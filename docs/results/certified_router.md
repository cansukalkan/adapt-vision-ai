# Garantili insan yönlendirmesi (DEC-020 §A)

- **Ölçüm:** 2026-12-15T17:47:01+00:00 · kalibrasyon `dev_search` (695), değerlendirme `dev_confirm` (342), tohum 20261215. Final test açılmadı.
- **Soru:** Otomatik verilen kararların hata oranı için "%(1 − δ) güvenle en fazla α" garantisi verilebilir mi; verilirse kaç vaka insana gider?
- **Yöntem:** Learn then Test, sabit sıra 0,15 → 0,125 → … → 0 (ürün bandından daralarak), kesin binom p-değeri. Reddedilemezse sistem güvenli tarafta kalır (tüm vakalar insana).

## Ana sonuç (α = %1, δ = %5: ürün sahibinin hedefi)

**Garanti verilemedi; sistem güvenli tarafta kalır.** Ürün bandında (w = 0,15) `dev_search`te 298 otomatik kararın 1'i yanlış; p = 0,201 > 0,05.

Bu yalnız seçilen sıranın sonucu değil. Ailedeki **hiçbir** bant, çoklu test düzeltmesi yapılmasa bile, %1'i %95 güvenle kanıtlayamıyor. En iyi üst sınır w = 0,20'de %1,20 (249 otomatik, 0 hata).
%1 / %95 için en az **299 hatasız otomatik karar** gerekir. 695 görüntülük kalibrasyon kümesinde hatasız kalan en geniş otomatik bölge 249 vaka.

**Ürüne alma kuralı (§1.7):** sağlanmadı; ürün R1b (0,85–1,15) ile kalır.

## Tüm ızgara

| α | δ | `dev_search` sonucu | ŵ | Otomatik (`dev_search`) | Otomatik (`dev_confirm`) | `dev_confirm` otomatik hata [%95 GA] | Gerçekleşen ≤ α | Bölmelerde güvenli tarafta | İhlal: garanti verilen bölmelerde (ön kayıt) | İhlal: tüm bölmelerde ¹ | Havuz riski > α ² | Gereken hatasız n |
|---|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|---:|
| %1 **(ana)** | %5 | güvenli tarafta (garanti yok) | — | %0 | %0 | — | — | %98,3 | %100,0 | %1,7 | %0,0 | 299 |
| %1 | %10 | güvenli tarafta (garanti yok) | — | %0 | %0 | — | — | %90,3 | %100,0 | %9,7 | %0,0 | 230 |
| %2 | %5 | garanti verildi | 0,150 | %42,9 | %40,9 | %0,71 [%0,02–%3,92] | evet | %43,7 | %9,9 | %5,6 | %0,0 | 149 |
| %2 | %10 | garanti verildi | 0,150 | %42,9 | %40,9 | %0,71 [%0,02–%3,92] | evet | %0,0 | %12,8 | %12,8 | %0,2 | 114 |
| %5 | %5 | garanti verildi | 0,025 | %58,4 | %55,0 | %2,66 [%0,87–%6,10] | evet | %0,0 | %11,4 | %11,4 | %0,0 | 59 |
| %5 | %10 | garanti verildi | 0,000 | %60,6 | %57,0 | %4,62 [%2,13–%8,58] | evet | %0,0 | %11,4 | %11,4 | %0,0 | 45 |

Bölmeler: `dev_search` ∪ `dev_confirm` (1037), 1000 kez ürün içinde tabakalı 2/3 kalibrasyon – 1/3 test.

¹ ² **Ön kayıt dışı, açıklayıcı.** Garanti "P(gerçek risk > α) ≤ δ" biçimindedir ve güvenli tarafta kalan bölme ihlal sayılmaz. Bu yüzden teoremle karşılaştırılacak oran tüm bölmeler üzerindendir (¹). Ön kayıtlı sütun yalnız garanti verilen bölmelere bakar; garanti nadiren verildiğinde (%1 satırları) yanıltıcı biçimde yüksek çıkar.

Test kümesi küçük olduğu için (~350 görüntü, ~140 otomatik karar) gözlenen test riski gerçek riskin gürültülü bir tahminidir. Gerçek risk α'ya yakınsa, gözlenen değer yaklaşık yarı yarıya α'nın üstüne çıkar. ² sütunu bu gürültüyü azaltır: seçilen bandın riski 1.037 görüntülük havuzun tamamında hesaplanır.

Karşılaştırma: bugünkü ürün kuralı R1b (w = 0,15) `dev_search`te %42,9 otomatik (1 hata), `dev_confirm`de %40,9 otomatik (1 hata, %0,71). R1b'nin gözlenen hatası düşük; eksik olan, bunun **garantisi**.

## Sertifika sınırı (betimsel, çoklu test düzeltmesi yok)

Her bant için `dev_search`te tek taraflı Clopper–Pearson üst sınırı. Bu satırlardan en küçüğü, bu aile ve bu veriyle kurulabilecek en güçlü sınırdır; hiçbir seçim yöntemi bundan iyisini kanıtlayamaz.

| w | Otomatik | Hata | %95 üst sınır | %90 üst sınır |
|---:|---:|---:|---:|---:|
| 0,000 | 421 | 14 | %5,15 | %4,75 |
| 0,025 | 406 | 12 | %4,74 | %4,35 |
| 0,050 | 389 | 7 | %3,35 | %3,01 |
| 0,075 | 369 | 5 | %2,83 | %2,50 |
| 0,100 | 351 | 3 | %2,19 | %1,89 |
| 0,125 | 325 | 3 | %2,37 | %2,04 |
| 0,150 | 298 | 1 | %1,58 | %1,30 |
| 0,200 | 249 | 0 | %1,20 | %0,92 |
| 0,250 | 202 | 0 | %1,47 | %1,13 |
| 0,300 | 186 | 0 | %1,60 | %1,23 |
| 0,400 | 146 | 0 | %2,03 | %1,56 |
| 0,500 | 105 | 0 | %2,81 | %2,17 |

En iyi %95 sınırı %1,20 (w = 0,20); en iyi %90 sınırı %0,92 (w = 0,20). %90 güvenle %1'in altına inen bant var, ama bu bant sıradan bağımsız seçilirse geçerli bir garanti olmaz (seçim sonradan yapılmış olur).

## Yorum

- **Ana bulgu:** Otomatik kararların gözlenen hatası düşük (R1b ile `dev_confirm`de 140 kararda 1 hata). Ama bu veri boyutunda bunu %95 güvenle **%1 garantisine** çevirmek mümkün değil. Garanti için gereken, daha iyi bir model değil, **daha çok etiketli kalibrasyon verisi** (hatasız en az 299 otomatik karar).
- **Sıranın bedeli:** Ön kayıtlı sıra ürün bandından (0,15) başlayıp daralıyor. %1 / %90 hücresinde w = 0,20 bandı tek başına sınansaydı garanti verilirdi (sınır tablosu). Ama bunu sonuç görüldükten sonra seçmek garantiyi geçersiz kılar; bu yüzden hücre güvenli tarafta kaldı.
- **Sistemin davranışı:** Garanti verilemeyen hedefte sistem sessizce ilerlemez; güvenli tarafta kalır ve bunu açıkça söyler. İncelenen LLM/ajan sistemlerinin (AnomalyGPT, AutoIAD, IndusAgent) makalelerinde böyle bir "veri yetmiyor" çıktısı raporlanmıyor.
- **Garanti tutuyor mu:** Seçilen bandın havuzun tamamındaki riski, garanti verilen hiçbir hücrede δ'dan sık α'yı aşmadı (en yüksek %0,2). Küçük test kümesindeki gözlenen ihlal (%5,6–%12,8) ölçüm gürültüsünü de içerir.
- **Gevşetilmiş hedefler:** %2 ve %5 hücreleri, aynı yöntemle hangi garantinin bugün verilebildiğini gösterir. Bunlar ana iddia değildir; ürün sahibine seçenek olarak sunulur.
- **Sınırlar:** Garanti, kalibrasyon ile yeni vakaların aynı dağılımdan geldiği varsayımına dayanır; yeni ürün ya da ışık değişiminde geçmez (Thai ve Anh, 2026 aynı sınırı yeni kategoriler için gösterir). `dev_confirm` değerlendirmesi kör değildir (DEC-020 §0).
