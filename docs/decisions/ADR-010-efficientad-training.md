# ADR-010 — EfficientAD eğitim döngüsü, quantile kaynağı ve harici varlıklar

**Tarih:** 2026-11-11 · **Durum:** Kabul · **İlgili:** ADR-001, needs §5.3, §7.1, PB-18

## Bağlam
- **Lightning modülü:** Anomalib 2.7.0'ın `EfficientAd` Lightning modülü, harita normalizasyon quantile'larını (`qa/qb_st`, `qa/qb_ae`) `on_validation_start` içinde doğrulama yükleyicisinden hesaplar. Bu projede tek değerlendirme verisi `dev_search`'tür. Quantile'ları orada hesaplamak skorları değerlendirme verisine göre ölçekler; bu bir sızıntıdır.
- **Spike bulguları:** Sprint 3 API spike'ı şunları gösterdi:
  - Autoencoder en az 256 px giriş ister (64 px'te `enconv6` hata verir).
  - Teacher parametreleri varsayılan olarak eğitilebilirdir.
  - Eğitim adımı ImageNet ceza görüntüsü (`batch_imagenet`) zorunlu tutar.

## Karar
1. **Eğitim döngüsü:** Döngü `vision/efficientad.py` içinde, `EfficientAdModel` üzerinde yazılır. Ayarlar:
   - Adam optimizer (lr 1e-4, weight decay 1e-5);
   - StepLR, adımların %95'inde ×0,1;
   - makaledeki gibi eğitim batch'i 1;
   - kayıp `loss_st + loss_ae + loss_stae`.
2. **Quantile kaynağı:** Harita quantile'ları train'den seed'li olarak ayrılan %10 normal görüntüde (`quantile_holdout`) hesaplanır. Teacher kanal ortalaması ve std'si kalan fit görüntülerinde hesaplanır. Değerlendirme verisi fit'e hiç girmez.
3. **Teacher:** Teacher, Anomalib sürüm varlığı `efficientad_pretrained_weights.zip` içindeki `pretrained_teacher_{small,medium}.pth` dosyasından yüklenir ve dondurulur. Dosyanın SHA-256'sı her koşunun `metrics.json` dosyasına yazılır.
4. **Ceza görüntüleri:** Ceza terimi için Imagenette (`imagenette2`, train bölmesi) kullanılır. Dönüşüm Anomalib ile aynıdır: 2× resize, p=0,3 gri ton, merkez kırpma. Ceza görüntüleri yalnız eğitim kaybına girer; değerlendirilmez ve yeniden dağıtılmaz.
5. **Eğitim adımı:** Makalede 70 000 adım var. Deney döngüsünde her politika en fazla 8 fit yapabileceği için 70 000 adım bütçeye sığmaz. Başlangıç değeri 10 000 adımdır. Pilot, capsule'da 2 500 / 5 000 / 10 000 / 20 000 adımlık bir kalite–maliyet eğrisi ölçer; nihai değer DEC-003'te dondurulur.
6. **Tekrarlanabilirlik:** CPU'da aynı seed aynı skoru verir ve bu testle korunur. GPU'da cuDNN işlemleri bit düzeyinde deterministik değildir; tekrarlanabilirlik seed varyansı olarak raporlanır (NFR-01).

## Sonuçlar
- Bizim EfficientAD sonuçlarımız, Anomalib'in hazır Lightning koşusundan farklı bir quantile kaynağı kullanır; bu fark tezde açıkça yazılır.
- Colab'da iki ağ indirmesi gerekir: teacher ağırlıkları ve Imagenette (~1,5 GB). Notebook ikisinin de SHA-256'sını yazdırır.

## Reddedilen alternatifler
- **Lightning `Engine` + `val_dataloader = train'in bir kesiti`:** Yapılandırma Anomalib datamodule'üne bağlanır ve kendi split/lineage sözleşmemizi aşar.
- **Ceza teriminin kapatılması:** Yöntemden sapma olur ve ikinci ailenin literatürle karşılaştırılabilirliğini bozar.

## Güncelleme (2026-11-12, DEC-003)
S3 adım ızgarası (2500 / 5000 / 10 000) ön-kayıtlı kuralla değerlendirildi; 10 000 adım korundu. EfficientAD arama ailesi değil, E0 referansıdır (DEC-003 §4).
