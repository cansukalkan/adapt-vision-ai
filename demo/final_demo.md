# Tez Sunumu Demo Senaryosu (yaklaşık 12 dakika)

**Ana mesaj:** "Sistem, yalnız sağlam örneklerden öğrenerek kusuru bulur. 30 ajanlık ekip her adımı kayıt altına alır, her iddiaya kaynak arar, kendini bağımsız bir Hakem'e denetletir. Son kararı insan verir. Sonuçlar, iyi olsun kötü olsun, önceden yazılmış kurallarla ölçüldü."

**Dürüstlük kuralları (sunum boyunca):**
- Ajanlar kural tabanlıdır, LLM yoktur.
- Galeri görüntüleri geliştirme verisidir; modelin gerçek başarısı final test tablosundadır.
- Skor bir arıza olasılığı değildir.

---

## Hazırlık

Demo, asıl veri tabanından ayrı bir **demo veri tabanında** (`adapt_demo`) çalışır. Vaka listesinde yalnız demo vakaları görünür; asıl veri tabanı hiç değişmez.

### Başlatma (tek komut)
Proje klasöründe bir PowerShell aç ve şunu çalıştır:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/demo_start.ps1
```
Betik sırasıyla:
1. Docker Desktop kapalıysa açar.
2. Veri tabanını başlatır.
3. Sunucuyu ve ajan sürecini iki yeni pencerede açar.
4. Hazırlık kontrolünü çalıştırır ve tarayıcıda Proje sekmesini açar.

Kontrolün her satırı ✓ olmalı. **Kapatmak:** açılan iki pencereyi ("ADAPT sunucu (demo)", "ADAPT worker (demo)") kapat.

### Vaka listesini sıfırlamak (prova sonrası, sunumdan önce)
Prova ya da denemelerde açılan vakaları silip dört demo vakasını yeniden üretir:
1. Açık iki pencereyi kapat.
2. Şunu çalıştır:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/demo_start.ps1 -Reset
   ```

Vaka kimlikleri her sıfırlamada değişir. Güncel bağlantılar **`demo/demo_links.md`** dosyasındadır; bu senaryodaki "hazır vaka" bağlantıları yerine o dosyadakileri kullan.

### Sunumdan 10 dakika önce
1. Başlatma komutunu çalıştır → "Hazır."
2. Tarayıcıda sekmeleri bu sırayla aç:
   - http://127.0.0.1:8000/proje/
   - http://127.0.0.1:8000/#urun=zipper&durum=kusurlu
   - `demo_links.md`'deki Hakem vakası
3. Bir terminali proje klasöründe hazır tut (sahne 5 için).
4. Tarayıcı yakınlaştırmasını %110–125 yap; jüri ekranı uzaktan görür.
5. **Kendin bir kez dene:** `demo_links.md`'deki "Ajanlar kaydı" bağlantısını 2× hızda izle. Gerçek ekranda 1× hız ve FPS ölçüldü (düzeltme sonrası 720p'de 30 FPS); 2×'in süresi ölçülmedi.

### Docker Desktop yeniden başladıysa
Sağlık kontrolü "veri tabanına ulaşılamıyor" diyorsa veri tabanı container'ının port yönlendirmesi kaybolmuş olabilir (provada bir kez görüldü). Şu komut onarır; veriler silinmez:
```powershell
docker compose up -d --force-recreate db
```

---

## Sahne 1 · Proje ne yapıyor? (1 dk) · Proje sekmesi

**Göster:** Üstteki "Bu proje ne yapıyor?" kutusu ve 5 adımlık akış.

**Söyle:** "Bir ürün fotoğrafı geliyor. Model yalnız sağlam örneklerden öğrendiği için kusuru 'normalden farklı bölge' olarak buluyor. Her fotoğraf bir vaka oluyor; vakayı 5 departmanda 30 ajan işliyor. Veri seti MVTec AD: CVPR 2019'da yayımlanmış, bu alanda en çok kullanılan veri seti."

## Sahne 2 · Canlı vaka (3 dk) · Muayene + Ajanlar

> **Provada ölçüldü:** Vaka yaklaşık **4 saniyede** biter (24 adım, 98 olay). Bu yüzden Ajanlar sekmesine sonradan geçince her şey "Tamamlandı" görünür. Canlı ekran da ~100 olayı birkaç saniyede alınca devir animasyonlarını atlar. Akışı jüriye göstermenin güvenilir yolu, vaka bittikten sonra **kaydını 2× hızda oynatmak**: yürüyüşlü, yaklaşık 1,3 dakika (tahmin). Gerçek ekranda ölçüldü: 1× hızda aynı kayıt ~2,7 dakika sürüyor; sunum için uzun.

1. **Muayene** sekmesinde (Fermuar + Kusurlu filtresi açık) **"Fermuar · kusurlu: kırık diş"** görüntüsünü seç.
   - Başlık: "Canlı demo"
   - "Vaka oluştur ve analiz et"
2. Birkaç saniye içinde sonuç gelir. Beklenen:
   - **Model kararı: KUSURLU** · veri seti etiketi: kusurlu → doğru karar ✓;
   - skor 0,659, karar eşiğinin 1,32 katı;
   - ısı haritasında kırmızı bölge dişin bozuk yerinde.

   **Söyle:** "Bu 4 saniyede 24 ajan adımı çalıştı. Şimdi kaydını yavaşlatıp izleyelim."
3. **"Ajanlar'da bu vakanın kaydını izle"** düğmesine bas; hız seçiminden **2×**'i seç.
   - **Göster:** Görev departmandan departmana taşınıyor (sarı dosya = görev devri): Kuyruk Sorumlusu → Koordinatör → Veri Güvenilirliği → Görsel Analiz → Kanıt & Doğrulama → Kabul Hakemi → İnsan Onay Masası.
   - **Söyle:** "Her adımı, o adımın istediği yeteneğe sahip tek ajan alıyor; buna görev dağıtım grafı diyoruz. Her ajan mesajını kendi dijital imzasıyla gönderiyor."
   - Kayıt bitince ya da yeterince gösterildiğinde **Muayene**'ye dön.
4. Aşağı kaydır ve sırayla göster:
   - **Ölçülmüş başarı tablosu:** "Bu karar tek başına bir şey kanıtlamaz; bu tablo modelin bu üründe, ayarlamada hiç kullanılmamış görüntülerde ne kadar başarılı olduğunu gösteriyor."
   - **Kanıt ve öneri:** her iddianın dayanağı. "Kaynağı bulunamayan iddia için kaynak uydurulmuyor, 'kanıt yok' yazılıyor."
   - **Hakem: DoD karşılandı (9/9).** "Hakem başka ajanların özetine güvenmiyor: imzaları yeniden doğruluyor, dosya özetlerini yeniden hesaplıyor."
   - **İnsan Onay Masası:** "Onayla"ya bas. "Sistem kendisi 'onaylandı' demiyor; kararı insan veriyor ve kayda geçiyor."

> **Yedek plan:** Vaka 30 saniyede bitmezse ya da worker kapalıysa, hazır vakayı aç: http://127.0.0.1:8000/#vaka=case_b29408386ac3 (fermuar · ayrık diş, KUSURLU, doğru). O vakanın ekranındaki **"Ajanlar'da bu vakanın kaydını izle"** düğmesi, ajan akışını hız seçeneğiyle (1× / 4× / anında) oynatır: http://127.0.0.1:8000/ajanlar/#kayit=case_b29408386ac3

## Sahne 3 · Zor vakalar: sistem emin değilse ne yapar? (2 dk) · Muayene

1. **Karanlık fayans:** http://127.0.0.1:8000/#vaka=case_40662d450555
   - **Göster:** Rota **"Kalite"**. Veri Uzmanı görüntünün çok karanlık olduğunu buldu ve ışık normalizasyonuyla yeniden analiz istedi; iki analiz karşılaştırıldı (28 adım).
   - **Göster (kalite kutusu):** Yalnız "çok karanlık" uyarısı var. Altında "Bulanıklık (ürün başına kalibre): normalize keskinlik … · eşik … → keskin" yazıyor.
   - **Söyle:** "Eski kural bu karanlık görüntüye yanlışlıkla 'bulanık' diyordu; karanlık görüntülerin %93'ünde bu hatayı yapıyordu. Provada bunu görünce kuralı düzelttik: artık keskinliği kontrasta göre ölçüyoruz ve eşiği her ürün için ayrı kalibre ediyoruz. Deneyler eski kuralla dondurulduğu için orada eski kural kaldı, sonuçlar değişmedi (DEC-012)."
2. **Sınıra yakın metal somun:** http://127.0.0.1:8000/#vaka=case_f8542f819860
   - **Göster:** Skor eşiğin 1,14 katı, yani sınıra yakın. Yönlendirici klasik modelden ikinci görüş istedi; klasik model aynı fikirde değil. Üstteki turuncu kutu: **"Yetersiz kanıt: kesin karar üretilmedi."**
   - **Dikkat:** Aynı ekranda "Model kararı: KUSURLU · doğru karar ✓" da görünür. **Söyle:** "Ana model kusurlu diyor ve haklı. Ama sınıra çok yakın ve ikinci görüş aynı fikirde değil. Bu yüzden sistem kendi kararını kesinleştirmiyor; ek fotoğraf veya uzman incelemesi istiyor ve kararı insana bırakıyor."

## Sahne 4 · Doğruluk: model ne kadar başarılı? (2 dk) · Proje sekmesi

**Göster:** Proje sekmesinin en üstündeki ana sonuç kutuları (0,976 AUROC, %93,3 dengeli doğruluk) ve hemen altındaki "Muayene modeli v3: 12 ürünün final testi" kartı: ürün başına dengeli doğruluk grafiği. Vida, hap, ahşap ayrıntısı kartın altındaki "Bütün metrikler" bölümünde.

**Söyle:**
1. "Final test görüntülerine model ve eşikler dondurulduktan sonra **bir kez** baktık; sıra git geçmişinde kayıtlı."
2. "Vidada eski model neredeyse tahmin düzeyindeydi: AUROC 0,59. Yeni model 0,97; dengeli doğruluk %59'dan %92'ye çıktı. Hapta %71'den %91'e."
3. "**Neden 'dengeli doğruluk'?** Bu görüntülerin %75–85'i kusurlu. Her şeye 'kusurlu' diyen bir model bile %80 doğruluk alır; 'Hep kusurlu' sütunu bunu gösteriyor. Dengeli doğruluk sağlam ve kusurlu tarafı eşit sayıyor."
4. "**Ahşapta eski model daha iyi çıktı**, kusursuzdu. Yeni model bir delik görüntüsünü kaçırdı. Bunu saklamadık."
5. Jüri galeriyi sorarsa: "Galerideki 36 görüntünün 36'sında karar doğru, ama bu iyimser bir sayı: eşiğin seçildiği geliştirme verisinden geliyorlar. Gerçek başarı bu final tablosudur. Vidada 'ön yüz bozuk' kusurlarının yalnız %60'ını yakalıyoruz."

## Sahne 5 · Güven: sistem kendini nasıl denetliyor? (2 dk) · Proje + terminal

1. **Proje → "Mimari: 10 bileşen"** kartı. "Bu satırların her biri sunucunun şu an yaptığı gerçek bir denetim: imzalar yeniden doğrulanıyor, sözleşmeler kodla karşılaştırılıyor. LLM bilerek kapsam dışı."
2. **Kurcalama denemesi (terminal):**
   ```powershell
   uv run python scripts/demo_tamper.py case_9ffc4064fb6c
   ```
   Beklenen:
   - **1)** Hakem 9/9;
   - **2)** kayıttaki tek bir ajan mesajı sonradan değiştiriliyor;
   - **3)** Hakem **8/9**: "imza geçersiz: match";
   - **4)** işlem geri alındı, veri tabanı değişmedi.

   **Söyle:** "Biri veri tabanında bir ajanın mesajını sonradan değiştirse, imza tutmaz ve Hakem bunu adıyla yakalar."
   - Provada süre: yaklaşık 2 saniye. İki kez çalıştırılsa ikisinde de önce 9/9 çıkar; değişiklik kalıcı değildir.
3. *(Zaman varsa)* **MCP:** `uv run python scripts/mcp_smoke.py`. Claude Desktop gibi başka bir program sistemi standart protokolle kullanıp vaka açıyor ve sonucunu okuyor. Provada süre: yaklaşık 4 saniye. Her çalıştırma vaka listesine yeni bir "MCP üzerinden açılan vaka" ekler.

## Sahne 6 · Bilimsel dürüstlük: D-BADE (1,5 dk) · Proje sekmesi

**Göster:** "D-BADE sonucu (önceden kaydedilmiş soru)" kutusu.

**Söyle:**
- **Soru:** "Bozulmuş görüntülerde hangi düzeltmenin önce deneneceğini seçen D-BADE, sabit sıradan daha iyi mi?"
- **Cevap hayır:** Fark −0,039 ve anlamlı değil.
- **Neden:** Maliyet terimi, pahalı ama işe yarayan aydınlatma düzeltmesini erteledi. Maliyet terimi çıkarılınca D-BADE sabit sırayla aynı sonucu verdi.
- **Değeri:** "Kuralları sonuçtan önce yazdığımız için bu olumsuz sonuç da güvenilir. Geliştirmede bulduğumuz 35 kazancın 33'ü finalde de aynı yönde çıktı."

## Kapanış (30 sn)

"Özetle:
- Gerçek ve yayımlanmış bir veri setinde ölçüldü.
- Final test her ürün grubu için yalnız bir kez açıldı.
- Yeni modelle vida ve hapta dengeli doğruluk %90'ın üstüne çıktı.
- Her vaka imzalı, kaynaklı ve bağımsız denetimli.
- Son karar insanda.

Sınırlar:
- tek veri seti;
- 30 ajan tek bir süreçte çalışıyor;
- bulanıklık kuralı hafif bulanıklığı her üründe yakalamıyor (%60), ızgarada hiç denetlemiyor;
- sağlam örnek sayısı az, güven aralıkları geniş."

---

## Prova sonuçları (17 Kasım 2026)

| Sahne | Ölçülen | Not |
|---|---|---|
| Hazırlık kontrolü | 1 sn, "Hazır." | `scripts/demo_check.py` |
| 2 · Canlı vaka | 4 sn, KUSURLU (doğru), Hakem 9/9, 24 adım | Akış kayıt oynatmayla gösterilir: 2× (~1,3 dk, tahmin); 1× gerçek ekranda ~2,7 dk |
| Gerçek ekran (görünür Edge) | Oynatma sırasında 30 FPS (720p, kare sınırı düzeltmesi sonrası; ilk ölçüm 22–24); canlı akış WebSocket | `releases/sprint-06/real_screen.json` |
| 3 · Zor vakalar | Ekranlar doğru | Kalite rotası 28 adım; sınıra yakın vaka "yetersiz kanıt" |
| 5 · Kurcalama | 2 sn, 9/9 → 8/9 → geri alındı | Kalıcı değişiklik yok |
| 5 · MCP | 4 sn, vaka açıldı, Hakem 9/9 | Vaka listesine bir vaka ekler |
| Provada düzeltilenler | — | "referansa göre" → "karar sınırına göre"; metal somun başarı kutusundaki tekrar eden not |

## Olası jüri soruları

| Soru | Kısa cevap |
|---|---|
| Ajanlar gerçekten ajan mı, yoksa fonksiyon zinciri mi? | Kural tabanlı ajanlar. Her birinin kimliği (imza anahtarı), yetenek etiketi, izinli eylem listesi ve A2A görev yaşam döngüsü var. Karar yetkisi kodda; LLM bilerek kullanılmadı (DEC-005, DEC-011). |
| Test verisine baktınız mı? | Kapsül, fayans ve fermuar finali v1 ile bir kez (DEC-008). Vida, hap ve ahşap finali v3 ile bir kez (DEC-010). Her seferinde önce paket commit edildi, ikinci çalıştırmayı sistem reddediyor. |
| Eşiği nasıl seçtiniz? | Final açılmadan, geliştirme verisinde (`dev_search`), dengeli doğruluğu en yüksek yapan değer; kural önceden yazıldı. |
| Neden PatchCore 320 değil 256? | 320 ortalamada 0,003 daha iyiydi. Ön kayıttaki kurala göre fark 0,005'ten küçükse daha hızlı model seçiliyor. |
| Neden LLM yok? | Ürün sahibi kararı. Ayrıca LLM son karar verici olsaydı aynı vaka her seferinde aynı sonucu vermeyebilirdi ve dondurulmuş sonuçlar yeniden üretilemezdi. |
| İmza neyi kanıtlıyor, neyi kanıtlamıyor? | Mesaj gönderildikten sonra (veri tabanında ya da yolda) değiştirilirse ya da başka bir rol adına yazılırsa yakalanır. 30 ajan tek bir süreçte çalıştığı için kimlik ayrımı mantıksaldır. |
| Sonuçlar yeniden üretilebilir mi? | Evet. Boş önbellekle yeniden kurulan modeller aynı skorları veriyor; Docker'daki vaka yerelle aynı skoru verdi (0,8286). |

## Yedekler

- **Sunucu açılmazsa:** ekran görüntüleri `releases/sprint-06/screenshots/` klasöründe, sıra numaralı.
- **Docker ile tek komut:** `docker compose --profile demo up -d --build` (ilk derleme birkaç dakika sürer; önceden yapın).
- **Kayıtlar:** `releases/sprint-06/`
  - final_v3_run.log, final_run.log;
  - demo_tamper.log, mcp_smoke.log;
  - architecture_clean_install.log.
