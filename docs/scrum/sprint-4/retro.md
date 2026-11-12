# Sprint 4 Retrospektif

## İyi giden
- **Kararlar koddan önce yazıldı.** DEC-004 (politika protokolü, göreli drift, B6 kuralları) sonuç görülmeden yazıldı. Politikaların davranışı test edilirken tartışma çıkmadı.
- **Kütüphane API'leri tahmin edilmeden doğrulandı.** Anthropic SDK 2.8 (`fallbacks`, `output_config`, hata sınıfları) ve MCP 2.3 (`FastMCP` → `MCPServer`) kurulu paketten okunarak plana girdi. MCP 2.x'teki ad değişikliği plan yazılmadan önce yakalandı.
- **Plan ile kod aynı tutuldu.** Plan dosyalarındaki kod blokları betikle diske aktarıldı. Plan tam kod içerdiği ve uygulama planı birebir kopyaladığı için sapma, düzeltme yapılınca görünür oldu.
- **Kural tabanlı fallback ilk günden vardı.** Bütün ajan döngüsü ve testleri API anahtarı olmadan çalışıyor. LLM eklendiğinde davranış farkı ölçülebilir olacak (B6 ↔ B5).
- **Güvenlik kuralları testle korunuyor:**
  - izinsiz kenar, rol taklidi ve uydurma eylem kimliği reddediliyor;
  - MCP'de yazma veya terfi aracı yok;
  - Planner'ın şeması katalog `enum`'u ile sınırlı.

## İyileştirilecek
- **Planda depolama semantiği gözden kaçtı.** `result.json` yeniden oynatmada değiştiği için yayın semantiğiyle (`write_bytes_atomic`) yazılamazdı. Yeniden oynatma testi bunu yakaladı. **Ders:** "türev çıktı" ile "yayımlanan artefakt" ayrımı plan aşamasında her dosya için yazılmalı.
- **Mevcut testlerin varsayımları kontrol edilmedi.** Yeni hata kodları, eski bir izlenebilirlik testini (kodlar = needs §17) kırdı. Test gevşetilmedi; kaynaklarıyla genişletildi. **Ders:** Enum veya sözlük genişletmeden önce onu sabitleyen testler aranmalı (`grep`).
- **Fixture yolu ayrıntısı.** `contents.root` paketin `raw/` alt dizini; CLI testi yanlış yolu verdi. Mevcut CLI testine bakılsaydı plan aşamasında yakalanırdı.
- **ADR'den sapma uygulamada kararlaştırıldı.** MCP istemci yolu yerine ortak geçit kullanılması gerekçeli ve testle kanıtlı. Ama bu sapma B2 planına baştan yazılmalıydı; yazıldı, ancak ADR'nin ilk hâlindeki cümle o zamana dek yanıltıcıydı.
- **Kapsam büyüdü.** Sprint 53 SP ile en büyüğüydü. Üç plan dosyasına bölmek (A, B1, B2) işi yönetilebilir tuttu.

## Sprint 5 için aksiyonlar
1. **Token pilotu ve capsule politika doğrulaması aynı Colab oturumunda yapılacak.**
   - Anthropic API anahtarı Colab'da `getpass` ile girilir; depoya ve sohbete girmez.
   - Yanıtlar `ReplayClient` ile kaydedilir (yeniden üretim).
   - Token bütçesi DEC'e yazılır (DEC-003 §6).
2. **Dondurmadan önce yapılacaklar (S5 ilk hafta):**
   - PB-28 (RAG + claim–evidence);
   - PB-49 (imza + yetki tokenı; `MessageBus.verifier` kancası hazır);
   - PB-50 (Judge);
   - PB-51 (CAG);
   - PB-53 (Judge kalibrasyonu).
3. **D-BADE (PB-30):** `run_policy` döngüsüne `policy_id="b5"` olarak eklenecek. Ajan döngüsünün (`run_case`) planı aday kaynağı olacak; seçim deterministik skorlayıcıda yapılacak (needs §11.3).
4. **Colab süre tahmini:** Her Colab işi öncesi süre `pilot_costs.csv` ile hesaplanıp notebook başlığına yazılacak (S3 aksiyonu sürüyor).
5. **Plan şablonu:** Her dosya için "türev / yayın" ayrımı ve dokunulan enum'ları sabitleyen testlerin listesi plana eklenecek.
