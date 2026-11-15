# Sprint 2 Ara Teslimi: Ajanlar Bölümü, Gerçek Ajan Zinciri, CPU Görsel Muayene

- **Tarih:** 15 Kasım 2026
- **Güncelleme:** Sprint 2 aynı gün tamamlandı; son kabul kaydı [acceptance.md](acceptance.md), sürüm notu [release_notes.md](release_notes.md). Bu belge ara teslimin tarihsel kaydıdır.
- **Durum (ara teslim anında):** Ara teslim. Sprint 2'nin çıkış kapısındaki üç iş henüz yapılmadığı için `sprint-02-demo` etiketi **atılmadı** (aşağıda "Kalanlar").
- **Karar:** [DEC-002](../../docs/decisions/DEC-002-agents-section-departments.md) (ürün sahibinin isteği: ayrı "Ajanlar" bölümü, departmanlı ve anlık 3D ofis)
- **Demo:** [demo/sprint-02.md](../../demo/sprint-02.md)

## Ekran görüntüleri

Hepsi çalışan uygulamadan alındı. Canlı ve sentetik görüntüler `scripts/capture_live.ps1` ile gerçek zamanlı yakalandı.

| Görüntü | Ne gösteriyor? |
|---|---|
| ![](screenshots/canli-11s.png) | **CANLI**, vaka açıldıktan 8 sn sonra: Koordinatör dosyayı Veri Uzmanı'na götürmüş ("📁 → Veri Uzmanı") |
| ![](screenshots/canli-16s.png) | **CANLI**, 13 sn: Veri Uzmanı dosyayı Görsel Analist'e taşıyor; Koordinatör masasına dönüyor |
| ![](screenshots/muayene-karo-catlak.png) | **Muayene**: orijinal + ısı haritası (çatlak birleşimi kırmızı), skor 16,25 / normal referans ≤ 7,18, kalite ölçümleri, 5 adımlı ajan izi |
| ![](screenshots/sentetik-30s.png) | **SENTETİK DEMO**, 30 sn: Hata Analisti dosyayı Deney Planlayıcı'ya götürüyor |
| ![](screenshots/sentetik-60s.png) | **SENTETİK DEMO**, 60 sn: bütün departmanlar işini bitirmiş; Bakım Danışmanı raporu Koordinatör'e götürüyor |
| ![](screenshots/ajan-sureci-kapali.png) | Ajan süreci kapalıyken üstteki sarı uyarı |

## Kabul kanıtları

### Gerçek ajan zinciri (uçtan uca)

Vaka `case_33c4ebdccc20` (kusurlu karo):

| Adım | Ajan | Süre | Sonuç |
|---|---|---:|---|
| intake | Koordinatör | 1 ms | Rota: Veri Uzmanı → Görsel Analist → Denetçi; çağrılmayan 6 rol gerekçeleriyle kayıtlı |
| data | Veri Uzmanı | 36 ms | Dosya sağlam, parmak izi doğru, kalite normal |
| vision | Görsel Analist | 3.709 ms | Skor 16,25 · normal referans ≤ 7,18 (oran 2,26) |
| validate | Denetçi | 2 ms | Şemaya uygun; desteksiz iddia yok |
| finalize | Koordinatör | 2 ms | İnsan Onay Masası'na gönderildi → vaka "İnsan incelemesi bekliyor" |

### Çökme ve devam (needs FR-22, NFR-04, AC-23)

| Saat | Olay |
|---|---|
| 11:13:35.971 | Vaka `case_88e920f73e42` açıldı (metal_nut, banka önbelleği silinmişti) |
| 11:13:38.800 | Tamamlanan adımlar: `intake, data` |
| 11:13:38.816 | Worker **zorla öldürüldü** (görsel analiz sürerken) |
| 11:13:40 | İş `running` durumunda asılı kaldı (sahibi ölü worker) |
| 11:13:57 | Worker yeniden başlatıldı: "Yarım kalan 1 iş kuyruğa geri alındı" |
| 11:14:01 | Vaka `awaiting_review`. **Aynı iş** 2. denemede tamamlandı |

`intake` ve `data` adımları **birer kez** kayıtlı, yani tekrar yapılmadılar. Yalnız yarım kalan `vision` yeniden çalıştı ve tek bir tahmin üretildi. Olay geçmişinde `job_queued, job_interrupted` var.

### Görsel modelin konum doğruluğu (gözle, demo görüntülerinde)

Isı haritasının en sıcak bölgesi tile çatlağında maskeyle örtüşüyor; capsule'de küçük çatlak bölgesinde zayıf ama doğru konumlu bir iz var. Bu bir **ölçüm değildir**. AUROC/piksel metrikleri Sprint 2'nin kalanındadır ve demo görüntüleri bilimsel kanıt sayılmaz (needs §29.4).

| Görüntü | Skor | Normal referans | Oran |
|---|---:|---:|---:|
| capsule · normal | 3,20 | 7,92 | 0,40 |
| capsule · çatlak | 7,44 | 7,92 | 0,94 |
| metal_nut · normal | 6,46 | 7,53 | 0,86 |
| metal_nut · büküntü | 8,04 | 7,53 | 1,07 |
| tile · normal | 6,94 | 7,18 | 0,97 |
| tile · çatlak | 16,25 | 7,18 | 2,26 |

Bulgu (keşifsel): capsule çatlağı normal aralığın içinde kaldı. 224×224 çözünürlük ince kusurları kaçırabilir (needs §7.1). Bu, S3'teki çözünürlük deneyinin gerekçesidir.

### Testler

| Paket | Sonuç |
|---|---|
| `uv run pytest` | **90 geçti** (38 unit + 52 entegrasyon, gerçek PostgreSQL) |
| `npm test` (vitest) | **22 geçti** (olay deposu, yol planlama, yönetmen, sentetik senaryo) |
| `uv run ruff check .`, `npm run build` (TypeScript strict) | Temiz |

Öne çıkan testler:
- iki worker aynı işi alamaz;
- süresi dolan iş kuyruğa döner;
- 3 başarısız denemeden sonra iş durur;
- veri kontrolü başarısızsa zincir durur ve görsel model hiç çağrılmaz;
- yarıda kalan iş tamamlanmış adımları tekrar yapmaz;
- SSE akışı yeni eklenen olayı anında iletir;
- sentetik senaryodaki her olay `synthetic` olarak işaretlidir;
- görev devri teslim edilmeden alıcı ajan "çalışıyor" görünmez.

## Kalanlar (Sprint 2 çıkış kapısı için)

| Madde | Neden önemli |
|---|---|
| PB-11 Split kilidi; final test görüntüleri ayrı köke | needs §5.3: final test erişimini fiziksel olarak ayırmak |
| PB-17 `demo` Compose profili (db + api + worker container'ları) | needs AC-32: S2 sonunda paket demo |
| PB-18 AUROC, AUPRC, pixel-AUROC; elle doğrulanmış küçük test | Görsel modelin ölçülmüş kalitesi |
| PB-14 Klasik özellik referansı | needs §7.1 karşılaştırma tabanı |

## Teknik notlar

- **Windows uyumluluğu:** Psycopg'nin async modu Windows'un varsayılan olay döngüsüyle çalışmıyor. SSE dinleyicisi bu yüzden senkron bağlantıyla, iş parçacığında, 1 saniyelik dilimlerle bekliyor.
- **Ekran görüntüleri:** Sanal zamanlı headless Edge, açık SSE akışını bitmemiş sayıp beklemeyi bitiremiyor ve animasyon karelerini ilerletmiyor. Çözüm:
  - durağan görüntülerde `?yoklama=1` parametresi;
  - hareketli anlarda DevTools protokolüyle gerçek zamanlı yakalama (`scripts/capture_live.ps1`).
- **Bağımlılık:** torch, torchvision, scikit-learn ve psutil artık ana bağımlılık (`uv sync` yeterli).
