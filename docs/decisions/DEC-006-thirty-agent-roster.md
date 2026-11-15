# DEC-006: Departman Başına En Az 6 Ajan (30 Ajanlık Kadro)

- **Tarih:** 15 Kasım 2026
- **Durum:** Kabul edildi
- **Karar veren:** Ürün sahibi. İstek: "her bir katmanda en az 6 ajan". Teyit: "departman başına 6, hepsi gerçek işte".
- **Bağlam:** DEC-002 (Ajanlar bölümü), DEC-005 (koşullu yönlendirme), needs §10, §28

## Karar

Ofisteki 5 departmanın her birinde 6 ajan olacak; toplam 30 ajan. Deney Sunucusu ve İnsan Onay Masası ajan değil istasyondur, sayıya dahil edilmez.

**Kural:** Her ajan yalnız kendisine ait **gerçek bir araç adımı** çalışınca hareket eder. Bunun için mevcut işler alt adımlara bölünür; ör. görsel analiz şu adımlara ayrılır:
1. banka kurulumu;
2. özellik çıkarımı;
3. patch eşleştirme;
4. ısı haritası;
5. bulgunun yazılması.

Gerçek işi henüz olmayan rol ofiste açıkça "Sprint N'te" yazar ve yalnız SENTETİK DEMO'da hareket eder.

"Rol sayısı LLM çağrısı sayısı değildir" (needs §10). Alt roller deterministik araçlardır; ayrı yapay zekâ modelleri değildir.

## Kadro

| Departman | Ajanlar (rol kimliği) | Gerçek işe bağlandığı sprint |
|---|---|---|
| Koordinasyon Merkezi | Koordinatör (`supervisor`), Yönlendirici (`router`), Oturum Yöneticisi (`session_manager`), Kuyruk Sorumlusu (`queue_manager`), Bütçe Sorumlusu (`budget_keeper`), Raporlayıcı (`reporter`) | 2 · 4 · 4 · 4 · 4 · 4 |
| Veri Güvenilirliği | Veri Uzmanı (`data_reliability`), Bütünlük Denetçisi (`integrity_checker`), Kalite Ölçümcüsü (`quality_inspector`), Tekrar Avcısı (`duplicate_detector`), Split Bekçisi (`split_guardian`), Lineage Kayıtçısı (`lineage_keeper`) | 2 · 4 · 4 · 4 · 4 · 4 |
| Görsel Analiz | Görsel Analist (`vision_analyst`), Özellik Çıkarıcı (`feature_extractor`), Banka Sorumlusu (`bank_keeper`), Patch Eşleştirici (`patch_matcher`), Isı Haritası Uzmanı (`heatmap_artist`), Hata Analisti (`failure_analyst`) | 2 · 4 · 4 · 4 · 4 · 3 |
| Araştırma & Deney | Deney Planlayıcı (`experiment_planner`), Kampanya Yöneticisi (`campaign_manager`), Koşul Tasarımcısı (`condition_designer`), Seçici Uzmanı (`policy_selector`), Maliyet Tahmincisi (`cost_estimator`), D-BADE Karar Uzmanı (`dbade_decision`) | 3 · 4 · 4 · 4 · 4 · 5 |
| Kanıt & Doğrulama | Denetçi (`validator`), Şema Kapısı (`schema_gatekeeper`), İzin Kapısı (`permission_gatekeeper`), Kabul Hakemi (`acceptance_judge`), Kanıt Araştırmacısı (`evidence_researcher`), Bakım Danışmanı (`maintenance_advisor`) | 2 · 4 · 4 · 4 · 5 · 5 |

Sprint 4 sonunda 30 ajandan 27'si gerçek işte olacak. D-BADE Karar Uzmanı, Kanıt Araştırmacısı ve Bakım Danışmanı Sprint 5'te gerçek işe bağlanacak.

## Sonuçlar

- Ofis yerleşimi büyür: 35 m × 25 m zemin, her departmanda iki sıra masa. Yürüme yolları masaların arasındaki koridorlardan geçer.
- 30 etiket ekranı doldurmasın diye boştaki ajanın etiketi küçük (yalnız ad) gösterilir. Çalışan veya seçili ajanın etiketi tam görünür.
- Intel grafikte performans ölçülür (Sprint 4 Görev 6). Gerekirse düşük güç / 2D modu kullanılır.
- Eski olaylardaki rol kimlikleri geçerli kalır; mevcut 9 rolün kimliği değişmez.
