# Veri Kartı

**Sürüm:** 0.1 (taslak) · **Tarih:** 2026-11-10 · **Sahip:** Veri sorumlusu (PO)

## 1. Kaynak envanteri

| Kaynak | Rol | Lisans | Erişim | Durum |
|---|---|---|---|---|
| MVTec AD [S1] | Ana benchmark | İndirilen paketteki lisans dosyasından kaydedilecek (yaygın olarak CC BY-NC-SA 4.0 bildirilir; **teyit edilecek**) | Resmi sayfa, lisans kabulü | İndirilecek (PO aksiyonu) |
| VisA [S2] | İkinci alan (SHOULD) | Veri CC BY 4.0; kod lisansı ayrı | Resmi depo | Sprint 6'da değerlendirilecek |
| MVTec AD 2 [S3] | Opsiyonel dış değerlendirme | Resmi koşullar | Resmi sayfa | Kapsam dışı (şimdilik) |
| Sentetik bozulmalar | Kontrollü stres | Proje üretimi | — | Sprint 3 |

Kaynağı veya lisansı bilinmeyen veri yayın paketine girmez (needs §6.1). Ham veri ve lisans dosyası `ADAPT_DATA_ROOT/raw/` altında değiştirilmeden saklanır.

## 2. MVTec AD yapısı (beklenen)

15 kategori (10 nesne, 5 doku). Her kategoride `train/good` (yalnız normal), `test/good` ve `test/<kusur_tipi>`, piksel maskeleri `ground_truth/<kusur_tipi>/*_mask.png`. Gerçek sayılar `adapt scan-mvtec` ile ölçülür ve `docs/data_coverage_mvtec.md` dosyasına yazılır; bu belgede tahmin edilmez.

## 3. Hedef kusur kapsam matrisi (needs §5.1)

| Hedef | Gereken etiket | MVTec AD'de durum | Karar |
|---|---|---|---|
| Çatlak | Görüntü etiketi + maske | Bazı kategorilerde adı “crack” olan kusur tipleri bulunması beklenir; tarama raporuyla teyit edilecek | Anahtar kelime adayı doğrulanırsa `crack` alt etiketi; aksi hâlde genel anomali |
| Korozyon | Uzman doğrulamalı sınıf/maske | Doğrudan korozyon sınıfı **beklenmiyor**; renk değişimi kusurları korozyon sayılmaz | Korozyon iddiasından çekinme; alan verisi yoksa yalnız gösterim düzeyi |
| Deformasyon | Sınıf/maske veya referans geometri | “bent/squeeze” benzeri tipler aday; fiziksel miktar çıkarılmaz | Görsel şekil anomalisi |
| Diğer anomali | Normal/anormal + maske | Tüm kategoriler | Genel tespit/lokalizasyon (ana ölçülen görev) |

## 4. Kategori seçim kuralı (sonuç görülmeden, önceden kayıtlı)

Tarama raporuna göre 3 kategori şu sırayla seçilir; seçim ve gerekçe protokol §5'e yazılır:

1. **Maske kapsamı** ≥ 0,95 (piksel metrikleri için).
2. Dev/final ayrımına izin verecek **anormal örnek sayısı**: kusur tipi başına geliştirme ve final için en az birkaç örnek kalabilmeli (kesin eşik PB-13'te).
3. Hedef ontolojiyle **ilişki**: en az bir kategoride `crack` adayı, en az birinde `deformation` adayı.
4. **Çeşitlilik**: en az bir nesne ve bir doku kategorisi.
5. **Hesaplama maliyeti**: eşitlikte daha küçük eğitim kümesi/çözünürlük tercih edilir.

Bu kural model sonuçlarına bakılmadan uygulanır. Kurala bakmadan seçim değiştirilirse sapma olarak kaydedilir.

## 5. Bilinen sınırlılıklar

- Ekipman kimliği yok → grup kimlikleri hash/yakın benzerlik ile türetilecek; metadata sınırlılığı raporlanacak.
- Açık benchmark olduğu için ImageNet ön eğitim kontaminasyonu tamamen dışlanamaz (needs §5.3).
- Laboratuvar çekim koşulları gerçek fabrika koşullarını temsil etmez; saha genellemesi iddia edilmez.
