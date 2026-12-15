# Kendini Kanıtlayan Sistem (DEC-021 §B)

Ölçüm: 2026-12-15. Ön kayıt: [DEC-021](../decisions/DEC-021-image-guard-and-self-certifying-system-preregistration.md). Final test açılmadı.

## Fikir

%1 hata garantisi için eksik olan şey etiketli veri. Sistem bu veriyi kullanıldıkça kendisi toplar:

- Otomatik karar alan her vaka, vaka kimliğinin özetine göre **%10** olasılıkla rastgele denetime seçilir.
- İnsan denetimde "Onayla" derse karar doğru, "Reddet" derse yanlış sayılır.
- Her sonuç, her an geçerli bir kanıt sayacını (e-süreci) günceller. Sayaç 1/δ = 20'yi geçtiği anda garanti verilir.
- Sabit örneklemli testlerden farkı: kanıta **her gün bakmak** geçerliliği bozmaz.

Hedef: otomatik kararların hata oranı < %1, güven %95. Yönlendirici: R1d (Görüntü Bekçisi üründe, DEC-022).

## Laboratuvar başlangıcı (`dev_confirm`)

- 137 otomatik karar, 1 hata (tohumlu sıra).
- Kanıt E = **0,71** (garanti eşiği 20; en yüksek değer 1,19).
- Garanti için **479 hatasız denetim** daha gerekli.
- Denetim oranı %10 olduğu için bu yaklaşık 4.790 otomatik karara karşılık gelir.

Tek bir hata kanıtı çok düşürür: bahis payı c olan bileşen hatada (1 − c) ile çarpılır. Bu, garantinin dürüst tarafıdır; %1 hedefi gerçekten çok veri ister.

## Simülasyon (1000 akış, 5000 denetime kadar)

Havuz: `dev_search` ∪ `dev_confirm` otomatik kararları (425 karar, 2 hata, gözlenen hata %0,47). Akışlar havuzdan iadeli örneklenir.

| Başlangıç | Garantiye ulaşan akış | Ortanca denetim | %90 akışta en çok |
|---|---:|---:|---:|
| Sıfırdan | %96,7 | 1348 | 3491 |
| Laboratuvar kanıtının üstüne | %96,5 | 1530 | 3579 |

Bu sayılar, gerçek hata oranının havuzdaki gibi olduğu varsayımına dayanır.
Laboratuvar kanıtı 1'in altında olduğu için (içindeki tek hata yüzünden) laboratuvar başlangıcı garantiyi hızlandırmıyor, biraz geciktiriyor. Ön kayıt gereği yine de kullanıldı; kart üretim kanıtını ayrıca da gösteriyor.

## Geçerlilik denetimi

Hata oranı tam %1 olan (yani garanti verilmemesi gereken) 1000 yapay akışta, 5000 adım boyunca **yanlış garanti oranı %4,7**. δ = %5 sınırının altında; e-süreci teorinin söylediği gibi davranıyor.

## Ürün

- Vaka zinciri, otomatik karar alan vakada denetim seçimini yönlendirici kaydına (`triage.audit`) yazar.
- Vaka listesinde "Rastgele denetim" rozeti görünür.
- `GET /api/certification`: hedef, laboratuvar ve üretim sayıları, kanıt E, garanti durumu, bekleyen denetim ve gereken hatasız denetim sayısı.
- Muayene sayfasında garanti kartı bu sayıları sade dille gösterir.

## Sınırlar

- Denetime seçilen her vaka incelenmelidir. İnsan yalnız kolay vakaları incelerse kanıt yanlı olur; kart bekleyen denetimleri bu yüzden gösterir.
- Laboratuvar ve üretim dağılımlarının aynı olduğu varsayılır. Kart, üretim denetimlerinin kanıtını ayrıca da gösterir.
- Garanti otomatik kararların **ortalama** hata oranı içindir; tek tek vakalar için değildir.
