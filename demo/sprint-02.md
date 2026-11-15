# Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika)

**Gösterilen:**
- Vaka açılınca gerçek ajanlar sırayla çalışır.
- Ajanlar sekmesindeki departmanlı 3D ofiste biri işini bitirince dosyayı yürüyerek bir sonrakine götürür.
- Sonuç Muayene sekmesinde ısı haritası ve skorla görünür.

**Dürüstlük notu:** Ajanlar bu sürümde **kural tabanlıdır, LLM kullanmaz**. D-BADE, Kanıt Araştırmacısı gibi rollerin gerçek işi henüz yok; ofiste "Sprint 5'te" yazar ve yalnız **SENTETİK DEMO** modunda hareket ederler.

## Ön koşul

[README → Kurulum](../README.md#kurulum-ilk-sefer) tamamlanmış ve Docker Desktop açık olmalı. İki PowerShell penceresi aç:

```powershell
# 1. pencere
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
docker compose up -d db
uv run adapt serve
```

```powershell
# 2. pencere
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
uv run adapt worker
```

Bir kategoride ilk analiz birkaç saniye sürer, çünkü o kategorinin normal bankası kurulur. Sonraki analizler önbellekten hızlıdır.

**Docker ile (alternatif ön koşul):** İki pencere yerine tek komut yeter: `docker compose --profile demo up -d --build`. Aşağıdaki adımlar aynıdır. 8. adımda `Ctrl+C` yerine `docker compose stop worker`, 9. adımda `docker compose start worker` kullan.

## Adımlar

| # | Ne yapılır | Ne görülür | Ne kanıtlanır |
|---|---|---|---|
| 1 | Tarayıcıda http://127.0.0.1:8000/ajanlar/ | Beş departman (Koordinasyon, Veri Güvenilirliği, Görsel Analiz, Araştırma & Deney, Kanıt & Doğrulama), 9 ajan, sunucu dolabı, İnsan Onay Masası; sol üstte yeşil **CANLI** | Ofis gerçek backend'e bağlı |
| 2 | Bir departman tabelasına tıkla; sonra "Tüm ofis" | Kamera o departmana gider ve geri döner | Gezinme |
| 3 | İkinci sekmede http://127.0.0.1:8000 (Muayene). Kusurlu karo (tile) görüntüsünü seç, **Vaka oluştur ve analiz et** | "Vaka açıldı ve ajanlara gönderildi" | Vaka ve iş aynı transaction'da kuyruğa girdi |
| 4 | Hemen Ajanlar sekmesine dön | Koordinatör çalışır, sonra elinde sarı dosyayla ("📁 → Veri Uzmanı") koridordan yürür. Veri Uzmanı kontrol eder, dosyayı Görsel Analist'e götürür; Görsel Analist çalışır ("Normal referans bankası: n/100"); Denetçi'ye, sonra Koordinatör'e geçer. İnsan Onay Masası "Senin onayını bekliyor" der. Sağda "Şu an çalışanlar" ve olay akışı | Her hareket gerçek bir olaydan gelir. Olay akışındaki zamanlar gerçek zamandır; animasyon sırayla oynatılır |
| 5 | Muayene sekmesinde vakayı aç | Orijinal ve ısı haritası yan yana: çatlak bölgesi kırmızı. Skor çubuğu ve kesikli "normal referans" çizgisi. "Bu modelin ölçülmüş başarısı" kutusu (AUROC, güven aralığı, klasik modelle karşılaştırma). Veri Uzmanı ölçümleri ve 5 adımlı ajan izi | Gerçek model çıktısı, ölçülmüş kalite ve izlenebilirlik |
| 6 | Ajanlar'da "Gerçek kayıt" listesinden bu vakayı seç | Mavi **GERÇEK KAYIT** rozeti; aynı zincir baştan oynatılır | Geçmiş akış yeni hesaplama yapmadan izlenir |
| 7 | **Sentetik demo** düğmesi | Turuncu kesikli **SENTETİK DEMO · gerçek iş değildir** rozeti. Bütün departmanlar sırayla çalışır: Hata Analisti → Deney Planlayıcı → D-BADE → sunucu dolabının LED'leri yanar → Kanıt → Denetçi → Bakım Danışmanı | Gelecekteki tam akış örneklenir; backend'e hiçbir şey yazılmaz |
| 8 | **Canlı** düğmesine dön. 2. pencerede `Ctrl+C` | "Ajan süreci kapandı". Sayfanın üstünde sarı uyarı: "Ajan süreci kapalı…" | Kapalı süreç dürüstçe gösterilir |
| 9 | Worker kapalıyken yeni bir vaka aç, sonra `uv run adapt worker` | Vaka "Analiz sırasında" bekler; worker açılınca ajanlar çalışır | Kuyruk kalıcıdır |

## Bilinen sınırlar

- Ajan zinciri sabit bir kural rotasıdır (Veri → Görsel → Denetim). Duruma göre farklı uzman çağırma S4'te gelecek.
- İnsan Onay Masası'nda henüz onay/ret düğmesi yok (S4, PB-30).
- Skor için kalibre bir eşik yok; skor yalnız "normal referans aralığı" ile karşılaştırılır.
