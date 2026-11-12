# DEC-004 — Politika koşusu protokolü, kalite sinyali ve baseline politikaları

- **Durum:** Kabul edildi · 2026-11-12 · S4 planlaması (PB-24, PB-25)
- **İlgili:** needs §11.1–11.4, §12.1, §12.3; protokol §4–§5; [DEC-003](DEC-003-catalog-budget-tolerances.md); S3 retro aksiyonu 1
- **Sonuç görülme durumu:** Hiçbir politika koşusu yapılmadan ve göreli drift hiç hesaplanmadan yazıldı. S3'te görülen tek şey mutlak drift tablosudur (train → dev); bu karar o tablonun ortaya koyduğu ölçüm hatasını düzeltir.

## 1. Kalite sinyali: göreli drift

- **Tanım:** Hedef koşulun dev_search görüntüleri, aynı dev_search görüntülerinin temiz hâliyle karşılaştırılır. Yöntem `drift_v1`'dir: KS + Holm, α 0,01, etki ≥ 0,5, en az 20 örnek. Bozulma türünün iki dev şiddeti ayrı sınanır; sinyal, sürüklenen özelliklerin birleşimidir. Hedef `clean` ise sinyal `not_applicable` olur.
- **Gerekçe:** S3'te mutlak drift (train → dev_search) temiz koşulda 3 kategorinin 2'sinde alarm verdi. Train yalnız normal görüntülerden, dev_search ise yaklaşık %80 kusurlu görüntülerden oluşur. Göreli karşılaştırmada iki taraf aynı görüntülerdir; fark yalnız çekim koşulundan gelir.
- **Reddedilen:** Yalnız dev normalleriyle drift. Kategori başına 9–13 normal vardır; bu, `min_samples` = 20'nin altındadır ve her zaman `insufficient_samples` döner.
- **Sınırlılık:** Aynı görüntüler iki kez kullanıldığı için örnekler eşleştirilmiştir. KS testi bağımsız örneklem varsayar; sinyal yalnız tarama amaçlıdır, anlamlılık iddiası taşımaz.
- **Kullanım:** Mutlak drift deney kaydında betimsel olarak kalır. Politikalara yalnız göreli sinyal gider; sinyal `a_quality_profile` eylemiyle üretilir ve maliyeti bütçeye dahildir.

## 2. Hedef skoru Q

- **Q(clean):** temiz koşul image-AUROC'u.
- **Q(tür):** türün dev şiddetlerindeki (s1, s2) image-AUROC'larının ortalaması. Görülmemiş şiddet (3) yalnız final dış dayanıklılık testindedir (needs §12.2).
- **Koruma ölçütleri:** temiz image-AUROC ve AUPRO.
- **Geçersiz deney:** Q hesaplanamayan (tek sınıf, eksik sonuç) ya da durumu `ok` olmayan deneyler kabul edilemez.

## 3. Politika koşusu

- **Birim:** politika × kategori × hedef × seed (DEC-003 §2). Bütçe 2 GPU-saat ve en fazla 8 pahalı fit'tir.
- **Başlangıç (E0):** `initial_config(family)` değerlendirmesi bütün politikalar için ortaktır ve politika bütçesine yazılmaz; ayrıca raporlanır. Bütün politikalar aynı incumbent'tan başlar (AC-12).
- **Aday:** incumbent'a tek bir D/M eylemi eklenerek elde edilen yapılandırma. Aynı yapılandırma anahtarını değiştiren eski eylem yenisiyle yer değiştirir. Koşu içinde daha önce değerlendirilmiş yapılandırmalar aday değildir; bu kural bütün politikalar için aynıdır. B2/E2 (TPE) bunun istisnasıdır, çünkü tam yapılandırma önerir: önerdiği yapılandırma `initial + eylem kümesi` olur.
- **Rezervasyon:** Yapılandırmanın başlangıçtan farkını oluşturan eylemlerin dondurulmuş üst maliyetleri toplanır. Her üst maliyet tam bir deneyi içerdiği için toplam muhafazakârdır. Rezerve edilemeyen aday seçilemez. Deneyden sonra gerçek maliyet yazılır; önbellekten gelen sonuç için orijinal ölçüm kullanılır (needs §11.4 sanal maliyet).
- **Zaman aşımı:** deney süreci rezervasyonun GPU (yoksa duvar) saniyesini aşarsa durdurulur (`TOOL_TIMEOUT`), harcanan süre maliyete yazılır. Colab'da deney ayrı süreçte koşar; yerel CPU testlerinde süreç içi koşar ve zaman aşımı uygulanmaz.
- **Kabul:** şu üç koşul birlikte sağlanmalıdır:
  - Q − Q(incumbent) ≥ 0,005;
  - temiz AUROC ≥ temiz AUROC(E0) − 0,01;
  - AUPRO ≥ AUPRO(E0) − 0,02 (E0'da AUPRO yoksa bu koşul uygulanmaz).

  Koruma ölçütleri birikmiş kaymayı önlemek için incumbent'a değil E0'a göre ölçülür. Karşılaştırmalarda kayan nokta payı 1e-9'dur.
- **Durma:** aşağıdakilerden ilk gerçekleşen koşuyu durdurur:
  - politika `stop` der;
  - 8 fit dolar;
  - art arda 3 geçerli deney kabul edilmez (başarısız veya geçersiz deney sayacı ne artırır ne sıfırlar);
  - aday kalmaz (`no_feasible_action`);
  - adaylar var ama hiçbiri rezerve edilemez (`budget_exhausted`).
- **Kopmada devam:** koşu, ortak deney önbelleğiyle baştan yeniden oynatılır. Politikalar deterministik olduğu için aynı kararlar alınır ve tamamlanmış deneyler önbellekten gelir. Başarısız deneyler de önbellekte kalır; yeniden oynatmada yeniden koşulmaz.

## 4. Baseline politikaları (needs §12.1)

| Kimlik | Grup | Seçim | Eylem uzayı |
|---|---|---|---|
| `e0` | E0 | Adaptasyon yok | — |
| `e1` | E1 | Sabit sıra: `d_illum_gain → d_illum_flatfield → d_aug_photometric → d_resize_320` | Yalnız D |
| `e2` | E2 | TPE (klasik HPO) | Yalnız M |
| `b0` | B0 ≡ E3 | Sabit karma sıra: `d_illum_gain → m_pc_coreset_025 → d_illum_flatfield → m_pc_neighbors_3 → d_aug_photometric → m_pc_coreset_001 → d_resize_320` | D + M |
| `b1` | B1 | Uygun adaylar arasından eşit olasılıklı rastgele seçim; RNG tohumu (seed, adım) | D + M |
| `b2` | B2 | TPE | D + M |
| `b6` | B6 | Kural tabanlı (aşağıda) | D + M + `a_quality_profile` |

- **TPE (`e2`, `b2`):**
  - Optuna `TPESampler(seed=seed, n_startup_trials=3)`, amaç Q'yu büyütmek.
  - Arama uzayı: her yapılandırma anahtarı için "değiştirme" ya da o anahtarı değiştiren katalog eylemlerinden biri. Uzay katalogdan türetilir; böylece B2 diğer politikalarla aynı karma kataloğu kullanır (needs §12.1).
  - Koşuda daha önce görülen yapılandırma yeniden koşulmaz; kayıtlı değeri TPE'ye bildirilir.
  - Art arda 50 örnekte yeni yapılandırma çıkmazsa politika durur.
- **Kural tabanlı (`b6`):**
  1. Önce `a_quality_profile` ile göreli drift sinyali alınır.
  2. Fotometrik özellikler (`brightness_mean`, `contrast_std`, `clipped_fraction`) sürüklendiyse önce `d_illum_gain`, sonra `d_illum_flatfield` denenir.
  3. Keskinlik özelliği (`blur_laplacian_var`) sürüklendiyse `d_resize_320`, sonra `d_aug_photometric` denenir.
  4. Sinyal yoksa (`no_drift`, `not_applicable`, `insufficient_samples`) model eylemleri denenir: `m_pc_coreset_025 → m_pc_neighbors_3 → m_pc_coreset_001`.
  5. Ardından kalan eylemler B0 sırasıyla denenir.
- **Sabit sıralar:** Sıralar sonuç görülmeden, veri ve model eylemleri dönüşümlü olacak şekilde ve katalog sırasıyla yazıldı.
- **Sonraya kalanlar:** E4 ≡ B5 (D-BADE) ile B3/B4 S5'tedir.
