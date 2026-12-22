# Ajan Başına Süre ve Hata Oranı

Güncelleme: 2026-12-22T05:40:54+00:00. Üreten: `scripts/agent_metrics.py`. Kaynak: `agent_results` tablosu (her ajan adımı süresi ve durumuyla kaydedilir). Yeni deney koşulmadı; final görüntüsü yok.

**Okuma.** *Pay* = o adımın bütün zincir süresindeki payı. *Başarısız* hata enjeksiyonu tablosunda çoğunlukla beklenen bir durdurmadır (bozuk dosya, sızıntı vb. yakalandı); günlük kullanım tablosunda ise gerçek bir aksaklıktır.

## Günlük kullanım ve demo vakaları (`adapt`)

- İş (vaka zinciri) sayısı: **156**. Bir zincirin toplam ajan süresi: medyan **1,10 sn**, %95'lik **9,17 sn**.

| Adım | Ajan | Çağrı | Başarısız | Atlandı | Medyan süre | %95 süre | Pay |
|---|---|---:|---:|---:|---:|---:|---:|
| `bank` | bank_keeper | 62 | 0 (%0,0) | 0 | 14 ms | 4,41 sn | %33,8 |
| `c_quality` | condition_designer | 74 | 0 (%0,0) | 0 | 1,09 sn | 1,60 sn | %19,3 |
| `duplicates` | duplicate_detector | 62 | 0 (%0,0) | 0 | 20 ms | 5,66 sn | %18,3 |
| `c_failure` | failure_analyst | 84 | 0 (%0,0) | 0 | 2 ms | 3,55 sn | %9,3 |
| `vision` | vision_analyst | 72 | 0 (%0,0) | 0 | 0 ms | 3,06 sn | %7,9 |
| `heatmap` | heatmap_artist | 62 | 0 (%0,0) | 0 | 270 ms | 416 ms | %4,1 |
| `c_quality` | data_reliability | 10 | 0 (%0,0) | 0 | 1,08 sn | 1,54 sn | %2,6 |
| `second_opinion` | failure_analyst | 13 | 0 (%0,0) | 0 | 88 ms | 2,24 sn | %1,7 |
| `match` | patch_matcher | 62 | 0 (%0,0) | 0 | 68 ms | 109 ms | %0,9 |
| `integrity` | integrity_checker | 62 | 0 (%0,0) | 0 | 28 ms | 81 ms | %0,5 |
| `quality` | quality_inspector | 62 | 0 (%0,0) | 0 | 24 ms | 64 ms | %0,4 |
| `schema` | schema_gatekeeper | 62 | 0 (%0,0) | 0 | 13 ms | 98 ms | %0,3 |
| `c_lineage` | lineage_keeper | 74 | 0 (%0,0) | 0 | 11 ms | 17 ms | %0,2 |
| `features` | feature_extractor | 62 | 0 (%0,0) | 0 | 4 ms | 52 ms | %0,2 |
| `data` | data_reliability | 72 | 0 (%0,0) | 0 | 0 ms | 70 ms | %0,1 |
| `judge` | acceptance_judge | 30 | 0 (%0,0) | 0 | 15 ms | 23 ms | %0,1 |
| `lineage` | lineage_keeper | 62 | 0 (%0,0) | 0 | 3 ms | 14 ms | %0,1 |
| `evidence` | evidence_researcher | 43 | 0 (%0,0) | 0 | 3 ms | 13 ms | %0,1 |
| `reanalysis_features` | feature_extractor | 4 | 0 (%0,0) | 0 | 36 ms | 134 ms | %0,1 |
| `c_intake` | campaign_manager | 74 | 0 (%0,0) | 0 | 2 ms | 4 ms | %0,0 |
| `c_finalize` | reporter | 74 | 0 (%0,0) | 0 | 2 ms | 4 ms | %0,0 |
| `c_plan` | policy_selector | 74 | 0 (%0,0) | 0 | 2 ms | 3 ms | %0,0 |
| `reanalysis_match` | patch_matcher | 4 | 0 (%0,0) | 0 | 6 ms | 56 ms | %0,0 |
| `split` | split_guardian | 62 | 0 (%0,0) | 0 | 0 ms | 7 ms | %0,0 |
| `triage` | router | 1 | 0 (%0,0) | 0 | 68 ms | 68 ms | %0,0 |
| `validate` | validator | 72 | 0 (%0,0) | 0 | 0 ms | 3 ms | %0,0 |
| `c_intake` | supervisor | 10 | 0 (%0,0) | 0 | 2 ms | 5 ms | %0,0 |
| `c_finalize` | supervisor | 10 | 0 (%0,0) | 0 | 2 ms | 3 ms | %0,0 |
| `c_plan` | experiment_planner | 10 | 0 (%0,0) | 0 | 2 ms | 3 ms | %0,0 |
| `finalize` | supervisor | 72 | 0 (%0,0) | 0 | 0 ms | 1 ms | %0,0 |
| `intake` | supervisor | 72 | 0 (%0,0) | 0 | 0 ms | 1 ms | %0,0 |
| `report` | reporter | 62 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `route` | router | 62 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `route_review` | router | 62 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `reanalysis` | vision_analyst | 4 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `permission` | permission_gatekeeper | 62 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `claim` | queue_manager | 62 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `maintenance` | maintenance_advisor | 43 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `claim_check` | validator | 43 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `budget` | budget_keeper | 17 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |

Zincir süresinin büyük kısmı şu adımlarda: `bank` (%33,8), `c_quality` (%19,3), `duplicates` (%18,3), `c_failure` (%9,3), `vision` (%7,9). **Denetim ve kontrol katmanının (bütünlük, kalite, bölüm koruması, şema, imza, Hakem, yönlendirme, raporlama) toplam süredeki payı: %2,0.** Medyanlar küçük, %95'likler büyüktür: ilk vakada banka ve eğitim vektörleri hesaplanır (soğuk başlangıç), sonraki vakalar önbellekten gelir.

## Hata enjeksiyonu (40 temiz + 50 kasıtlı hatalı vaka) (`adapt_ablation`)

- İş (vaka zinciri) sayısı: **91**. Bir zincirin toplam ajan süresi: medyan **497 ms**, %95'lik **1,39 sn**.

| Adım | Ajan | Çağrı | Başarısız | Atlandı | Medyan süre | %95 süre | Pay |
|---|---|---:|---:|---:|---:|---:|---:|
| `heatmap` | heatmap_artist | 66 | 0 (%0,0) | 0 | 320 ms | 666 ms | %47,8 |
| `duplicates` | duplicate_detector | 66 | 0 (%0,0) | 0 | 4 ms | 28 ms | %16,7 |
| `match` | patch_matcher | 66 | 0 (%0,0) | 0 | 70 ms | 204 ms | %11,7 |
| `triage` | router | 66 | 0 (%0,0) | 0 | 46 ms | 110 ms | %6,1 |
| `integrity` | integrity_checker | 91 | 15 (%16,5) | 0 | 16 ms | 58 ms | %4,4 |
| `quality` | quality_inspector | 66 | 0 (%0,0) | 0 | 18 ms | 53 ms | %3,0 |
| `judge` | acceptance_judge | 66 | 0 (%0,0) | 0 | 13 ms | 36 ms | %2,1 |
| `schema` | schema_gatekeeper | 66 | 0 (%0,0) | 0 | 12 ms | 34 ms | %2,0 |
| `second_opinion` | failure_analyst | 15 | 0 (%0,0) | 0 | 52 ms | 73 ms | %1,7 |
| `reanalysis_match` | patch_matcher | 8 | 0 (%0,0) | 0 | 97 ms | 106 ms | %1,5 |
| `bank` | bank_keeper | 66 | 0 (%0,0) | 0 | 6 ms | 23 ms | %1,5 |
| `evidence` | evidence_researcher | 66 | 0 (%0,0) | 0 | 3 ms | 9 ms | %0,6 |
| `features` | feature_extractor | 66 | 0 (%0,0) | 0 | 3 ms | 8 ms | %0,5 |
| `lineage` | lineage_keeper | 66 | 0 (%0,0) | 0 | 3 ms | 7 ms | %0,4 |
| `reanalysis_features` | feature_extractor | 8 | 0 (%0,0) | 0 | 3 ms | 5 ms | %0,1 |
| `split` | split_guardian | 76 | 10 (%13,2) | 0 | 0 ms | 1 ms | %0,0 |
| `vision` | vision_analyst | 66 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `budget` | budget_keeper | 22 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `claim` | queue_manager | 90 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `claim` | supervisor | 1 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `claim_check` | validator | 66 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `data` | data_reliability | 66 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `finalize` | supervisor | 66 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `intake` | supervisor | 91 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `maintenance` | maintenance_advisor | 65 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `maintenance` | reporter | 1 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `permission` | permission_gatekeeper | 66 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `reanalysis` | vision_analyst | 8 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `report` | reporter | 66 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `route` | router | 91 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `route_review` | router | 66 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |
| `validate` | validator | 66 | 0 (%0,0) | 0 | 0 ms | 0 ms | %0,0 |

Zincir süresinin büyük kısmı şu adımlarda: `heatmap` (%47,8), `duplicates` (%16,7), `match` (%11,7), `triage` (%6,1). **Denetim ve kontrol katmanının (bütünlük, kalite, bölüm koruması, şema, imza, Hakem, yönlendirme, raporlama) toplam süredeki payı: %18,6.** Medyanlar küçük, %95'likler büyüktür: ilk vakada banka ve eğitim vektörleri hesaplanır (soğuk başlangıç), sonraki vakalar önbellekten gelir.

## Sonuç

- Zincir süresinin çoğu, ajan olmasa da yapılacak model ve veri işidir (banka, eşleştirme, ısı haritası, kopya taraması). Denetim ve kontrol katmanının payı yukarıdaki tablolarda ölçülmüştür; Öncelik 8 ablasyonu bu katmanın sessiz hatayı %90'dan %18'e (bekçiyle %0'a) indirdiğini göstermişti.
- Gereksiz çağrı: ajan zinciri her vakada aynı adımları çalıştırır; *atlandı* sütunu, zincirin gerekmediğinde hangi adımları atladığını gösterir.
