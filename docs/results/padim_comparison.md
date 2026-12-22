# İkinci Model Karşılaştırması: PatchCore ile PaDiM (aynı özellikler)

Güncelleme: 2026-12-22T05:48:10+00:00. Üreten: `scripts/padim_comparison.py`. Ön kayıt: [DEC-023](../decisions/DEC-023-padim-comparison-preregistration.md).

> **Geliştirme ölçümüdür.** Yalnız `dev_confirm` (ayarlamada hiç kullanılmamış bölüm); final test açılmadı. PaDiM'in ayarları önceden sabitlendi (d = 100 rastgele boyut, ε = 0,01); hiçbir ayar aranmadı. Etkin model değişmedi.

**Ne karşılaştırıldı?** İki model de aynı WideResNet-50-2 özelliklerini kullanır; fark yalnız karar başlığındadır. **PatchCore** her patch'i normal patch'lerden oluşan bellek bankasındaki en yakın komşusuyla karşılaştırır. **PaDiM** her patch konumu için normal görüntülerden bir ortalama ve kovaryans öğrenir; skor, Mahalanobis uzaklığıdır. İkisi de eğitimsiz (geri yayılım yok) ve CPU'da çalışır.

## 1. Sonuç

- Ortalama görüntü AUROC (15 ürün, dev_confirm): **PatchCore 0,988**, **PaDiM 0,898**.
- Fark (PatchCore − PaDiM): **0,090**, %95 güven aralığı [0,057; 0,125] → **PatchCore anlamlı biçimde daha iyi (aralık sıfırı içermiyor)**.
- Ürün bazında: PatchCore 8 üründe önde, 7 üründe eşit, 0 üründe geride.

## 2. Ürün bazında

| Ürün | Görüntü (kusurlu) | PatchCore AUROC | PaDiM AUROC | Fark | PatchCore ms/görüntü | PaDiM ms/görüntü | PatchCore bellek (MB) | PaDiM bellek (MB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Şişe | 16 (12) | 1,000 | 1,000 | 0,000 | 94,2 | 25,7 | 39,4 | 41,4 |
| Kablo | 30 (18) | 0,995 | 0,935 | 0,060 | 102,5 | 25,5 | 41,0 | 41,4 |
| Kapsül | 26 (21) | 0,971 | 0,695 | 0,276 | 106,6 | 28,0 | 41,0 | 41,4 |
| Halı | 23 (17) | 1,000 | 0,990 | 0,010 | 104,5 | 25,6 | 41,0 | 41,4 |
| Izgara | 14 (10) | 0,975 | 0,750 | 0,225 | 102,7 | 26,2 | 41,0 | 41,4 |
| Fındık | 22 (14) | 1,000 | 1,000 | 0,000 | 104,9 | 26,1 | 41,0 | 41,4 |
| Deri | 25 (19) | 1,000 | 1,000 | 0,000 | 71,6 | 17,1 | 41,0 | 41,4 |
| Metal somun | 23 (19) | 1,000 | 0,974 | 0,026 | 102,2 | 26,4 | 41,0 | 41,4 |
| Hap | 33 (28) | 0,914 | 0,764 | 0,150 | 101,3 | 26,3 | 41,0 | 41,4 |
| Vida | 33 (25) | 0,985 | 0,400 | 0,585 | 103,6 | 26,0 | 41,0 | 41,4 |
| Fayans | 24 (17) | 1,000 | 1,000 | 0,000 | 102,6 | 25,3 | 41,0 | 41,4 |
| Diş fırçası | 8 (6) | 1,000 | 1,000 | 0,000 | 29,4 | 26,9 | 11,3 | 41,4 |
| Transistör | 20 (8) | 1,000 | 1,000 | 0,000 | 103,5 | 28,2 | 40,3 | 41,4 |
| Ahşap | 16 (12) | 0,979 | 0,958 | 0,021 | 104,2 | 26,1 | 41,0 | 41,4 |
| Fermuar | 29 (23) | 1,000 | 1,000 | 0,000 | 99,2 | 25,2 | 41,0 | 41,4 |

Süreler yalnız karar başlığınındır (özellik çıkarma iki modelde ortaktır ve aynı sürer). Bellek: PatchCore = bellek bankası, PaDiM = ortalama + ters kovaryans matrisleri.

**Neden bu fark?** PaDiM her patch *konumu* için ayrı bir normal dağılım öğrenir; parça görüntüde her seferinde aynı yerde ve aynı açıda değilse (vida, kapsül, ızgara, hap) normal örnekler de o konumda farklı görünür ve kusur ayırt edilemez. PatchCore her patch'i bütün bankayla, konumdan bağımsız karşılaştırır; bu yüzden yön ve konum değişen ürünlerde belirgin biçimde daha iyidir. PaDiM'in karar başlığı yaklaşık 4 kat hızlıdır (yaklaşık 26 ms'ye karşı 100 ms), ama bu fark özellik çıkarmanın (görüntü başına yaklaşık 250 ms) yanında küçüktür.

## 3. Model seçimine etkisi

Etkin model v3.2 PatchCore olarak kalır (ön kayıt, madde 5). Bu karşılaştırma, aynı özellikler üzerinde literatürün iki standart eğitimsiz yönteminden hangisinin bu veride daha iyi ayırdığını ölçer; tezde model seçiminin gerekçesine eklenir.

## 4. Sınırlar

- PaDiM'in özgün hâli üç katman ve 550 boyut kullanır; burada PatchCore'un özellikleri paylaşıldı. Bu yüzden sonuç "aynı özelliklerde PaDiM-tipi başlık" içindir, özgün makalenin sayısıyla karşılaştırılmaz.
- dev_confirm küçüktür (342 görüntü); güven aralığı bu yüzden verilmiştir.
