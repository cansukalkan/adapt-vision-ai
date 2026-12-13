# İnsan Döngüde: Belirsizliğe Göre Yönlendirme (Öncelik 7, DEC-018 §1)

- **Tarih:** 13.12.2026
- **Model:** etkin v3.2 (PatchCore 256) ve kayıtlı ürün eşikleri; ikinci görüş: klasik model (renk + gradyan histogramı).
- **Veri:** 15 ürünün `dev_confirm` (birincil) ve `dev_search` (eşiğin seçildiği veri, iyimser) bölümleri. **Final test kullanılmadı.**
- **Kural (ön kayıtlı, ölçümden önce yazıldı):** skor/eşik oranı 0,85–1,15 bandındaysa **ya da** v3 ile klasik model çelişiyorsa vaka insana gider; diğerleri otomatik karar alır.
- **Ham veri:** `reports/hitl/routing.json`. Hiçbir ayar bu ölçüme bakılarak seçilmedi.

## Kısa sonuç

- **İnsan iş yükü %40,9 azaldı** (`dev_confirm`: 140/342 vaka otomatik geçti; önceden her vaka insana gidiyordu).
- **Otomatik geçen vakalarda doğruluk %99,3** (139/140; dengeli doğruluk 0,995). v3'ün tek başına doğruluğu bütün vakalarda %95,9.
- **v3'ün hatalarının 13/14 kadarı insana yönlendirildi** (%92,9); 1 hata otomatik geçti.
- İnsan yönlendirilen vakalarda doğru karar verirse sistem doğruluğu %99,7 olur (üst sınır; gerçek insan doğruluğu değerlendirici çalışmasında ölçülür). İnsan v3'ü aynen onaylarsa %95,9 kalır (alt sınır).
- `dev_search`te (iyimser): iş yükü %43,0 azaldı, otomatik doğruluk %99,7, hataların %95,0'i insana gitti.

### Açık beyan: model çelişkisi bu veride ek hata yakalamadı

Yalnız bant kuralı (R0) da aynı hataları yakaladı (13/14) ve iş yükünü %72,2 azalttı; R1'de bu oran %40,9. Klasik model zayıf olduğu için çelişki sinyali çoğunlukla doğru vakaları insana gönderiyor. Ön kayıt gereği ürünün kuralı R1 olarak kaldı (ölçüme bakılarak değiştirilmedi). R0'a geçmek iş yükünü yaklaşık iki kat daha azaltır; bu, yeni bir ön kayıt ve ürün sahibinin kararını gerektirir.

## Kurallar karşılaştırması (havuzlanmış)

| Bölüm | Kural | Otomatik pay (iş yükü azalması) | Otomatik doğruluk | Otomatik hata | Yakalanan hata | Sistem doğruluğu (üst sınır) |
|---|---|---|---|---|---|---|
| `dev_confirm` | R0: yalnız bant | %72,2 (247/342) | %99,6 | 1 | 13/14 | %99,7 |
| `dev_confirm` | R1: bant + model çelişkisi (ürünün kuralı) | %40,9 (140/342) | %99,3 | 1 | 13/14 | %99,7 |
| `dev_confirm` | R2: bant + dönüşüm tutarsızlığı (keşifsel) | %64,0 (219/342) | %99,5 | 1 | 13/14 | %99,7 |
| `dev_search` | R0: yalnız bant | %68,2 (474/695) | %99,8 | 1 | 19/20 | %99,9 |
| `dev_search` | R1: bant + model çelişkisi (ürünün kuralı) | %43,0 (299/695) | %99,7 | 1 | 19/20 | %99,9 |
| `dev_search` | R2: bant + dönüşüm tutarsızlığı (keşifsel) | %60,0 (417/695) | %100,0 | 0 | 20/20 | %100,0 |

Yönlendirme nedenleri (`dev_confirm`, bir vaka birden çok nedene sahip olabilir): sınıra yakın 95, modeller çelişiyor 147, dönüşüm tutarsızlığı 69 (yalnız R2'de kullanılır).

## Ürün başına (`dev_confirm`, R1)

| Ürün | n | Otomatik | Otomatik doğruluk | v3 hatası | İnsana giden hata | Sınıra yakın | Çelişki |
|---|---|---|---|---|---|---|---|
| şişe | 16 | 15 (%93,8) | %100,0 | 0 | 0 | 0 | 1 |
| kablo | 30 | 9 (%30,0) | %100,0 | 3 | 3 | 14 | 11 |
| kapsül | 26 | 10 (%38,5) | %100,0 | 1 | 1 | 6 | 13 |
| halı | 23 | 12 (%52,2) | %100,0 | 1 | 1 | 4 | 9 |
| ızgara | 14 | 8 (%57,1) | %100,0 | 1 | 1 | 4 | 3 |
| fındık | 22 | 10 (%45,5) | %100,0 | 0 | 0 | 6 | 7 |
| deri | 25 | 15 (%60,0) | %100,0 | 0 | 0 | 2 | 8 |
| metal somun | 23 | 1 (%4,3) | %100,0 | 0 | 0 | 3 | 20 |
| hap | 33 | 5 (%15,2) | %100,0 | 4 | 4 | 19 | 19 |
| vida | 33 | 0 (%0,0) | — | 2 | 2 | 20 | 25 |
| fayans | 24 | 11 (%45,8) | %100,0 | 0 | 0 | 4 | 12 |
| diş fırçası | 8 | 7 (%87,5) | %85,7 | 1 | 0 | 1 | 0 |
| transistör | 20 | 7 (%35,0) | %100,0 | 0 | 0 | 7 | 7 |
| ahşap | 16 | 12 (%75,0) | %100,0 | 1 | 1 | 3 | 3 |
| fermuar | 29 | 18 (%62,1) | %100,0 | 0 | 0 | 2 | 9 |

## Nasıl okunmalı

- **Otomatik pay**, insanın artık bakmak zorunda olmadığı vakaların oranıdır. Otomatik geçen vaka da kaydedilir; insan isterse açıp düzeltebilir.
- **Otomatik hata**, insana hiç gitmeden yanlış karar alan vakadır; yönlendirmenin asıl bedeli budur.
- Klasik model zayıf bir modeldir (bazı ürünlerde AUROC 0,7 civarı); çelişki sinyali bu yüzden çok vakayı insana gönderir. Bu bilinçli bir güvenlik payıdır: kural, iş yükünü azaltmayı hatayı kaçırmamaya göre ikinci planda tutar.
- Örnek sayısı küçüktür (ürün başına 14–40 vaka); oranlar yön göstericidir.

## Arayüzde

Vaka hattının sonunda **Yönlendirme** adımı (Hata Analisti) bu kuralı uygular. Net vaka **"Otomatik karar"** durumuyla kapanır ve İnsan Onay Masası'nın kuyruğuna girmez; sınıra yakın ya da çelişkili vaka **"İnsan onayı bekliyor"** olur. Nedeni vaka ekranında yazılıdır.
