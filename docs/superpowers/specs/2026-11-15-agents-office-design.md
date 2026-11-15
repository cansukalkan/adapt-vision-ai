# Ajanlar Bölümü ve Gerçek Ajan Zinciri — Tasarım

- **Tarih:** 15 Kasım 2026 · **Durum:** Kabul edildi (ürün sahibi)
- **Dayanak:** needs §10, §17, §18, §28; karar [DEC-002](../../decisions/DEC-002-agents-section-departments.md)

## 1. Amaç

Ajanların çalışmasını **ayrı bir bölümde**, **departmanlara ayrılmış** bir 3D ofiste, **anlık** olarak göstermek. Ekrandaki her hareket backend'de gerçekten olan bir işe karşılık gelir. Tek istisna, kalıcı rozetle işaretlenen sentetik demodur.

## 2. Bölümler

| Sayfa | Adres | İçerik |
|---|---|---|
| Muayene | `/` | Vaka oluşturma, vaka listesi, vaka ayrıntısı (görüntü, ısı haritası, skor, kalite kontrolleri, ajan izi), olay akışı |
| Ajanlar | `/ajanlar/` | Tam ekran 3D ofis, "Şu an çalışanlar" listesi, canlı olay akışı, seçili ajan paneli, mod seçimi |

Üst menü iki sayfada da aynıdır. 3D kodu (Three.js) yalnız Ajanlar sayfasında yüklenir.

## 3. Departmanlar ve ajanlar

| Departman | Ajan (`role_id`) | needs §10 rolü | Bu sprintte gerçek işi |
|---|---|---|---|
| Koordinasyon Merkezi | Koordinatör (`supervisor`) | Supervisor | Vakayı kabul eder, rota kararı verir, zinciri kapatır |
| Veri Güvenilirliği | Veri Uzmanı (`data_reliability`) | Data Reliability | Parmak izi, açılabilirlik, boyut, bulanıklık, pozlama kontrolü |
| Görsel Analiz | Görsel Analist (`vision_analyst`) | Vision Analysis | MobileNetV3 + patch-NN: skor ve ısı haritası |
| Görsel Analiz | Hata Analisti (`failure_analyst`) | Failure Analysis | Yok. Geliştirme hata profili S3'te |
| Araştırma & Deney | Deney Planlayıcı (`experiment_planner`) | Hypothesis/Experiment Planner | Yok (S3) |
| Araştırma & Deney | D-BADE Karar Uzmanı (`dbade_decision`) | D-BADE Decision | Yok (S5) |
| Araştırma & Deney | Deney Yürütücü **sunucusu** (`experiment_runner`) | Experiment Runner (araç servisi, ajan değil) | Yok (S3) |
| Kanıt & Doğrulama | Kanıt Araştırmacısı (`evidence_researcher`) | Evidence Research | Yok. Onaylı belge koleksiyonu yok; Koordinatör bunu gerekçeli olarak kaydeder |
| Kanıt & Doğrulama | Denetçi (`validator`) | Validation/Critic | Sonucun şemasını ve iddia sınırlarını denetler |
| Kanıt & Doğrulama | Bakım Danışmanı (`maintenance_advisor`) | Maintenance Support | Yok (S5) |
| Ortak alan | İnsan Onay Masası (`human_review`) | İnsan kararı | Vaka incelemeye hazır olunca "senin onayını bekliyor" |

Yerleşim, roller ve renkler `configs/office/layout.json` dosyasındadır. API bunu `/api/office/layout` adresinden verir; tarayıcı yerleşimi kendisi uydurmaz.

## 4. Gerçek ajan zinciri (bir vaka için)

```text
Vaka oluşturuldu ──(aynı transaction)──▶ jobs: case_pipeline (queued)
Worker işi sahiplenir (FOR UPDATE SKIP LOCKED + süreli lease)
 1. Koordinatör      tool_started → tool_completed  (rota kararı + çağrılmayan roller ve gerekçeleri)
 2. handoff          Koordinatör → Veri Uzmanı
 3. Veri Uzmanı      tool_started → tool_completed | tool_failed (QUALITY_BLOCKED → zincir durur)
 4. handoff          Veri Uzmanı → Görsel Analist
 5. Görsel Analist   tool_started → (ilerleme: banka parçaları) → tool_completed (skor, ısı haritası)
 6. handoff          Görsel Analist → Denetçi
 7. Denetçi          tool_started → tool_completed (şema + iddia sınırı denetimi)
 8. handoff          Denetçi → Koordinatör
 9. Koordinatör      tool_completed ("incelemeye hazır"); İnsan Onay Masası: waiting_human
```

- Her adımın durum değişikliği ve olayı **aynı transaction'da** yazılır. Adım sonuçları `agent_results` tablosunda tutulur.
- İş yarıda kalırsa (worker kapanır), lease süresi dolunca iş `interrupted` olarak uzlaştırılır ve yeniden kuyruğa alınır. Tamamlanan adımlar tekrar yapılmaz.
- Ajanlar bu sprintte **kural tabanlıdır (LLM yok)**. Arayüzde bu açıkça yazar (needs §19.1, çalışma profili 1).

## 5. Görsel model (CPU)

- **Encoder:** MobileNetV3-Small, `features[:9]`, 224×224, dondurulmuş.
- **Normal banka:** Kategorinin `train` bölmesinden seed'li en fazla 100 görüntü. Bunların 10'u bankaya girmez; normal referans skorları için ayrılır. Banka en fazla 5.000 patch içerir.
- **Önbellek:** Görüntü özellikleri `cache/features/<encoder_sürümü>/<sha256>.npy` altında tutulur. Banka parçalar hâlinde kurulur ve her parça bir ilerleme olayı üretir.
- **Skor:** En uzak patch'in en yakın normal komşusuna mesafesi. Isı haritası 14×14 mesafe haritasının orijinal boyuta büyütülmüş hâlidir; `artifacts/heatmaps/` altına kaydedilir.
- **Eşik yok:** Ekranda skor ve "normal referans aralığı" (ayrılmış 10 normal görüntünün en yüksek skoru) gösterilir. Bu kalibre bir olasılık değildir ve kesin karar değildir.

## 6. Anlık akış

- `events` tablosuna her eklemede PostgreSQL `NOTIFY adapt_events` tetiklenir (migration 0002).
- `GET /api/office/stream?after_seq=N` (Server-Sent Events) bildirimi alınca yeni olayları gönderir; 15 saniyede bir "kalp atışı" yollar.
- Tarayıcı bağlantı koparsa son `seq`'ten yeniden bağlanır. SSE kullanılamazsa 2 saniyelik yoklamaya döner.

## 7. Animasyon kuralları

- Durum **yalnız** olaydan gelir. Animasyonlar her ajan için ayrı bir kuyrukta sırayla oynatılır.
- Gerçek süreler ve zaman damgaları panelde ayrıca görünür; animasyon süresi hesaplama süresi sayılmaz.
- `handoff`: gönderen ajan dosyayı alır, koridordan alıcının masasına yürür, teslim eder ve geri döner.
- `running`: yazma hareketi, parlayan ekran, başının üstünde aşama ve ilerleme.
- Boşta: hareketsiz, yalnız sabit duruş. Hiçbir ajan hareket etmiyorsa sahne yeniden çizilmez.

## 8. Modlar

| Mod | Kaynak | Rozet |
|---|---|---|
| CANLI | SSE ile gelen gerçek olaylar | yeşil `CANLI` |
| GERÇEK KAYIT | Seçilen geçmiş vakanın olayları (`trace_id`), özgün sırayla; yeni hesaplama yok | mavi `GERÇEK KAYIT` |
| SENTETİK DEMO | Tarayıcıdaki sabit senaryo; backend'e hiçbir şey yazılmaz | turuncu `SENTETİK DEMO · gerçek iş değildir` |

## 9. Test

- **Backend:**
  - İş kuyruğu: sahiplenme, lease, uzlaştırma, çift sahiplenme yok.
  - Zincir: olay sırası, aynı transaction, kalite engeli, yarıda kalan işin devamı.
  - Veri kontrolleri ve görsel model: gerçek küçük görüntüler.
  - SSE: olay eklenince akışa düşmesi.
- **Frontend:**
  - Olaylardan animasyon kuyruğu (yönetmen).
  - Koridor yol planı.
  - Mod ayrımı.
- **Uçtan uca:** gerçek vaka → worker → Ajanlar ekranında hareket (ekran görüntüleri).
