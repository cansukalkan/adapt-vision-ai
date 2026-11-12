# Sprint 3 Retrospektif

## İyi giden
- **EfficientAD API spike'ı plandan önce yapıldı** ve ciddi bir sızıntıyı yakaladı. Anomalib'in Lightning modülü, harita quantile'larını doğrulama (= değerlendirme) verisinden hesaplıyordu. Kendi eğitim döngümüzü yazdık; quantile'lar train holdout'undan hesaplanıyor (ADR-010).
- **Ön-kayıt işe yaradı.** EfficientAD adım seçim kuralı sonuçlardan önce commit mesajına yazıldı. Sonuç kurala aykırı bir "tercih" doğurmadı: 10 000 adım seçildi. Toleranslar dev_search AUROC çözünürlüğüyle gerekçelendirildi.
- **Tekrarlanabilirlik üç ayrı koşuda tutarlı çıktı.** PatchCore capsule 0,9773 hem Sprint 2'de, hem S3 ana koşusunda, hem pilotta elde edildi. Pilot yapılandırma anahtarları yerelde yeniden hesaplanarak Colab çıktısıyla eşleştirildi.
- **Kopmada devam (`run_or_resume`)** ve aşamalı pilot, yeniden başlatmalarda biten koşuları tekrar yapmadı.

## İyileştirilecek
- **Süre tahmini yanlıştı (en ciddi süreç hatası).** Pilotu "~1,5 saat" diye planladım. EfficientAD koşusu PatchCore'un yaklaşık 10 katı sürdü (27 dk); pilotun 10 000 adımlık bölümü ~4,5 saat sürecekti. Durdurulup iki aşamaya bölündü. Sprint 2'deki "maliyet ölçeğe göre tahmin edilmeli" dersi model ailesi düzeyinde tekrarlandı. **Ders:** Pahalı bir koşudan önce her ailenin tek deney süresi ölçülür ve tahmin buna dayanır.
- **Fizibilite hesabında birim hatası.** Kod, üç kategoriyi tek politika bütçesine sığdırmaya çalışıyordu; protokolde birim kategori başınadır. Sonuçlar gelince yakalandı. **Ders:** Protokoldeki birim tanımı koda geçerken bir testle sabitlenir; test, protokol cümlesine atıf yapar.
- **Pilot tasarımında sıra hatası.** EfficientAD eylemleri, adım sayısı sabitlenmeden 10 000 adımda ölçülecekti; adım değişseydi maliyetler geçersiz kalacaktı. **Ders:** Sabitlenecek bir hiperparametre, ona bağlı ölçümlerden önce kararlaştırılır.
- **Beklenen değer hatası tekrarlandı.** `test_experiment`'te `n_pixel_images >= 3` yazılmıştı; sentetik fixture'da gerçek değer 2. Sprint 2'deki "beklenen sayıları betikle kontrol et" aksiyonu plan yazarken tam uygulanmadı.
- **Ortam sorunları temiz klonda çıktı:**
  - Windows MAX_PATH, scikit-learn'ün uzun yollu modüllerini kırdı; doğrulama kısa yolda yapılıyor.
  - `.python-version` yoktu; uv 3.14 seçiyordu (Colab 3.12). Sürüm sabitlendi.
- **flatfield maliyeti.** Büyük çekirdekli Gaussian filtresi capsule'da deneyi 6 kat uzattı. FFT ile kesin ama ancak ~2 kat hızlanabildi. Yöntem seçerken hesap maliyeti de önceden düşünülmeli.

## Bulgu → tasarım değişikliği
- **Mutlak drift yanıltıcı.** Kalite drift'i bozulmaları 18/18 yakaladı, ama temiz koşulda da 3 kategorinin 2'sinde alarm verdi. Sebep: train yalnız normallerden, dev_search ise %80 kusurlu görüntülerden oluşuyor. Ajanlara bu haliyle verilseydi D-BADE her vakada "veri kalitesi sorunu" görecekti.

## Sprint 4 için aksiyonlar
1. **Data Reliability rolünün kalite sinyali:** Göreli drift (koşul ↔ dev temiz) veya yalnız dev normalleriyle drift kullanılacak. Hangisinin kullanılacağı S4 planlamasında sonuç görülmeden seçilir ve yeni bir DEC'e yazılır. Mutlak drift yalnız betimsel kalır.
2. **Maliyet tahmini kuralı:** S4–S5'teki her Colab işinden önce süre tahmini `pilot_costs.csv` ile hesaplanır ve notebook başlığına yazılır.
3. **Protokol birimleri testte sabitlenir:** bütçe birimi, önbellek anahtarı (yapılandırma × kategori × seed), rol aktivasyon sınırları.
4. **ADR-011 kapsamı:** S4 ~30 SP büyüdü. Planlamada kapsam düşürme sırası (PB-52 ağ profilleri önce) baştan yazılır.
5. **Token bütçesi:** S4 ajan pilotunda ölçülür (DEC-003 §6).
