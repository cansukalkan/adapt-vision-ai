# D-BADE Genişletilmiş Deney (DEC-015): Bulgular

Kaynak: [dbade_v2.md](dbade_v2.md) (veri tabanından otomatik üretilir), ön kayıt [DEC-015](../decisions/DEC-015-dbade-expanded-matrix-preregistration.md), protokol `protocol_v2` (dondurulmuş, özet `37662ec0…`). Arama yalnız `dev_search`'te; doğrulama `dev_confirm`'de bir kez; final test açılmadı.

## 1. Ne yapıldı

İlk deney (v1, DEC-007) tek üründe 9 hücreydi ve ana karşılaştırmada p = 1,00 çıktı: deney bir şey söyleyemeyecek kadar küçüktü. Bu deneyde yöntem aynen korundu (aynı katalog eylemleri, bütçe 22,1 sn, kabul kapısı, D-BADE parametreleri, prior ve maliyet kalibrasyonu), yalnız kapsam büyütüldü:

- 4 ürün (kapsül, vida, hap, ahşap) × 16 koşul (temiz + 5 bozulma türü × 3 şiddet) × 5 seed × 8 seçici = **2.560 kampanya**, hepsi tamamlandı.
- Çıkarım birimi (ürün, koşul) kümesi: 64 küme. Seed'ler bağımsız tekrar sayılmadı; bu, hücre düzeyinden daha temkinli bir testtir.

## 2. Ana sonuç (ön kayıtlı, AUC_norm, Holm düzeltmeli)

| Karşılaştırma | Ortalama fark | %95 GA | Önde / eşit / geride (64 küme) | p (Holm) |
|---|---:|---|---|---:|
| D-BADE − sabit sıra (ana) | +0,022 | [+0,017, +0,027] | 63 / 1 / 0 | < 0,001 |
| D-BADE − rastgele | +0,013 | [+0,010, +0,017] | 56 / 1 / 7 | < 0,001 |
| D-BADE − kural | +0,010 | [+0,006, +0,014] | 48 / 0 / 16 | < 0,001 |

DEC-015'in yorum kuralı 1 uygulanır: p < 0,05 ve fark ≥ 0,005 (pratik eşik). **Bu kapsamda D-BADE, AUC_norm'da sabit sıradan, rastgeleden ve kuraldan anlamlı ve pratik olarak daha iyidir.** Fark dört ürünün her birinde ve 16 koşulun hepsinde pozitif; güven aralığı 15 koşulda sıfırı dışlıyor (aydınlatma s3'te sıfırı içeriyor). Bu kırılımlar keşifseldir. Hücre düzeyi duyarlılık analizi aynı sonucu verir.

## 3. Bu sonuç neyi söylüyor, neyi söylemiyor

**Söylediği:** AUC_norm, "bütçe harcandıkça o ana kadarki en iyi AUROC" eğrisinin alanıdır. D-BADE, ucuz ve işe yarayan eylemleri önce denediği için iyileşmeye **daha erken ve daha ucuza** ulaşıyor: ortalama nominal harcama 9,8 sn, sabit sırada 19,0 sn, kuralda 17,1 sn.

**Söylemediği:**
- **Bütçe sonundaki AUROC farkı anlamlı değil** (keşifsel): D-BADE − sabit sıra +0,002 (p 0,47). Kural seçicinin son kazancı D-BADE'den biraz yüksek (−0,006, p 0,035, düzeltmesiz). Yani D-BADE daha iyi son ayar bulmuyor; aynı düzeye yarı bütçeyle geliyor.
- **Kalite sinyalinin katkısı yok:** kalite sinyalsiz sürüm 64 kümenin 58'inde birebir aynı sonucu verdi (fark +0,0000, p 0,75). RQ3 bu deneyde de desteklenmedi.
- **Kazancı maliyet terimi taşıyor:** maliyet terimsiz sürüm D-BADE'den 0,007 geride (p < 0,001). "Yalnız model eylemleri" seçicisi D-BADE'e çok yakın (+0,002): bu katalogda ucuz model eylemleri çoğu durumda yeterli.

## 4. dev_confirm doğrulaması (bir kez, yön kontrolü)

- dev_search'te kazanç bulan 1.389 kampanyanın 746'sında (%54) kazanç ayrı veride de pozitif. Ortalama kazanç dev_search'te +0,052, aynı kampanyalarda dev_confirm'de +0,031: kazancın bir kısmı arama verisine uyumdan geliyor, ama yön çoğunlukla korunuyor.
- Keşifsel (ön kayıtta hipotez değil): son ayarın dev_confirm kazancında D-BADE sabit sıradan +0,011 [+0,002, +0,020] (p 0,027) ve rastgeleden +0,010 (p 0,027) önde; kuraldan farkı anlamlı değil (+0,006, p 0,21). dev_confirm küçük olduğu için (ürün başına 16–33 görüntü) bu yalnız destekleyici bir işarettir.

## 5. v1 ile birlikte okuma

| | v1 (DEC-007/008) | v2 (DEC-015) |
|---|---|---|
| Kapsam | kapsül, 3 koşul, 3 seed (9 hücre) | 4 ürün, 16 koşul, 5 seed (320 hücre, 64 küme) |
| AUC_norm (D-BADE − sabit) | +0,009, GA [−0,001, +0,020], belirsiz | +0,022, GA [+0,017, +0,027], anlamlı |
| Son kazanç | finalde −0,039, anlamlı değil | dev_search'te +0,002, anlamlı değil |

v1'in olumsuz sonucu geri alınmaz ve raporda kalır. İki deney çelişmiyor: v1'de görülen "D-BADE yarı bütçe harcıyor" deseni v2'de yeterli güçle anlamlı çıktı; "daha iyi son sonuç" iddiası ise iki deneyde de desteklenmedi.

## 6. Önerilen sonuç cümlesi

> Ön kayıtlı genişletilmiş deneyde (4 ürün, 16 bozulma koşulu, 5 seed, 2.560 kampanya), D-BADE eşit nominal bütçe altında kalite–maliyet alanında (AUC_norm) sabit sıra, rastgele ve kural seçicilerden anlamlı olarak daha iyiydi (ana fark +0,022, %95 GA [+0,017, +0,027], Holm p < 0,001). Bu üstünlük, iyileşmeye yaklaşık yarı bütçeyle ulaşmaktan gelmektedir; bütçe sonundaki AUROC'ta seçiciler arasında anlamlı fark yoktur. Kalite sinyalinin seçime katkısı gözlenmemiştir. Sonuçlar MVTec AD'nin dört ürünü ve sentetik bozulmalarla sınırlıdır; final test bu deney için açılmamıştır.

## 7. Sınırlar

- Sentetik bozulmalar; tek veri seti; dört ürün.
- D-BADE parametreleri ve prior'lar v1'den (Sprint 3 pilotu ve fayans/fermuar) aynen alındı; bu ürünlerde ayarlanmadı, ama başka ayarlar daha iyi ya da kötü olabilir.
- Nominal maliyet tek makinede kalibre edildi.
- dev_confirm küçük; final test bu deney için kullanılmadı.
