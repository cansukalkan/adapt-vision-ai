# Sprint 2 Retrospektif

## İyi giden
- **Gerçek veriyi model sonucundan önce incelemek** gerçek bir sızıntıyı ortaya çıkardı: tile'da `test/rough/002` ve `test/rough/008`, eğitimdeki karoların kusurlu hâliydi (dHash 6 ve 16). Sabit eşikle çalışılsaydı ya bu sızıntı kaçacaktı ya da capsule'da sahte tekrarlar üretilecekti. Kategori bazlı göreli eşik (DEC-002) görsel incelemeyle doğrulandı.
- **Plan öz-denetimi ve TDD** iki doğruluk hatasını kod yazılmadan önce ya da ilk koşuda yakaladı:
  - türev raporlarda final kimliği sızıntısı (tam raporlar final köküne taşındı),
  - Anomalib coreset seçiminin NumPy global RNG'sine bağlı olması (aynı seed farklı model üretiyordu).
- API spike'ı (R18) plan yazılmadan önce yapıldı; adapter ilk denemede çalıştı.
- AUROC, scikit-learn ile 1e-15 içinde aynı çıktı.

## İyileştirilecek
- Bash heredoc içindeki `\n` / `\s` kaçışları iki kez bozuk kod üretti (ruff yakaladı). Kod üreten betikler artık dosya olarak yazılıp çalıştırılıyor.
- Plandaki bazı testlerin beklenen değerleri (split tabakası, IoU çözünürlüğü) plan aşamasında elle hesaplanırken hatalıydı; öz-denetimde düzeltildi. Plan yazarken beklenen sayılar küçük bir betikle kontrol edilmeli.
- Sızıntı kuralı ilk planda yalnız split dosyalarını kapsıyordu; "türev her dosya" kapsamı sonradan eklendi.
- Küçük ayarlı (128 px, %1 coreset) duman testinin hızına bakıp resmi ayarı (256 px, %10 coreset) CPU'da koşmaya çalıştım; k-center-greedy seçimi ~235 bin yama üzerinde 85 dakikada ilk kategoriyi bile bitiremedi ve durduruldu. Ders: maliyet, ölçeğe göre tahmin edilmeli. Coreset seçimi doğrusal değil, (seçilen × toplam) ile büyüyor. Plandaki Colab GPU yolu (ADR-003) doğruydu.

- **En ciddi hata:** `.gitignore`'daki `data/` kuralı `src/adapt_vision/data/` paketinin 12 dosyasını Sprint 1'den beri git'ten ve wheel'den dışlıyordu. Yerel testler (diskteki dosyalarla) yeşildi; Colab'da `No module named adapt_vision.data` ile ortaya çıktı. Sprint 1'deki "temiz ortamda import" kontrolü yalnız `execution` modüllerini denediği için yakalayamadı. Düzeltme: desenler köke sabitlendi; paketleme sözleşme testleri ve DoD'ye temiz klon doğrulaması eklendi.

## Sprint 3 için aksiyonlar
1. EfficientAD adapter'ı için de önce API spike'ı yapılacak (Sprint 2'deki gibi).
2. Bozulma düzeneğinde (PB-21) türev görüntüler `TransformRun` ile kaydedilecek ve final test havuzu değişmeyecek (needs §12.4).
3. Kaynak ölçer (PB-20) CPU ve GPU ölçümlerini ayrı raporlayacak. CPU baseline süreleri Colab GPU süreleriyle karıştırılmayacak (ADR-003).
4. Kod üreten tüm yardımcılar `scripts/` altında dosya olarak tutulacak.
