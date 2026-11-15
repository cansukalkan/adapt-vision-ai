# Sprint 4: Gerçek Ajanlarla Çalışan 3D Ofis — Tasarım ve Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal (needs §22 S4, §29.2):** Vakayı Supervisor'a ver → duruma göre doğru uzmanlar gerçek araçları çağırsın → doğru avatar etkinleşsin → kanıt/hata paneli güncellensin → tarayıcı yenilenince olay imlecinden kaldığı yerden bağlansın → insan kararı bekletilip kaydedilsin. Gerçek kayıt oynatma ayrı rozetli. 2D / düşük güç modu ve FPS ölçümü.

**Kararlar:**
- [DEC-005](../../decisions/DEC-005-conditional-routing-and-messages.md): yönlendirme yalnız kural tabanlıdır (ürün sahibinin kararı).
- [DEC-006](../../decisions/DEC-006-thirty-agent-roster.md): her departmanda 6, toplam 30 ajan; hepsi gerçek alt adıma bağlı (ürün sahibinin isteği).

## Tasarım özeti

### 0. 30 ajanlık kadro (PB-50, DEC-006)
- `configs/office/layout.json`: 30 ajan ve 2 istasyon; 35 × 25 m zemin; departman başına iki sıra masa.
- Yerleşim doğrulaması: her departmanda en az 6 ajan.
- Yürüme yolları sıralar arası koridordan geçer.
- Boştaki ajanın etiketi küçük gösterilir.
- Zincirler alt adımlara bölünür; her alt adım kendi rolünün olaylarını üretir:
  - **vaka:** Koordinatör → Yönlendirici → Bütünlük Denetçisi → Split Bekçisi → Kalite Ölçümcüsü → Veri Uzmanı → Banka Sorumlusu → Özellik Çıkarıcı → Patch Eşleştirici → Isı Haritası Uzmanı → Görsel Analist → (Hata Analisti) → Şema Kapısı → İzin Kapısı → Denetçi → Raporlayıcı → İnsan Onay Masası;
  - **kampanya:** Kampanya Yöneticisi, Koşul Tasarımcısı, Lineage Kayıtçısı, Seçici Uzmanı, Maliyet Tahmincisi, Oturum Yöneticisi, Kabul Hakemi, Bütçe Sorumlusu;
  - **iş kuyruğu:** Kuyruk Sorumlusu.

### A. Koşullu yönlendirme (PB-25)
- `agents/router.py`: `rule_router_v2`. Saf fonksiyon: (vaka durumu, adım sonuçları) → (sonraki rol, çağrılmayanlar, gerekçe).
- Dört rota: standart, kalite (yeniden analiz), belirsiz (Hata Analisti + klasik ikinci görüş), çelişki (`insufficient_evidence`).
- Sınırlar: 6 rol aktivasyonu, 2 yeniden analiz, 1 tekrar.
- Kabul: en az 3 farklı gerçek iz (demo görüntüleriyle ve kontrollü karanlık kopyayla).

### B. Mesaj sözleşmesi ve kapılar (PB-26)
- `domain/messages.py`: `AgentMessage` (pydantic).
- Migration 0005: `agent_messages`, `human_reviews`.
- `configs/agents/permissions.json`: rol → izinli eylemler.
- Kapılar:
  - şema kapısı: 1 düzeltme denemesi, sonra fallback;
  - izin kapısı: katalog dışı eylem `PERMISSION_DENIED`.
- Kampanya zinciri de mesaj yazar.

### C. İnsan kararı (PB-30)
- `POST /api/cases/{id}/review` (onayla / reddet / ek kanıt iste, not).
- Muayene ekranında karar düğmeleri ve karar geçmişi.
- Ofiste İnsan Onay Masası "Senin onayını bekliyor" → karar verilince "Tamamladı".

### D. Ofis: kanıt paneli, yeniden bağlanma, 2D / düşük güç (PB-28, PB-29)
- Seçili ajan paneli:
  - son araç sonucu, kaynak (görüntü / ısı haritası küçük resmi), durum, geçen süre, karar gerekçesi;
  - yönlendiricinin "neden bu uzman, neden diğerleri değil" açıklaması.
- Olay işleyici (reducer):
  - tekrar eden veya sırası bozuk olay yok sayılır (seq ile);
  - bağlantı koparsa `Last-Event-ID` ile devam edilir;
  - aradaki boşluk `/api/office/events?after_seq` ile doldurulur.
- Otomatik tarayıcı testi (DevTools protokolü):
  - sayfa açık → API kapatılır → "BAĞLANTI YOK" rozeti görülür;
  - API açılır → kayıp olaylar tamamlanır;
  - yenileme sonrası durum aynıdır.
- 2D görev listesi modu (3D kapalı) ve düşük güç modu (12 FPS).
  - 30 FPS tavanı.
  - Görünmeyen sekmede çizim durur.
  - Sahne hareketsizken yalnız olayda çizilir.
- FPS / CPU ölçümü: worker çalışırken ve boştayken; referans bilgisayar raporu.

### E. Paketleme (PB-49)
- Docker demo profili Sprint 3–4 koduyla yeniden kabul testi.
- İmaj boyutu ölçümü. API imajı torch'suz ayrılırsa küçülme raporlanır.

## Görevler
1. DEC-005, DEC-006 ve plan (ölçümden önce commit).
1b. 30 ajanlık yerleşim, yol planlama, etiketler (+ testler, ekran görüntüsü).
2. Mesaj şeması, izinler, migration 0005, şema/izin kapıları (+ testler).
3. Yönlendirici `rule_router_v2` ve vaka zincirine bağlanması; yeniden analiz ve ikinci görüş araçları (+ testler, 3 gerçek iz).
4. İnsan kararı API'si ve Muayene ekranı (+ testler).
5. Ofis: kanıt paneli, reducer tekrar/sıra testleri, 2D ve düşük güç modları, FPS sayacı.
6. Otomatik yeniden bağlanma tarayıcı testi ve FPS / CPU ölçüm raporu.
7. Docker demo kabulü ve imaj boyutu.
8. Kabul, belgeler, ekran görüntüleri, `sprint-04-demo`.
