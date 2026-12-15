# DEC-022: Görüntü Bekçisi ürüne alındı (ürün sahibi kararı, ölçümden sonra)

- **Tarih:** 15 Aralık 2026
- **Durum:** Kabul edildi.
- **Karar veren:** Ürün sahibi ("evet bekçiyi ürüne al").
- **İlgili kararlar:** [DEC-021](DEC-021-image-guard-and-self-certifying-system-preregistration.md) (bekçinin ön kaydı ve sonucu).

## Bu karar neden ayrı?

DEC-021 §A.4'teki ön kayıtlı ürüne alma kuralının üç koşulundan biri tutmadı:

| Koşul | Sonuç |
|---|---|
| GMK-1'de sessiz hata R1b'den kesin düşük | ✅ %18 → %0 |
| `dev_confirm`de ek insan payı ≤ 5 puan | ✅ %0,9 (3 vaka) |
| `dev_confirm`de otomatik doğruluk düşmesin | ❌ %99,29 → %99,27 |

Bu yüzden ön kayda göre bekçi ürüne **alınmadı** ve bu sonuç değiştirilmedi. Bu belge, ölçümler görüldükten **sonra** ürün sahibinin verdiği ayrı bir karardır. Tezde de böyle anlatılır: ön kayıtlı bir sonuç değil, gerekçeli bir ürün kararı.

## Gerekçe

- Üçüncü koşuldaki düşüş yeni bir hatadan gelmiyor. Otomatik hata sayısı aynı (1 → 1). Bekçinin insana gönderdiği 3 vakada model zaten doğruydu; bunlar paydadan çıkınca oran 0,02 puan düştü.
- Ürün sahibinin önceliği, hatalı girdinin fark edilmeden karara dönüşmemesi. Bekçi GMK-1'de kaçan 9 vakanın 9'unu yakaladı.
- Bedel küçük ve ölçülü: `dev_confirm`de otomatik oran %40,9 → %40,1; GMK-1 temiz vakalarında %55 → %48.

## Ne değişti?

- **Yönlendirme R1d** (`router.TRIAGE_RULE`): R1b'ye ek olarak bekçi `ood` ya da `memorized` bayrağı koyarsa vaka insana gider.
- **Bekçi çalışamazsa** (ör. okunamayan özellik) vaka yine insana gider (`error` bayrağı). Güvenli tarafta kalınır.
- Bekçi, yönlendirici adımında çalışır; 28 rollük kadro değişmedi. Sonucu yönlendirici kaydında (`triage.guard`) saklanır ve vaka sayfasında gerekçe olarak görünür.
- Eşikler değişmedi (DEC-021 §A.2, `dev_search`): M* = 2,747, N* = 0,549. `configs/models/image_guard.json` dosyasında `deployed: true` olarak işaretlendi.
- **Kendini Kanıtlayan Sistem** DEC-021 §B.2 gereği dağıtımdaki yönlendiriciyi kullanır. Laboratuvar kanıtı R1d ile yeniden hesaplandı: 137 otomatik karar, 1 hata, E = 0,71; garanti için **479 hatasız denetim** gerekli ([self_certification.md](../results/self_certification.md)).

## Sınırlar

- R1d'nin `dev_confirm` ve GMK-1 sayıları, eşikleri seçmekte kullanılmayan verilerde ölçüldü. Ama ürüne alma kararı bu sayılar görüldükten sonra verildiği için, bu sayılar R1d'nin kör bir değerlendirmesi sayılmaz.
- Final test açılmadı.
