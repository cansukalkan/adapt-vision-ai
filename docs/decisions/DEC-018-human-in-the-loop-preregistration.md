# DEC-018: İnsan Döngüde (HITL) — Belirsizliğe Göre Yönlendirme, Geri Besleme Döngüsü, Değerlendirici Çalışması (Ön Kayıt)

- **Tarih:** 13 Aralık 2026
- **Durum:** Kabul edildi. Kurallar ve ölçüler **ölçümden önce** yazıldı ve commit edildi.
- **Karar veren:** Ürün sahibi (Öncelik 7: "Sadece sınıra yakın vakalar (0,85–1,15 bandı) ve modellerin çeliştiği vakalar insana gitsin, net vakalar otomatik geçsin … İnsan 'reddet: bu aslında sağlam' derse görüntü bir aday kuyruğuna girsin; onay sonrası bellek bankasına eklensin ve eşik yeniden kalibre edilsin … Final teste hiç dokunmamasına dikkat et … 50–100 vaka, 2–3 değerlendirici, Cohen's kappa … HITL haritası").
- **İlgili kararlar:** [DEC-005](DEC-005-conditional-routing-and-messages.md) (koşullu yönlendirme, 0,85–1,15 bandı), [DEC-008](DEC-008-final-evaluation-protocol.md) (final protokolü), [DEC-010](DEC-010-inspection-model-v3-preregistration.md) (v3 ve Youden eşiği), [DEC-017](DEC-017-real-iad-multiview-evidence-plan.md) (dönüşüm altında tutarlılık).

## Neden

Şu ana kadar her vaka İnsan Onay Masası'na gidiyordu: insan yalnızca sonda onaylıyordu. Bu karar döngüyü gerçek bir döngü yapar: (1) insan yalnız gerektiği yerde çağrılır, (2) insanın düzeltmesi modele geri döner, (3) insan kararlarının kendi tutarlılığı ölçülür.

## Genel kural: final test açılmaz

Bu kararın hiçbir ölçümü, hiçbir simülasyonu ve hiçbir ürün özelliği `final_test` görüntülerine dokunmaz. Bütün ölçümler `dev_search` ve `dev_confirm` üzerindedir. Bellek bankasına yalnız araştırmaya açık bölümlerden (`train`, `dev_search`, `dev_confirm`) ya da veri setinde olmayan yüklemelerden görüntü eklenebilir; `final_test` görüntüsü zaten SplitGuard tarafından analizden önce reddedilir.

## 1. Belirsizliğe göre yönlendirme

### 1.1 Kural (birincil, R1)

Bir vaka **insana gider**, eğer en az biri doğruysa:

1. **Sınıra yakın:** skor / karar eşiği oranı 0,85–1,15 bandında (uçlar dahil; DEC-005 ile aynı bant).
2. **Modeller çelişiyor:** etkin model (v3, PatchCore) ile klasik model (renk + gradyan histogramı; karar: skor > normal referans üst sınırı) kararın farklı tarafında.
3. **Yetersiz kanıt:** Denetçinin hükmü "yetersiz kanıt" (ör. ışık normalizasyonlu yeniden analiz tarafı değiştirdi) ya da görüntü bulanık.
4. **Tamamlanma kriterleri (DoD) karşılanmadı:** vaka zaten "ek kanıt gerekli" durumuna gider.

Bunların hiçbiri yoksa vaka **otomatik karar** alır ("Otomatik geçti": v3'ün kararı, yani sağlam ya da kusurlu). Otomatik karar alan vaka da kayıtlıdır; insan isterse onu açıp kararı düzeltebilir.

Ürün içinde klasik model şimdiye kadar yalnız sınıra yakın vakalarda çağrılıyordu. R1'in 2. maddesi için klasik model bütün vakalarda (ucuz, el yapımı öznitelik) "Yönlendirme" adımında çağrılır.

### 1.2 Ölçüm (geliştirme verisi, ayar yok)

- Veri: 15 ürünün `dev_search` (695 görüntü) ve `dev_confirm` (342 görüntü) bölümleri. **Birincil sonuç `dev_confirm`'dir**; `dev_search` eşiğin seçildiği veridir ve iyimserdir, ikincil olarak raporlanır.
- v3 skorları ve eşikleri: etkin kayıttaki (v3.2) değerler. Klasik model: ürünün kendi `train` bankası.
- Ölçüler (ürün başına ve havuzlanmış):
  - **İnsan iş yükü azalması** = otomatik karar alan vaka oranı (önceki durumda %0 otomatik, her vaka insana gidiyordu).
  - **Otomatik kararların doğruluğu** (ve dengeli doğruluğu).
  - **Yakalanan hata oranı** = v3'ün yanlış olduğu vakalardan insana yönlendirilenlerin oranı.
  - **Sistem doğruluğu:** iki senaryo, ikisi de raporlanır: (a) insan, yönlendirilen vakalarda v3'ün kararını aynen onaylar (alt sınır: v3 tek başına); (b) insan, yönlendirilen vakalarda doğru karar verir (üst sınır). Gerçek insan doğruluğu §3'teki çalışmayla ölçülür.
- Karşılaştırma satırları (keşifsel, seçim yapılmaz): R0 = yalnız bant; R2 = bant + dönüşüm altında tutarsızlık (DEC-017, `reports/tta`). Ürünün kuralı R1'dir ve bu ölçüme bakılarak değiştirilmez.

## 2. Geri besleme döngüsü (aktif öğrenme)

### 2.1 Ürün akışı

1. İnsan, modelin **kusurlu** dediği bir vakayı **"Reddet: bu aslında sağlam"** diye kapatırsa görüntü **aday kuyruğuna** girer (`bank_candidates`, durum "bekliyor").
2. Aday kuyruğu ayrı bir insan kararıdır: insan adayı **onaylar** ya da **geri çevirir**. Tek bir yanlış tıklama modeli değiştirmez.
3. Onaylanan aday için bir "banka güncelleme" işi kuyruğa girer. İş:
   - görüntünün `final_test` olmadığını yeniden doğrular (SplitGuard);
   - görüntüyü o ürünün bellek bankasına ekler (yalnız bankaya; referans görüntüleri değişmez);
   - eşiği yeniden kalibre eder: `dev_search` Youden eşiği, **bankaya eklenen görüntüler hariç**;
   - yeni bir kayıt sürümü açar (ör. `v3.2-gb1`), eski sürümü silmez;
   - **güvenlik kapısı:** `dev_confirm` dengeli doğruluğu (eklenen görüntüler hariç) önceki sürümden düşük değilse yeni sürüm etkin olur; düşükse kayıtlı kalır ama etkinleştirilmez ve neden yazılır. Geri alma (`rollback`) her zaman mümkündür.

### 2.2 Simülasyon (tezdeki ölçüm)

Gerçek kullanıcı düzeltmesi az olacağı için döngünün etkisi geliştirme verisinde simüle edilir:

- Her üründe `dev_search` sağlam görüntüleri sabit bir tohumla (20261213) ikiye bölünür: **akış yarısı** ve **kalibrasyon yarısı**. Kusurlu `dev_search` görüntülerinin hepsi kalibrasyondadır.
- **Aday:** akış yarısındaki sağlam görüntülerden v3'ün insana yönlendireceği, yani oranı **0,85 veya üstü** olanlar (insanın gördüğü ve "sağlam" diye onayladığı vakalar: "reddet: aslında sağlam" ve sınıra yakın onaylanan sağlamlar). İnsanın doğru karar verdiği varsayılır; bu varsayım açıkça yazılır.
- Karşılaştırılan üç durum, hepsi `dev_confirm`'de (hiçbir `dev_confirm` görüntüsü bankaya eklenmez):
  - **A. v3 (kayıtlı):** bugünkü banka ve eşik.
  - **B. Aynı kalibrasyon, ek yok:** bugünkü banka, eşik kalibrasyon yarısında yeniden seçilir. (Kalibrasyon kümesinin küçülmesinin etkisini bankadan ayırmak için.)
  - **C. Geri beslemeli:** banka + adaylar, eşik kalibrasyon yarısında yeniden seçilir.
- Ölçüler: ürün başına ve ortalama AUROC, dengeli doğruluk, özgüllük (sağlam doğru), yanlış alarm sayısı. **Birincil karşılaştırma C – B** (bankaya eklemenin kendi etkisi).
- Aday çıkmayan ürünlerde C = B'dir ve öyle raporlanır.
- Bu simülasyon hiçbir ürün ayarını seçmez ve etkin modeli değiştirmez.

## 3. Daha büyük insan çalışması (değerlendiriciler arası uyum)

- **Set:** 60 vaka = 15 ürün × (2 sağlam + 2 kusurlu), `dev_confirm`'den sabit tohumla (20261213) rastgele. Ürün ve etiket gizli tutulmaz (ürün adı görünür), doğru cevap gizlidir.
- **Değerlendiriciler:** 2–3 kişi (D1, D2, D3; isim yazılmaz). Kararları ürün sahibi toplar; **sonuç uydurulmaz**, dosya gelmeden rapor "bekleniyor" der.
- **İki aşama (her vakada):** (1) yalnız görüntü → "sağlam / kusurlu"; (2) modelin önerisi, skoru ve ısı haritası gösterilir → son karar (değiştirebilir). Böylece hem insanın tek başına hem de yapay zekâ destekli kararı ölçülür.
- **Ölçüler:** her değerlendiricinin doğruluğu (gerçek etikete göre), modelle uyumu, aşama 2'de fikir değiştirme oranı (doğruya / yanlışa); değerlendirici çiftleri için **Cohen's kappa** (iki aşama ayrı); 3 değerlendirici varsa ek olarak **Fleiss kappa**. Kappa yorumu Landis–Koch ölçeğiyle.
- Önceki 18 vakalık çalışma (`docs/results/human_review.md`) olduğu gibi kalır; bu çalışma onu büyütür.

## 4. HITL haritası

Sistemde insanın karar verdiği her nokta tek bir şemada gösterilir (`docs/results/hitl_map.md`): çalışma oturumunu başlatma, vaka sonucunda onay / ret / ek kanıt (yalnız insana yönlendirilen vakalar), otomatik geçen vakayı isteğe bağlı düzeltme, aday kuyruğu onayı, model sürümü terfi / geri alma, ön kayıt ve dondurma, final açılışı. Otomatik olan kapılar (şema kapısı, İzin Kapısı, bütçe, DoD hakemi, SplitGuard) aynı şemada "insan değil" diye ayrı renkte gösterilir.

## Raporlama

- Sonuç iyi ya da kötü çıksa da olduğu gibi yazılır: `docs/results/hitl_routing.md`, `docs/results/feedback_loop.md`, `docs/results/rater_study.md`.
- Bu kararla hiçbir model terfi etmez; v3.2 etkin kalır.
