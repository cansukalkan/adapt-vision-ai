# Öğrenen yönlendirici ve R1b güvenlik eki (DEC-019 §2, §1.5)

Ölçüm: 2026-12-13T10:09:45+00:00 · eğitim dev_search (695 görüntü, 20 v3 hatası) · değerlendirme dev_confirm (342 görüntü, 14 v3 hatası) · final test açılmadı.

Hedef: v3'ün yanlış olduğu vakayı insana göndermek. R1 = ürün kuralı (bant ∨ modeller çelişiyor ∨ bulanık). Öğrenen sürümlerin eşiği dev_search'te katlama dışı olasılıklarla, otomatik doğruluk R1'den düşük kalmayacak biçimde seçildi.

## dev_confirm (birincil)

| Yönlendirici | Otomatik karar | Otomatik doğruluk | Otomatik hatalı | İnsana giden v3 hatası |
|---|---|---|---|---|
| R1 (kural, ürün) | %40,9 (140/342) | %99,3 | 1 | 13/14 |
| R1b (R1 + kalite/tekrar uyarısı) | %40,9 (140/342) | %99,3 | 1 | 13/14 |
| Lojistik regresyon (eşik 0,375) | %77,5 (265/342) | %98,9 | 3 | 11/14 |
| Karar ağacı (derinlik 3) (eşik 0,000) | %0,0 (0/342) | — | 0 | 14/14 |

## dev_search (eğitim verisi; öğrenenler için katlama dışı)

| Yönlendirici | Otomatik karar | Otomatik doğruluk | Otomatik hatalı | İnsana giden v3 hatası |
|---|---|---|---|---|
| R1 | %42,9 (298/695) | %99,7 | 1 | 19/20 |
| R1b | %42,9 (298/695) | %99,7 | 1 | 19/20 |
| Lojistik regresyon | %73,4 (510/695) | %99,8 | 1 | 19/20 |
| Karar ağacı | %0,0 (0/695) | — | 0 | 20/20 |

## Öğrenen modeller neye bakıyor

Lojistik regresyon katsayıları (standartlaştırılmış): |log oran| -3,41, skor/eşik oranı -3,03, klasik model oranı +0,88, dönüşümde tutarsız +0,73, parlaklık +0,49, modeller çelişiyor +0,37, normalize keskinlik +0,24, kontrast +0,15.

Karar ağacı önemleri: skor/eşik oranı 1,00.

```
|--- ratio <= 1.06
|   |--- ratio <= 0.84
|   |   |--- class: 0
|   |--- ratio >  0.84
|   |   |--- ratio <= 1.00
|   |   |   |--- class: 1
|   |   |--- ratio >  1.00
|   |   |   |--- class: 0
|--- ratio >  1.06
|   |--- class: 0
```

## Karar (ön kayıttaki kurala göre)

- Lojistik regresyon: ürün kuralı olmaz; kural tabanlı R1 kalır (koşul: dev_confirm'de otomatik oran ≥ R1 + 5 puan, otomatik doğruluk ≥ R1, yakalanan hata ≥ R1).
- Karar ağacı: ürün kuralı olmaz; kural tabanlı R1 kalır (koşul: dev_confirm'de otomatik oran ≥ R1 + 5 puan, otomatik doğruluk ≥ R1, yakalanan hata ≥ R1).
- Karar ağacı: dev_search'te hiçbir olasılık eşiği R1'in otomatik doğruluğunu (%99,7) tutturamadı; bu yüzden her vaka insana gider (otomatik oran %0).
- Ödünleşim: lojistik regresyon otomatik oranı %40,9 → %77,5 çıkarıyor (insan iş yükü yaklaşık %62 azalır), ama 2 v3 hatasını daha otomatik geçirir. Ürün güvenliği öncelikli olduğu için R1 kalır; bu, gelecekte daha çok etiketli hatayla yeniden denenecek bir seçenektir.
- Karar ağacının öğrendiği tek ölçüt skor/eşik oranıdır ve öğrendiği bölge (yaklaşık 0,84–1,00 → hata riski) kural tabanlı bandın (0,85–1,15) eşiğin altındaki yarısıdır: veriden öğrenilen kural, elle yazılan kuralı büyük ölçüde doğruluyor.
- R1b güvenlik eki: temiz dev_confirm'de otomatik oranı 0,0 puan düşürüyor → **ürün kuralı olur** (sınır 2 puan).
- v3 hata sayısı küçük (20 / 14); sonuç keşifseldir.
