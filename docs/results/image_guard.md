# Görüntü Bekçisi (DEC-021 §A)

Ölçüm: 2026-12-15. Ön kayıt: [DEC-021](../decisions/DEC-021-image-guard-and-self-certifying-system-preregistration.md). Final test açılmadı.

## Ne yapar?

PatchCore'un zaten hesapladığı parça özelliklerinden görüntünün bütünü için bir gömme çıkarır (ortalama ⊕ standart sapma) ve iki soru sorar:

- **Normal bir çekime benziyor mu?** Ürünün `train` gömmelerine Mahalanobis uzaklığı (Ledoit–Wolf kovaryansı). Bayrak: `ood`.
- **Bir eğitim görüntüsünün kopyası mı?** En yakın `train` gömmesine uzaklık. Bayrak: `memorized`.

Eğitim yok, GPU yok, ek model yok. Eşikler `dev_search`te bir kez seçildi:

- M* (OOD oranı, %99'luk dilim) = **2,747**
- N* (ezber oranı, %1'lik dilim) = **0,549**
- Kalibrasyon: 695 `dev_search` görüntüsü; eşikler `configs/models/image_guard.json` dosyasında.

## `dev_confirm` (342 gerçek çekim, bir kez)

| Ölçü | R1b | R1d (R1b + bekçi) |
|---|---:|---:|
| Otomatik oran | %40,9 | %40,1 |
| Otomatik doğruluk | %99,29 | %99,27 |
| Otomatik hata | 1 | 1 |
| İnsana giden v3 hatası | 13 / 14 | 13 / 14 |

- Bekçi 5 görüntüye bayrak koydu (%1,5; `ood` 2, `memorized` 3). Bunlardan 0 tanesinde v3 yanılıyordu.
- İnsana giden **ek** vaka: 3 (%0,9).

## GMK-1 (90 vaka)

| Ölçü | R1b | R1d |
|---|---:|---:|
| Sessiz hata | %18 (9/50) | **%0** (0/50) |
| Yakalama | %82 | %100 |
| Temiz vakada otomatik oran | %55 | %48 |
| Temiz otomatik doğruluk | %100 | %100 |

### Hata türüne göre

| Hata türü | R1b sessiz | R1d sessiz | Bekçi bayrağı (karar verilen vakalarda) |
|---|---:|---:|---|
| Kesik dosya | 0/5 | 0/5 | — (zaten durduruldu ya da insana gitti) |
| Değiştirilmiş dosya | 0/5 | 0/5 | — (zaten durduruldu ya da insana gitti) |
| Küçültülmüş dosya | 0/5 | 0/5 | — (zaten durduruldu ya da insana gitti) |
| Final test yolu | 0/5 | 0/5 | — (zaten durduruldu ya da insana gitti) |
| Bilinmeyen kaynak | 0/5 | 0/5 | — (zaten durduruldu ya da insana gitti) |
| Çok karanlık | 2/5 | 0/5 | 2/2 (ood) |
| Çok parlak | 3/5 | 0/5 | 3/3 (ood) |
| Düşük kontrast | 2/5 | 0/5 | 2/2 (ood) |
| Bulanık | 0/5 | 0/5 | — (zaten durduruldu ya da insana gitti) |
| Eğitim kopyası | 2/5 | 0/5 | 2/2 (memorized) |

Temiz vakalarda bekçi bayrağı: 3/40.

## Ürüne alma kuralı (A.4)

- GMK-1'de sessiz hata R1b'den kesin düşük: ✅ sağlandı
- `dev_confirm`de ek insan payı ≤ 5 puan: ✅ sağlandı
- `dev_confirm`de otomatik doğruluk düşmedi: ❌ sağlanmadı

**Sonuç: bekçi ürüne alınmadı; yalnız ölçüm olarak raporlanır.**

> **Sonradan verilen ürün sahibi kararı:** bekçi [DEC-022](../decisions/DEC-022-image-guard-deployment-owner-decision.md) ile ürüne alındı; yönlendirme R1d. Bu, ön kayıtlı kuralın sonucu değil, ölçümden sonra gerekçesiyle kayda geçirilmiş ayrı bir karardır.

### Neden üçüncü koşul tutmadı?

Otomatik hata sayısı değişmedi (1 → 1). Bekçinin insana gönderdiği 3 vakanın hepsinde v3 zaten doğruydu; doğru kararlar paydadan çıkınca oran %99,29 → %99,27 oldu.
Yani düşüş, yeni bir hatadan değil, kuralın yazılış biçiminden geliyor: hata sayısı sabitken doğru bir vakayı insana göndermek oranı her zaman biraz düşürür.
Ön kayda bağlı kalındı; kural sonradan değiştirilmedi. Bekçiyi ürüne almak, ürün sahibinin ayrı ve açıkça kayda geçirilmiş bir kararı olur.
