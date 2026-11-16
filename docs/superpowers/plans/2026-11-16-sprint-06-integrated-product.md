# Sprint 6: Tez ve Sunuma Hazır Bütünleşik Ürün — Tasarım ve Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal (needs §22 S6, §24):** Gerçek kısa canlı vaka → kayıtlı gerçek deney oynatma → sonuç/ablation raporu → insan incelemesi ve sürüm geri dönüşü. Dondurulmuş final değerlendirme (bir kez), güven aralıkları ve sınırlar, yeniden üretim, paket demo, performans ve kabul raporu.

**Kararlar:**
- [DEC-008](../../decisions/DEC-008-final-evaluation-protocol.md): final test en son, bir kez (ürün sahibi).
- D-BADE iyileştirmesi (PB-53) bu sprintte yapılmaz. Tez mevcut ön kayıtlı sonuçla yazılır; ürün sahibinden aksi bir istek gelmedi.

## Görevler (sıra önemli: final test en son)

1. DEC-008 ve plan (final açılmadan commit).
2. **Dayanıklılık (PB-51):** Worker, veri tabanı bağlantısı koparsa yeniden bağlanır; iş kaybolmaz (+ test).
3. **Kayıt oynatma hızı (PB-52):** 1× / 4× / anında; özgün zaman damgaları korunur.
4. **Sürüm geri dönüşü (AC-09):** muayene modeli sürüm kaydı (yapılandırma + banka dosyası özeti); `adapt model rollback`, hash doğrulamasıyla. Migration geri dönüş testi (0006 → 0005 → 0006, geçici veri tabanında).
5. **Yeniden üretim (AC-10):** `adapt experiment reproduce`. En az 3 kampanya incumbent'ı **boş önbellekle** yeniden ölçülür; tolerans 1e-6.
6. **Performans (AC-24, AC-28):** Soğuk önbellekle kampanya çalışırken ve worker kapalıyken ofis FPS ve CPU ölçümü; RAM; rapor.
7. **Docker (AC-32, PB-49):** Temiz kurulum → durdur → devam; imaj boyutu; API imajının torch'suz ayrılması (kapasite yeterse).
8. **Final değerlendirme (AC-14, AC-15):** paket `final_v1` dondurulur, commit edilir; ardından `adapt final run --once`.
9. **Teslim:** final rapor, sınırlar, literatür matrisi (AC-17), teslim paketi dizini (§24.5), kabul kaydı (AC-01…AC-34 durumu), demo, `sprint-06-demo`.
