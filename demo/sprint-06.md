# Sprint 6 Demo Senaryosu: Tez Sunumu (yaklaşık 10 dakika)

**Akış (needs §29.2 S6):**
1. kısa gerçek canlı vaka;
2. kayıtlı gerçek deney oynatma;
3. sonuç ve ablation raporu;
4. insan incelemesi;
5. sürüm geri dönüşü.

**Dürüstlük notu:**
- Ajanlar kural tabanlıdır, LLM kullanılmaz.
- Sunumda büyük deney kampanyası yeniden başlatılmaz; kayıtlı gerçek sonuçlar oynatılır.
- Final test bir kez açıldı; sonuçlar `docs/results/final_v1.md` dosyasındadır.

## Hazırlık (sunumdan önce)

```powershell
docker compose --profile demo up -d --build    # veya: adapt serve + adapt worker
```

## 1. Canlı vaka (2 dk)

1. Muayene sekmesinde **tile · kusurlu (crack)** görüntüsünü seç → "Vaka oluştur ve analiz et".
2. Hemen Ajanlar sekmesine geç. 30 ajanlık ofiste görevin departmandan departmana taşındığı görülür:
   - Kuyruk Sorumlusu → Koordinatör → Yönlendirici;
   - Veri Güvenilirliği → Görsel Analiz → Kanıt & Doğrulama;
   - Raporlayıcı → İnsan Onay Masası.
3. Muayene'ye dön: ısı haritası, skor, yönlendirici gerekçesi, kaynaklı kanıt, bakım önerisi.

## 2. Kayıtlı gerçek deney oynatma (2 dk)

1. Ajanlar sekmesi → "Gerçek kayıt" listesinden **S5 kanıt: karo çatlak (karanlık kopya)** kaydını seç, hız **4×**.
   - Kalite rotası görülür: Veri Uzmanı ışık normalizasyonu ister; Şema ve İzin Kapısı onaylar; yeniden analiz yapılır; kanıt aranır.
2. Oynatma yeni hesaplama yapmaz; rozet "GERÇEK KAYIT" der.

## 3. Sonuç ve ablation (3 dk)

1. Deneyler sekmesi → **Ön kayıtlı deney matrisi** kartı.
   - 72/72 kampanya ve güven aralığı grafiği görülür.
   - Ana sonuç: geliştirmede belirsiz.
2. Bir D-BADE kampanyasının karar tablosunu aç. Maliyet teriminin pahalı ama güçlü eylemi neden seçmediği görülür.
3. `docs/results/final_v1.md` dosyasını göster:
   - muayene modelinin final AUROC'u;
   - final test üzerindeki ön kayıtlı karşılaştırma;
   - geliştirme kazançlarının finalde korunup korunmadığı.

## 4. İnsan incelemesi (1 dk)

Muayene sekmesinde yetersiz kanıtlı kapsül vakasını aç → **Ek kanıt iste**, not: "yakın çekim fotoğraf". Durum "Ek kanıt istendi" olur ve karar geçmişe yazılır.

## 5. Sürüm geri dönüşü (2 dk)

```powershell
uv run adapt model list        # v1 (Sprint 2 modeli) ve v2 (matristen bir incumbent), geçiş geçmişi
uv run adapt model promote v2  # banka özetleri doğrulanır
uv run adapt model rollback    # v1'e döner; özet uyuşmazsa reddeder
```

Kanıt: [releases/sprint-06/rollback.log](../releases/sprint-06/rollback.log). v1'e dönünce aynı vaka skoru ve referansı birebir geri geldi.

## Ek kanıtlar

- Yeniden üretim (boş önbellek, 3/3 birebir): [reproduce.json](../releases/sprint-06/reproduce.json)
- Performans (boşta / ağır yük): [performance.json](../releases/sprint-06/performance.json)
- Docker temiz kurulum: [docker_clean_install.log](../releases/sprint-06/docker_clean_install.log)
