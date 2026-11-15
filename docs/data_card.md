# Veri Kartı — MVTec AD

Bu kart, projede kullanılan veri setinin ne olduğunu, nereden geldiğini ve nasıl korunduğunu anlatır.

## Kısaca

**MVTec AD**, endüstriyel parçaların ve yüzeylerin fotoğraflarından oluşan, herkese açık bir araştırma veri setidir. Her kategoride iki tür görüntü bulunur:

- **Normal (kusursuz) görüntüler:** Model "normal neye benzer" sorusunu bunlardan öğrenir.
- **Kusurlu görüntüler:** Çizik, çatlak ve büküntü gibi kusurlar içerir. Çoğunda kusurun yerini piksel piksel gösteren bir **maske** vardır.

## Kaynak ve lisans

| Alan | Değer |
|---|---|
| Ad | MVTec Anomaly Detection Dataset (MVTec AD) |
| Yayıncı | MVTec Software GmbH |
| Atıf | Bergmann, Fauser, Sattlegger, Steger. *A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection*, CVPR 2019; genişletilmiş sürüm IJCV 2021 |
| Lisans | Creative Commons **BY-NC-SA 4.0** (atıf zorunlu, ticari kullanım yok, aynı lisansla paylaşım). Tam metin: [`data/LICENSE-mvtec_ad.txt`](../data/LICENSE-mvtec_ad.txt) |
| Resmi sayfa | https://www.mvtec.com/research-teaching/datasets/mvtec-ad |
| İndirilen arşiv | `mvtec_anomaly_detection.tar.xz` |
| Arşiv SHA-256 | `cf4313b13603bec67abb49ca959488f7eedce2a9f7795ec54446c649ac98cd3d` |

Bu tez ticari değildir. Lisans, veri setinin bu çalışmada kullanılmasına izin verir.

## Projede nerede?

| Ne | Nerede | Git'te mi? |
|---|---|---|
| Ham veri (15 kategori, 6.644 dosya, ~4,9 GB) | `data/raw/mvtec_ad/` | Hayır. Çok büyük olduğu için git dışında, OneDrive'da yedeklenir |
| Dosya listesi ve parmak izleri | [`manifests/mvtec_ad_raw.json`](../manifests/mvtec_ad_raw.json) | Evet |
| Lisans metni | [`data/LICENSE-mvtec_ad.txt`](../data/LICENSE-mvtec_ad.txt) | Evet |
| Küçük demo örnekleri | [`demo/fixtures/`](../demo/fixtures/) | Evet (atıflı) |

**Parmak izi (SHA-256)**, bir dosyanın içeriğinden hesaplanan 64 karakterlik bir koddur. Dosyada tek bir bayt bile değişirse kod da değişir. Böylece verinin bozulup bozulmadığı kesin olarak anlaşılır.

## Veriyi doğrulama

Veri klasörünün manifestle birebir aynı olduğunu kontrol etmek için:

```powershell
uv run adapt data verify
```

15 Kasım 2026'da proje içindeki kopya, kaynak kopyayla (`C:/adapt-data/raw/mvtec_ad`) karşılaştırıldı. Dosyaların tamamı (6.644) aynı çıktı; eksik, fazla veya değişmiş dosya bulunmadı.

## Koruma kuralları

1. `data/raw/` **salt-okunurdur**. Hiçbir kod bu dosyaları değiştirmez veya silmez. Dönüştürülmüş her görüntü ayrı bir klasöre, yeni bir sürüm olarak yazılır.
2. Değerlendirme için ayrılan **final test** görüntüleri, deney sırasında ajanlara ve geliştirme sürecine gösterilmez (needs §5.3).
3. Split (görüntülerin eğitim, geliştirme ve final test gruplarına ayrılması) S1'de taslak olarak hazırlanır, S2'de kilitlenir.
4. MVTec AD, korozyon için etiket içermez. Çatlak ve deformasyona benzeyen kusur türleri ayrıca listelenir: [kapsam matrisi](data_coverage.md).

## Sınırlılıklar

- Görüntüler laboratuvar koşullarında çekilmiştir. Gerçek fabrika ortamındaki ışık, açı ve kir çeşitliliği daha fazladır.
- Parça veya ekipman kimliği yoktur. Aynı fiziksel parçanın birden fazla fotoğrafı olabilir. Bu nedenle tekrarları bulmak için içerik özeti kullanılır.
- Bir görüntüdeki "çatlak benzeri iz", malzemenin yorulduğu veya parçanın arızalanacağı anlamına gelmez (needs §2.1).
