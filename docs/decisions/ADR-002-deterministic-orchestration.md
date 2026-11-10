# ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi

- **Durum:** Kabul edildi · 2026-11-10
- **İlgili gereksinimler:** FR-08, FR-09, FR-11, AC-05; needs §10, §12.3, §19.1

## Bağlam
needs §10: "LLM önerir; izin ve kaynak sınırları kod tarafından uygulanır." Ablation'lar (tek ajan, statik çok ajan, dinamik routing kapalı) aynı altyapıda rol aç/kapa ile çalıştırılmalı; her ajan çağrısının maliyeti ölçülmeli.

## Karar
Supervisor, saf Python ile yazılmış açık bir durum makinesidir. Roller ortak bir `Role` protokolünü uygular; aktivasyon kuralları yapılandırma dosyasından okunur ve sınırlar (vaka başına ≤6 aktivasyon, ≤2 yeniden analiz, araç başına 1 tekrar; pilot sonrası dondurulur) kodda zorlanır. Her karar, çağrılmayan alternatifler ve gerekçeyle `AgentDecision` olarak kaydedilir; Streamlit "Ajan Karar İzi" ekranı bu kayıtları gösterir (S4).

## Sonuçlar
- (+) Ablation izolasyonu tek konfigürasyon değişikliği; deneysel kontrol yüksek.
- (+) Yeniden üretilebilirlik: aynı girdi + kayıtlı LLM yanıtı → aynı karar (replay).
- (−) Hazır framework'lerin sunduğu görselleştirme ve araçlar elle yazılır.

## Reddedilen alternatifler
LangGraph ve benzeri framework'ler: ek bağımlılık; ablation sırasında framework içi davranışı ayrıştırmak zor. İleride adapter olarak eklenebilir (needs §19.1).
