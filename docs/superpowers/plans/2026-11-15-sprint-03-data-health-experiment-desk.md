# Sprint 3 — Veri Sağlığı ve Deney Masası: Tasarım ve Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal (needs §22 S3, §29.2):** Kontrollü düşük kalite/bozuk/tekrarlı örnek → kalite bayrağı ve karantina → izinli veri/model adayını seç → sonuç ve maliyeti karşılaştır. Sabit / rastgele / kural seçicilerin kuyrukları, 1–5 dk parçalar, 60 dakikalık oturum kapısı, yedek → boş veri tabanına geri yükleme.

**Spec:** needs §6, §7.3, §11, §12, §27, §30.5 · Karar: [DEC-004](../../decisions/DEC-004-action-catalog-and-guardrails.md)

## Tasarım özeti

### A. Veri sağlığı (Data Reliability ajanı)
- `adapt data health --category capsule`: araştırmaya açık bütün görüntülerde (train, dev_search, dev_confirm) şu kontroller yapılır:
  - açılabilirlik, parmak izi, boyut;
  - bulanıklık ve pozlama (`quality_rules_v1`);
  - **algısal hash** (dHash, 64 bit) ile yakın tekrar arama.
- Sonuçlar `quality_issues` tablosuna yazılır. Engelleyici sorunlar `quarantined` olarak işaretlenir. Ham dosya taşınmaz; karantina bir kayıttır.
- Yakın tekrar grubu iki farklı bölmeye düşüyorsa bu **split çakışmasıdır**. Rapora yazılır ve deney başlatmayı engeller.
- **Hata enjeksiyonu:** geliştirme görüntülerinden türetilen kontrollü bozuk kopyalar (`data/derived/health_fixture/`, git dışı) üretilir: kesik dosya, yanlış boyut, bulanık, karanlık, kopya. Kontrollerin bunları yakalama oranı ölçülür: tür başına precision ve recall (needs §13).

### B. Kontrollü bozulmalar ve veri sürümleri
- Koşullar: `clean`, `illumination_s1` (parlaklık ×0,55 ve gama 1,4), `blur_s1` (Gauss σ = 2). Bozulmalar deterministik ve sürümlüdür.
- Bozulma ölçüm anında geliştirme görüntüsüne uygulanır. Aynı görüntünün temiz ve bozulmuş hâli aynı grup kimliğini taşır (needs §12.4). Final teste uygulanmaz.
- Her türetilmiş veri `dataset_versions` tablosunda kaydedilir: ebeveyn, dönüşüm, parametre, kod özeti, manifest özeti.

### C. Eylem kataloğu ve deney (DEC-004)
- **Veri eylemleri:** ışık normalizasyonu (gri dünya + histogram germe), çözünürlük 224 → 320, banka görüntülerine parlaklık çeşitlendirmesi.
- **Model eylemleri:** banka 5.000 → 10.000 patch, k = 1 → 3 komşu ortalaması, özellik katmanı `features[:7]` (daha ince ayrıntı).
- **Deney:** bir aday yapılandırma × koşul (`clean` / `illumination_s1` / `blur_s1`) × `dev_search`. Ölçülenler: AUROC, maliyet (duvar saati ve CPU saniyesi) ve başarısızlık.
- **Kabul kapısı:** geliştirme kazanımı ≥ 0,005 ve temiz koşulda düşüş ≤ 0,01. Bütçe aşılmaz.

### D. Seçiciler (B ekseni, ilk üçü)
- **B0 sabit:** katalog sırası.
- **B1 rastgele:** seed'li rastgele sıra.
- **B6 kural:** Veri Uzmanı'nın kalite sinyaline göre: aydınlatma kayması → ışık normalizasyonu önce; bulanıklık → çözünürlük önce; sinyal yoksa model eylemleri önce.
- Her kampanya: politika × koşul × seed. En fazla 4 aday; incumbent (en iyi kabul edilen yapılandırma) güncellenir.
- Çağrılmayan alternatifler ve gerekçeleri karar izine yazılır.

### E. Kampanya işi ve ajanlar
- `jobs.kind = "experiment_campaign"`. Her aday bir adımdır (1–5 dk). Biten adım tekrar yapılmaz.
- Ofiste Araştırma & Deney departmanı gerçek işe bağlanır:
  1. Koordinatör kampanyayı kabul eder.
  2. Veri Uzmanı kalite sinyalini hazırlar.
  3. Hata Analisti hata profilini çıkarır (kusur türüne göre en zayıf grup).
  4. Deney Planlayıcı adayları seçer.
  5. Deney Sunucusu çalıştırır (LED'ler gerçek işte yanar).
  6. Denetçi kabul kapısını uygular.
  7. Koordinatör kapatır.

### F. 60 dakikalık oturum (needs §27, FR-22, NFR-13)
- `sessions` tablosu kullanılır. Deney kampanyası yalnız aktif oturumda çalışır.
- 55. dakikadan sonra yeni aday başlatılmaz. 60. dakikada oturum kapanır; iş checkpoint'le kuyruğa bırakılır.
- Kullanıcı duraklatabilir ve sonra devam ettirebilir.
- `adapt session start|status|pause|resume|close` komutları ve API.

### G. Yedek ve geri yükleme (needs §30.5, FR-31, AC-33)
- `adapt backup create`:
  - `pg_dump` (veri tabanı container'ında);
  - dosya parmak izi manifesti (`artifacts/`, `cache/banks/`);
  - özet bilgisi (tablo sayıları, son olay numarası);
  - hepsi `backups/<zaman>/` altında (git dışı).
- `adapt backup verify`:
  - geçici boş bir veri tabanına geri yükler;
  - tablo sayılarını, ilişkileri, son olay imlecini ve dosya özetlerini karşılaştırır;
  - örnek bir vakanın açılabildiğini kontrol eder;
  - geçici veri tabanını siler.

### H. Arayüz: üçüncü sekme "Deneyler"
- Veri sağlığı raporu: sorunlar, karantina ve split çakışması.
- Kampanya başlatma: politika, koşul, seed.
- Aday tablosu: aile, AUROC, fark, maliyet, kabul/ret ve gerekçe.
- En iyi sonuç / maliyet eğrisi.
- Oturum paneli: kalan dakika, duraklat/devam.

## Görevler
1. DEC-004 (katalog ve toleranslar) — sonuç görülmeden commit.
2. Veri sağlığı: dHash, yakın tekrar, `quality_issues`, karantina, split çakışması, hata enjeksiyonu ölçümü (+ testler).
3. Bozulmalar, `dataset_versions`, deney yapılandırması ve aday değerlendirici (+ testler).
4. Seçiciler ve kampanya yürütücüsü; oturum kapısı (+ testler).
5. Kampanya işi, worker'a bağlama, ajan olayları (+ testler).
6. Yedek ve geri yükleme (+ gerçek PostgreSQL testi).
7. API ve "Deneyler" sekmesi; ekran görüntüleri.
8. Kampanya pilotu (capsule, 3 koşul, B0/B1/B6, seed 0); gerçek 60 dakikalık oturum testi; kabul, belgeler, `sprint-03-demo`.
