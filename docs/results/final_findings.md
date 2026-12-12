# Final Bulguları ve Tez İçin Sonuç Özeti

- **Tarih:** 16 Kasım 2026
- **Ham sonuç:** [final_v1.md](final_v1.md) ve [final_v1.json](final_v1.json). İkisi de `adapt final report` ile tekil `final_runs` kaydından (`final_9483e5e964`) üretildi.
- **Ön kayıt:** [DEC-007](../decisions/DEC-007-dbade-protocol-preregistration.md) (matris) ve [DEC-008](../decisions/DEC-008-final-evaluation-protocol.md) (final).
- **Sıra kanıtı (git):** DEC-008 (`28c1de0`) → final modülü (`f143a99`) → paket donduruldu (`d00911e`, 87 madde) → final bir kez çalıştı → sonuç (`415f22f`).
  - Commit mesajında "90 madde" yazıyor; doğrusu 87 (9 başlangıç + 72 kampanya + 6 muayene modeli). Yazım hatası; paketin içeriği ve özeti değişmedi.
  - İkinci `adapt final run --once` çağrısı "zaten çalıştırıldı" diye reddedildi.

## 1. Muayene modeli (temiz koşul, final test)

| Kategori | MobileNetV3 + patch-NN | Klasik referans | Görüntü (kusurlu / normal) |
|---|---|---|---|
| capsule | **0,842** [0,700–0,964] · pixel 0,984 | 0,770 [0,618–0,904] · pixel 0,965 | 52 (43 / 9) |
| tile | 0,909 [0,808–0,978] · pixel 0,905 | **0,952** [0,882–1,000] · pixel 0,870 | 45 (32 / 13) |
| zipper | **0,784** [0,601–0,933] · pixel 0,952 | 0,676 [0,483–0,843] · pixel 0,909 | 60 (47 / 13) |

- Derin özellikler capsule ve zipper'da klasik referanstan iyi. **tile'da görüntü düzeyinde klasik referans daha iyi** (0,952'ye karşı 0,909). Geliştirmede sıralama tersti (0,956'ya karşı 0,905). Bu yön değişimi raporlanır; final sonucuna bakarak model seçilmez.
- Piksel düzeyinde MobileNetV3 üç kategoride de iyi.
- Final kümeleri küçük ve normal görüntüler az (9–13). Güven aralıkları geniş; capsule'da 0,70–0,96.

## 2. Ana tez karşılaştırması (ön kayıtlı, final kazancı)

| Karşılaştırma | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (Holm) |
|---|---:|---|---|---:|
| **D-BADE − sabit sıra (ana)** | **−0,039** | [−0,097, +0,004] | 1 / 5 / 3 | 1,00 |
| D-BADE − rastgele | −0,014 | [−0,053, +0,012] | 2 / 5 / 2 | 1,00 |
| D-BADE − kural | −0,041 | [−0,099, +0,000] | 0 / 7 / 2 | 1,00 |

**Sonuç:**
- Final testte D-BADE'nin sabit sıradan iyi olduğu gösterilemedi. Ortalama yön D-BADE'nin aleyhine.
- Güven aralığı sıfırı az farkla içerdiği için "daha kötü" de denemez.
- Bu sonuç geliştirmedeki son kazanç bulgusuyla tutarlı. Geliştirmede D-BADE sabit sıraya göre −0,030 gerideydi; finalde −0,039.

## 3. Kayıp nereden geliyor?

Kaybın neredeyse tamamı aydınlatma kaymasından:

| Hücre | Sabit sıra final kazancı | D-BADE final kazancı | D-BADE (maliyet terimsiz) |
|---|---:|---:|---:|
| aydınlatma · seed 12 | +0,261 | +0,054 | +0,261 |
| aydınlatma · seed 13 | +0,158 | +0,000 | +0,158 |

D-BADE bu hücrelerde ışık normalizasyonunu denemedi; geliştirmede bulunan hata modu (s5_findings.md §3) finalde de görüldü. **Maliyet terimsiz D-BADE**, final kazancında sabit sıra ve kural seçicisiyle aynı düzeye çıktı (+0,054 ortalama).

Kalite sinyali ablation'ı (D-BADE kalite sinyalsiz) D-BADE ile birebir aynı kaldı. Bu kurulumda kalite sinyalinin katkısı finalde de görülmedi.

## 4. Geliştirmeden finale tutarlılık

- Geliştirmede kazanç gösteren 35 kampanyanın **33'ünde** final kazancı da pozitif.
- Seçim yanlılığı (dev_search'e aşırı uyum) bu ölçekte sınırlı görünüyor.
- Kazançların büyüklüğü değişebiliyor. Örneğin aydınlatma · seed 12'de sabit sıra geliştirmede +0,158, finalde +0,261 kazandı.

## 5. Tez için sonuç cümlesi (önerilen)

> Bu prototipte, bütçeli veri ve model deney seçimi için önerilen D-BADE sezgiseli, eşit nominal bütçe altında sabit sıradan daha düşük maliyetle çalıştı. Ancak ne geliştirmede (kalite–maliyet alanı) ne final testte (final kazancı) üstünlüğü gösterilebildi. Final kazancında ortalama fark D-BADE'nin aleyhine olup istatistiksel olarak anlamlı değildir. Ablation, kaybın maliyet teriminden geldiğini gösteriyor: maliyet terimi, karanlık görüntülerde güçlü ama pahalı ışık normalizasyonunu engelledi. Kalite sinyalinin seçime ölçülebilir katkısı görülmedi. Sonuçlar tek kategori, 9 hücre ve küçük final kümeleriyle sınırlıdır.

> **Güncelleme (DEC-015, 12 Aralık 2026).** Yukarıdaki sonuç v1 deneyine (kapsül, 9 hücre) aittir ve değiştirilmedi. Ayrı bir ön kayıtla, final açılmadan geliştirme verisinde yapılan genişletilmiş deney (4 ürün, 16 koşul, 5 seed, 2.560 kampanya) AUC_norm'da D-BADE'in sabit sıradan anlamlı olarak daha iyi olduğunu gösterdi (+0,022, Holm p < 0,001); bütçe sonundaki AUROC farkı orada da anlamlı değil. Ayrıntı: [dbade_v2_findings.md](dbade_v2_findings.md).

## 6. Geçerlilik tehditleri

- **Dış geçerlilik:** tek kategori (capsule), tek veri seti (MVTec AD), sentetik bozulmalar.
- **İç geçerlilik:**
  - D-BADE parametreleri Sprint 3 pilotundan sonra seçildi.
  - Prior iki kategoriden ve kova başına iki gözlemden geldi.
  - Seed yalnız banka ve sinyal örneklemesini değiştirir.
- **İstatistiksel güç:** 9 hücre; final kümelerinde 9–13 normal görüntü; bootstrap görüntü düzeyinde, çünkü parça/ekipman grubu bilgisi yok.
- **Yapı geçerliliği:**
  - AUC_norm bir arama süreci ölçütü, final kazancı ise sonuç ölçütü; iki ölçüt farklı soruları cevaplıyor.
  - Nominal maliyet tek bir bilgisayarda kalibre edildi.
- **Kapsam dışı karşılaştırmalar:** TPE, tek LLM ve statik çok LLM ajan seçicileri çalıştırılmadı.
