# DEC-005: Koşullu Yönlendirme, Mesaj Sözleşmesi ve İnsan Kararı (Sprint 4)

- **Tarih:** 15 Kasım 2026
- **Durum:** Kabul edildi. Yönlendirme ölçümleri yapılmadan önce yazıldı.
- **Karar veren:** Ürün sahibi (yalnız kural tabanlı yönlendirme) ve geliştirici
- **Bağlam:** needs §10, §10.1, §10.2, §4.3, §22 S4, §28.5

## Karar 1: Yönlendirici yalnız kural tabanlıdır

Ürün sahibi Sprint 4'te LLM istemedi. Yönlendirici `rule_router_v2` deterministiktir: aynı girdi her zaman aynı rotayı verir. Mesaj sözleşmesi, ileride bir LLM önerici eklenebilecek şekilde tasarlanır. Bir LLM yalnız önerebilir; izin ve sınırları her durumda kod uygular.

## Karar 2: Rotalar ve tetikleyiciler

Vaka zinciri her adımdan sonra yönlendiriciye sorar. Yönlendirici bir sonraki rolü ve **çağırmadığı alternatifleri gerekçeleriyle** kaydeder.

| Rota | Tetikleyici (ölçülebilir) | Çağrılan ek rol | Sonuç |
|---|---|---|---|
| **Standart** | Kalite bayrağı yok; skor / normal referans oranı < 0,85 veya > 1,15 | — | Denetçi → İnsan Onay Masası |
| **Kalite** | Veri Uzmanı'nın kalite bayrağı (`underexposed`, `overexposed`, `low_contrast`, `blur_warning`) | Veri Uzmanı: izinli düzeltmeyle **yeniden analiz** | Pozlama/kontrast bayrağında ışık normalizasyonu (`illum_norm`) uygulanmış görüntü yeniden skorlanır; iki skor da kaydedilir. Bulanıklık için izinli düzeltme yoktur, sonuç "belirsiz" notu taşır. |
| **Belirsiz** | Oran 0,85–1,15 aralığında (normal referans sınırına yakın) | Hata Analisti: ikinci görüş | Klasik referans modeli aynı görüntüyü skorlar. Kategorinin geliştirme hata profiline (S2 ölçümü) bakılır. |
| **Çelişki** | İki model referansa göre farklı taraftadır (biri üstünde, biri içinde) | Denetçi | Kesin karar üretilmez. Vaka `insufficient_evidence` notuyla insan incelemesine gider ve ek görüntü / uzman incelemesi istenir (needs §4.3). |

**Sınırlar (needs §10.1):**
- vaka başına en fazla 6 rol aktivasyonu;
- en fazla 2 yeniden analiz;
- araç başına en fazla 1 otomatik tekrar.

Sınıra ulaşılırsa zincir çekimser kalır ve insan kararına gider.

**Neden 0,85–1,15?** Normal referans, modelin görmediği 10 normal görüntünün en yüksek skorudur. Sınıra ±%15 yakın skorlar, referans örnekleminin küçüklüğü (n = 10) nedeniyle güvenilir biçimde ayrılamaz. Bant ölçümden önce seçilmiştir. Sonradan değiştirilirse yeni bir karar kaydı gerekir.

Kanıt Araştırmacısı ve Bakım Danışmanı Sprint 5–6'da gelir. Bu sprintte "çağrılmadı" gerekçesiyle kaydedilirler. Kaynak uydurulmaz.

## Karar 3: Mesaj sözleşmesi (needs §10.2)

Her rol çıktısı `AgentMessage` şemasıyla `agent_messages` tablosuna yazılır. Alanlar: `message_id`, `trace_id`, `case_id` veya `experiment_id`, `role`, `schema_version`, `evidence_ids`, `tool_result_ids`, `hypotheses`, `proposed_action`, `uncertainties`, `cost_estimate`.

- **Şema kapısı:** Mesaj doğrulanmazsa bir düzeltme denemesi yapılır; yine olmazsa kural tabanlı fallback veya çekimserlik.
- **İzin kapısı:** `proposed_action`, rolün izinli eylem listesinde (`configs/agents/permissions.json`) yoksa reddedilir. Reddedilen öneri `PERMISSION_DENIED` olayıyla kayda geçer ve yürütülmez.
- Yürütme kararı serbest metinden değil şemalı alanlardan üretilir. Ölçülmemiş güven puanı olasılık gibi kullanılmaz.

## Karar 4: İnsan kararı

İnsan Onay Masası'nda vaka için üç karar vardır:
- **Onayla:** sonuç incelendi;
- **Reddet:** sonuç yanlış veya kullanılamaz;
- **Ek kanıt iste.**

Karar, not ve zaman damgasıyla `human_reviews` tablosuna yazılır ve vaka geçmişinde görünür. Sistem insan kararı olmadan "onaylandı" demez. Duraklat/devam düğmeleri backend onayı gelmeden durum değiştirmiş gibi görünmez.
