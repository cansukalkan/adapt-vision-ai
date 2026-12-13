# İnsan Döngüde: Geri Besleme Döngüsü Simülasyonu (Öncelik 7, DEC-018 §2)

- **Tarih:** 13.12.2026
- **Model:** etkin v3.2 (PatchCore 256). Simülasyon etkin modeli **değiştirmedi**.
- **Veri:** bankaya yalnız `dev_search` sağlamları eklendi; değerlendirme `dev_confirm`'de (hiçbir `dev_confirm` görüntüsü bankaya girmedi). **Final test kullanılmadı.**
- **Protokol (ön kayıtlı):** `dev_search` sağlamları tohum 20261213 ile akış / kalibrasyon yarılarına bölündü. Akış yarısında oranı ≥ 0,85 olan (insana giden) sağlamlar "insan onaylı sağlam" sayıldı ve bankaya eklendi; eşik kalibrasyon yarısında Youden ile yeniden seçildi. İnsanın doğru karar verdiği varsayıldı.
- **Ham veri:** `reports/hitl/feedback_loop.json`.

## Kısa sonuç

- 11 üründe toplam 47 görüntü bankaya eklendi.
- **Bankaya eklemenin etkisi (C − B), 15 ürün ortalaması:** dengeli doğruluk −0,013, AUROC +0,0007. 1 üründe dengeli doğruluk arttı, 4 üründe düştü.
- Yanlış alarm (sağlama "kusurlu"): A 4, B 4, C 7; kaçan kusur: A 10, B 10, C 8 (`dev_confirm`, 15 ürün toplamı).
- **Yorum:** toplam hata B'de 14, C'de 15. AUROC neredeyse aynı kaldı: bankaya eklemek sıralamayı bozmadı, ama eşik az sayıda sağlam görüntüyle yeniden seçilince tek tek görüntüler sınırın öbür yanına geçebiliyor (kabloda kaçan kusur azaldı; vida, fayans ve ahşapta yanlış alarm arttı). **Bu veride geri besleme ölçülebilir bir doğruluk kazancı getirmedi.** Bu yüzden üründe yeni sürüm `dev_confirm` güvenlik kapısını geçmeden etkinleşmez.

## Ortalama (`dev_confirm`, 15 ürün)

| Durum | AUROC | Dengeli doğruluk | Özgüllük (sağlam doğru) | Duyarlılık (kusur yakalama) | Yanlış alarm | Kaçan kusur |
|---|---|---|---|---|---|---|
| A. v3 (kayıtlı) | 0,9880 | 0,955 | 0,954 | 0,956 | 4 | 10 |
| B. eşik kalibrasyon yarısında, ek yok | 0,9880 | 0,955 | 0,954 | 0,956 | 4 | 10 |
| C. geri beslemeli (banka + adaylar) | 0,9887 | 0,941 | 0,919 | 0,963 | 7 | 8 |

## Ürün başına (`dev_confirm`)

| Ürün | Eklenen | AUROC B → C | Dengeli doğruluk A / B / C | Yanlış alarm A / B / C |
|---|---|---|---|---|
| şişe | 0 | 1,000 → 1,000 | 1,000 / 1,000 / 1,000 | 0 / 0 / 0 |
| kablo | 8 | 0,995 → 0,977 | 0,917 / 0,917 / 0,972 | 0 / 0 / 0 |
| kapsül | 1 | 0,971 → 1,000 | 0,900 / 0,900 / 0,900 | 1 / 1 / 1 |
| halı | 3 | 1,000 → 1,000 | 0,917 / 0,917 / 0,917 | 1 / 1 / 1 |
| ızgara | 0 | 0,975 → 0,975 | 0,950 / 0,950 / 0,950 | 0 / 0 / 0 |
| fındık | 7 | 1,000 → 1,000 | 1,000 / 1,000 / 1,000 | 0 / 0 / 0 |
| deri | 1 | 1,000 → 1,000 | 1,000 / 1,000 / 1,000 | 0 / 0 / 0 |
| metal somun | 3 | 1,000 → 1,000 | 1,000 / 1,000 / 1,000 | 0 / 0 / 0 |
| hap | 5 | 0,914 → 0,914 | 0,846 / 0,846 / 0,829 | 1 / 1 / 1 |
| vida | 8 | 0,985 → 0,985 | 0,917 / 0,917 / 0,875 | 1 / 1 / 2 |
| fayans | 1 | 1,000 → 1,000 | 1,000 / 1,000 / 0,929 | 0 / 0 / 1 |
| diş fırçası | 0 | 1,000 → 1,000 | 0,917 / 0,917 / 0,917 | 0 / 0 / 0 |
| transistör | 9 | 1,000 → 1,000 | 1,000 / 1,000 / 1,000 | 0 / 0 / 0 |
| ahşap | 1 | 0,979 → 0,979 | 0,958 / 0,958 / 0,833 | 0 / 0 / 1 |
| fermuar | 0 | 1,000 → 1,000 | 1,000 / 1,000 / 1,000 | 0 / 0 / 0 |

## Nasıl okunmalı

- **B ile C arasındaki tek fark bankaya eklenen görüntülerdir**; ikisinde de eşik aynı (küçültülmüş) kalibrasyon kümesinde seçildi. Bu yüzden C − B, geri beslemenin kendi etkisidir.
- A ile B arasındaki fark yalnız kalibrasyon kümesinin yarıya inmesinden gelir (eşik daha az veriyle seçilir).
- Ürün başına sağlam örnek sayısı küçüktür (`dev_confirm`'de 4–12); tek bir görüntü dengeli doğruluğu 0,05–0,1 oynatabilir. Sonuçlar yön göstericidir.
- Simülasyon insanın her zaman doğru karar verdiğini varsayar. Yanlış bir "sağlam" onayı bankayı kirletir; bu yüzden üründe aday kuyruğu ayrı bir insan onayı ister ve yeni sürüm yalnız `dev_confirm` güvenlik kapısını geçerse etkin olur.

## Üründe akış

1. İnsan, modelin kusurlu dediği vakayı **"Reddet: bu aslında sağlam"** ile kapatır → görüntü **aday kuyruğuna** girer.
2. Proje ekranındaki **Aday kuyruğu**nda insan adayı onaylar ya da geri çevirir.
3. Onaylanan aday için banka güncelleme işi çalışır: SplitGuard denetimi (final test asla), bankaya ekleme, `dev_search` Youden eşiği (eklenenler hariç), yeni kayıt sürümü, `dev_confirm` güvenlik kapısı. Kapıyı geçemeyen sürüm etkin olmaz; geri alma her zaman mümkündür.
