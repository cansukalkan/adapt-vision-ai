# Sprint 5 Bulguları: D-BADE ve Ön Kayıtlı Deney Matrisi

- **Tarih:** 16 Kasım 2026
- **Ham sonuçlar:** [s5_matrix.md](s5_matrix.md) ve [s5_matrix.json](s5_matrix.json). İkisi de `adapt experiment analyze` ile veri tabanından üretildi.
- **Ön kayıt:** [DEC-007](../decisions/DEC-007-dbade-protocol-preregistration.md).
  - Protokol `protocol_v1`, ilk kampanyadan önce donduruldu (özet `6f148b61…`).
  - Analiz kodu, matris bitmeden commit edildi (`247faf2`).
- **Kapsam:**
  - capsule; temiz, aydınlatma kayması ve bulanıklık koşulları; seed 11, 12, 13; 8 seçici.
  - 72 kampanya, 163 aday değerlendirmesi, 0 başarısız deney.
  - Arama yalnız `dev_search` üzerinde yapıldı; final test kapalı.

> **Bu bir tez sonucu değildir.** Yalnız 1 kategori ve 9 (koşul, seed) hücresi var; deterministik seçicilerde seed, bağımsız veri tekrarı değildir. Sonuçlar ön kayda göre okunmalıdır. Aşağıdaki "keşifsel" bulgular hipotez üretir; kanıt değildir.

## 1. Ön kayıtlı ana sonuç: belirsiz

| Karşılaştırma (AUC_norm) | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (Holm) |
|---|---:|---|---|---:|
| **D-BADE − sabit sıra (ana)** | +0,0089 | [−0,0014, +0,0201] | 4 / 4 / 1 | 0,56 |
| D-BADE − rastgele | +0,0084 | [−0,0019, +0,0199] | 3 / 4 / 2 | 0,56 |
| D-BADE − kural | +0,0042 | [−0,0033, +0,0123] | 3 / 5 / 1 | 0,56 |

Ortalama fark, önceden belirlenen pratik eşiğin (0,005) üstünde. Ancak güven aralığı sıfırı içeriyor ve düzeltilmiş p-değeri büyük. **9 hücreyle D-BADE'nin sabit sıradan iyi olduğu gösterilemedi.** Daha kötü olduğu da gösterilemedi.

## 2. D-BADE ne yaptı? Ucuz, ama son kazancı daha küçük

| Seçici | AUC_norm | Son kazanç | Nominal harcama |
|---|---:|---:|---:|
| B0 sabit sıra | 0,8445 | +0,045 | 20,5 sn |
| B6 kural | 0,8492 | +0,045 | 16,6 sn |
| **B5 D-BADE** | **0,8534** | +0,015 | **9,4 sn** |
| D-BADE (maliyet terimsiz) | 0,8508 | +0,045 | 12,2 sn |

- D-BADE bütçenin ortalama yarısından azını harcadı. Ucuz adayları önce denediği ve erken durduğu için AUC_norm'u yüksek.
- Ama son incumbent kazancı sabit sıradan ortalama **0,030 daha düşük** (keşifsel; GA [−0,074, +0,002]).
- AUC_norm, "bütçe boyunca ne kadar erken iyi modele sahip olundu" sorusunu ölçer. "En sonunda ne kadar iyi model bulundu" sorusunun cevabı burada farklı. Bu fark tezde ayrıca tartışılmalı.

## 3. Hata modu: maliyet terimi iyi ama pahalı eylemi engelledi

Aydınlatma kaymasında (karanlık kovası) ön bilgi en büyük kazancı ışık normalizasyonundan bekliyordu:
- beklenen değer: μ = +0,235;
- pilot gözlemleri: zipper +0,40, tile +0,07.

Ama bu eylemin nominal maliyeti bütçenin %67–90'ıydı.

| Seed | Sabit sıra | D-BADE | D-BADE (maliyet terimsiz) |
|---|---|---|---|
| 12 | ışık normalizasyonu kabul, +0,158 | iki ucuz eylem, +0,057, sonra **dur** | +0,158 |
| 13 | ışık normalizasyonu kabul, +0,170 | üç ret, +0,000 | +0,170 |

Karar gerekçesi panelindeki skor tablosu bunu adım adım gösteriyor:
1. Skor = (μ + β·σ) / (ε + maliyet payı). Ucuz banka eylemi 0,82 skor aldı, pahalı ama güçlü ışık normalizasyonu 0,37.
2. Ucuz adaylar reddedilince aile güncellemesi kalan veri eylemlerinin beklentisini de düşürdü.
3. "Umut veren aday yok" kuralı kampanyayı bitirdi.

Maliyet terimi kaldırılınca D-BADE sabit sıranın kazancını yakaladı. Yani bu kurulumda kaybı **maliyet terimi** yarattı.

## 4. Ablation'lar (keşifsel)

- **Kalite sinyalsiz D-BADE:** AUC_norm'u D-BADE ile aynı (0,8534; 9 hücrenin 9'unda eşit). Kalite kovası seçimi değiştirmedi, çünkü maliyet terimi ve aile güncellemesi baskın. Bu kurulumda **kalite sinyalinin ölçülebilir katkısı görülmedi.**
- **Maliyet terimsiz D-BADE:** son kazançta sabit sıraya eşit (+0,045), daha az harcamayla (12,2 sn).
- **E1 yalnız veri ve E2 yalnız model:** E2, ucuz model eylemleri sayesinde en yüksek AUC_norm ortalamasına sahip (0,8545). Ama son kazancı küçük (+0,017).

## 5. `dev_confirm` doğrulaması (tek seferlik)

- 26 görüntülük `dev_confirm` üzerinde 81 ölçüm yapıldı: 72 kampanya incumbent'ı ve 9 başlangıç yapılandırması.
- İkinci çalıştırma kodla reddedildi.
- `dev_search`'te kazanç gösteren 35 kampanyanın **29'unda** kazanç doğrulamada da pozitif, 6'sında sıfır veya negatif.
- Geliştirme kümesine aşırı uyum (seçim yanlılığı) sınırlı görünüyor. Ancak doğrulama kümesi küçük; bu yalnız yön kontrolüdür.

## 6. Sprint 3 pilotundan düzeltilenler

- **Maliyet (PB-46):** Nominal maliyet önbellekten ve kampanya sırasından bağımsız. Soğuk kalibrasyonda geçiş başına 0,045–0,097 sn ölçüldü; nominal bütçe 22,1 sn. Gerçek süreler ayrıca kayıtlı.
- **dev_confirm (PB-47):** Doğrulama bir kez yapıldı (yukarıda).

## 7. Sınırlar

- 1 kategori, 9 hücre, 3 seed. Seed yalnız banka ve sinyal örneklemesini değiştirir.
  - Başlangıç AUROC'u seed'e göre çok değişiyor (temiz koşulda 0,884–0,943). Banka örneklemesi kendi başına güçlü bir varyans kaynağı.
- D-BADE parametreleri (β, ε, w) Sprint 3 pilotu görüldükten sonra seçildi. Prior ana kategoriden alınmadı; seed'ler yeni.
- Prior iki kategoriden (tile, zipper) geldi. Kovalar başına yalnız 2 gözlem var, bu yüzden σ değerleri geniş.
- Nominal maliyet bu bilgisayarda kalibre edildi; başka donanımda oranlar değişebilir.
- B2 (TPE), B3 (tek LLM) ve B4 (statik çok LLM ajan) çalıştırılmadı.

## 8. Sonraki adım için öneri (protokolü değiştirmeden)

Bu matristen sonra D-BADE'yi aynı `dev_search` üzerinde ayarlamak seçim yanlılığı yaratır. Bu yüzden `protocol_v1` olduğu gibi kalır. İyileştirme hipotezleri **yeni bir ön kayıtla** ve **yeni veride** (başka bir kategori) sınanmalıdır:
1. Maliyet teriminin etkisini yumuşatmak, örneğin maliyet payının karekökünü kullanmak.
2. Aile güncellemesini veri ve model ailelerine göre ayrı tutmak.
3. "Dur" kararından önce en az bir yüksek beklentili adayı denemek.
