# Model Kartı: ADAPT-Vision Muayene Modelleri

Teslim paketi madde 4. Etkin sürüm: **v3.1**. Kayıt: `configs/models/registry.json`; geçiş ve geri dönüş için `adapt model list / promote / rollback`.

## v3 / v3.1: PatchCore 256 (etkin)

| | |
|---|---|
| **Görev** | Görüntü düzeyinde genel anomali tespiti (kusurlu / sağlam) ve ısı haritasıyla yer gösterme. Kusur **türü** iddia edilmez. |
| **Yöntem** | PatchCore tarzı (Roth vd., CVPR 2022). Dondurulmuş WideResNet-50-2 (ImageNet, torchvision `95faca4d…`). layer2 + layer3 özellikleri, 3×3 yerel ortalama, 512 boyut. Greedy k-center çekirdek küme: %10, en fazla 20.000 patch. Girdi 256×256. Skor, en uzak patch'in en yakın normal patch'e mesafesidir. |
| **Eğitim** | Yalnız sağlam görüntüler: kilitli `split_v1`'in `train` bölmesi, %90'ı bankaya. Ayrılan %10 normal referans içindir. Etiketli kusur görülmez; gradyanla eğitim yoktur. |
| **Karar eşiği** | Ürün başına, `dev_search`'te dengeli doğruluğu en yüksek yapan skor (Youden). Final açılmadan seçildi ve donduruldu. |
| **Seçim** | Ön kayıtlı aday araması (DEC-010): v1, pc224, pc256, pc320. pc256, en yüksek ortalamaya 0,005'ten yakın olan en hızlı aday olarak seçildi. |
| **v3 → v3.1** | Model aynıdır. v3.1, DEC-013'ün 9 ürününün ön kayıtlı eşiklerini ve final sonuçlarını ekler. |
| **Hız** | İşlemcide görüntü başına yaklaşık 250 ms. Banka kurulumu ürün başına 1,5–3 dakika (bir kez, önbellekli). |
| **Veri** | MVTec AD (Bergmann vd., CVPR 2019), CC BY-NC-SA 4.0. Ticari olmayan kullanım. |

### Final test başarısı (her ürün bir kez · [final_v3_all.md](results/final_v3_all.md))

**12 ürün ortalaması:** AUROC **0,976**, dengeli doğruluk **%93,3**, doğruluk **%92,6**.

| Ürün | AUROC | Dengeli doğruluk | Ön kayıt |
|---|---:|---:|---|
| Şişe | 1,000 | %100 | DEC-013 |
| Fındık | 1,000 | %100 | DEC-013 |
| Deri | 1,000 | %100 | DEC-013 |
| Transistör | 1,000 | %97,9 | DEC-013 |
| Ahşap | 0,995 | %97,8 | DEC-010 |
| Kablo | 1,000 | %97,3 | DEC-013 |
| Metal somun | 1,000 | %95,9 | DEC-013 |
| Halı | 0,995 | %94,1 | DEC-013 |
| Izgara | 0,989 | %93,8 | DEC-013 |
| Vida | 0,973 | %91,7 | DEC-010 |
| Hap | 0,949 | %90,6 | DEC-010 |
| Diş fırçası | 0,817 | %60,8 | DEC-013 |

**Kapsül, fayans, fermuar:** Final testleri v1 ile açıldı (DEC-008); v3'ün bunlarda yalnız geliştirme sonucu var (`dev_confirm` dengeli doğruluk %90 / %100 / %100).

### Genişletilmiş metrikler ([metrics_extended.md](results/metrics_extended.md))

**Final, görüntü düzeyi (12 ürün toplamı, kayıtlı skorlardan; final yeniden açılmadı):** TP 356 · FP 6 · TN 145 · FN 24. Kesinlik **%98,3**, duyarlılık **%93,7**, özgüllük **%96,0**, F1 **0,960**; ürün ortalaması AUPR **0,991**, F1-max **0,983** (F1-max eşiği ölçülen veride seçtiği için üst sınırdır). Hesaplanan karışıklık matrisleri final kayıtlarıyla birebir aynıdır (12/12).

**Piksel düzeyi (dev_confirm, 15 ürün, geliştirme ölçümü):** P-AUROC **0,979**, AUPRO (FPR ≤ 0,3) **0,924**, P-AP 0,585, P-F1max 0,590. Final ısı haritaları saklanmadığı için piksel metrikleri finalde ölçülmedi; ölçmek finali ikinci kez açmak olurdu. En zayıf ürün ahşap (P-AUROC 0,894).

### Bilinen sınırlar

- **Diş fırçası zayıf:** Eşik, 5 sağlam görüntülü küçük bir geliştirme setinden seçildi ve o sete fazla uydu; finalde 12 kusurun 7'si kaçtı.
- **Eşik seçimi az veriye dayanıyor:** Bazı ürünlerde AUROC 1,000 iken düz doğruluk %93–97'de kaldı (metal somun, kablo). Model sıralamayı doğru yapıyor; eşik az sayıdaki sağlam geliştirme görüntüsünden seçildiği için biraz kaydı.
- **Kusur türüne göre zayıf yerler:** vidada "ön yüz bozuk" (%60 yakalama), hapta "çatlak" (%70).
- **Kapsam:** Tek veri seti (MVTec AD), sabit kamera ve aydınlatma. Saha genellemesi iddia edilmez (AC-20).
- **Anlam:** Skor bir arıza olasılığı değildir. Son kararı insan verir.

## v1: MobileNetV3-Small + patch-NN (Sprint 2, kayıtta duruyor)

| | |
|---|---|
| **Yöntem** | MobileNetV3-Small (ImageNet), features[:9], 224. Banka: 90 train görüntüsü, rastgele 5.000 patch. Karar sınırı: normal referans üst sınırı (kalibre edilmemiş). |
| **Final (DEC-008)** | Kapsül 0,842 · fayans 0,909 · fermuar 0,784 AUROC. |
| **Final (DEC-010 karşılaştırması)** | Vida 0,592 · hap 0,796 · ahşap 1,000 AUROC. |
| **Geri dönüş** | `adapt model rollback` ile v1'e dönülür; banka özetleri doğrulanır. |

## Yeniden üretim

```powershell
uv run python scripts/model_search_v3.py     # aday araması (DEC-010)
uv run python scripts/dev_eval_v4.py         # 9 ürünün geliştirme ölçümü (DEC-013)
uv run adapt model list                      # sürümler ve banka özetleri
```

Boş önbellekle yeniden kurulan model aynı skorları birebir verir ([model_v3_dev.md](results/model_v3_dev.md)).
