# DEC-008: Final Değerlendirme Protokolü (Sprint 6)

- **Tarih:** 16 Kasım 2026
- **Durum:** Kabul edildi. Final test hiç açılmadan yazıldı.
- **Karar veren:** Ürün sahibi ("final testi en sonda aç") ve geliştirici
- **Bağlam:** needs §12.4, §13, §24.2 (AC-14, AC-15, AC-16) · [DEC-003](DEC-003-category-and-split-lock.md) (split kilidi) · [DEC-007](DEC-007-dbade-protocol-preregistration.md) (ön kayıt)

## Karar 1: Ne zaman

Final test, Sprint 6'nın **son teknik adımıdır**. Diğer bütün işler (yeniden üretim, geri dönüş, performans, Docker) bittikten ve değerlendirme paketi dondurulup commit edildikten sonra **bir kez** çalıştırılır.

## Karar 2: Ne değerlendirilir (değerlendirme paketi `final_v1`)

Paket, final test açılmadan `configs/protocol/final_v1.json` olarak yazılır. Final sonucuna bakılarak paketten hiçbir şey çıkarılmaz veya eklenmez.

### A. Ana tez karşılaştırması (`protocol_v1` matrisi, capsule)

- `protocol_v1`'in 72 kampanyasının her birinin **son incumbent'ı**, kendi koşulu ve seed'iyle.
- Her (koşul, seed) için başlangıç yapılandırması (E0): 9 ölçüm.
- Koşullar final görüntülerine geliştirmedekiyle **aynı deterministik dönüşümle** uygulanır (`conditions-v1`). Etiket ve görüntü havuzu değişmez.

### B. Muayene modeli (Sprint 2 dondurulmuş modeli)

- MobileNetV3 + patch-NN ve klasik referans; capsule, tile ve zipper; temiz koşul, varsayılan banka örneklemesi.

## Karar 3: Ölçütler

- **Görüntü düzeyi:** AUROC; final görüntüleri üzerinde bootstrap %95 GA (normal ve kusurlu ayrı katmanlı, 1.000 tekrar).
- **Piksel düzeyi:** pixel-AUROC; yalnız B bölümü, maskesi olan görüntüler.
- **Final kazancı (A):** `AUROC_final(incumbent) − AUROC_final(E0, aynı koşul ve seed)`.

## Karar 4: Final karşılaştırmaları (A)

- **Ana:** `dbade − fixed` final kazancı; 9 hücrede eşleştirilmiş fark, hücre düzeyinde bootstrap %95 GA, işaret çevirme testi.
- **İkincil:** `dbade − random`, `dbade − rule`. Üç karşılaştırmaya Holm düzeltmesi uygulanır.
- **Keşifsel:** Bütün seçicilerin final kazancı tablosu; ablation'lar; geliştirme → final tutarlılığı (geliştirme kazancının işareti finalde korunuyor mu).
- **Pratik anlamlı fark:** final kazancında 0,005 (DEC-007 ile aynı).
- Not: `AUC_norm` bir arama süreci ölçütüdür ve yalnız geliştirmede tanımlıdır; finalde hesaplanmaz.

## Karar 5: Nasıl (bir kez ve ayrık)

- Değerlendirme kodu (`evaluation/final.py`) yalnız `final_root` altındaki ayrı alanı okur.
  - Araştırma tarafındaki `SplitGuard` final testi reddetmeye devam eder; final modülü araştırma ajanlarından ve worker'dan çağrılamaz.
- Her final dosyası çalıştırmadan önce `final_manifest.json` ile SHA-256 kontrolünden geçer. Uyuşmazlık varsa çalışma durur.
- Komut yalnız `adapt final run --once` ile çalışır. Dondurulmuş `protocol_v1` ve `final_v1` paketlerinin özetleri kontrol edilir.
- Sonuç, paket özetiyle tekil bir veri tabanı kaydına (`final_runs`) yazılır. İkinci çalıştırma kodla ve veri tabanı kısıtıyla reddedilir.
- Sonuç ne çıkarsa raporlanır. Final sonucuna bakarak yöntem, kategori veya seed seçilmez.
- Kod hatası çıkarsa protokol ihlali olarak açıklanır; düzeltilmiş ikinci çalıştırma ayrıca etiketlenir ve ana sonuç yerine geçmez.

## Karar 6: Sınırlar raporda zorunlu

Raporda şunlar açıkça yazılır:
- tek ana kategori;
- 9 hücre;
- final test boyutu;
- deterministik seçicilerde seed'in anlamı;
- D-BADE parametrelerinin pilot sonrası seçildiği;
- LLM tabanlı seçicilerin çalıştırılmadığı.
