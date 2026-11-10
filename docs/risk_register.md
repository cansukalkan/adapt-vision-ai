# Risk Kaydı

**Son gözden geçirme:** 2026-11-10 (Sprint 1 planning) · **Sahip:** tek geliştirici (PO); alan uzmanlığı gerektiren riskler için danışman

Ölçek: Olasılık / Etki = Düşük · Orta · Yüksek · Çok yüksek. Durum: `açık` · `izleniyor` · `azaltıldı` · `gerçekleşti` · `kapandı`.

| ID | Risk | O / E | Tetikleyici (erken uyarı) | Önleme ve fallback | Sprint | Durum |
|---|---|---|---|---|---|---|
| R01 | Üç kusur türü için veri yetersizliği | Y / Y | Tarama raporunda corrosion adayı yok | Kapsam matrisi; anomali görevini koru, semantik iddiayı daralt | S1 | **gerçekleşti (korozyon)** — çatlak/deformasyon mevcut; korozyon iddiasından çekinilir (DEC-001) |
| R02 | Kapsamın platform projesine dönüşmesi | Y / Y | Sprint hedefi dışı iş > %20 SP | Modüler monolit, haftalık çıkış kapıları, YAGNI | Tümü | izleniyor |
| R03 | Final/geliştirme sızıntısı | O / Çok Y | Leakage testi kırmızı | Grup split, `SplitGuard`, hash kilidi, import sınırı testi | S1–S6 | azaltıldı (S1 kapısı kuruldu) |
| R04 | Validation'a adaptif aşırı uyum | Y / Y | dev_search sorgu sayısı plandan fazla | Sınırlı sorgu, tek seferlik dev_confirm, dondurulmuş final | S5 | açık |
| R05 | GPU/VRAM ve süre sınırı | Y / Y | Pilot fit süresi × matris > bütçe | Küçük kategori kümesi, cache adaleti, katalog sınırı | S3 | açık |
| R06 | Ajan kazancının ek maliyetten gelmesi | Y / Y | B5 maliyeti B2'den belirgin yüksek | Aynı kaynak tavanı, toplam overhead, kalite–maliyet eğrisi | S5 | açık |
| R07 | Klasik referansların zayıf kurulması | O / Y | B2 katalogun yalnız model kısmını kullanıyor | Aynı karma katalogda TPE/random/kural | S4 | açık |
| R08 | LLM geçersiz eylem veya kaynak üretmesi | Y / Y | Şema hatası oranı | Şema, whitelist, pasaj kontrolü, çekimserlik | S4 | açık |
| R09 | Veri/model nedeninin ayırt edilememesi | Y / O | Aynı hata iki aileye eşit atanıyor | Karşılaştırmalı hipotez, tek değişkenli deney | S5 | açık |
| R10 | Risk skorunun yanlış yorumlanması | O / Y | UI'da skor/olasılık karışması | Alanları ayrı adlandır; risk modülü veri kapısı | S4/S6 | açık |
| R11 | Sentetik deneyden saha genellemesi | Y / Y | Metinde saha iddiası | Gerçek/sentetik rapor ayrımı | S6 | açık |
| R12 | Yeniden üretilemeyen API/LLM çıktısı | Y / O | Replay ile farklı karar | Prompt/yanıt logu, model kimliği, replay | S4 | açık |
| R13 | Lisans veya veri paylaşım sorunu | O / Y | Lisans dosyası belirsiz | Veri kartı; veri yerine manifest/kod paylaşımı | S1 | azaltıldı — MVTec lisansı CC BY-NC-SA 4.0 teyit edildi; veri depoya girmez |
| R14 | Anlamlı üstünlük bulunmaması | O / O | Pilot farklar marj içinde | Negatif sonuç kabulü; koşul analizi | S6 | açık |
| R15 | Sensör-zaman eşleme hatası | O / Y | — (modül kapalı) | Füzyon kapısı, available_at kontrolü | — | kapandı (kapsam dışı) |
| R16 | OneDrive senkronizasyonunun hash bütünlüğünü bozması | O / Y | Veri kökü OneDrive altında | ADR-004: `Settings` reddeder; venv dışarıda | S1 | azaltıldı |
| R17 | Colab GPU tipinin oturumlar arası değişmesi | Y / O | env.json'da farklı GPU adı | Aynı karşılaştırmayı aynı GPU tipinde koş veya maliyeti normalize et (ADR-003) | S3 | açık |
| R18 | Anomalib/torch sürüm uyumsuzluğu | O / O | Colab kurulum hatası | Sürümü S2'de sabitle; adapter arayüzü sayesinde değiştirilebilir | S2 | açık |
