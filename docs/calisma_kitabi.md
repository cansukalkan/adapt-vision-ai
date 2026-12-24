# ADAPT-Vision AI — Çalışma Kitabı

*Projeyi baştan sona, her konuyu açıklayarak öğrenmek için. Hazırlanma: 15 Aralık 2026.*

Bu kitabın amacı: jüri hangi noktadan sorarsa sorsun ne yaptığını, **neden** öyle yaptığını ve **hangi sayıyla** kanıtladığını anlatabilmen.

Her bölüm aynı sırayı izler:
1. **Konu anlatımı:** kavramlar sade dille ve örnekle.
2. **Oku:** projede açıp bakacağın dosyalar.
3. **Kendini sına:** kitabı kapatıp sesli cevaplayacağın sorular.

**Önerilen tempo:** günde bir bölüm; Bölüm 4 ve 6 için ikişer gün. Toplam yaklaşık 10 gün. Sonda sekiz ek var: sayı kartı, sözlük, jüri soruları, 10 günlük plan, yeni eklenenler, web sitesini anlatma rehberi (Ek F), bütün soruların cevap anahtarı (Ek G) ve PatchCore ile literatür karşılaştırması (Ek H).

---

# Bölüm 1 — Büyük resim

## 1.1 Proje hangi problemi çözüyor?

Fabrikada üretilen her ürünün (şişe, vida, kumaş, kablo…) fotoğrafı çekilir ve kusurlu olup olmadığına bakılır. Buna **endüstriyel görsel muayene** denir.

Bu işin iki zorluğu var:
- **Kusurlu örnek azdır.** Fabrika çoğunlukla sağlam ürün üretir; her kusur türünden yüzlerce örnek toplamak çoğu zaman imkânsızdır. Bu yüzden model, kusuru öğrenmek yerine **"normal neye benzer"** bilgisini öğrenir ve normalden sapanı işaretler. Buna **anomali tespiti** denir.
- **Model yanıldığında suçlu her zaman model değildir.** Görüntü bulanık, karanlık ya da bozuk olabilir, ya da eğitimde zaten görülmüş bir görüntü sızmış olabilir. Yani **veri** de suçlu olabilir.

Tezin başlığı bu ikinci noktayı vurgular: *Veri Farkındalıklı Çok Ajanlı Yapay Zekâ ile Endüstriyel Görsel Anomali Tespitinde Adaptif Deney Planlama ve Güvenilir Veri Yönetimi.*

## 1.2 Tek cümlelik özet

> Eğitim gerektirmeyen, CPU'da çalışan bir muayene modeli (PatchCore) ve onun etrafında her kararı denetleyen, kayda geçiren ve gerektiğinde insana soran 28 deterministik ajandan oluşan bir sistem.

## 1.3 Tezin iddiası: doğruluk değil, güvenilirlik

Bunu çok iyi anlaman gerekiyor, çünkü jüri mutlaka soracak.
- Sistemin final ortalaması **AUROC 0,979** (%97,9).
- Literatürde en iyi yöntemler MVTec AD'de **%99'un üstünde**: PatchCore 99,1, SimpleNet 99,6.

Yani **doğrulukta en iyi değiliz** ve bunu iddia etmiyoruz. İddiamız üç şey:
1. **Güvenilirlik:** Hatalı girdi sessizce karara dönüşmüyor; sistem emin değilse insana soruyor; garanti veremiyorsa bunu söylüyor.
2. **Tekrarlanabilirlik:** Aynı girdi her zaman aynı sonucu veriyor (3/3 yeniden üretimde fark 0); her karar imzalı ve kayıtlı.
3. **Düşük maliyet:** GPU yok, model eğitimi yok, sıradan bir dizüstü bilgisayarda çalışıyor.

## 1.4 Bir görüntünün sistemdeki yolculuğu

Bu yolculuğu ezbere anlatabilmelisin; sunumun omurgası budur.

1. **Vaka açılır.** Kullanıcı Muayene sayfasında bir görüntü seçer.
2. **Koordinatör işi alır** ve vakayı kabul eder.
3. **Giriş kontrolleri:**
   - **Bütünlük Denetçisi:** Dosya var mı, açılıyor mu, parmak izi (SHA-256) kayıtla aynı mı, boyutu doğru mu? Bozuksa vaka **durdurulur**.
   - **Split Bekçisi:** Görüntü final testten mi geliyor? Öyleyse vaka **durdurulur**, çünkü final test kilitli.
   - **Kalite Ölçümcüsü:** Bulanık, çok karanlık, çok parlak ya da düşük kontrastlı mı?
   - **Tekrar Avcısı:** Bir eğitim görüntüsünün kopyası mı (sızıntı)?
4. **Muayene:**
   - **Banka Sorumlusu** normal örnek bankasını hazırlar.
   - **Özellik Çıkarıcı** görüntüyü parçalara ayırıp özellikleri çıkarır.
   - **Patch Eşleştirici** her parçayı bankayla karşılaştırıp skoru hesaplar.
   - **Isı Haritası Uzmanı** kusurun nerede olduğunu gösteren haritayı üretir.
   - **Görsel Analist** skoru eşikle karşılaştırır.
5. **Kapılar:**
   - **Şema Kapısı:** Her ajan mesajı doğru biçimde mi?
   - **İzin Kapısı:** Önerilen eylemler izinli mi?
6. **Denetim:**
   - **Denetçi** kararın sınırlarını yazar ("açık karar" ya da "yetersiz kanıt").
   - **Kanıt Araştırmacısı** iddialara kaynak pasajı bulur.
   - Denetçi her iddianın dayanağını kontrol eder.
7. **Yönlendirme (R1d):** Vaka net mi? Netse **otomatik karar** alır, değilse **İnsan Onay Masası**'na gider. **Görüntü Bekçisi** de burada çalışır. Otomatik kararların %10'u **rastgele denetime** seçilir.
8. **Rapor ve Hakem:** Raporlayıcı vaka özetini yazar. **Hakem** 9 maddelik "bitti mi" kontrolünü yapar. Koordinatör vakayı kapatır.

## 1.5 Araştırma soruları

- **RQ1 (ana soru):** Eşit bütçede, veri ve model müdahaleleri arasında kanıta göre seçim yapan D-BADE, sabit plana göre daha iyi kalite–maliyet dengesi sağlar mı? (Bölüm 5.)
- **RQ2:** Dinamik uzman çağırma, bütün ajanları her zaman çalıştırmaya göre maliyeti azaltır mı?
- **RQ3:** Kalite sinyali seçimi iyileştirir mi?
- **RQ4:** Doğrulayıcı açık/kapalı fark eder mi?
- **RQ5:** Sistemin güvenilirlik ve kullanılabilirlik gereksinimleri.

RQ2 ve RQ4 için gerekli karşılaştırmalar (B2–B4) çalıştırılmadı; bunu olumsuz sonuç olarak yazıyoruz (Bölüm 7).

### Oku
- [README.md](../README.md): her önceliğin bir satırlık özeti.
- [thesis_outline.md](thesis_outline.md) §1: tezin bölüm iskeleti.
- [needs.md](../needs.md) §1–§3: başlangıç isteği ve araştırma soruları.

### Kendini sına
1. Projeyi 30 saniyede anlat.
2. Neden "en doğru model" iddiası kurmuyoruz? Üç iddiamız ne?
3. Bir görüntünün yolculuğunu 8 adımda anlat.
4. Bir vaka hangi durumlarda durdurulur, hangi durumlarda insana gider? İkisinin farkı ne?

---

# Bölüm 2 — Veri ve dürüstlük düzeni

## 2.1 MVTec AD veri seti

- **İçerik:** Endüstriyel anomali tespitinin en yaygın kıyas veri seti. 15 ürün: şişe, kablo, kapsül, halı, ızgara, fındık, deri, metal somun, hap, vida, fayans, diş fırçası, transistör, ahşap, fermuar.
- **Yapı:** Eğitim kısmında yalnız sağlam görüntüler var; test kısmında sağlam ve kusurlu görüntüler, kusurlular için de piksel maskeleri.
- **Lisans:** CC BY-NC-SA 4.0, yani yalnız ticari olmayan kullanım. Türettiğimiz görüntüleri bu yüzden depoya koymuyoruz.
- **Sınırı:** Her örnek **tek bir fotoğraf**; aynı nesnenin başka açıdan çekimi yok. Bu, "ek kanıt" çalışmasında önemli bir sınır oldu (Bölüm 3.6).

## 2.2 Kilitli bölünme: `split_v1`

Toplam 5.354 görüntü dört bölüme ayrıldı ve bölünme **kilitlendi** (bir daha değişmez):

| Bölüm | Sayı | Ne için? |
|---|---:|---|
| `train` | 3.629 | Yalnız sağlam görüntüler. Modelin "normal" bilgisi buradan gelir. |
| `dev_search` | 695 | Eşik, ayar ve kural seçmek için. Burada istediğimiz kadar deneyebiliriz. |
| `dev_confirm` | 342 | `dev_search`te seçilen şeyi **bir kez** doğrulamak için. |
| `final_test` | 688 | Tezin asıl sonucu. Donmuş paket başına **yalnız bir kez** açılır. |

**Neden dört bölüm?** Bir şeyi seçtiğin veriyle ölçersen sonuç iyimser çıkar, çünkü seçim o verinin tesadüflerine uyar (**aşırı uyum**). Bu yüzden seçim (`dev_search`), seçimi doğrulama (`dev_confirm`) ve asıl sonuç (`final_test`) ayrı verilerde yapılır.

**Sızıntı önlemi:** Aynı görüntünün kopyaları farklı bölümlere düşerse model sınavın sorusunu önceden görmüş olur. Bunu önlemek için görüntüler SHA-256 parmak iziyle gruplandı ve **aynı gruptakiler aynı bölüme** kondu.

## 2.3 Final test neden bu kadar korunuyor?

- **Fiziksel ayrım:** Final görüntüleri proje klasörünün **dışında** ayrı bir alanda duruyor.
- **Ajan erişimi yok:** Split Bekçisi (`split_guard.py`) bir görüntünün final testten geldiğini görürse vakayı durdurur. Final yalnız `adapt final run` komutuyla, insan tarafından açılır.
- **Tek açılış:** Her donmuş paket için final bir kez çalıştırılır; ikinci çalıştırma sistem tarafından **reddedilir** ve bu ret kayıtlıdır.

**Neden?** Finale bakıp bir şeyi değiştirip tekrar ölçersen, final artık "hiç görülmemiş veri" olmaz ve sonuç güvenilmez hale gelir.

**Önemli ayrıntı (DEC-014):** Kapsül, fayans ve fermuarın final görüntüleri daha önce v1 modeliyle bir kez görülmüştü. v3 için yapılan ölçüm bu yüzden **"ikinci değerlendirme"** olarak işaretli; ayar yapılmadı. Bunu sorulursa açıkça söyle.

## 2.4 Ön kayıt: tezin yöntem omurgası

**Ön kayıt**, bir deneyin kuralını (ne ölçülecek, neye göre karar verilecek, hangi eşikte "başarılı" sayılacak) sonuçlar görülmeden **önce** yazıp git'e commit etmektir. Commit zamanı, kuralın sonuçtan önce yazıldığını kanıtlar.

Bu projede 22 karar belgesi var (`docs/decisions/DEC-001` … `DEC-022`). Kural tutmadığında sonuç **değiştirilmez**; olumsuz sonuç olduğu gibi raporlanır. Örnekler:
- D-BADE v1 finalde kaybetti → raporlandı (DEC-008).
- Doğruluk araması terfi kuralını geçemedi → v3 kaldı (DEC-016).
- Görüntü Bekçisi kuralı küçük bir farkla geçemedi → "alınmadı" yazıldı. Ürüne alma ayrı bir kararla verildi (DEC-022).

**Jüriye cümle:** "Ön kayıt, sonuca göre kural değiştirmemi engelleyen bir kilit. Tezdeki olumsuz sonuçların çokluğu bu kilidin çalıştığının kanıtı."

### Oku
- [data_card.md](data_card.md): veri kartı.
- [DEC-003](decisions/DEC-003-category-and-split-lock.md) (bölünme kilidi), [DEC-008](decisions/DEC-008-final-evaluation-protocol.md) (final protokolü), [DEC-014](decisions/DEC-014-final-v5-capsule-tile-zipper-v3-preregistration.md) (ikinci değerlendirme).
- [thesis_outline.md](thesis_outline.md) §4: ön kayıt zinciri tablosu.
- Kod: `src/adapt_vision/data/split_guard.py`.

### Kendini sına
1. Dört bölümün adını, sayısını ve amacını söyle.
2. `dev_search` ile `dev_confirm` neden ayrı? Tek bir geliştirme kümesi olsa ne olurdu?
3. Sızıntı nedir, nasıl önlendi?
4. Ön kaydı bir arkadaşına örnekle anlat.
5. Kapsül, fayans ve fermuar neden "ikinci değerlendirme"?

---

# Bölüm 3 — Muayene modeli

## 3.1 PatchCore nasıl çalışır?

1. **Özellik çıkarma.** ImageNet'te (milyonlarca genel fotoğraf) önceden eğitilmiş bir sinir ağı (**WideResNet-50-2**) kullanılır. Ağ görüntüyü küçük **parçalara (patch)** bölünmüş gibi işler ve her parçayı 512 sayılık bir diziyle (**özellik vektörü**) temsil eder. 256 piksellik bir görüntüden 1.024 parça çıkar. **Ağı yeniden eğitmiyoruz**; hazır bilgisini kullanıyoruz.
2. **Bellek bankası.** Sağlam `train` görüntülerinin bütün parça özellikleri bir bankada toplanır. Bu, "bu ürünün normal parçaları böyle görünür" bilgisidir.
3. **Coreset (küçültme).** Banka çok büyük olduğu için temsil gücünü koruyarak küçültülür: %10 oranında, en fazla 20.000 parça. Birbirine çok benzeyen parçaların hepsini tutmak gereksizdir; bankayı en iyi kapsayan parçalar seçilir (açgözlü coreset).
4. **Skor.** Yeni görüntünün her parçası için bankadaki **en yakın** normal parça bulunur ve aradaki uzaklık ölçülür. Normal bir parça bankada çok yakın bir eş bulur; kusurlu bir parça (çizik, kırık) bulamaz. Görüntünün **anomali skoru**, en uzak parçanın uzaklığıdır.
5. **Isı haritası.** Parçaların uzaklıkları görüntünün üzerine boyanır: kırmızı = normalden en farklı bölge.
6. **Eşik.** Skor, ürüne özel bir **eşikle** karşılaştırılır: eşiğin üstü "kusurlu", altı "sağlam".

**Neden "eğitimsiz"?** Sinir ağının ağırlıkları hiç değişmiyor. "Öğrenme" yalnız normal parçaları bankaya koymaktan ibaret. Bu yüzden GPU gerekmiyor ve sonuç tekrarlanabilir.

## 3.2 Eşik nasıl seçildi?

Eşik her ürün için `dev_search`te **Youden kuralıyla** seçildi: duyarlılık + özgüllük − 1 değerini en büyük yapan eşik. Yani kusurluyu yakalama ile sağlamı doğru bırakma arasında en iyi dengeyi veren nokta.

**Sorun:** Bazı ürünlerde `dev_search`te çok az sağlam görüntü var (diş fırçasında 5). Az veriyle seçilen eşik kararsızdır. Diş fırçasının zayıflığının ana nedeni bu.

## 3.3 v1'den v3'e

| Sürüm | Yöntem | dev_search ort. AUROC | Hız (CPU) |
|---|---|---:|---:|
| v1 | MobileNetV3 + patch-NN | 0,860 | 55 ms |
| PatchCore 224 | aday | 0,967 | 194 ms |
| **PatchCore 256 (v3)** | **seçilen** | **0,982** | **250 ms** |
| PatchCore 320 | aday | 0,985 | 336 ms |

**Seçim kuralı (önceden yazıldı, DEC-010):** "En yüksek ortalamaya 0,005'ten yakın olan adaylar içinde en hızlısı." 320 piksel 0,003 daha iyi ama %34 daha yavaş; fark gürültü sınırında olduğu için 256 seçildi.

## 3.4 Sonuçlar ve metrikleri doğru okumak

**Final sonuçları (v3, 15 ürün):**
- Ortalama **AUROC 0,979**; ilk kez açılan 12 üründe 0,976.
- Dengeli doğruluk %94,0.
- Şişe, fındık, deri gibi ürünlerde AUROC 1,000; vida 0,973, hap 0,949.
- En zayıf ürün diş fırçası: 0,817.
- Karışıklık matrisi (15 ürün toplamı): TP 476 · FP 8 · TN 178 · FN 26. Kesinlik %98,3, duyarlılık %94,8, özgüllük %95,7.

**Metrikleri ayırt et:**
- **AUROC:** Modelin skorları kusurluları sağlamlardan ne kadar iyi **sıralıyor**? Eşikten bağımsızdır. 1,0 kusursuz sıralama, 0,5 yazı tura.
- **Doğruluk:** Seçilen eşikte kaç karar doğru? Eşiğe bağlıdır.
- **Dengeli doğruluk:** (duyarlılık + özgüllük) / 2. Kusurlu ve sağlam sayıları dengesizken doğruluktan daha adildir.

**Bu ayrım neden önemli?** AUROC 1,000 iken doğruluk %93 olabilir. Model skorları kusursuz sıralıyordur ama eşik az veriyle seçildiği için birkaç görüntü yanlış tarafa düşer. Jüri "AUROC 1 ise neden hata var?" diye sorarsa cevabın bu.

## 3.5 Doğruluğu artırma denemesi (DEC-016)

- **Ne denendi:** 21 aday. Girdi boyutu (256/320/448), coreset oranı (%1/%10), komşu sayısı (k = 1/3/9) ve üç omurgalı bir ensemble.
- **dev_search:** En iyi aday 0,9917, v3 0,9885.
- **dev_confirm:** Seçilen aday (320 / %1 / k=1) AUROC'u 0,9880'den 0,9896'ya çıkardı, ama dengeli doğruluğu 0,955'ten 0,932'ye düşürdü ve ızgara ürününde AUROC'u 0,05 düşürdü.
- **Sonuç:** Terfi kuralı sağlanmadı; v3 kaldı ve final açılmadı.
- **Ders:** Fark, ürün başına 2–12 sağlam görüntülük doğrulama kümesinin gürültüsünden küçük. Az veride küçük farklar güvenilir değil.

## 3.6 Sağlamlık ve "ek kanıt"

**Bozulma eğrisi:** Dondurulmuş v3, `dev_confirm` görüntülerine yapay bozulmalar eklenerek ölçüldü:

| Bozulma | Temiz | En ağır şiddet |
|---|---:|---:|
| Aydınlatma | 0,988 | 0,652 |
| JPEG sıkıştırma | 0,988 | 0,836 |
| Bulanıklık | 0,988 | 0,890 |
| Kontrast | 0,988 | 0,916 |
| Gauss gürültüsü | 0,988 | 0,927 |

En büyük zayıflık **aydınlatma**. Ağır aydınlatma bozulmasında model her görüntüye "kusurlu" der (özgüllük 0). Bu bulgu, Kalite Ölçümcüsü'nün ve sonradan Görüntü Bekçisi'nin neden gerekli olduğunu gösterir.

**"Ek kanıt" (Öncelik 6):** MVTec'te aynı nesnenin ikinci fotoğrafı olmadığı için, görüntünün döndürülmüş, aynalanmış ve yakınlaştırılmış 5–8 kopyası üretilip modelin kararının **tutarlı** olup olmadığına bakıldı.
- Modelin yanıldığı görüntülerin %50'sinde kopyalar tutarsızdı; doğru bildiklerinin %19'unda.
- Kopyaların ortalaması AUROC'u düşürdüğü için karar için kullanılmadı.
- Gerçek çok açılı kanıt (Real-IAD veri seti) gelecek çalışmaya bırakıldı (DEC-017).

### Oku
- [model_card.md](model_card.md).
- [model_v3_dev.md](results/model_v3_dev.md), [final_v3_all.md](results/final_v3_all.md), [metrics_extended.md](results/metrics_extended.md).
- [accuracy_search.md](results/accuracy_search.md), [robustness.md](results/robustness.md), [tta_consistency.md](results/tta_consistency.md).
- Kod: `src/adapt_vision/vision/patchcore.py`, özellikle `greedy_coreset`, `PatchCoreModel.score` ve `fit`.

### Kendini sına
1. PatchCore'u bir arkadaşına 1 dakikada anlat. Neyi öğreniyor, neyi öğrenmiyor?
2. Coreset nedir, neden gerekli?
3. Youden eşiği nedir? Diş fırçasında neden sorun çıkardı?
4. AUROC 1,000 olan bir üründe doğruluk neden %100 olmayabilir?
5. Neden 320 değil de 256? Neden ensemble kullanmadık?
6. Model en çok hangi bozulmaya karşı zayıf ve bunu sistem nasıl telafi ediyor?

---

# Bölüm 4 — Ajanlar ve sistem mimarisi

## 4.1 Bu projede "ajan" ne demek?

Bu projede ajan, **belirli bir yeteneği olan, her adımı kayda geçen deterministik bir yazılım rolüdür**. Bir LLM (ChatGPT benzeri dil modeli) değildir.

**Neden LLM yok?** (DEC-005, DEC-011)
- LLM aynı girdiye farklı zamanlarda farklı cevap verebilir. Muayene kararı ise **tekrarlanabilir** olmalı.
- LLM'in neden öyle karar verdiğini denetlemek zordur. Bizim ajanlarımızın her kararı bir kurala ve ölçüme dayanır.
- LLM yalnız bir yerde var: **açıklama ajanı**. O da isteğe bağlı, varsayılan olarak kapalı ve kararı değiştirmiyor; yalnız açıklama metni yazıyor (DEC-019 §3).

Literatürdeki ajan sistemlerinden (AutoIAD, IndusAgent) farkımız tam olarak bu. Onlar ajanları modeli geliştirmek ya da LLM ile çıkarım yapmak için kullanıyor; bizimkiler **denetim ve güvenlik** için.

## 4.2 28 rol

- **Kadro:** Başta 30 rol vardı. Ölçüm sonrası (DEC-019) iş yapmayan 2 rol birleştirildi:
  - Kuyruk Sorumlusu → Koordinatör;
  - Bakım Danışmanı → Raporlayıcı.
  
  Şimdi **28 rol** var ve her birinin ölçülmüş bir işi var.
- **Atama:** Hangi adımı hangi rolün yaptığı **görev dağıtım grafından (TAG)** gelir. Her adım bir yetenek etiketi ister; o etiketi taşıyan tek rol adımı alır. Elle yazılmış bir eşleme yok.
- **Görünüm:** Ajanlar sekmesindeki **3D ofis**, bu rolleri masalarda gösterir ve vaka ilerledikçe hangi ajanın çalıştığını canlı gösterir.

## 4.3 Mimari katmanlar

| Katman | Teknoloji | Görevi |
|---|---|---|
| Arka uç | FastAPI (Python) | Site ve API uçları |
| Veri tabanı | PostgreSQL + Alembic | Vakalar, ajan sonuçları, olaylar, incelemeler; şema sürümlü |
| Worker | Python + torch | Ağır analiz işi; API'den ayrı süreç |
| Arayüz | Vite + TypeScript + Three.js | Muayene, Ajanlar (3D), Deneyler, Proje sekmeleri |
| Kurulum | Docker Compose | Veri tabanı ve imajlar; API imajı torch'suz (1,14 GB), worker imajı 3,46 GB |

**Neden API ve worker ayrı?** Analiz ağırdır (torch). Ayrı süreçte çalışınca site her zaman hızlı kalır ve analiz çökse bile site ayakta kalır.

## 4.4 Mimari bileşenler

Her birini bir cümleyle bilmen yeterli:
- **JSON Schema:** Her ajan mesajının biçim sözleşmesi. Şema Kapısı uymayan mesajı reddeder (1 düzeltme hakkı var).
- **Ed25519 imza:** Her ajan mesajı ajanın özel anahtarıyla imzalanır. Böylece kimin ne dediği sonradan inkâr edilemez ve mesaj değiştirilirse anlaşılır.
- **İzin Kapısı:** Ajanların önerebileceği eylemler bir katalogla sınırlı; katalog dışı eylem reddedilir.
- **RAG (BM25 + TF-IDF):** İddialar için onaylı bir belge koleksiyonundan pasaj arama. LLM yok; klasik arama.
- **CAG:** Bu aramanın iki katmanlı önbelleği.
- **MCP:** Sistemin araçlarını dış istemcilere standart bir protokolle açar.
- **A2A:** Ajanlar arası görev devri; yaşam döngüsü kurallarıyla.
- **WebSocket:** Arayüze canlı olay akışı (ajan adımları anında görünür).
- **Hakem:** Her vakanın sonunda 9 maddelik "bitti mi" (Definition of Done) kontrolü.

**Hakem'in 9 kontrolü:**
1. Planlanan bütün adımlar tamamlandı.
2. Bütün mesajlar şema ve izin kapısından geçti.
3. Saklanan imzalar yeniden doğrulandı (Ed25519).
4. Üretilen dosyalar kayıttaki özetle birebir aynı (lineage).
5. Skor, karar sınırı ve Denetçi kararı tutarlı.
6. Ölçülen skor iddiası araç sonucuna dayanıyor.
7. Literatür iddialarının kaynağı var.
8. Sınırlılık notları eşik kaynağına uygun.
9. Görev devirleri yaşam döngüsü kurallarına uyuyor.

## 4.5 Güvenilirlik özellikleri

- **Oturum:** Deney kampanyaları yalnız açık bir çalışma oturumunda başlar (en çok 60 dakika); oturum bitince durur ve sonra kaldığı yerden devam eder. Vaka analizi oturum beklemez; worker açıksa her zaman çalışır.
- **Yarıda kalan iş:** Her adımın sonucu veri tabanına yazıldığı için iş yarıda kalırsa aynı rota yeniden kurulur ve biten adımlar atlanır.
- **Hash doğrulamalı geri dönüş:** Model sürümü geri alınırken dosyaların özeti doğrulanır.
- **Yeniden üretim:** 3 bağımsız çalıştırmada sonuç farkı 0.

## 4.6 Yönlendirme kuralının evrimi

Bu tabloyu çok iyi bil; her satır bir ölçümün sonucu:

| Kural | Karar | Vakayı insana gönderen durumlar |
|---|---|---|
| R1 | DEC-018 | Skor/eşik oranı 0,85–1,15 arasında (sınıra yakın) **veya** v3 ile klasik model çelişiyor **veya** Denetçi "yetersiz kanıt" diyor **veya** görüntü bulanık |
| R1b | DEC-019 | R1'e ek olarak: **kalite uyarısı** (çok karanlık, çok parlak, düşük kontrast) **veya** eğitim görüntüsünün **yakın kopyası** |
| R1c | DEC-020 | İstatistiksel garantiyle bant seçme denemesi; ürüne girmedi |
| **R1d** | **DEC-022** | R1b'ye ek olarak: **Görüntü Bekçisi bayrağı**; bekçi çalışamazsa da insana. **Şu an üründe.** |

**"Oran" nedir?** Skorun eşiğe bölümü. 1'in üstü kusurlu, altı sağlam. 0,85–1,15 bandı "eşiğe çok yakın, karar kırılgan" demek.

## 4.7 "Neden ajan?" sorusunun ölçülmüş cevabı (DEC-019)

Bu deney tezin en önemli savunmalarından biri.

**Düzen:** 5 üründen 90 vaka hazırlandı:
- 40 temiz vaka;
- 50 kasıtlı hatalı vaka. 10 hata türü × 5 ürün: kesik dosya, değiştirilmiş dosya, küçültülmüş dosya, final test yolu, bilinmeyen kaynak, çok karanlık, çok parlak, düşük kontrast, bulanık, eğitim kopyası.

Her vaka iki yoldan geçti: **düz hat** (görüntü → skor → eşik → karar) ve **ajan zinciri**.

**Sonuçlar:**
- **Temiz vakalarda doğruluk aynı: %97,5.** Ajanlar doğruluk kazandırmıyor; aynı modeli kullanıyorlar.
- **Hatalı vakalarda:** Ajan zinciri 50 vakanın 41'ini yakaladı (25'ini hata koduyla durdurdu, gerisini uyardı ya da insana gönderdi). Düz hat 45'inde hiçbir uyarı vermeden karar verdi, 5'inde çöktü.
- **Bedel:** vaka başına 0,10 saniye yerine 1,03 saniye.

**Hangi ajan neyi yakaladı?**
- Dosya bozuklukları → Bütünlük Denetçisi.
- Final test ve bilinmeyen kaynak → Split Bekçisi.
- Kötü çekim → Kalite Ölçümcüsü.
- Eğitim kopyası → Tekrar Avcısı.

**Öğrenen yönlendirici:** Kuralın yerine makine öğrenmesi denendi (lojistik regresyon, karar ağacı). Lojistik regresyon otomatik oranı %40,9'dan %77,5'e çıkardı, ama 14 hatanın yalnız 11'ini insana gönderdi (kural 13'ünü gönderiyor). Güvenlik önceliği yüzünden **kural tabanlı yönlendirici kaldı.**

### Oku
- [architecture_components.md](architecture_components.md).
- [DEC-005](decisions/DEC-005-conditional-routing-and-messages.md), [DEC-006](decisions/DEC-006-thirty-agent-roster.md), [DEC-011](decisions/DEC-011-architecture-components-no-llm.md), [DEC-019](decisions/DEC-019-agent-ablation-preregistration.md).
- [agent_ablation.md](results/agent_ablation.md), [learned_router.md](results/learned_router.md).
- Kod:
  - `src/adapt_vision/agents/pipeline.py`: dosyanın başındaki adım listesi. Not: oradaki "MobileNetV3" ifadesi v1'den kalma; v3'te bu adımları PatchCore yapıyor.
  - `src/adapt_vision/agents/router.py`: `triage` fonksiyonu, yani R1d kuralının kendisi.
  - `src/adapt_vision/agents/judge.py`: Hakem'in 9 kontrolü.

### Kendini sına
1. Bu projede ajan nedir, LLM'den farkı ne? LLM nerede ve neden kapalı?
2. Bir vakanın adımlarını rolleriyle sırayla say (en az 15).
3. Mesajlar neden imzalı? İmza olmasaydı ne riskli olurdu?
4. Hakem'in 9 kontrolünden en az 6'sını say.
5. R1'den R1d'ye her adımda ne eklendi ve neden?
6. Ajanlar doğruluğu artırmıyorsa neden varlar? Sayıyla cevap ver.
7. Öğrenen yönlendirici daha çok vakayı otomatik bitiriyorken neden seçilmedi?

---

# Bölüm 5 — D-BADE: bütçeli deney seçimi

## 5.1 Problem

Model bir koşulda kötüleşti diyelim: örneğin görüntüler karardı. Ne yapmalı?
- **Veriyi düzelten eylemler:** ışık normalizasyonu, daha yüksek çözünürlük, bankaya parlaklık çeşitlemeleri eklemek.
- **Modeli değiştiren eylemler:** bankayı büyütmek, en yakın 3 komşunun ortalamasını almak, farklı katman kullanmak.

Her eylemin bir maliyeti (CPU süresi) var ve bütçe sınırlı. Hangi sırayla denemeli? **D-BADE** bu soruya cevap veren seçim kuralının adı. Adı bu projede kondu; belgelerde resmî bir açılımı yok. Jüriye "veri farkındalıklı, bütçeli deney seçimi" diye anlatabilirsin.

## 5.2 Formül

Her aday eylem `a` için:

```
maliyet payı(a) = tahmini maliyet / bütçe
skor(a) = [ beklenen kazanç + β · belirsizlik ] / [ ε + maliyet payı(a) ]
```

- **Beklenen kazanç:** Geçmiş deneylerde bu tür eylemin kaliteyi ortalama ne kadar artırdığı.
- **β · belirsizlik:** Az denenmiş eylemlere keşif şansı verir. Sonucundan emin olmadığımız eylem, belki çok iyidir.
- **Maliyet payı:** Pahalı eylem cezalandırılır. Böylece ucuz ve iyi eylemler önce denenir.
- **ε:** Sıfıra bölmeyi engelleyen küçük sayı.

En yüksek skorlu eylem seçilir, uygulanır, sonucu ölçülür, tahminler güncellenir. Bütçe bitene ya da durma koşulu sağlanana kadar devam edilir.

## 5.3 Eylem kataloğu ve karşılaştırma

**Eylemler:**

| Eylem | Tür | Ne yapar? |
|---|---|---|
| `d_illum_norm` | Veri | Işık normalizasyonu: beyaz dengesi ve kontrast germe |
| `d_resolution_320` | Veri | Girdi 224 → 320 piksel; ince kusurlar için |
| `d_bank_brightness_aug` | Veri | Bankaya ×0,7 ve ×1,3 parlaklık kopyaları |
| `m_bank_10k` | Model | Banka sınırı 5.000 → 10.000 parça |
| `m_knn_3` | Model | Skor = en yakın 3 parçanın ortalama uzaklığı |
| `m_layer_7` | Model | Daha yerel (daha az soyut) özellik katmanı |

**Karşılaştırılan seçiciler:**
- sabit sıra;
- rastgele;
- kural: kalite sinyaline bakan, elle yazılmış;
- D-BADE;
- D-BADE'in iki ablasyonu: maliyet terimsiz ve kalite sinyalsiz.

## 5.4 Sonuçlar: iki yüzlü bir hikâye

**v1 (DEC-007/008: kapsül, 3 koşul, 3 seed, 72 kampanya, final testte):**
- D-BADE sabit sıranın gerisinde kaldı: fark −0,039, anlamlı değil. **Ana hipotez desteklenmedi.**
- **Neden?** Karanlık görüntülerde en güçlü eylem ışık normalizasyonuydu, ama bütçenin %67–90'ını tutuyordu. Maliyet terimi onu cezalandırdı ve D-BADE onu hiç denemedi. Maliyet terimsiz sürüm sabit sırayla aynı sonucu yakaladı.

**v2 (DEC-015: 4 ürün, 16 koşul, 5 seed, 2.560 kampanya, yalnız geliştirme verisi):**

| Karşılaştırma (AUC_norm) | Fark | p (Holm) |
|---|---:|---:|
| D-BADE − sabit sıra | +0,022 | < 0,001 |
| D-BADE − rastgele | +0,013 | < 0,001 |
| D-BADE − kural | +0,010 | < 0,001 |

- D-BADE ortalama 9,8 saniye harcadı, sabit sıra 19,0 saniye.
- **Ama** bütçe sonundaki AUROC farkı anlamlı değil (+0,002, p 0,47).

**Doğru yorum:** D-BADE **daha iyi son model bulmuyor**; aynı kaliteye **daha hızlı ve daha ucuz** ulaşıyor. v2'de 16 koşulun çoğunda ucuz eylemler yeterliydi; D-BADE onları önce denediği için maliyet terimi bu kez avantaja döndü.

**Kalite sinyali (RQ3):** Sinyalsiz sürüm D-BADE ile birebir aynı sonucu verdi (v2'de 64 kümenin 58'inde). Kalite sinyalinin katkısı görülmedi.

## 5.5 İstatistik kavramları

- **AUC_norm:** Bütçe ekseninde kalite eğrisinin altındaki alanın normalize hâli. "Ne kadar erken ve ucuz iyileşti" sorusunu ölçer. Final kazancı ise "sonunda ne kadar iyi" sorusunu ölçer.
- **Holm düzeltmesi:** Üç karşılaştırma yapınca birinin şans eseri anlamlı çıkma olasılığı artar. Holm, p-değerlerini buna göre sıkılaştırır.
- **Monte Carlo işaret çevirme testi:** Farkların işaretlerini rastgele çevirerek "bu fark şans eseri olabilir mi?" diye sınayan, dağılım varsayımı gerektirmeyen test.
- **Bootstrap güven aralığı:** Veriden iadeli yeniden örnekleme yaparak sonucun belirsizliğini ölçme.

### Oku
- [needs.md](../needs.md) §11 (algoritma), [DEC-004](decisions/DEC-004-action-catalog-and-guardrails.md) (eylem kataloğu), [DEC-007](decisions/DEC-007-dbade-protocol-preregistration.md), [DEC-015](decisions/DEC-015-dbade-expanded-matrix-preregistration.md).
- [final_findings.md](results/final_findings.md), [dbade_v2_findings.md](results/dbade_v2_findings.md).
- Kod: `src/adapt_vision/experiments/selector.py`, `src/adapt_vision/experiments/dbade.py`.

### Kendini sına
1. D-BADE formülünü yaz ve her terimi açıkla.
2. β terimi neden var?
3. v1'de neden kaybetti? v2'de neden kazandı? Maliyet terimi ikisinde nasıl farklı rol oynadı?
4. "D-BADE daha iyi model buluyor" demek neden yanlış? Doğru cümle ne?
5. AUC_norm ile final kazancının farkı ne?
6. Holm düzeltmesi neden gerekli?

---

# Bölüm 6 — Senin özgün katkıların

Tezin en özgün kısmı burası. Her katkıyı **problem → yöntem → sayı → sınır** sırasıyla anlatabilmelisin.

## 6.1 İnsan döngüde (DEC-018)

- **Problem:** Her vakayı insana göstermek pahalı; hiçbirini göstermemek riskli.
- **Yöntem:** Belirsizliğe göre yönlendirme (R1). Net vaka otomatik karar alır; skoru eşiğe yakın ya da iki model çelişiyorsa insana gider.
- **Sayılar (`dev_confirm`, 342 vaka):**
  - **İnsan iş yükü %40,9 azaldı** (140 vaka otomatik).
  - Otomatik kararların doğruluğu **%99,3** (140'ta 139).
  - Modelin 14 hatasından 13'ü insana gitti.
- **Geri besleme döngüsü:** İnsan "bu aslında sağlam" derse görüntü bir aday kuyruğuna girer. İkinci bir onaydan sonra bankaya eklenir, eşik yeniden seçilir ve bir güvenlik kapısından geçerse yeni model etkinleşir. Simülasyonda 47 görüntü eklendi; **ölçülebilir kazanç olmadı** (dengeli doğruluk −0,013). Bu da bir olumsuz sonuç.
- **İnsanın karar verdiği 7 nokta:**
  1. çalışma oturumunu başlatma;
  2. İnsan Onay Masası;
  3. otomatik kararı düzeltme;
  4. aday kuyruğu;
  5. model terfisi ve geri alma;
  6. ön kayıt;
  7. final açılışı.
- **Değerlendirici çalışması:** 60 vakalık, iki aşamalı çalışma hazırlandı (önce yalnız görüntü, sonra model önerisiyle; kappa otomatik hesaplanıyor). Kararlar bekleniyor; uydurulmadı.

## 6.2 Güvenli Muayene Kıyası GMK-1 (DEC-020)

- **Problem:** Literatür modelleri yalnız temiz görüntüde ölçüyor. Bozuk dosya, karanlık çekim ya da eğitim kopyası geldiğinde ne olduğunu kimse raporlamıyor. Oysa fabrikada bunlar olur.
- **Yöntem:** Bölüm 4.7'deki 90 vaka adı konmuş, yeniden kullanılabilir bir kıyasa çevrildi. Vaka listesi ve dosya özetleri `benchmarks/gmk1/manifest.json`'da; başka bir sistem de aynı vakaları koşabilir. Her vaka beş durumdan birine iner: uyarısız karar, uyarılı karar, insana gitti, durduruldu, çöktü.
- **Yeni ölçü — sessiz hata oranı:** Hatalı vakaların **uyarısız karara** dönüşme payı. Düşük olması iyi.
- **Sayılar:**

| Sistem | Sessiz hata |
|---|---:|
| Yalın hat (skor → eşik) | %90 (45/50) |
| Ajan zinciri, R1b | %18 (9/50) |
| Ajan zinciri + Görüntü Bekçisi, R1d | **%0 (0/50)** |

- **Önemli gözlem:** Yalın hatta sessiz hata oranı **modelden bağımsızdır**. Kontrol olmayınca her girdi karara dönüşür; PaDiM, PatchCore ya da SimpleNet koysan da %90 çıkar (kalan %10 çöken dosyalar). Bu yüzden diğer modelleri ayrıca çalıştırmadık.

## 6.3 Garantili yönlendirme (DEC-020)

**Soru:** "Otomatik verilen kararların hatası %95 güvenle %1'in altındadır" diyebilir miyiz? Hedefi sen koydun: α = %1 (hata oranı), δ = %5 (yanılma payı, yani %95 güven).

**Yöntem: Learn then Test (LTT).**
1. Otomatik karar bandı geniş bir değerden başlayıp sabit bir sırayla daraltılır: 0,15 → 0,125 → … → 0.
2. Her adımda `dev_search`teki otomatik kararların hata sayısına bakılır ve kesin bir **binom testi** yapılır: "Gerçek hata %1 olsaydı bu kadar az hata görme olasılığım ne?"
3. Olasılık (p-değeri) %5'in altındaysa o bant için garanti verilir; değilse durulur.
4. **Hiçbir bant geçemezse sistem güvenli tarafta kalır:** bütün vakalar insana gider.

**Sonuç: %1 / %95 garantisi bu veriyle verilemedi.**
- Ürün bandında (0,15) 298 otomatik kararda 1 hata vardı; p = 0,201.
- Hiçbir bant, çoklu test düzeltmesi yapılmasa bile geçemedi. En iyi üst sınır %1,20.

**299 sayısının mantığı (formülü bil):** Hiç hata görmeden "%95 güvenle hata < %1" diyebilmek için şu koşul gerekir:

```
(1 − α)^n ≤ δ   →   n ≥ ln δ / ln(1 − α) = ln 0,05 / ln 0,99 ≈ 298,1   →   n = 299
```

Yani **en az 299 hatasız otomatik karar** gerekir. Kalibrasyon verisindeki hatasız en geniş otomatik bölge 249 vaka; yetmiyor.

**Gevşek hedefler:** %2 / %95 garantisi verildi. `dev_confirm`de otomatik oran %40,9, otomatik hata %0,71.

**Mesaj:** Eksik olan model değil, **etiketli veri**. Sistem garanti veremeyince bunu açıkça söylüyor ve güvenli tarafta kalıyor. Bu da bir güvenilirlik özelliği.

## 6.4 Görüntü Bekçisi (DEC-021, DEC-022)

**Problem:** R1b'de 9 hatalı vaka uyarısız geçti: 7'si kötü çekim (karanlık, parlak, düşük kontrast), 2'si eğitim kopyası. Kalite Ölçümcüsü'nün sabit eşikleri bunları yakalayamadı; piksel tabanlı kopya ölçüsü fındık ve vidada güvenilir değildi.

**Yöntem (sade anlatım):**
1. PatchCore zaten her görüntü için 1.024 parça × 512 sayı hesaplıyor (önbellekte duruyor).
2. Bu parçaların **ortalaması ve standart sapması** yan yana konunca görüntünün 1.024 sayılık bir "parmak izi" (gömme) çıkar.
3. **Soru 1, "Bu görüntü bu ürünün normal bir çekimine benziyor mu?":** Parmak izinin, ürünün eğitim görüntülerinin parmak izlerine **Mahalanobis uzaklığı** ölçülür.
   - Mahalanobis, verinin yayılımını hesaba katan uzaklıktır. Normal çekimlerde zaten çok değişen bir özellikteki fark az sayılır; hiç değişmeyen bir özellikteki fark ise alarm sayılır.
   - Bu hesap için kovaryans gerekir. 1.024 boyut, birkaç yüz örnekten fazla olduğu için sıradan kovaryans kararsızdır; **Ledoit–Wolf büzmesi** onu kararlı hale getirir.
   - Uzaklık fazlaysa bayrak **`ood`** (dağılım dışı) olur.
4. **Soru 2, "Bir eğitim görüntüsünün kopyası mı?":** En yakın eğitim parmak izine uzaklık ölçülür. Gerçek yeni bir çekim hiçbir eğitim görüntüsüne bu kadar yakın olmaz. Çok yakınsa bayrak **`memorized`** (ezber) olur.
5. Eğitimsiz, ek model yok, CPU'da çalışıyor.

**Eşikler (`dev_search`, 695 görüntü):** Her ürünün skorları kendi medyanına bölünür (oran). M* = OOD oranlarının %99'luk dilimi = **2,747**; N* = ezber oranlarının %1'lik dilimi = **0,549**. Böylece gerçek çekimlerde her bayrak için yaklaşık %1 yanlış alarm beklenir.

**Sayılar:**
- **GMK-1:** sessiz hata %18'den **%0**'a indi. Kaçan 9 vakanın 9'u yakalandı: 7'si `ood`, 2'si `memorized`.
- **`dev_confirm` (342 gerçek çekim):** 5 bayrak (%1,5). Fazladan insana giden 3 vaka (%0,9). Otomatik hata sayısı 1 → 1, değişmedi.
- **Bedel:** GMK-1 temiz vakalarında otomatik oran %55'ten %48'e düştü.

**Ön kayıt hikâyesi (dürüstlük örneği; iyi bil):**
- Ön kayıttaki ürüne alma kuralının üç koşulu vardı. İkisi sağlandı; üçüncüsü ("otomatik doğruluk düşmesin") tutmadı: %99,29 → %99,27.
- Düşüşün nedeni yeni bir hata değil. Bekçinin insana gönderdiği 3 vakada model zaten doğruydu; doğru kararlar paydadan çıkınca oran 0,02 puan düştü. Yani kural kötü seçilmişti: "otomatik hata sayısı artmasın" denseydi geçerdi.
- Kurala uyuldu: rapora **"alınmadı"** yazıldı ve bu değiştirilmedi.
- Sonra ürün sahibi olarak sen, ölçümden sonra ve gerekçesiyle **ayrı bir kararla** bekçiyi ürüne aldın (DEC-022). Tezde bu, ön kayıtlı bir sonuç değil, kayda geçirilmiş bir ürün kararı olarak anlatılır; R1d sayılarının kör bir değerlendirme olmadığı da açıkça yazılır.
- **Güvenli taraf:** Bekçi bir görüntüyü denetleyemezse vaka yine insana gider.

## 6.5 Kendini Kanıtlayan Sistem (DEC-021)

**Problem:** %1 garantisi için 299'dan fazla hatasız karar gerekiyor ama elimizdeki etiketli veri yetmiyor (6.3).

**Fikir:** Eksik veriyi sistem, **kullanıldıkça kendisi toplasın.**

**Nasıl?**
1. **Rastgele denetim:** Otomatik karar alan her vaka %10 olasılıkla denetime seçilir.
   - Seçim, vaka kimliğinin SHA-256 özetine göre yapılır. Böylece rastgele, tekrarlanabilir ve önceden tahmin edilemez.
   - Karar yine otomatik verilir; denetim sonradan yapılır.
   - Vaka listesinde **"Rastgele denetim"** rozeti görünür.
2. **Sonuç:** İnsan "Onayla" derse model doğru (X = 0), "Reddet" derse yanlış (X = 1) sayılır. "Ek kanıt" sonuç sayılmaz.
3. **Kanıt sayacı (e-süreci):** Her denetim sonucu sayacı bir çarpanla günceller (formül aşağıda).
4. **Garanti anı:** E ≥ 1/δ = **20** olduğu anda "%95 güvenle hata < %1" garantisi verilir.

**Kanıt sayacının formülü:**

```
E ← E × (1 + λ · (α − X)),   λ = c / (1 − α)
```

- Doğru karar (X = 0) sayacı biraz büyütür.
- Hata (X = 1) sayacı (1 − c) ile çarpar, yani sert düşürür.
- Tek bir "bahis payı" c yerine üç payın (0,5 / 0,7 / 0,9) **ortalaması** kullanılır; böylece sonuç tek bir seçime bağlı kalmaz.

**Neden e-süreci? (Ville eşitsizliği)**
- Klasik testlerde sonuca **tekrar tekrar bakmak** geçerliliği bozar: her gün bakıp "geçti mi?" dersen, şans eseri bir gün geçer.
- E-süreci bir **süpermartingal**dir: gerçek hata %1 veya fazlaysa sayaç ortalamada büyümez. **Ville eşitsizliği** bu durumda sayacın **hiçbir zaman** 20'ye ulaşma olasılığının en fazla 1/20 = %5 olduğunu söyler.
- Bu yüzden sayaca **her an bakılabilir**; garanti kartı da bu sayede canlı gösterilebiliyor.

**Sayılar:**
- **Laboratuvar başlangıcı** (R1d, `dev_confirm`): 137 otomatik karar, 1 hata. E = **0,71**; tek hata sayacı 1'in altına itti.
- Garanti için **479 hatasız denetim** gerekiyor. %10 denetim oranıyla bu yaklaşık **4.790** otomatik karar demek.
- **Simülasyon:** Gerçek hata gözlenen düzeyde (%0,47) olsaydı akışların %96,7'si 5.000 denetim içinde garantiye ulaşıyor (ortanca 1.348 denetim).
- **Geçerlilik denetimi:** Gerçek hata tam %1 iken, yani garanti verilmemesi gerekirken, 1.000 yapay akışta yanlış garanti oranı **%4,7**. Bu %5 sınırının altında; yöntem teorinin söylediği gibi çalışıyor.

**Üründe:**
- Muayene sayfasındaki **"Otomatik karar garantisi"** kartı (laboratuvar ve kullanım sayıları, kanıt, "479 hatasız denetim daha gerekli");
- `GET /api/certification`;
- denetim rozeti.

**Sınırlar:**
- Denetime seçilen **her** vaka incelenmeli. İnsan yalnız kolay vakaları incelerse kanıt yanlı olur; kart bu yüzden bekleyen denetimleri gösteriyor.
- Laboratuvar ve kullanım verisinin aynı dağılımdan geldiği varsayılıyor; kart kullanım kanıtını ayrıca da gösteriyor.
- Garanti, otomatik kararların **ortalama** hata oranı içindir; tek tek vakalar için değildir.

## 6.6 Katkıların özgünlüğü (dürüst çerçeve)

Kullanılan yöntemlerin kendisi literatürde var:
- PatchCore (Roth vd. 2022);
- Learn then Test (Angelopoulos vd. 2021);
- Mahalanobis OOD (Lee vd. 2018);
- Ledoit–Wolf (2004);
- bahisle güven dizileri ve e-süreçleri (Waudby-Smith ve Ramdas; Ramdas vd. 2023).

**Senin katkın** bunları deterministik bir ajan zincirinde birleştirmek ve ölçmek:
- güvenlik kıyası (GMK-1) ve sessiz hata ölçüsü;
- veri yetmezliği sınırının sayıyla gösterilmesi;
- Görüntü Bekçisi;
- garantisini kullanımda kendisi toplayan sistem.

Hepsi ön kayıtlı ve final testine dokunulmadan yapıldı.

### Oku
- [hitl_routing.md](results/hitl_routing.md), [hitl_map.md](results/hitl_map.md), [feedback_loop.md](results/feedback_loop.md).
- [safety_benchmark.md](results/safety_benchmark.md), [certified_router.md](results/certified_router.md).
- [image_guard.md](results/image_guard.md), [self_certification.md](results/self_certification.md).
- [DEC-018](decisions/DEC-018-human-in-the-loop-preregistration.md), [DEC-020](decisions/DEC-020-certified-routing-and-safety-benchmark-preregistration.md), [DEC-021](decisions/DEC-021-image-guard-and-self-certifying-system-preregistration.md), [DEC-022](decisions/DEC-022-image-guard-deployment-owner-decision.md).
- Kod (kısa; ikisini de tamamen oku): `src/adapt_vision/vision/image_guard.py`, `src/adapt_vision/agents/certification.py`.

### Kendini sına
1. İnsan döngüde yönlendirme iş yükünü ne kadar azalttı ve doğruluğa ne oldu?
2. Sessiz hata oranını tanımla. Yalın hatta neden modelden bağımsız?
3. LTT'yi adım adım anlat. Garanti verilemeyince sistem ne yapıyor?
4. 299 sayısını formülle türet.
5. Mahalanobis uzaklığı Öklid uzaklığından neden daha uygun? Ledoit–Wolf neden gerekli?
6. Bekçi ön kayıtlı kuralı geçemediği hâlde neden üründe? Bunu ön kaydı çiğnemeden nasıl savunursun?
7. E-süreci nedir? Neden eşik 20? "Her an bakılabilir" neden önemli?
8. 479 denetim neden gerekiyor ve kaç otomatik karara denk geliyor?
9. Kendini Kanıtlayan Sistem'in en büyük sınırı ne?

---

# Bölüm 7 — Olumsuz sonuçlar ve geçerlilik tehditleri

Jüri en çok buradan sorar. Olumsuz sonucu saklamamak tezin gücüdür. Her birini "ne oldu, neden, ne öğrendik" diye anlatabilmelisin.

## 7.1 Olumsuz sonuçlar

1. **v1'de D-BADE ana hipotezi desteklenmedi** (final −0,039, anlamlı değil). *Ders:* maliyet terimi güçlü ama pahalı eylemi engelleyebiliyor.
2. **v2'de de daha iyi son sonuç yok.** Üstünlük yalnız hız ve maliyette.
3. **Maliyet terimi hata modu:** ışık normalizasyonu bütçenin %67–90'ını tuttuğu için hiç denenmedi.
4. **Kalite sinyalinin katkısı görülmedi (RQ3):** sinyalsiz sürüm aynı sonucu verdi.
5. **Diş fırçası zayıf** (dengeli doğruluk %60,8; 12 kusurun 7'si kaçtı). Eşik 5 sağlam görüntüden seçildi.
6. **B2–B4 karşılaştırmaları çalıştırılmadı.** RQ2 ve RQ4 için ölçülmüş üstünlük yok; yalnız işlevsel olarak gösterildi.
7. **Doğruluk araması kazanç getirmedi.** Ensemble kazancı bu veride görülmedi.
8. **"Ek kanıt" gerçek başka açı değil.** Tutarsızlık özgül de değil (doğru kararların %19'unda da var).
9. **Geri besleme döngüsü doğruluğu artırmadı.**
10. **Ajanlar doğruluk kazandırmadı.** Katkıları güvenlikte.
11. **%1 garantisi bu veriyle verilemedi.**
12. **Görüntü Bekçisi ön kayıtlı kuralı geçemedi**; ürüne ayrı bir kararla alındı.
13. **Garanti için kullanımda yaklaşık 479 hatasız denetim gerekiyor;** laboratuvar başlangıcı hızlandırmıyor.

## 7.2 Geçerlilik tehditleri

- **Dış geçerlilik (genellenebilirlik):**
  - tek veri seti (MVTec AD);
  - sabit kamera ve ışık;
  - bozulmalar sentetik;
  - D-BADE v1'de tek, v2'de dört üründe denendi.
  
  Gerçek fabrikada aynı sonuç beklenemez.
- **İç geçerlilik:** D-BADE parametreleri pilot çalışmadan sonra seçildi. v3'ü seçmek, kapsam kararından sonra alınmış ayrı bir karardır; sırası commit'lerle kayıtlı.
- **İstatistiksel güç:** Ürün başına az sayıda sağlam görüntü (5–24), geniş güven aralıkları (diş fırçası AUROC 0,55–1,00). Bootstrap görüntü düzeyinde yapıldı.
- **Yapı geçerliliği:**
  - AUC_norm süreç ölçüsü, final kazancı sonuç ölçüsü;
  - maliyet tek bir makinede kalibre edildi;
  - eşik az veriye dayanıyor.
- **İnsan incelemesi:**
  - tek inceleyici, 18 vaka;
  - model hiç yanılmadığı için kappa hesaplanamadı;
  - "Reddet" düğmesinin anlamı karıştı (sonradan düzeltildi).
  
  60 vakalık çok değerlendiricili çalışma hazır, kararlar bekleniyor.

### Oku
- [thesis_outline.md](thesis_outline.md) §3: tamamı.
- [literature_matrix.md](literature_matrix.md) §3–§4: nerede duruyoruz, ne iddia etmiyoruz.

### Kendini sına
1. En büyük üç zayıflığını söyle; her birine nasıl cevap verirsin?
2. Bu kadar olumsuz sonuca rağmen tez neden değerli?
3. Dış geçerlilik tehdidine karşı gelecek çalışma önerin ne?

---

# Bölüm 8 — Demo pratiği

## 8.1 Siteyi açmak

**Sunum için tek komut.** Ayrı demo veri tabanını kullanır, asıl veri tabanına dokunmaz:

```
powershell -ExecutionPolicy Bypass -File scripts/demo_start.ps1
```

Vaka listesini sıfırlamak için sona `-Reset` ekle.

**Elle açmak** (proje klasöründe, Docker Desktop açıkken; sunucu ve worker ayrı terminallerde):

```
docker compose up -d db
uv run adapt serve
uv run adapt worker
```

Site adresi: http://127.0.0.1:8000. Worker kapalıysa sitenin üstünde sarı bir uyarı çıkar ve yeni vaka analiz edilmez.

## 8.2 10 dakikalık gösterim akışı

Prova et:
1. **Proje sekmesi (1 dk):** veri bölümleri, etkin model, final sonuçları, karar listesi. *Cümle:* "Her sayı kayıtlı bir dosyadan geliyor."
2. **Muayene, net vaka (2 dk):** kusurlu bir şişeyle vaka aç. Otomatik karar, ısı haritası ve açıklama kutusunu göster. *Cümle:* "Kırmızı bölge kusurun yeri; açıklama kararı değiştirmiyor."
3. **Ajanlar sekmesi (2 dk):** aynı vakanın adımlarını 3D ofiste canlı izlet. *Cümle:* "Her adım imzalı bir mesaj; Hakem sonunda 9 kontrol yapıyor."
4. **Sınıra yakın vaka (1 dk):** "İnsana yönlendirildi" kutusu; Onayla / Reddet düğmeleri.
5. **Bekçi örneği (1 dk):** karanlık bir görüntü; "Görüntü Bekçisi: normal çekimlere benzemiyor" uyarısı. *Cümle:* "Eskiden bu görüntü sessizce karar alıyordu."
6. **Garanti kartı (1 dk):** "Garanti için 479 hatasız denetim daha gerekli" ve rastgele denetim rozeti.
7. **Deneyler sekmesi (2 dk):** D-BADE kampanyası ve sonuç grafiği.

## 8.3 Olası aksilikler

- **Site açılmıyor:** Docker Desktop açık mı? `docker compose up -d db` çalıştı mı?
- **Vaka "bekliyor"da kalıyor:** worker açık mı? (Sarı şerit "Ajan süreci kapalı" diyorsa kapalıdır.) Vaka analizi için çalışma oturumu gerekmez; oturum yalnız Deneyler sekmesindeki kampanyalar içindir.
- **Yedek plan:** Her adımın ekran görüntüsünü önceden al ve sunuma koy.

### Kendini sına
1. Siteyi sıfırdan, kimseye sormadan aç.
2. Her ekran için "bu ne gösteriyor?" sorusuna bir cümle hazırla.
3. Gösterim sırasında worker kapanırsa ne yaparsın?

---

# Ek A — Ezber sayı kartı

| Konu | Sayı |
|---|---|
| Bölünme | train 3.629 · dev_search 695 · dev_confirm 342 · final 688 (toplam 5.354) |
| Ürün / ajan | 15 ürün · 28 ajan (30'dan indi) |
| v3 final ortalama AUROC | 0,979 (ilk açılış 12 ürün: 0,976) |
| v3 final dengeli doğruluk | %94,0 |
| En zayıf ürün | diş fırçası: AUROC 0,817, dengeli doğruluk %60,8 |
| v3 hızı | ~250 ms / görüntü (CPU) |
| Final karışıklık matrisi | TP 476 · FP 8 · TN 178 · FN 26 |
| Literatür I-AUROC | PatchCore 99,1 · SimpleNet 99,6 · PaDiM 95,3 · EfficientAD 98,8 / 99,1 |
| Model seçimi (dev_search) | v1 0,860 · PatchCore 256: 0,982 · 320: 0,985 |
| Sağlamlık (en ağır) | aydınlatma 0,652 · JPEG 0,836 · bulanıklık 0,890 |
| D-BADE v1 final | −0,039 (anlamlı değil) |
| D-BADE v2 AUC_norm | sabit +0,022 · rastgele +0,013 · kural +0,010 (Holm p < 0,001) |
| İnsan yükü azalması | %40,9 (140/342 otomatik); otomatik doğruluk %99,3 |
| Ajan ablasyonu | temiz doğruluk %97,5 (eşit); 41/50 hatalı vaka yakalandı; 0,10 → 1,03 sn |
| Sessiz hata (GMK-1) | yalın %90 · R1b %18 · R1d %0 |
| %1 / %95 için gereken | ≥ 299 hatasız karar (ln 0,05 / ln 0,99) |
| Bekçi eşikleri | M* = 2,747 · N* = 0,549 |
| Bekçi `dev_confirm` | 5 bayrak (%1,5) · 3 ek insan (%0,9) · hata 1 → 1 |
| Kendini Kanıtlayan Sistem | denetim %10 · E = 0,71 · 479 hatasız denetim · ~4.790 karar · yanlış garanti %4,7 |
| Yeniden üretim / testler | 3/3, fark 0 · 362 Python + 33 arayüz testi |

# Ek B — Terimler sözlüğü

- **Anomali tespiti:** Normalin ne olduğunu öğrenip normalden sapanı işaretlemek.
- **AUROC:** Skorların kusurluyu sağlamdan ayırma başarısı; eşikten bağımsız. 1 kusursuz, 0,5 yazı tura.
- **Duyarlılık (recall):** Kusurluların ne kadarı yakalandı.
- **Özgüllük:** Sağlamların ne kadarına doğru "sağlam" dendi.
- **Kesinlik (precision):** "Kusurlu" denenlerin ne kadarı gerçekten kusurlu.
- **Dengeli doğruluk:** (duyarlılık + özgüllük) / 2.
- **F1:** Kesinlik ve duyarlılığın harmonik ortalaması.
- **Youden eşiği:** Duyarlılık + özgüllük − 1'i en büyük yapan eşik.
- **Patch / özellik vektörü:** Görüntü parçası ve onu temsil eden sayı dizisi.
- **Bellek bankası / coreset:** Normal parçaların deposu / o deponun temsil gücü korunarak küçültülmesi.
- **Isı haritası:** Görüntünün hangi bölgesinin normalden ne kadar farklı olduğunu gösteren renkli harita.
- **Aşırı uyum:** Seçimin, seçildiği verinin tesadüflerine uyması; sonucu iyimser gösterir.
- **Sızıntı:** Test verisinin eğitim ya da seçim sırasında görülmesi.
- **Ön kayıt:** Kuralı sonuçtan önce yazıp commit etmek.
- **OOD (dağılım dışı):** Modelin gördüğü verilere hiç benzemeyen girdi.
- **Mahalanobis uzaklığı:** Verinin yayılımını hesaba katan uzaklık.
- **Kovaryans / Ledoit–Wolf:** Özelliklerin birlikte nasıl değiştiği / örnek azken bunu kararlı tahmin etme yöntemi.
- **Holm düzeltmesi:** Çoklu testte şans eseri anlamlılığı önleyen düzeltme.
- **Bootstrap:** İadeli yeniden örneklemeyle belirsizlik ölçme.
- **Binom testi / Clopper–Pearson:** Hata sayısından gerçek hata oranı için sınır çıkarma.
- **Learn then Test (LTT):** Bir ayarı hata garantisiyle seçme yöntemi.
- **α / δ:** Hedef hata oranı (%1) / garantinin yanılma payı (%5, yani %95 güven).
- **E-süreci:** Her yeni gözlemle güncellenen, her an bakılabilen kanıt sayacı.
- **Süpermartingal / Ville eşitsizliği:** Ortalamada büyümeyen süreç / böyle bir sürecin bir eşiği hiç aşmama olasılığına verilen sınır.
- **Sessiz hata oranı:** Hatalı girdinin uyarısız karara dönüşme payı (bu tezde tanımlandı).
- **DoD (Definition of Done):** "Bitti" sayılma koşulları; Hakem'in 9 kontrolü.
- **AUC_norm:** Bütçe boyunca kalite eğrisinin normalize alanı.
- **Ed25519:** Mesajları imzalamak için kullanılan dijital imza algoritması.
- **RAG / CAG:** Kaynak pasajı arayıp getirme / bu aramanın önbelleği.

# Ek C — Jüri soruları ve cevap iskeletleri

1. **"Neden PatchCore'dan daha iyi değilsiniz?"**
   Yeni model iddiam yok. PatchCore'u CPU'da ve eğitimsiz kullanıp etrafına güvenlik ve denetim katmanı kurdum. Literatürün ölçmediği şeyi ölçtüm: sessiz hata. Yalın hatta %90, benim sistemimde %0.
2. **"Ajanlar olmadan da aynı doğruluğu alıyorsunuz; ajanlar gereksiz değil mi?"**
   Bunu ölçtüm; doğruluk gerçekten aynı. Ama 50 hatalı vakanın 41'ini ajan zinciri yakaladı, düz hat hiçbirini; bekçiyle 50'nin 50'si. Ajanların işi doğruluk değil güvenlik ve denetlenebilirlik. Bedeli vaka başına yaklaşık 1 saniye.
3. **"Neden LLM kullanmadınız?"**
   Muayene kararı tekrarlanabilir ve denetlenebilir olmalı. LLM aynı girdiye farklı cevap verebilir. LLM'i yalnız açıklama için isteğe bağlı tuttum; kararı değiştirmiyor.
4. **"D-BADE işe yaramadı mı?"**
   v1'de ana hipotez desteklenmedi; saklamadım. Nedenini de buldum: maliyet terimi. v2'de 2.560 kampanyada D-BADE anlamlı biçimde daha hızlı ve ucuz iyileşiyor, ama daha iyi son model bulmuyor.
5. **"Bekçiyi kural tutmadığı hâlde ürüne almanız ön kaydı çiğnemek değil mi?"**
   Hayır. Ön kayıt sonucunu değiştirmedim; raporda "alınmadı" yazıyor. Ürün kararını ölçümden sonra, gerekçesiyle ayrı bir belgede (DEC-022) verdim. Gerekçe: hata sayısı değişmedi, düşüş doğru kararların paydadan çıkmasından geldi; sessiz hata %18'den %0'a indi. Bu sayıların artık kör bir değerlendirme olmadığını da açıkça yazdım.
6. **"%1 garantiniz yok; o zaman ne garanti ediyorsunuz?"**
   Bugün %2 / %95 garantisi var. %1 için verinin yetmediğini sayıyla gösterdim: en az 299 hatasız karar gerekiyor. Sistem bu veriyi kullanımda topluyor ve 479 hatasız denetimde garantiyi kendisi veriyor. Yanlış garanti oranı simülasyonda %4,7.
7. **"Sadece MVTec AD; gerçek fabrikada çalışır mı?"**
   Bu en büyük dış geçerlilik tehdidim ve tezde açıkça yazıyor. Gelecek çalışma: MVTec AD 2 (gerçek ışık değişimi) ve Real-IAD (çok açılı çekim; planı DEC-017'de hazır).
8. **"Final testi kaç kez açtınız?"**
   Her donmuş paket için bir kez. İkinci çalıştırma sistem tarafından reddediliyor ve kaydı var. Kapsül, fayans ve fermuar için v3 ölçümü "ikinci değerlendirme" olarak işaretli.
9. **"Diş fırçası neden bu kadar kötü?"**
   Eşik yalnız 5 sağlam görüntüden seçildi; final kümesi 17 görüntü, güven aralığı 0,55–1,00. Az veri sorunu; gizlemedim.
10. **"Özgün katkınız tam olarak ne?"**
    Yöntemlerin kendisi literatürde var. Katkım bunları deterministik bir ajan zincirinde birleştirip ölçmek: GMK-1 kıyası ve sessiz hata ölçüsü, veri yetmezliği sınırının sayıyla gösterilmesi, Görüntü Bekçisi ve garantisini kullanımda kendisi toplayan sistem. Hepsi ön kayıtlı ve final testi korunarak.
11. **"Mahalanobis yerine neden basit bir parlaklık eşiği kullanmadınız?"**
    Sabit kalite eşikleri zaten vardı ve 9 vakayı kaçırdı. Mahalanobis yalnız parlaklığa değil, ürünün normal görünümünün bütününe bakıyor ve eşiği her ürüne göre kalibre ediliyor.
12. **"E-süreci yerine her gün binom testi yapsanız olmaz mıydı?"**
    Olmaz. Her gün bakıp "geçti mi?" diye sormak, sonunda şans eseri geçme olasılığını %5'in çok üstüne çıkarır. E-süreci her an bakmaya izin veren geçerli bir yöntem; simülasyonda yanlış garanti %4,7 çıktı.

# Ek D — 10 günlük çalışma planı

| Gün | Bölüm | Gün sonu hedefi |
|---|---|---|
| 1 | 1 — Büyük resim | Projeyi 30 saniyede ve yolculuğu 8 adımda anlatabiliyorum |
| 2 | 2 — Veri ve dürüstlük | Bölünmeyi ve ön kaydı örnekle anlatabiliyorum |
| 3 | 3 — Muayene modeli | PatchCore'u ve metrik farklarını anlatabiliyorum |
| 4 | 4 — Ajanlar (1. gün) | Adımlar, roller, mimari bileşenler |
| 5 | 4 — Ajanlar (2. gün) | Yönlendirme evrimi ve ablasyon sayıları; siteyi açıp bir vakayı izledim |
| 6 | 5 — D-BADE | Formülü yazıp iki yüzlü sonucu anlatabiliyorum |
| 7 | 6 — Katkılar (1. gün) | İnsan döngüde, GMK-1, garantili yönlendirme; 299 formülü |
| 8 | 6 — Katkılar (2. gün) | Bekçi ve Kendini Kanıtlayan Sistem; image_guard.py ve certification.py okundu |
| 9 | 7 — Olumsuz sonuçlar | 13 olumsuz sonucu ve 4 tehdidi sayabiliyorum |
| 10 | 8 — Demo + Ek C | 10 dakikalık demo provası; 12 jüri sorusuna sesli cevap |

**Son tavsiye:** Her bölümün sonunda soruları sesli cevapla, mümkünse birine anlat. Takıldığın yerde ilgili sonuç dosyasına dön; tezdeki her sayının kaynağı `docs/results/` klasöründe.

# Ek E — Yeni eklenenler (22 Aralık 2026)

Bu ek, kitap yazıldıktan sonra bir dış değerlendirmeye cevap olarak eklenen çalışmaları anlatır. Hiçbiri projenin yönünü değiştirmez: model, eşikler ve yönlendirme kuralı (R1d) aynı kaldı. Final teste dokunulmadı; yeni sayıların hepsi ya kayıtlı final skorlarından ya da geliştirme verisinden hesaplandı.

## E.1 Değerlendirme ne dedi, biz ne yaptık?

Değerlendirme projeye 13 alanda puan verdi. En düşük puanlar test (68), ölçeklenme (73) ve deney tasarımı (76) alanlarındaydı. Önerilerin bir kısmı zaten projede vardı ama değerlendiren kişi testleri çalıştıramadığı için görememişti:

- entegrasyon testleri gerçek PostgreSQL üzerinde koşuyor;
- iki işçinin aynı işi almaması, işçinin yeniden başlaması ve veri tabanı kopunca yeniden bağlanması test ediliyor;
- ajan imza anahtarları yenilenebiliyor;
- ürün bazında karışıklık matrisi, özgüllük, ışık sağlamlığı ve hata görselleri raporlanıyor;
- her ajan adımının süresi kaydediliyor.

Eksik olanları ekledik. Projenin yönünü değiştirecek olanları (EfficientAD, Redis, yeni veri seti) bilinçli olarak eklemedik; nedenleri E.9'da.

## E.2 Sürekli entegrasyon (CI) ve test kapsamı

**Ne demek?** CI, kod GitHub'a her gönderildiğinde testlerin temiz bir bilgisayarda otomatik çalışmasıdır. "Benim bilgisayarımda çalışıyor" ile "her yerde çalışıyor" arasındaki farkı kapatır.

- GitHub Actions iki iş çalıştırır:
  - Python: kod denetimi (ruff) ve testler; testler gerçek PostgreSQL ile, compose dosyasındaki aynı veri tabanı üzerinde çalışır.
  - Arayüz: tsc, vitest ve vite build.
- **Test kapsamı (coverage):** testler çalışırken kodun hangi satırlarının gerçekten çalıştığını ölçer. Sonuç **%80** (7.972 satırın yaklaşık 6.400'ü). Hiç test edilmeyen iki dosya var: komut satırı (`cli.py`) ve gerçek modelle vaka analizi (`patchcore_case.py`).
- Ham MVTec verisi lisans ve boyut yüzünden GitHub'da yok. Bu veriye bakan 3 test GitHub'da gerekçesi yazılarak atlanır; senin bilgisayarında çalışır.
- Test sayısı: **384 Python + 33 arayüz testi**.

**Okunacak dosyalar:** `.github/workflows/ci.yml`, README'deki CI rozeti.

## E.3 Mimari bağımlılık testi

**Ne demek?** Katmanlı bir sistemde alt katmanlar üst katmanları bilmemelidir. Örneğin model kodu (vision) veri tabanını ya da API'yi import etmemelidir. Aksi halde parçalar birbirine dolanır ve değiştirilemez hale gelir.

- `tests/unit/test_architecture.py` bütün kaynak kodu okur ve 9 katman kuralını denetler. Fonksiyonların içindeki importlar da sayılır.
- Test ilk çalıştığında **gerçek bir ihlal buldu:** model kaydı, işçi sürecindeki bir yardımcı fonksiyonu kullanıyordu. Bu fonksiyon model katmanına taşındı (`AnalyzerPaths.from_settings`); davranış değişmedi.
- Tek izinli istisna, gerekçesiyle yazıldı: şema dışa aktarıcısı Hakem raporunun şemasını okur.

**Okunacak dosya:** `docs/architecture_components.md` → "Katman kuralları".

## E.4 İşletim ve güvenlik eklemeleri

| Ekleme | Sade anlatım |
|---|---|
| `/api/health/live` | "Süreç ayakta mı?" Veri tabanına bakmaz. |
| `/api/health/ready` | "İş almaya hazır mı?" Veri tabanı ve şema kontrol edilir; ajan sürecinin (worker) açık olup olmadığı da yazılır. |
| `X-Request-ID` | Her isteğe bir kimlik verilir. Bir hatayı loglarda baştan sona izlemeyi sağlar. |
| JSON log (`ADAPT_LOG_FORMAT=json`) | Loglar makinenin okuyabileceği tek satırlık kayıtlar olur; merkezi log sistemine aktarılabilir. |
| API anahtarı (`ADAPT_API_KEY`) | Ayarlanırsa veri değiştiren istekler anahtar ister. Varsayılan kapalı; demo değişmez. |
| İstek sınırı | Aynı kaynaktan dakikada en fazla 240 yazma isteği; aşılırsa "429: çok fazla istek". |
| Dekompresyon bombası koruması | Küçük dosya boyutunda ama milyarlarca pikselden oluşan bir görüntü belleği doldurabilir. Pillow bunu fark ediyordu, ama hatası yakalanmıyordu; artık görüntü reddedilip vaka durduruluyor. **Bu gerçek bir açıktı.** |
| Tahmindeki model izi | Her tahmin kaydına model sürümü (v3.2), banka anahtarı ve bankanın SHA-256 özeti yazılır. "Bu karar hangi modelle verildi?" sorusu sonradan kanıtlanabilir. |

**Okunacak dosyalar:** `src/adapt_vision/interfaces/guards.py`, `src/adapt_vision/logging_setup.py`, `tests/integration/test_ops_api.py`, `tests/unit/test_hardening.py`.

## E.5 Güven aralıkları ve MCC

**Güven aralığı ne demek?** 0,979 tek bir sayıdır. Aynı deney başka görüntülerle tekrarlansa sonuç biraz değişirdi. %95 güven aralığı, sonucun büyük olasılıkla hangi aralıkta olacağını gösterir. **Bootstrap** ile hesaplandı: görüntüler 2.000 kez yerine koyarak yeniden seçildi ve ölçü her seferinde yeniden hesaplandı. Her üründe sağlam ve kusurlu görüntüler ayrı ayrı seçildi (tabakalı).

**MCC ne demek?** Matthews korelasyon katsayısı, −1 ile +1 arasında bir ölçüdür ve karışıklık matrisinin dört hücresine de bakar. Kusurlu görüntüler sağlamlardan çok fazla olduğunda doğruluk yanıltabilir; MCC yanıltmaz. 1 kusursuz, 0 rastgele demektir.

| Ölçü (15 ürün, 688 final görüntüsü) | Değer | %95 güven aralığı |
|---|---:|---|
| AUROC | 0,979 | [0,960; 0,993] |
| Dengeli doğruluk (ürün ortalaması) | 0,940 | [0,918; 0,961] |
| Dengeli doğruluk (bütün görüntüler toplanarak) | 0,953 | [0,936; 0,968] |
| F1 | 0,966 | [0,955; 0,976] |
| **MCC** | **0,880** | [0,847; 0,915] |

- **İki dengeli doğruluk neden farklı?** Model kartındaki %94,0 ürünlerin ortalamasıdır; her ürün eşit ağırlıktadır. %95,3 ise bütün görüntüler tek havuzda toplanarak hesaplanır. İkisi de doğrudur; jüri sorarsa farkı böyle anlat.
- **En zayıf ürünler (MCC):** diş fırçası 0,207 [−0,251; 0,609], hap 0,712, vida 0,778. Diş fırçasında yalnız 17 final görüntüsü var; aralığın bu kadar geniş olması, bu ürün hakkında kesin bir şey söylenemeyeceğini gösterir.
- **Kesinlik–duyarlılık eğrileri:** 15 ürün tek şekilde gösterildi; kırmızı nokta dondurulmuş eşiğin eğri üstündeki yeri.
- **Sınır:** aralık yalnız görüntü örneklemesinin belirsizliğini içerir; eşik seçimi belirsizliği dahil değildir.

**Okunacak dosyalar:** `docs/results/metrics_ci.md`, `docs/results/figures/pr_curves.png`.

## E.6 İkinci model: PaDiM karşılaştırması (DEC-023)

**Neden?** "Neden PatchCore?" sorusuna şimdiye kadar tek cevabımız, MobileNetV3 (v1) ile yaptığımız karşılaştırmaydı. Literatürün standart ikinci eğitimsiz yöntemi PaDiM eksikti.

**Nasıl?** Proje kuralına uyuldu: önce ön kayıt yazıldı ve commit edildi, sonra ölçüldü.
- İki model de **aynı WideResNet-50-2 özelliklerini** kullanır; fark yalnız karar başlığındadır:
  - **PatchCore:** her patch'i bellek bankasındaki en yakın normal patch'le karşılaştırır, konuma bakmaz;
  - **PaDiM:** her patch *konumu* için normal görüntülerden bir ortalama ve kovaryans öğrenir; skor Mahalanobis uzaklığıdır.
- Ayarlar önceden sabitlendi: 100 rastgele boyut ve ε = 0,01. Hiçbir ayar aranmadı.
- Ölçüm yalnız dev_confirm'de (342 görüntü) yapıldı. Sonuç ne çıkarsa çıksın ürün değişmeyecekti.

**Sonuç:**
- Ortalama AUROC farkı (PatchCore − PaDiM) **+0,090**, %95 güven aralığı **[+0,057; +0,125]**. Aralık sıfırı içermediği için fark anlamlıdır.
- PatchCore **8 üründe önde, 7 üründe eşit, hiçbirinde geride değil.**
- En büyük farklar parçanın konumu ve yönü değişen ürünlerde: vida 0,985'e karşı **0,400**, kapsül 0,971'e karşı 0,695, ızgara 0,975'e karşı 0,750.
- **Neden?** PaDiM "bu konumda normalde ne olur" diye öğrenir. Vida her fotoğrafta farklı açıda durursa aynı konumdaki normal görüntüler de birbirine benzemez. PatchCore konumdan bağımsız karşılaştırdığı için etkilenmez.
- PaDiM'in karar başlığı yaklaşık 4 kat hızlıdır (26 ms'ye karşı 100 ms). Ama özellik çıkarma zaten görüntü başına yaklaşık 250 ms sürdüğü için bu fark önemsizdir.

**Okunacak dosyalar:** `docs/decisions/DEC-023-padim-comparison-preregistration.md`, `docs/results/padim_comparison.md`.

## E.7 D-BADE ve klasik optimizasyon yöntemleri

**Soru:** "D-BADE'i Optuna/TPE veya Bayesçi optimizasyon gibi güçlü klasik yöntemlerle karşılaştırdınız mı?"

**Cevabın özü:** Bu deney düzeninde klasik yöntemler rastgele aramayla aynı davranır. Rastgele arama (B1) ise zaten ölçüldü.
- Eylem kataloğu yalnız **6 eylem**; bütçe kampanya başına **en fazla 4 denemeye** yetiyor (2.560 kampanyanın hiçbiri 4'ü geçmedi).
- **TPE** ilk 10 denemeyi rastgele seçer, sonra öğrenmeye başlar; 4 denemede hep rastgeledir.
- **Bandit (UCB1)** önce her eylemi bir kez dener (6 deneme); 4'te bu aşama bitmez.
- **Gauss süreçli Bayesçi optimizasyon** başlangıç tasarımında bütçeyi tüketir.
- D-BADE'in farkı: her kampanyaya **önceki kampanyalardan öğrenilmiş öncüllerle** ve **görüntünün kalite sinyaliyle** başlar. Klasik yöntemler her kampanyaya sıfırdan başlar.

| D-BADE − rastgele arama | Fark | %95 güven aralığı |
|---|---:|---|
| Arama verimliliği (AUC_norm) | +0,013 | [+0,010; +0,017] (anlamlı) |
| Bütçe sonundaki AUROC kazancı | +0,001 | [−0,003; +0,005] (fark yok) |
| Ortalama harcama | 9,8 sn | rastgele aramada 18,3 sn |

**Jüriye cümle:** "D-BADE aynı sonuca yaklaşık yarı maliyetle ve daha erken ulaşıyor; katkısı doğruluk değil arama verimliliği. Klasik yöntemlerin öğrenebileceği büyüklükte bir eylem alanı ileri çalışma."

**Okunacak dosya:** `docs/results/dbade_vs_classical.md`.

## E.8 Ajan başına süre ve hata oranı

- `agent_results` tablosundaki kayıtlardan her ajanın çağrı sayısı, başarısızlık oranı, medyan ve %95'lik süresi çıkarıldı.
- **Günlük kullanımda (156 iş) denetim ve kontrol katmanı toplam sürenin yalnız %2,0'ını alır.** Bu katman bütünlük, kalite, bölüm koruması, şema, imza, Hakem, yönlendirme ve raporlamadan oluşur. Sürenin geri kalanı, ajan olmasa da yapılacak model işidir (banka, eşleştirme, ısı haritası, kopya taraması).
- Hata enjeksiyonu verisinde bu pay %18,6'dır. Orada model önbellekten çalıştığı için kendi işi çok kısa sürer.
- Bir ajanın "başarısız" görünmesi hata enjeksiyonu verisinde çoğunlukla görevini yaptığı anlamına gelir; örneğin Bütünlük Denetçisi bozuk dosyayı durdurmuştur.
- **Jüriye cümle:** "Ajanlar sessiz hatayı %90'dan %0'a indiriyor ve bunun süre bedeli yaklaşık %2."

**Okunacak dosya:** `docs/results/agent_metrics.md`.

## E.9 Belgelerdeki düzeltmeler ve ölçeklenme planı

- **Sürüm:** model kartı "etkin sürüm v3.1" diyordu; doğrusu **v3.2**. Model aynıdır; v3.1 ve v3.2 yalnız yeni final sonuçlarını kayda ekler.
- **Ajan sayısı:** 28 ajan, 28 masa. Ofiste ajan olmayan 2 istasyon daha var (İnsan Onay Masası ve Deney Sunucusu); bu yüzden 30 çalışma noktası görünür.
- **Ölçeklenme planı** (`docs/scaling_plan.md`) tek makineden çok makineye geçişi anlatır:
  - **Zaten hazır olanlar:** veri tabanındaki iş kuyruğu birden çok işçiyle çalışabiliyor, adım sonuçları kalıcı, sağlık kontrolleri ve JSON log var.
  - **Eklenmesi gerekenler:** ortak dosya deposu ve çok sunuculu istek sınırı.
  - **Ertelenenler:** Redis ve çok makineli yük testi.
- **Bilinçli olarak eklenmeyenler:**
  - EfficientAD: eğitim ve GPU ister, tezin "eğitimsiz ve CPU'da çalışır" iddiasıyla çelişir;
  - Redis ve ayrı çıkarım servisi: mimariyi değiştirir;
  - diş fırçası ve ağır aydınlatma iyileştirmesi: modeli değiştirmek gerekir;
  - gerçek kamera verisi: elimizde yok.

## E.10 Kendini sına

1. CI nedir ve bu projede hangi kontrolleri çalıştırır? Ham veri gerektiren testler GitHub'da ne olur?
2. Test kapsamı %80 ne demek? Hangi iki dosya hiç test edilmiyor?
3. Mimari bağımlılık testi ne buldu ve nasıl düzeltildi?
4. Canlılık ile hazırlık kontrolünün farkı nedir? Worker kapalıyken hazırlık ne söyler?
5. Dekompresyon bombası nedir, neden gerçek bir açıktı?
6. MCC'yi bir cümleyle anlat. Genel MCC ve aralığı kaç?
7. Model kartındaki %94,0 ile raporlardaki %95,3 neden farklı?
8. Diş fırçasının güven aralığı neden bu kadar geniş?
9. PaDiM ile PatchCore'un farkı nedir? Fark kaç ve aralık nedir? Vida neden 0,400?
10. TPE neden bu deneyde rastgele aramayla aynıdır? D-BADE'in rastgele aramaya karşı neyi anlamlı, neyi anlamsız?
11. Denetim katmanının süre payı kaç? Bunu jüriye nasıl bir cümleyle söylersin?
12. Değerlendirmenin hangi önerilerini bilinçli olarak uygulamadık, neden?

# Ek F — Web sitesini anlatmak

Bu ek, sitenin her ekranını jüriye nasıl anlatacağını gösterir. Her ekran için üç şey var:
- **Ne görüyoruz:** ekrandaki parçalar, yukarıdan aşağıya.
- **Ne anlama geliyor:** o parçanın arkasındaki fikir; kitabın hangi bölümüne bağlandığı.
- **Jüriye cümle:** sunumda söyleyebileceğin hazır bir cümle.

Görüntüler 22 Aralık 2026'da gerçek siteden alındı. Vaka örnekleri, Bölüm 4.7'deki ajan ablasyonu deneyinin ayrı veri tabanından geliyor; asıl veri tabanına ve final teste dokunulmadı.

## F.1 Her sayfada aynı olan üst çubuk

- **Dört sekme:** Muayene, Ajanlar, Deneyler, Proje. Sunumda bu sırayla değil, Bölüm 8.2'deki sırayla gezersin.
- **Sağ üstteki yeşil rozet ("Sunucuya bağlı"):** Arayüz sunucudan canlı olay alıyor demektir. Yanında "yoklama" yazıyorsa canlı akış yerine 2 saniyede bir sorulan yedek yöntem kullanılıyordur; görüntü alırken bu kullanıldı.
- **Sarı şerit ("Ajan süreci kapalı"):** Worker çalışmıyor; yeni vaka analiz edilemez. Eski vakalar ve bütün sonuçlar yine görünür. Sunumdan önce bu şeridin **olmadığından** emin ol (worker'ı başlat). Görüntülerde şerit var, çünkü bunlar yalnız okuma amacıyla alındı.

## F.2 Muayene sayfası: otomatik karar alan bir vaka

![Otomatik karar alan vaka](site_anlatimi/01_vaka_otomatik.jpg)

**Ne görüyoruz (soldan sağa, yukarıdan aşağıya):**
1. **Yeni vaka paneli (sol üst):** Ürün filtreleri (Şişe, Kablo…) ve "Sağlam / Kusurlu" filtresi. Altta 202 görüntülük galeri: 135 kusurlu, 67 sağlam. Bir görüntü seçip "Vaka oluştur ve analiz et" dersin.
2. **Vaka başlığı:** Vaka adı, kimliği, zamanı ve **durum rozeti**. Yeşil "Otomatik karar (net vaka)", sarı "İnsan incelemesi bekliyor", kırmızı "Analiz başarısız".
3. **Orijinal görüntü (solda):** Altındaki yazı görüntünün boyutunu ve **veri seti etiketini** gösterir ("kusurlu: kirlenme"). Bu etiket yalnız demo için yazılır; **model bunu görmez**.
4. **Isı haritası (sağda):** Mavi normal, kırmızı normalden en farklı bölge. Burada kırmızı bölge şişenin içine uzanan kirle aynı yerde.
5. **Karar kutusu (yeşil):** "Otomatik karar: kusurlu. Oran 2,44, sınırdan uzak ve modeller aynı tarafta." Yani R1d kuralının hiçbir koşulu tetiklenmedi.
6. **Açıklama kutusu:** Skoru, eşiği ve ısı haritasındaki bölgeyi Türkçe cümleyle anlatır. Altında "Kaynak: şablon (LLM yok)" yazar. Kararı değiştirmez.
7. **Anomali skoru çubuğu:** "Model kararı: KUSURLU" ve "Veri seti etiketi: kusurlu → doğru karar". Renkli çubukta kesikli çizgi **eşik** (0,609), beyaz işaret **skor** (1,485). İşaret çizginin ne kadar uzağındaysa karar o kadar net.
8. **İnceleme düğmeleri (sağ alt):** "Onayla: model kararı doğru", "Ek kanıt iste: emin değilim", "Reddet: model kararı yanlış". Otomatik vakada bile insan kararı sonradan düzeltebilir.
9. **Otomatik karar garantisi kartı (sol alt):** F.7'de ayrıca anlatılıyor.

**İnce nokta:** Vakanın adı "bottle_clean_6", ama görüntü kusurlu. Buradaki "clean", ablasyon deneyinde **dosyaya hata enjekte edilmediği** anlamına gelir; görüntünün kendisi MVTec'teki kusurlu bir şişedir. Jüri sorarsa böyle açıkla.

**Jüriye cümle:** "Model skoru eşiğin 2,4 katı, iki model aynı fikirde, kalite sorunu yok; bu yüzden vaka insana gitmeden otomatik karar aldı. Isı haritası kusurun yerini, açıklama kutusu da nedenini gösteriyor; ikisi de kararı değiştirmiyor."

## F.3 Sınıra yakın vaka: karar insana bırakılıyor

![İnsana yönlendirilen vaka](site_anlatimi/02_vaka_insana.jpg)

**Ne görüyoruz:**
- Sağlam bir fındık. Model doğru karar vermiş: "Model kararı: SAĞLAM", etiket de sağlam.
- Ama skor 0,766, eşik 0,852; **oran 0,90**. Bu, 0,85–1,15 bandının içinde.
- Bu yüzden sarı kutu: **"İnsana yönlendirildi: kararı sen ver. Oran 0,90, sınıra yakın."**
- Sağ altta başlık "İnsan Onay Masası: kararı sen ver" olur ve vaka sen karar verene kadar bekler.

**Ne anlama geliyor:** Model haklı olsa bile skor eşiğe çok yakınsa karar **kırılgandır**: görüntü biraz farklı çekilseydi karar değişebilirdi. Sistem bu durumda kararı kendisi vermez (Bölüm 4.6, R1 kuralı; Bölüm 6.1).

**Jüriye cümle:** "Model burada doğru, ama eşiğe çok yakın. Sistem doğru olup olmadığını bilemez; bildiği tek şey kararın kırılgan olduğu. Bu yüzden insana soruyor. Ölçümde bu kural modelin 14 hatasından 13'ünü insana gönderdi."

## F.4 Görüntü Bekçisi'nin yakaladığı vaka

![Bekçinin yakaladığı karanlık şişe](site_anlatimi/03_vaka_bekci.jpg)

**Ne görüyoruz:**
- Bilerek çok karartılmış bir şişe görüntüsü. Isı haritası neredeyse her yeri sarı-turuncu gösteriyor: model bütün görüntüyü "normalden farklı" buluyor.
- Skor eşiğin 1,68 katı, yani sınırdan uzak.
- Buna rağmen sarı kutu: **"Görüntü Bekçisi: görüntü bu ürünün normal çekimlerine benzemiyor (ışık, kontrast, ürün ya da çekim düzeni farklı olabilir)."**
- Açıklama kutusu da aynı nedeni söylüyor: "Bu yüzden karar sana bırakıldı."

**Ne anlama geliyor:** Eski kuralda (R1b) bu görüntü **uyarısız otomatik karar** almıştı. Bu, GMK-1'deki 9 sessiz hatadan biriydi. Bekçi, görüntünün ürünün normal çekimlerinden ne kadar uzak olduğunu Mahalanobis uzaklığıyla ölçtü ve bayrak koydu (Bölüm 6.4).

**Jüriye cümle:** "Model burada emin görünüyor: oran 1,68. Ama görüntünün kendisi bozuk; böyle bir girdiye verilen kararın anlamı yok. Bekçi bunu fark edip vakayı bana gönderdi. Sessiz hata oranı bu sayede %18'den %0'a indi."

## F.5 Vaka sayfasının alt kısmı: kanıt, öneri ve Hakem

![Kanıt kutusu ve Hakem'in 9 kontrolü](site_anlatimi/04_kanit_ve_hakem.jpg)

Vaka sayfasında aşağı indikçe sırayla şunlar gelir:
1. **"Bu modelin şişe için ölçülmüş başarısı":** Aynı eşikle dev_confirm ve final testteki AUROC, dengeli doğruluk, duyarlılık, özgüllük ve görüntü sayısı. Vakanın hangi ürünle ilgili olduğuna göre değişir.
2. **Karışıklık matrisi (görüntünün üstü):** O ürünün final sonuçları. Şişe için 25 doğru kusurlu, 8 doğru sağlam, hiç hata yok. Altında piksel düzeyindeki ölçüler (P-AUROC 0,987).
3. **"Kanıt ve öneri: her iddianın dayanağı" (sol):**
   - "Skor 1,48, eşiğin üstünde": dayanağı bu vakada ölçülen araç sonucu.
   - "Önceden eğitilmiş ağ özellikleriyle en yakın komşu karşılaştırması…": dayanağı PatchCore makalesinden alınmış bir pasaj, lisansıyla birlikte.
   - Dayanağı bulunamayan iddia "kanıt yok" diye gösterilir; **kaynak uydurulmaz**.
4. **Raporlayıcı'nın inceleme önceliği önerisi (kırmızı kutu):** "Öncelik yüksek: ısı haritasındaki bölgeye bakılması önerilir." Bu bir **öneridir**; makineye komut göndermez.
5. **Hakem (sağ):** "DoD karşılandı (9/9)". Her satır Bölüm 4.4'teki 9 kontrolden biridir ve altında sayısı yazar: 23/23 adım, 21 mesaj, 21/21 imza geçerli, 2 dosya, 24 görev devri.
6. **Yönlendirici ve Veri Uzmanı kutuları:** Hangi ek uzmanların neden çağrıldığı ya da çağrılmadığı ve görüntünün kalite ölçümleri (keskinlik, parlaklık, kontrast).

**Jüriye cümle:** "Hakem başka ajanların özetine güvenmez. İmzaları yeniden doğrular, dosya özetlerini yeniden hesaplar ve sonra 'bitti' der. Kanıt kutusundaki her iddianın bir dayanağı var; bulamazsa 'kanıt yok' yazar."

## F.6 Ajan izi: kim, ne yaptı, ne kadar sürdü

![Bir vakanın ajan izi](site_anlatimi/05_ajan_izi.jpg)

- Vaka sayfasının en altında. Vakanın **bütün adımları**, sırayla: işin sahiplenilmesi, vaka kabulü, bütünlük, split, kalite, kopya, banka, özellik, skor, ısı haritası, kapılar, Denetçi, yönlendirme, kanıt, rapor, Hakem ve kapanış.
- Her satırda: ajanın adı, adımın adı, ne bulduğu ve **kaç milisaniye sürdüğü**. Bu vakada en uzun adım ısı haritası (396 ms); denetim adımlarının çoğu 0–37 ms.
- **"Eski kayıt" notu:** Bazı satırlarda "Koordinatör (eski kayıt: Kuyruk Sorumlusu)" yazar. Bu vaka iki rol birleştirilmeden önce çalıştırıldı (DEC-019). Kayıt değiştirilmez; yalnız bugünkü adı da gösterilir.

**Jüriye cümle:** "Bu liste denetim izinin kendisi. Her satır imzalı bir mesajdan geliyor. Bir kararın neden verildiğini sonradan adım adım gösterebiliyorum. Denetim adımları milisaniyeler sürüyor; asıl süre ısı haritası ve skor gibi model işinde."

## F.7 Otomatik karar garantisi kartı

![Garanti kartı](site_anlatimi/06_garanti_karti.jpg)

**Ne görüyoruz:**
- **"Garanti için 479 hatasız denetim daha gerekli."**
- **Laboratuvar:** 137 otomatik karar, 1 hata (dev_confirm başlangıcı).
- **Kullanımda:** 0 denetim tamamlandı, 0 hata, 0 denetim bekliyor.
- **Kanıt E = 0,71** (garanti eşiği 20).
- En altta hedef: otomatik kararların hata oranı %1'in altında, %95 güvenle. Otomatik kararların %10'u rastgele denetime seçilir.

**Ne anlama geliyor:** Bu, Bölüm 6.5'teki Kendini Kanıtlayan Sistem'in arayüzdeki yüzü. Vaka listesinde denetime seçilen vakalarda "Rastgele denetim" rozeti görünür. Onayladıkça kanıt büyür, bir hata kanıtı sert düşürür.

**Jüriye cümle:** "Bugün %1 garantisi veremiyorum ve kart bunu açıkça söylüyor. Kart, garantiye ulaşmak için kaç hatasız denetim gerektiğini de söylüyor. Kanıta her an bakılabiliyor; bu, istatistiksel geçerliliği bozmuyor."

## F.8 Ajanlar sayfası: 3D ofis

![Ajanlar sekmesi, 3D ofis](site_anlatimi/07_ajanlar_ofis.jpg)

**Ne görüyoruz:**
- **Üst çubuk:**
  - Modlar: **Canlı** (gerçek ajanlar, gerçek iş), **Gerçek kayıt** (geçmiş bir vakanın kaydını yeniden oynatır; hız 1×, 2×…), **Sentetik demo** (etiketli örnek akış; worker kapalıyken de gösterilebilir).
  - Görünüm: "Tüm ofis" ya da "Yalnız çalışanlar"; "3D", "Düşük güç" ya da "2D liste".
  - Sağda saniyedeki kare sayısı (FPS) ve üst sınırı (30). Görüntüde 1 FPS yazıyor, çünkü görüntü ekransız (headless) bir tarayıcıda alındı; normal tarayıcıda daha yüksek olur.
- **Ofis:** Beş renkli departman ve masalarındaki ajanlar:
  - Veri Güvenilirliği (yeşil, 6): Bütünlük Denetçisi, Split Bekçisi, Kalite Ölçümcüsü, Tekrar Avcısı, Lineage Kayıtçısı, Veri Uzmanı;
  - Koordinasyon Merkezi (mavi, 5): Koordinatör, Yönlendirici, Raporlayıcı, Bütçe Sorumlusu, Oturum Yöneticisi;
  - Görsel Analiz (turuncu, 6): Banka Sorumlusu, Özellik Çıkarıcı, Patch Eşleştirici, Isı Haritası Uzmanı, Görsel Analist, Hata Analisti;
  - Araştırma ve Deney (mor, 6): Kampanya Yöneticisi, Deney Planlayıcı, Koşul Tasarımcısı, Maliyet Tahmincisi, Seçici Uzmanı, D-BADE Karar Uzmanı;
  - Kanıt ve Doğrulama (kırmızı, 5): Şema Kapısı, Denetçi, İzin Kapısı, Kanıt Araştırmacısı, Kabul Hakemi.
- **İki istasyon:** İnsan Onay Masası (ortada) ve Deney Sunucusu (mor bölümde). Bunlar ajan değil; bu yüzden 28 ajan ama 30 çalışma noktası var.
- **Masa etiketleri:** her ajanın son durumu ("Tamamladı", "Boşta"…).
- **Sağ panel:**
  - "Şu an çalışanlar";
  - "Seçili ajan": bir ajana tıklayınca ne yaptığı ve görevi;
  - "Departmanlar": tıklayınca kamera o departmana gider;
  - "Olay akışı": arka uçtan gelen gerçek olaylar, numarası ve saatiyle.
- **Alttaki renk açıklaması:** çalışıyor, görev aldı, bekliyor, tamamladı, hata, boşta; taşınan dosya görev devri demek.

**Ne anlama geliyor:** Ofis bir süs değil, olay akışının görsel hâlidir. Her animasyon arka uçtaki gerçek bir olaydan gelir; sahne durum uydurmaz.

**Jüriye cümle:** "Muayene sekmesinde açtığım vakayı burada canlı izliyoruz. Bir ajan çalışırken masası yanar, iş bitince bir sonraki ajana dosya taşınır. Bu dosya, görev devrinin kendisi. Sağdaki olay akışı aynı şeyi yazıyla gösteriyor."

## F.9 Deneyler sayfası: D-BADE

![Deneyler sekmesi](site_anlatimi/08_deneyler.jpg)

**Ne görüyoruz:**
- **Başlık kartı:** "Bozulmuş görüntüde hangi düzeltme önce denenmeli?" ve dört sayı:
  - 72/72 kampanya tamamlandı;
  - 8 seçici × 3 koşul × 3 seed;
  - D-BADE ortalama 9,4 saniye harcadı, sabit sıra 20,5;
  - ana karşılaştırma **"Belirsiz"** (fark +0,0089, Holm p 0,56).
- **Çalışma oturumu (sol):** Deney kampanyaları yalnız açık bir oturumda çalışır (en çok 60 dakika). "Oturum başlat / Duraklat / Sürdür / Kapat" düğmeleri. Vaka analizi oturum beklemez.
- **Yeni deney kampanyası:** Seçici (yöntem), koşul (bozulma), ürün ve seed seçilip sıraya alınır. Her aday bir kabul kapısından geçer: en az +0,005 kazanç ve temiz görüntülerde en fazla 0,01 düşüş.
- **Veri sağlığı:** Veri Uzmanı her ürünü tarar: taranan görüntü, karantina, bölümler arası çakışma. Engelleyici bir sorun varsa o üründe deney açılmaz.
- **Ön kayıtlı deney matrisi:** "protocol_v1 dondurulmuş, bütünlük sağlam" rozeti ve dosyanın özeti. Altında **seçici özeti** tablosu: her seçici için AUC_norm, son AUROC, kazanç, harcama, aday ve kabul sayısı.
- **Ön kayıtlı karşılaştırmalar grafiği:** Her satır bir karşılaştırma. Kırmızı nokta ortalama fark, yatay çizgi %95 güven aralığı. Çizgi 0'ı (dikey kesikli çizgiyi) kestiği için fark anlamlı değil. Altındaki kutu bunu açıkça yazar.
- **Kampanyalar listesi ve kampanya ayrıntısı:** Seçilen kampanyanın başlangıç ve en iyi AUROC'u, kazancı, maliyeti, durma nedeni ve **kalite–maliyet eğrisi**. Eğri, harcanan bütçeye göre ulaşılan en iyi kaliteyi gösterir.

**Önemli:** Bu sayfa **v1 matrisini** (DEC-007, kapsül, 72 kampanya) gösterir ve sayıları dev_search ölçümüdür. v1'in final sonucu (−0,039) `final_findings.md`'de, genişletilmiş v2 (2.560 kampanya) `dbade_v2_findings.md`'de. Jüri "v2 nerede?" diye sorarsa böyle söyle.

**Jüriye cümle:** "Bu sayfa olumsuz sonucu saklamıyor; ana karşılaştırmanın üstünde 'Belirsiz' yazıyor. Kurallar sonuç görülmeden donduruldu ve özetle kilitlendi. v2'de deney 2.560 kampanyaya genişletildi. Orada D-BADE aynı kaliteye anlamlı biçimde daha ucuz ulaşıyor, ama daha iyi son model bulmuyor."

## F.10 Proje sayfası: tezin tek sayfalık özeti

![Proje sekmesi](site_anlatimi/09_proje.jpg)

**Ne görüyoruz:**
- **"Bu proje ne yapıyor?"** Bir paragraf ve beş adım: fotoğraf seçilir, veri ekibi denetler, görsel analiz skor ve ısı haritası üretir, kanıt ekibi kaynak bulur, son karar gerekirse insanındır.
- **Altı kart:**
  - 0,979: 15 ürünün final ortalama AUROC'u;
  - %94,0: ortalama dengeli doğruluk;
  - 28 ajan, 5 departman;
  - 9/9 mimari bileşen canlı doğrulandı;
  - 5.354 görüntü, 15 ürün;
  - 23 ön kayıtlı karar kaydı.
- **"Muayene modeli v3":** 0,979 / %94,0 / %93,6 (ortalama düz doğruluk) ve **ürün başına dengeli doğruluk çubukları**. Diş fırçası tek kırmızı çubuk (%60,8); dikey ince çizgi %90 düzeyi.
- **Genişletilmiş metrikler:** 15 ürün toplamı karışıklık matrisi (476 / 26 / 8 / 178), kesinlik %98,3, duyarlılık %94,8, özgüllük %95,7, F1 0,966; altında piksel düzeyi ölçüler (dev_confirm).
- **Görsel analiz (aşağıda):** Her ürün için sağlam örnek, kusurlu örnek, gerçek kusur maskesi ve v3 ısı haritası yan yana; skorları ve eşikleri yazılı.

**Ne anlama geliyor:** Proje sekmesi tezin özetidir. Her sayı kayıtlı bir sonuç dosyasından gelir ve hangi karar belgesine dayandığı yazılıdır (DEC-010, DEC-013, DEC-014). Zayıf ürün gizlenmez, kırmızıyla gösterilir.

**Jüriye cümle:** "Buradaki her sayı kayıtlı bir dosyadan geliyor; final her ürün için bir kez açıldı. 15 üründen 14'ünde dengeli doğruluk %90'ın üstünde. Diş fırçası zayıf, çünkü eşiği 5 sağlam görüntüyle seçildi; bunu saklamadım, kırmızıyla gösteriyorum."

## F.11 Sunumda ekran başına tek cümle

| Ekran | Tek cümle |
|---|---|
| Proje | "Tezin özeti: final AUROC 0,979, 28 ajan, 23 ön kayıtlı karar; her sayı bir dosyadan geliyor." |
| Muayene, net vaka | "Model emin ve kalite sorunu yok; otomatik karar. Isı haritası kusurun yerini gösteriyor." |
| Muayene, sınıra yakın vaka | "Karar kırılgan olduğu için sistem bana soruyor." |
| Muayene, bekçi vakası | "Girdi bozuk; model emin görünse de karar bana bırakılıyor." |
| Kanıt ve Hakem | "Her iddianın dayanağı var; Hakem imzaları yeniden doğrulayıp 9/9 diyor." |
| Ajan izi | "Kararın denetim izi: kim, ne yaptı, kaç milisaniye sürdü." |
| Garanti kartı | "Garanti yok ve sistem bunu söylüyor; 479 hatasız denetimde garantiyi kendisi verecek." |
| Ajanlar | "Aynı vakayı 3D ofiste canlı izliyoruz; her hareket gerçek bir olay." |
| Deneyler | "D-BADE'in ön kayıtlı matrisi; olumsuz sonuç 'Belirsiz' diye yazıyor." |

**Görüntü dosyaları:** `docs/site_anlatimi/` klasöründe. Sunumdan önce bunları yedek olarak slayta koy (Bölüm 8.3).

# Ek G — Cevap anahtarı

Bu ek, Bölüm 1–8'in ve Ek E'nin sonundaki "Kendini sına" sorularını cevaplar. Nasıl kullanmalı:
1. Önce soruyu kitabı kapatıp **sesli** cevapla.
2. Sonra buradaki cevapla karşılaştır. Sayılar ve nedenler aynı mı?
3. Ezberleme; kendi cümlenle söyle. Jüri aynı soruyu başka kelimelerle sorar.

Her sayı kitabın ilgili bölümünden ve `docs/results/` dosyalarından gelir.

## G.1 Bölüm 1 — Büyük resim

**1. Projeyi 30 saniyede anlat.**
"Fabrikada ürün fotoğraflarında kusur arayan bir sistem kurdum. Muayene modeli PatchCore: yalnız sağlam örneklerden 'normal'i öğreniyor, model eğitimi ve GPU gerektirmiyor, sıradan bir bilgisayarda çalışıyor. MVTec AD'nin 15 ürününde final AUROC 0,979. Modelin etrafında 28 deterministik ajan var: dosyayı, görüntü kalitesini ve veri sızıntısını denetliyor, her adımı imzalayıp kaydediyor, emin olmadığında insana soruyor. Katkım doğruluk değil güvenilirlik. Bozuk ya da kötü çekilmiş bir girdinin uyarısız karara dönüşme oranını %90'dan %0'a indirdim. Ayrıca otomatik kararlar için istatistiksel garantiyi kullanım sırasında kendisi toplayan bir mekanizma kurdum."

**2. Neden "en doğru model" iddiası kurmuyoruz? Üç iddiamız ne?**
- Çünkü değiliz. Bizim final ortalamamız 0,979; literatürde PatchCore 99,1, SimpleNet 99,6 raporluyor. Bizimki kendi kilitli bölmemizde ölçüldüğü için sayılar yan yana durur ama doğrudan yarıştırılamaz.
- Üç iddia:
  - **güvenilirlik:** hatalı girdi sessizce karara dönüşmez; emin değilse insana sorar; garanti veremiyorsa bunu söyler;
  - **tekrarlanabilirlik:** aynı girdi aynı sonucu verir (3/3 yeniden üretimde fark 0); her karar imzalı ve kayıtlı;
  - **düşük maliyet:** GPU yok, model eğitimi yok, dizüstü bilgisayarda çalışır.

**3. Bir görüntünün yolculuğunu 8 adımda anlat.**
1. Vaka açılır: kullanıcı Muayene sayfasında görüntü seçer.
2. Koordinatör işi alır ve vakayı kabul eder.
3. Giriş kontrolleri: Bütünlük Denetçisi (dosya bozuk mu, parmak izi aynı mı), Split Bekçisi (final testten mi), Kalite Ölçümcüsü (bulanık, karanlık, parlak, düşük kontrast), Tekrar Avcısı (eğitim kopyası mı).
4. Muayene: Banka Sorumlusu normal bankayı hazırlar; Özellik Çıkarıcı özellikleri çıkarır; Patch Eşleştirici skoru hesaplar; Isı Haritası Uzmanı haritayı üretir; Görsel Analist skoru eşikle karşılaştırır.
5. Kapılar: Şema Kapısı mesaj biçimini, İzin Kapısı önerilen eylemleri denetler.
6. Denetim: Denetçi kararın sınırlarını yazar; Kanıt Araştırmacısı iddialara kaynak bulur; Denetçi her iddianın dayanağını kontrol eder.
7. Yönlendirme (R1d): net vaka otomatik karar alır, değilse İnsan Onay Masası'na gider; Görüntü Bekçisi burada çalışır; otomatik kararların %10'u rastgele denetime seçilir.
8. Rapor ve Hakem: Raporlayıcı özeti yazar, Hakem 9 maddelik "bitti mi" kontrolünü yapar, Koordinatör vakayı kapatır.

**4. Bir vaka hangi durumlarda durdurulur, hangi durumlarda insana gider? Farkı ne?**
- **Durdurulur** (hata koduyla, karar üretilmez): dosya kesik, değiştirilmiş ya da yanlış boyutta (Bütünlük Denetçisi); görüntü final testten ya da bilinmeyen bir kaynaktan geliyor (Split Bekçisi); piksel sayısı güvenli sınırın üstünde (dekompresyon bombası).
- **İnsana gider** (analiz yapılır ama kararı insan verir): skor/eşik oranı 0,85–1,15 arasında; v3 ile klasik model çelişiyor; Denetçi "yetersiz kanıt" diyor; görüntü bulanık; kalite uyarısı var (karanlık, parlak, düşük kontrast); eğitim görüntüsünün yakın kopyası; Görüntü Bekçisi bayrak koydu ya da çalışamadı.
- **Fark:** Durdurmada girdi geçersizdir, analiz etmek anlamsız ya da yasaktır. İnsana gitmede girdi geçerlidir ama modelin kararı güvenilir değildir; model skorunu ve önerisini verir, son kararı insan verir.

## G.2 Bölüm 2 — Veri ve dürüstlük düzeni

**1. Dört bölümün adı, sayısı ve amacı.**

| Bölüm | Sayı | Amaç |
|---|---:|---|
| train | 3.629 | Yalnız sağlam; bellek bankası buradan |
| dev_search | 695 | Eşik, ayar, kural seçmek; serbestçe denenir |
| dev_confirm | 342 | Seçileni bir kez doğrulamak |
| final_test | 688 | Asıl sonuç; donmuş paket başına bir kez |

Toplam 5.354 görüntü.

**2. dev_search ile dev_confirm neden ayrı? Tek küme olsa ne olurdu?**
Bir şeyi seçtiğin veride ölçersen sonuç iyimser çıkar, çünkü seçim o verinin tesadüflerine uyar (aşırı uyum). Tek küme olsaydı iki kötü seçenek kalırdı: ya seçimi ve doğrulamayı aynı veride yapıp iyimser bir sayı rapor etmek, ya da her seçimi doğrulamak için final testi açmak; o zaman final "hiç görülmemiş veri" olmaktan çıkardı. Doğruluk aramasında (DEC-016) bu ayrım işe yaradı: dev_search'te en iyi görünen aday, dev_confirm'de dengeli doğruluğu düşürdü ve terfi etmedi.

**3. Sızıntı nedir, nasıl önlendi?**
Sınavın sorusunu önceden görmek gibidir: test görüntüsünün ya da kopyasının eğitimde veya seçimde görülmesi. Önlemler:
- görüntüler SHA-256 parmak iziyle gruplandı; aynı gruptakiler aynı bölüme kondu;
- final görüntüleri proje klasörünün dışında duruyor; Split Bekçisi final yolunu görürse vakayı durdurur;
- vaka düzeyinde Tekrar Avcısı ve Görüntü Bekçisi'nin "ezber" (memorized) bayrağı, eğitim görüntüsünün kopyasını yakalar.

**4. Ön kaydı bir arkadaşına örnekle anlat.**
"Maçtan önce tahminini kâğıda yazıp zarfa koymak gibi. Görüntü Bekçisi'ni ürüne almanın üç koşulunu ölçmeden önce yazdım ve git'e commit ettim; commit zamanı kuralın sonuçtan önce yazıldığını kanıtlıyor. Ölçünce üçüncü koşul küçük bir farkla tutmadı. Kuralı değiştirmedim; raporda 'alınmadı' yazıyor. Ürüne almayı sonradan, gerekçesiyle ayrı bir kararla (DEC-022) yaptım."

**5. Kapsül, fayans ve fermuar neden "ikinci değerlendirme"?**
Bu üç ürünün final görüntüleri daha önce v1 modeliyle bir kez değerlendirilmişti (DEC-008). v3 ile yapılan ölçüm aynı görüntülere ikinci bakış olduğu için "ikinci değerlendirme" olarak işaretli (DEC-014). Ayar yapılmadı. İlk kez açılan diğer 12 ürünün ortalaması ayrıca raporlanıyor: AUROC 0,976.

## G.3 Bölüm 3 — Muayene modeli

**1. PatchCore'u 1 dakikada anlat. Neyi öğreniyor, neyi öğrenmiyor?**
"ImageNet'te önceden eğitilmiş bir ağ (WideResNet-50-2) her görüntüyü 1.024 küçük parçaya bölüp her parçayı 512 sayılık bir vektörle anlatıyor. Sağlam eğitim görüntülerinin bütün parçalarını bir bellek bankasına koyuyorum ve bankayı coreset ile küçültüyorum. Yeni bir görüntünün her parçası için bankadaki en yakın normal parçaya uzaklığa bakıyorum. Kusurlu parça yakın bir eş bulamaz. Görüntünün skoru en uzak parçanın uzaklığı, ısı haritası da bu uzaklıkların görüntüye boyanmış hâli. Skor eşiğin üstündeyse kusurlu."
- **Öğrendiği:** yalnız normal parçaların nasıl göründüğü (banka).
- **Öğrenmediği:** ağın ağırlıkları değişmez; kusur türlerini de öğrenmez. Bu yüzden "eğitimsiz", GPU'suz ve tekrarlanabilir.

**2. Coreset nedir, neden gerekli?**
Bankayı temsil gücünü koruyarak küçültmektir: %10 oranında, en fazla 20.000 parça. Açgözlü yöntem, her adımda seçilmiş parçalara en uzak kalan parçayı ekler; böylece bankanın bütün bölgeleri kapsanır. Gerekli, çünkü birbirine çok benzeyen yüz binlerce parçayı tutmak hem belleği hem en yakın komşu aramasını gereksiz yere büyütür.

**3. Youden eşiği nedir? Diş fırçasında neden sorun çıkardı?**
Youden eşiği, "duyarlılık + özgüllük − 1" değerini en büyük yapan eşiktir: kusurluyu yakalamak ile sağlamı doğru bırakmak arasındaki en iyi denge. Her ürün için dev_search'te seçildi. Diş fırçasında dev_search'te yalnız **5 sağlam** görüntü vardı. Bu kadar az veriyle seçilen eşik kararsızdır. Finalde dengeli doğruluk %60,8 kaldı, 12 kusurun 7'si kaçtı; AUROC ise 0,817. Yani sorun büyük ölçüde sıralamada değil, eşikte.

**4. AUROC 1,000 olan bir üründe doğruluk neden %100 olmayabilir?**
AUROC eşikten bağımsızdır; yalnız skorların kusurluları sağlamların üstüne **sıralayıp sıralamadığına** bakar. Doğruluk ise belirli bir eşikteki kararları sayar. Eşik final verisinde değil dev_search'te, az veriyle seçildi. Sıralama kusursuz olsa bile eşik iki grubun arasındaki boşluğa tam denk gelmeyebilir; birkaç görüntü yanlış tarafa düşer.

**5. Neden 320 değil de 256? Neden ensemble kullanmadık?**
- **256:** Seçim kuralı önceden yazılmıştı (DEC-010): "En yüksek ortalamaya 0,005'ten yakın adaylar içinde en hızlısı." 320 piksel yalnız 0,003 daha iyi (0,985'e karşı 0,982) ama %34 daha yavaş (336'ya karşı 250 ms). Fark gürültü sınırında.
- **Ensemble:** Doğruluk aramasında (DEC-016) üç omurgalı ensemble dahil 21 aday denendi. Seçilen aday dev_confirm'de AUROC'u biraz artırdı ama dengeli doğruluğu 0,955'ten 0,932'ye düşürdü, ızgarada AUROC'u 0,05 düşürdü. Terfi kuralı sağlanmadı. Ayrıca ensemble yaklaşık üç kat hesap ister. Az veride bu büyüklükteki farklar güvenilir değil.

**6. Model en çok hangi bozulmaya karşı zayıf, sistem bunu nasıl telafi ediyor?**
**Aydınlatma:** temiz 0,988'den en ağır şiddette 0,652'ye düşüyor; model her görüntüye "kusurlu" diyor (özgüllük 0). Sistem modeli düzeltmiyor, kötü girdiyi otomatik karara sokmuyor:
- Kalite Ölçümcüsü karanlık, parlak ve düşük kontrastlı görüntüye uyarı koyar; R1b bunları insana gönderir;
- sabit eşiklerin kaçırdıklarını Görüntü Bekçisi yakalar ("ood" bayrağı); R1d ile sessiz hata %0.

## G.4 Bölüm 4 — Ajanlar ve sistem mimarisi

**1. Bu projede ajan nedir, LLM'den farkı ne? LLM nerede ve neden kapalı?**
- Ajan, belirli bir yeteneği olan, her adımını imzalı mesajla kayda geçen **deterministik bir yazılım rolüdür**. Kararları kurala ve ölçüme dayanır; aynı girdiye her zaman aynı çıktıyı verir.
- LLM ise aynı girdiye farklı cevap verebilir ve kararının nedenini denetlemek zordur. Muayene kararı tekrarlanabilir ve denetlenebilir olmalı (DEC-005, DEC-011).
- LLM yalnız **açıklama ajanında** var: isteğe bağlı, varsayılan olarak kapalı (açmak için `explain_llm` ayarı ve Anthropic anahtarı gerekir). Açılsa bile yalnız açıklama metnini yazar; kararı değiştirmez.

**2. Bir vakanın adımlarını rolleriyle sırayla say (en az 15).**
Ajan izindeki sıra (Ek F.6):
1. Koordinatör: işin sahiplenilmesi;
2. Koordinatör: vaka kabulü;
3. Yönlendirici: ilk rota;
4. Bütünlük Denetçisi: dosya bütünlüğü;
5. Split Bekçisi: split kontrolü;
6. Kalite Ölçümcüsü: kalite ölçümü;
7. Tekrar Avcısı: yakın tekrar kontrolü;
8. Veri Uzmanı: kalite bulgusunun yorumu;
9. Banka Sorumlusu: normal referans bankası;
10. Özellik Çıkarıcı: özellik çıkarımı;
11. Patch Eşleştirici: skor;
12. Isı Haritası Uzmanı: ısı haritası;
13. Lineage Kayıtçısı: dosya kaynağı ve özeti;
14. Görsel Analist: görsel bulgu (eşikle karşılaştırma);
15. Yönlendirici: ek uzman kararı;
16. Şema Kapısı: mesaj şeması;
17. İzin Kapısı: eylem izni;
18. Denetçi: denetim ve son karar;
19. Yönlendirici: insana mı, otomatik mi (R1d);
20. Kanıt Araştırmacısı: kanıt araması;
21. Denetçi: iddia–kaynak denetimi;
22. Raporlayıcı: inceleme önceliği önerisi;
23. Raporlayıcı: vaka raporu;
24. Kabul Hakemi: 9 kontrol (DoD);
25. Koordinatör: kapanış (otomatik karar ya da İnsan Onay Masası'na gönderim).

**3. Mesajlar neden imzalı? İmza olmasaydı ne riskli olurdu?**
Her ajan mesajı, o ajanın özel anahtarıyla Ed25519 ile imzalanır. İki şey sağlar: **kimin ne dediği inkâr edilemez** ve mesaj sonradan değiştirilirse **anlaşılır**. Hakem vakanın sonunda bütün imzaları yeniden doğrular. İmza olmasaydı veri tabanındaki bir kayıt sessizce değiştirilebilir ya da bir ajan adına sahte mesaj yazılabilirdi. Denetim izi o zaman kanıt değil, yalnız bir iddia olurdu.

**4. Hakem'in 9 kontrolünden en az 6'sını say.**
1. Planlanan bütün adımlar tamamlandı.
2. Bütün mesajlar şema ve izin kapısından geçti.
3. Saklanan imzalar yeniden doğrulandı.
4. Üretilen dosyalar kayıttaki özetle birebir aynı.
5. Skor, karar sınırı ve Denetçi kararı tutarlı.
6. Ölçülen skor iddiası araç sonucuna dayanıyor.
7. Literatür iddialarının kaynağı var.
8. Sınırlılık notları eşik kaynağına uygun.
9. Görev devirleri yaşam döngüsü kurallarına uyuyor.

**5. R1'den R1d'ye her adımda ne eklendi ve neden?**
- **R1 (DEC-018):** belirsizliğe göre yönlendirme. Oran 0,85–1,15, iki model çelişiyor, Denetçi "yetersiz kanıt" ya da görüntü bulanık ise insana. Neden: her vakayı insana göstermek pahalı, hiçbirini göstermemek riskli.
- **R1b (DEC-019):** kalite uyarısı ve eğitim kopyası da insana. Neden: hata enjeksiyonu, karanlık, parlak ve düşük kontrastlı görüntülerin ve kopyaların sessizce karar aldığını gösterdi. Yakalanan hatalı vaka 34'ten 41'e çıktı.
- **R1c (DEC-020):** bandı istatistiksel garantiyle (LTT) seçme denemesi. %1/%95 hedefi bu veriyle karşılanamadığı için ürüne girmedi.
- **R1d (DEC-022):** Görüntü Bekçisi bayrağı ve bekçi çalışamazsa da insana. Neden: R1b'de hâlâ 9 sessiz hata vardı; bekçiyle 0. **Şu an üründe.**

**6. Ajanlar doğruluğu artırmıyorsa neden varlar? Sayıyla cevap ver.**
- Ablasyonda temiz vakalarda doğruluk iki yolda da %97,5; ajanlar aynı modeli kullanıyor.
- 50 kasıtlı hatalı vakada: düz hat 45'inde uyarısız karar verdi, 5'inde çöktü, hiçbirini yakalamadı. Ajan zinciri 41'ini yakaladı (25'ini durdurdu); bekçiyle sessiz hata 50'de 0.
- Bedeli: vaka başına 0,10 saniye yerine 1,03 saniye. Günlük kullanımda denetim katmanı toplam sürenin %2,0'ı.
- Cümle: "Ajanların işi doğruluk değil, güvenlik ve denetlenebilirlik."

**7. Öğrenen yönlendirici daha çok vakayı otomatik bitiriyorken neden seçilmedi?**
Lojistik regresyon otomatik oranı %40,9'dan %77,5'e çıkardı, ama modelin 14 hatasından yalnız **11'ini** insana gönderdi; kural tabanlı yönlendirici **13'ünü** gönderiyor. Daha az insan iş yükü, daha fazla kaçan hata demekti. Güvenlik öncelikli olduğu ve önceden yazılmış karşılaştırma kuralı bunu gerektirdiği için kural tabanlı yönlendirici kaldı. Karar ağacı ise kullanılabilir bir eşik bulamadı.

## G.5 Bölüm 5 — D-BADE

**1. Formülü yaz ve her terimi açıkla.**

```
maliyet payı(a) = tahmini maliyet / bütçe
skor(a) = [ beklenen kazanç + β · belirsizlik ] / [ ε + maliyet payı(a) ]
```

- **Beklenen kazanç:** geçmiş deneylerde bu tür eylemin kaliteyi ortalama ne kadar artırdığı.
- **β · belirsizlik:** az denenmiş eyleme keşif şansı.
- **Maliyet payı:** eylemin bütçenin ne kadarını tükettiği; pahalı eylem cezalandırılır.
- **ε:** sıfıra bölmeyi önleyen küçük sayı.

En yüksek skorlu eylem uygulanır, sonucu ölçülür, tahminler güncellenir; bütçe bitene ya da durma koşuluna kadar devam edilir.

**2. β terimi neden var?**
Keşif için. β olmasaydı seçici hep "şimdiye kadar en iyi görünen" eylemi seçerdi. Az denenmiş ama aslında çok iyi olan bir eylemi hiç keşfetmezdi. Belirsizliği yüksek eyleme küçük bir bonus vermek bu tuzağı önler.

**3. v1'de neden kaybetti, v2'de neden kazandı? Maliyet terimi ikisinde nasıl rol oynadı?**
- **v1** (kapsül, 3 koşul, 72 kampanya, final): Karanlık görüntülerde en güçlü eylem ışık normalizasyonuydu ama bütçenin %67–90'ını tutuyordu. Maliyet terimi onu cezalandırdı; D-BADE onu hiç denemedi. Sonuç: sabit sıraya göre −0,039, anlamlı değil. Maliyet terimsiz sürüm sabit sırayla aynı sonucu yakaladı.
- **v2** (4 ürün, 16 koşul, 2.560 kampanya, geliştirme verisi): Koşulların çoğunda ucuz eylemler yeterliydi. D-BADE onları önce denediği için daha erken ve ucuz iyileşti: AUC_norm'da sabit sıraya +0,022, rastgeleye +0,013, kurala +0,010 (Holm p < 0,001); harcama 9,8 saniyeye karşı 19,0.
- **Ders:** Aynı maliyet terimi, en iyi eylem pahalı olduğunda zarar, ucuz olduğunda yarar getiriyor.

**4. "D-BADE daha iyi model buluyor" demek neden yanlış? Doğru cümle ne?**
Çünkü bütçe sonundaki AUROC farkı anlamlı değil: sabit sıraya +0,002 (p 0,47), rastgele aramaya +0,001 [−0,003; +0,005]. **Doğru cümle:** "D-BADE aynı kaliteye daha erken ve yaklaşık yarı maliyetle ulaşıyor; katkısı arama verimliliği."

**5. AUC_norm ile final kazancının farkı ne?**
- **AUC_norm:** Bütçe boyunca ulaşılan en iyi kalitenin eğrisi altındaki normalize alan. Süreci ölçer: ne kadar **erken ve ucuz** iyileşti.
- **Final kazancı:** Bütçe bittiğinde başlangıca göre AUROC artışı. Sonucu ölçer: **sonunda** ne kadar iyi.
- Bir seçici erken iyileşip sonunda diğerleriyle aynı yere varabilir. D-BADE'in v2'deki durumu tam olarak bu.

**6. Holm düzeltmesi neden gerekli?**
Üç karşılaştırma yapınca, gerçekte hiç fark olmasa bile en az birinin şans eseri "anlamlı" çıkma olasılığı artar: %5 düzeyinde üç bağımsız testte yaklaşık %14. Holm, p-değerlerini küçükten büyüğe sıralar ve her birini kademeli olarak sıkılaştırılmış bir eşikle karşılaştırır. Böylece üç testin toplamında yanlış "anlamlı" deme olasılığı %5'te kalır.

## G.6 Bölüm 6 — Senin özgün katkıların

**1. İnsan döngüde yönlendirme iş yükünü ne kadar azalttı, doğruluğa ne oldu?**
dev_confirm'deki 342 vakanın 140'ı otomatik karar aldı: **insan iş yükü %40,9 azaldı**. Otomatik kararların doğruluğu **%99,3** (140'ta 139). Modelin 14 hatasının 13'ü insana gitti. Yani iş yükü azalırken otomatik kararlar neredeyse hatasız kaldı.

**2. Sessiz hata oranını tanımla. Yalın hatta neden modelden bağımsız?**
Hatalı (bozuk, sızıntılı, kötü çekilmiş) girdilerin **hiçbir uyarı almadan karara dönüşme payıdır**; düşük olması iyidir. Yalın hatta (skor → eşik) girdiyi reddeden ya da uyaran bir kontrol yoktur. Okunabilen her dosya bir skor ve bir karar alır. Bu yüzden oran modele değil kontrolün yokluğuna bağlıdır. PatchCore, PaDiM ya da SimpleNet koysan da %90 çıkar; kalan %10, hiç açılamayıp çöken dosyalardır.

**3. LTT'yi adım adım anlat. Garanti verilemeyince sistem ne yapıyor?**
1. Otomatik karar bandı geniş başlar ve sabit bir sırayla daraltılır: 0,15 → 0,125 → … → 0.
2. Her adımda dev_search'teki otomatik kararların hata sayısına bakılır.
3. Kesin binom testi sorulur: "Gerçek hata %1 olsaydı bu kadar az hata görme olasılığım ne?"
4. p < %5 ise o bant garanti alır; değilse durulur (sabit sıra, çoklu teste karşı korur).
5. Hiçbir bant geçemezse yöntemin kuralı, otomatik karar vermemektir.

Sonuç: %1/%95 garantisi verilemedi; en iyi üst sınır %1,20. Ön kayıt gereği ürün bugünkü bantla çalışmaya devam ediyor; bu bant %2/%95 garantisini alıyor (dev_confirm'de otomatik hata %0,71). Sistem garanti veremediğini açıkça söylüyor; bu da bir güvenilirlik özelliği.

**4. 299 sayısını formülle türet.**
Hiç hata görmeden "%95 güvenle hata < %1" diyebilmek için, gerçek hata %1 olsaydı n kararın hepsinin doğru çıkma olasılığı %5'in altında olmalı:

```
(1 − α)^n ≤ δ  →  n ≥ ln δ / ln(1 − α) = ln 0,05 / ln 0,99 ≈ 298,1  →  n = 299
```

Kalibrasyon verisindeki hatasız en geniş otomatik bölge 249 vaka; yetmiyor.

**5. Mahalanobis neden Öklid'den daha uygun? Ledoit–Wolf neden gerekli?**
- **Öklid** her özelliği eşit sayar. Ama normal çekimlerde bazı özellikler zaten çok değişir, bazıları hiç değişmez. **Mahalanobis** bu yayılımı ve özellikler arasındaki ilişkiyi hesaba katar. Hep değişen bir özellikteki fark az sayılır; hiç değişmeyen bir özellikteki fark alarm sayılır. "Normal çekimlerden ne kadar uzak?" sorusunun doğru ölçüsü budur.
- **Ledoit–Wolf:** Mahalanobis için kovaryans matrisinin tersi gerekir. Gömme 1.024 boyutlu, örnek sayısı ise ürün başına birkaç yüz; sıradan kovaryans bu durumda tekildir, tersi alınamaz ya da çok kararsızdır. Ledoit–Wolf onu basit bir hedefe doğru "büzerek" terslenebilir ve kararlı hale getirir.

**6. Bekçi ön kayıtlı kuralı geçemediği hâlde neden üründe? Ön kaydı çiğnemeden nasıl savunursun?**
- Ön kayıtlı sonuç değiştirilmedi: raporda hâlâ "alınmadı" yazıyor.
- Tutmayan koşul "otomatik doğruluk düşmesin" idi: %99,29'dan %99,27'ye düştü. Neden yeni bir hata değil: bekçinin insana gönderdiği 3 vakada model zaten doğruydu; doğru kararlar paydadan çıkınca oran 0,02 puan düştü. **Otomatik hata sayısı 1'den 1'e, değişmedi.**
- Kazanç ise büyük: sessiz hata %18'den %0'a.
- Ürüne alma, ölçümden sonra ve gerekçesiyle **ayrı bir ürün sahibi kararı** olarak kaydedildi (DEC-022). R1d sayılarının kör bir değerlendirme olmadığı tezde açıkça yazıyor.
- Cümle: "Ön kayıt sonucu değiştirmemi engelliyor, ürün kararı vermemi engellemiyor. İkisini ayrı belgelerde tuttum."

**7. E-süreci nedir? Neden eşik 20? "Her an bakılabilir" neden önemli?**
- **E-süreci:** Her denetim sonucuyla güncellenen bir kanıt sayacı: E ← E × (1 + λ(α − X)). Doğru karar onu biraz büyütür, hata sert düşürür. Üç bahis payının (0,5 / 0,7 / 0,9) ortalaması kullanılır.
- **Eşik 20 = 1/δ:** Gerçek hata %1 ya da fazlaysa sayaç ortalamada büyümez (süpermartingal). **Ville eşitsizliği**, böyle bir sayacın hiçbir zaman 1/δ = 20'ye ulaşma olasılığının en fazla δ = %5 olduğunu söyler.
- **Her an bakılabilir:** Klasik testte sonuca her gün bakıp "geçti mi?" diye sormak, şans eseri geçme olasılığını %5'in çok üstüne çıkarır. E-süreci her bakışta geçerli kalır. Bu yüzden garanti kartı canlı gösterilebiliyor. Simülasyonda yanlış garanti oranı %4,7, sınırın altında.

**8. 479 denetim neden gerekiyor, kaç otomatik karara denk geliyor?**
Laboratuvar başlangıcında 137 otomatik kararda 1 hata vardı. Bu tek hata kanıtı E = 0,71'e, yani başlangıç değeri 1'in altına itti. Her hatasız denetim kanıtı yalnız küçük bir çarpanla büyütür; 0,71'den 20'ye çıkmak hesapla 479 hatasız denetim ister. Denetim oranı %10 olduğu için bu yaklaşık **4.790 otomatik karar** demek. 299'dan fazla olmasının iki nedeni var: başlangıçta bir hata var ve her an bakabilme özgürlüğünün bir bedeli var.

**9. Kendini Kanıtlayan Sistem'in en büyük sınırı ne?**
Kanıt, **denetime seçilen her vakanın gerçekten incelenmesine** dayanır. İnsan yalnız kolay vakaları incelerse kanıt yanlı olur ve garanti anlamını yitirir; kart bu yüzden bekleyen denetimleri gösteriyor. Diğer sınırlar: laboratuvar ile kullanım verisinin aynı dağılımdan geldiği varsayımı (kart kullanım kanıtını ayrıca gösteriyor) ve garantinin tek tek vakalar için değil, otomatik kararların **ortalama** hata oranı için olması.

## G.7 Bölüm 7 — Olumsuz sonuçlar

**1. En büyük üç zayıflığın ve cevapların.**
- **Doğrulukta literatürün gerisindeyiz** (0,979; literatür 99+). Cevap: "Yeni model iddiam yok. İddiam güvenilirlik, tekrarlanabilirlik ve düşük maliyet. Aynı özelliklerle PaDiM'den anlamlı biçimde iyiyim (+0,090), CPU'da ve eğitimsiz çalışıyorum."
- **Tek veri seti ve sentetik bozulmalar** (dış geçerlilik). Cevap: "Tezde açıkça yazdım. Gelecek çalışma MVTec AD 2 ve Real-IAD; planı DEC-017'de hazır."
- **D-BADE'in ana hipotezi v1'de desteklenmedi;** v2'de de daha iyi son model yok. Cevap: "Saklamadım; nedenini, yani maliyet teriminin pahalı eylemi engellemesini buldum. v2'de 2.560 kampanyada arama verimliliği anlamlı; katkıyı verimlilik olarak tanımlıyorum."
- Yedek zayıflıklar: diş fırçası (eşik 5 sağlam görüntüden), %1 garantisi verilemedi (veri yetmedi), insan değerlendirici çalışması kararları bekliyor.

**2. Bu kadar olumsuz sonuca rağmen tez neden değerli?**
- Olumsuz sonuçlar **ön kayıtla** bulundu; yani sonuçlar sonradan güzelleştirilmedi. Bu, olumlu sonuçlara da güvenilebileceğini gösterir.
- Her olumsuz sonucun **nedeni** açıklandı ve bir ders çıkarıldı (maliyet teriminin hata modu, az verinin eşik sorunu).
- Ölçülmüş, somut katkılar var: sessiz hata %90'dan %0'a; garantinin nerede bittiğinin sayıyla gösterilmesi (299); garantiyi kullanımda toplayan sistem; yeniden kullanılabilir GMK-1 kıyası.
- Sistem tekrarlanabilir ve ucuz: GPU yok, model eğitimi yok, her karar imzalı.

**3. Dış geçerlilik tehdidine karşı gelecek çalışma önerin ne?**
- **MVTec AD 2:** gerçek ışık değişimleri; sentetik bozulma yerine gerçek koşul.
- **Real-IAD:** aynı nesnenin çok açılı çekimleri; gerçek "ek kanıt" (planı DEC-017'de).
- **VisA** gibi ikinci bir veri seti.
- **Gerçek bir hatta pilot:** kendi kameramızla toplanan veri ve Kendini Kanıtlayan Sistem'in garantiyi kullanımda toplaması.
- **Çok değerlendiricili insan çalışması:** 60 vakalık çalışma hazır, kararlar bekleniyor.

## G.8 Bölüm 8 — Demo pratiği

**1. Siteyi sıfırdan, kimseye sormadan aç.**
1. Docker Desktop'ı aç ve tamamen başlamasını bekle.
2. Proje klasöründe: `powershell -ExecutionPolicy Bypass -File scripts/demo_start.ps1` (vaka listesini sıfırlamak için sona `-Reset`). Bu komut ayrı demo veri tabanını kullanır.
3. Elle açmak istersen, ayrı terminallerde: `docker compose up -d db`, `uv run adapt serve`, `uv run adapt worker`.
4. Tarayıcıda http://127.0.0.1:8000.
5. Kontrol: sağ üstte yeşil "Sunucuya bağlı" rozeti var mı, sarı "Ajan süreci kapalı" şeridi **yok** mu?

**2. Her ekran için "bu ne gösteriyor?" cümlesi.**
Ek F.11'deki tablo. Kısaca: Proje = tezin özeti; Muayene = tek bir kararın bütün gerekçesi; Ajanlar = aynı vakanın canlı izi; Deneyler = D-BADE'in ön kayıtlı matrisi ve sonucu.

**3. Gösterim sırasında worker kapanırsa ne yaparsın?**
- Belirti: üstte sarı "Ajan süreci kapalı" şeridi çıkar, yeni vaka "bekliyor"da kalır.
- Panik yok: site ve eski vakalar çalışmaya devam eder. Yeni bir terminalde `uv run adapt worker` ile başlat.
- Yarıda kalan iş kaybolmaz: her adımın sonucu veri tabanında olduğu için worker aynı rotayı yeniden kurar ve biten adımları atlar.
- Bu sırada daha önce analiz edilmiş bir vakayı ya da Ajanlar sekmesindeki "Gerçek kayıt" modunu göster.
- Jüriye: "Bu da bir dayanıklılık özelliği: analiz süreci düşse de site ayakta ve iş kaybolmuyor."
- En kötü durumda önceden aldığın ekran görüntülerine geç (`docs/site_anlatimi/`).

## G.9 Ek E — Yeni eklenenler

**1. CI nedir, hangi kontrolleri çalıştırır? Ham veri gerektiren testler GitHub'da ne olur?**
CI, kod GitHub'a her gönderildiğinde testlerin temiz bir bilgisayarda otomatik çalışmasıdır. İki iş var:
- **Python:** ruff ile kod denetimi ve pytest; testler gerçek PostgreSQL üzerinde çalışır;
- **arayüz:** tsc, vitest ve vite build.

Ham MVTec verisi lisans ve boyut yüzünden GitHub'da yok. Ona bakan 3 test GitHub'da gerekçesi yazılarak **atlanır**; senin bilgisayarında çalışır.

**2. Test kapsamı %80 ne demek? Hangi iki dosya hiç test edilmiyor?**
Testler çalışırken kodun satırlarının %80'i (7.972 satırın yaklaşık 6.400'ü) en az bir kez çalışıyor. Hiç test edilmeyen iki dosya: komut satırı (`cli.py`) ve gerçek modelle vaka analizi (`patchcore_case.py`). Kapsam, bir satırın çalıştığını gösterir, doğru çalıştığını değil; bu yüzden tek başına kalite ölçüsü değildir.

**3. Mimari bağımlılık testi ne buldu, nasıl düzeltildi?**
Test, 9 katman kuralını bütün kaynak kodda denetler. İlk çalıştığında gerçek bir ihlal buldu: model katmanındaki model kaydı, worker katmanındaki bir yardımcı fonksiyonu kullanıyordu; alt katman üst katmana bağlıydı. Fonksiyon model katmanına taşındı (`AnalyzerPaths.from_settings`), davranış değişmedi. Tek izinli istisna gerekçesiyle yazıldı: şema dışa aktarıcısı Hakem raporunun şemasını okur.

**4. Canlılık ile hazırlık kontrolünün farkı? Worker kapalıyken hazırlık ne söyler?**
- **Canlılık** (`/api/health/live`): "Süreç ayakta mı?" Veri tabanına bakmaz. Cevap verirse süreç yaşıyordur.
- **Hazırlık** (`/api/health/ready`): "İş almaya hazır mı?" Veri tabanını ve şema sürümünü kontrol eder. Biri bozuksa 503 döner.
- **Worker kapalıyken:** hazırlık yine "ready" der (HTTP 200), çünkü API iş almaya hazırdır. Ama cevabın içinde `worker.online: false` ve `status: stopped` yazar. Yani sorun görünür, ama API'yi gereksiz yere "hazır değil" ilan etmez.

**5. Dekompresyon bombası nedir, neden gerçek bir açıktı?**
Dosya boyutu küçük ama açılınca milyarlarca piksel olan bir görüntüdür; açılınca belleği doldurup sistemi çökertebilir. Pillow bu durumu fark edip hata fırlatıyordu, ama bizim kodumuz bu hatayı **yakalamıyordu**; vaka kontrolsüz bir hatayla düşüyordu. Artık hata yakalanıyor ve vaka "piksel sayısı güvenli sınırın üstünde" gerekçesiyle durduruluyor. Bir testle doğrulandı.

**6. MCC'yi bir cümleyle anlat. Genel MCC ve aralığı kaç?**
MCC, karışıklık matrisinin dört hücresine de bakan, −1 ile +1 arasında bir ölçüdür; sınıflar dengesizken bile yanıltmaz (1 kusursuz, 0 rastgele). Genel MCC **0,880**, %95 güven aralığı **[0,847; 0,915]**.

**7. Model kartındaki %94,0 ile raporlardaki %95,3 neden farklı?**
İkisi de dengeli doğruluk ama farklı hesaplanıyor:
- **%94,0** ürünlerin ortalamasıdır; her ürün eşit ağırlıktadır, zayıf diş fırçası ortalamayı aşağı çeker;
- **%95,3** bütün görüntüler tek havuzda toplanarak hesaplanır; çok görüntüsü olan ürünler daha ağırdır.

İkisi de doğru; hangisinin kullanıldığını söylemek yeter.

**8. Diş fırçasının güven aralığı neden bu kadar geniş?**
Diş fırçasında yalnız 17 final görüntüsü var. Bootstrap'te bu az sayıda görüntü yeniden örneklendiğinde birkaç görüntünün girip çıkması sonucu çok değiştirir. MCC 0,207, aralık [−0,251; 0,609]. Aralığın sıfırın altına inmesi, bu ürün hakkında kesin bir şey söylenemeyeceğini gösterir.

**9. PaDiM ile PatchCore'un farkı nedir? Fark kaç, aralık ne? Vida neden 0,400?**
- İkisi de aynı WideResNet-50-2 özelliklerini kullanır; fark karar başlığındadır.
  - **PatchCore** her parçayı bankadaki en yakın normal parçayla karşılaştırır, **konuma bakmaz**.
  - **PaDiM** her parça **konumu** için normal görüntülerden ortalama ve kovaryans öğrenir; skor Mahalanobis uzaklığıdır.
- Fark (PatchCore − PaDiM) **+0,090**, %95 aralık **[+0,057; +0,125]**; sıfırı içermediği için anlamlı. PatchCore 8 üründe önde, 7'sinde eşit, hiçbirinde geride değil.
- **Vida 0,400:** vida her fotoğrafta farklı açıda duruyor. PaDiM "bu konumda normalde ne olur" diye öğrendiği için aynı konumdaki normal görüntüler bile birbirine benzemiyor ve öğrendiği dağılım işe yaramıyor. PatchCore konumdan bağımsız olduğu için etkilenmiyor (0,985).

**10. TPE neden bu deneyde rastgele aramayla aynı? D-BADE'in rastgele aramaya karşı neyi anlamlı, neyi anlamsız?**
- Katalogda 6 eylem var, bütçe kampanya başına en fazla 4 denemeye yetiyor. TPE ilk 10 denemeyi rastgele seçip ancak sonra öğrenmeye başlıyor; 4 denemede hep rastgele kalıyor. Bandit ve Bayesçi yöntemler de başlangıç aşamasını bu bütçede bitiremiyor.
- **Anlamlı:** arama verimliliği, AUC_norm +0,013 [+0,010; +0,017]; harcama 9,8 saniyeye karşı 18,3.
- **Anlamsız:** bütçe sonundaki AUROC kazancı, +0,001 [−0,003; +0,005].

**11. Denetim katmanının süre payı kaç? Jüriye cümle?**
Günlük kullanımda (156 iş) toplam sürenin **%2,0**'ı. Hata enjeksiyonu verisinde %18,6, çünkü orada model önbellekten çalıştığı için kendi işi çok kısa sürüyor. Cümle: "Ajanlar sessiz hatayı %90'dan %0'a indiriyor ve bunun süre bedeli yaklaşık %2."

**12. Değerlendirmenin hangi önerilerini bilinçli olarak uygulamadık, neden?**
- **EfficientAD:** eğitim ve GPU ister; tezin "eğitimsiz ve CPU'da çalışır" iddiasıyla çelişir. İkinci model olarak eğitimsiz PaDiM ölçüldü.
- **Redis ve ayrı çıkarım servisi:** mimariyi değiştirir; ölçeklenme planında ileri adım olarak yazıldı.
- **Diş fırçası ve ağır aydınlatma iyileştirmesi:** modeli değiştirmek ve finali yeniden açmak gerekir.
- **Gerçek kamera verisi ve yeni veri setleri:** elimizde yok; gelecek çalışma.
- **Playwright testleri ve Docker'ı root olmayan kullanıcıyla çalıştırma:** demoyu bozma riski var.

# Ek H — PatchCore ile literatür karşılaştırması (24 Aralık 2026)

Hocan, modelimizin sonuçlarını PatchCore'un literatürdeki sonuçlarıyla karşılaştıran bir tablo ve kullanılan kaynakları istedi. Bu ek o çalışmayı anlatıyor. Ayrıntılı belgeler: `docs/patchcore_karsilastirma.md` ve `docs/patchcore_kaynaklar.md` (ikisinin PDF'i de aynı klasörde).

## H.1 Neyi neyle karşılaştırdık?

Dört grup sonuç yan yana konuldu:

1. **PatchCore'un orijinal makalesi.** Roth vd., *Towards Total Recall in Industrial Anomaly Detection*, CVPR 2022. Modelimizin dayandığı yöntemin kendisi.
2. **Web of Science dergi makaleleri.** Web of Science Core Collection'da yapılan taramada bulunan ve PatchCore'u MVTec AD'de kendisi çalıştıran dört makale (H.2'nin sonunda).
3. **anomalib.** Intel'in açık kaynak anomali tespiti kütüphanesi (Akcay vd., ICIP 2022). PatchCore'u makaleden bağımsız olarak yeniden uyguluyor ve kendi sonuç tablosunu yayımlıyor.
4. **Bu proje.** Kilitli final testi (688 görüntü, tek açılış) ve ayarlamada kullanılmayan `dev_confirm` bölmesi (342 görüntü).

Bu iş için final test yeniden açılmadı; daha önce kaydedilmiş sonuçlar kullanıldı.

## H.2 Kısaca sonuç

| Kaynak | Görüntü AUROC, 15 ürün ortalaması |
|---|---:|
| Makale, coreset %10 (bizimle aynı bellek bankası oranı) | %99,0 |
| Makale, coreset %25 (makalenin ana sonucu) | %99,1 |
| Makale, 3 omurgalı ensemble (en yüksek sonuç) | %99,6 |
| anomalib, WRN-50 | %98,0 |
| **Bu proje, kilitli final** | **%97,9** |
| Bu proje, `dev_confirm` | %98,8 |

Üç cümlede:
- Makalenin aynı ayarından **1,1 puan** gerideyiz; bağımsız yeniden üretimle (anomalib) **aynı düzeydeyiz**.
- **15 ürünün 12'sinde** makaleyle aynı ya da öndeyiz. Farkın çoğu **diş fırçasından** geliyor (final testte 17 görüntü).
- Piksel düzeyinde ortalamalar neredeyse aynı: makale **98,1**, anomalib **98,0**, biz **97,9**.

### Web of Science dergilerindeki yeniden üretimler

Hocan kaynakların Web of Science'tan gelmesini istedi. Bu yüzden Web of Science Core Collection'da şu tarama yapıldı (24 Aralık 2026):

- **Sorgu:** `TS=(PatchCore) AND TS=(MVTec*)`; belge türü *Article*, dizin *SCI-EXPANDED*.
- **Sonuç:** 21 makale. Dışa aktarılan liste: `docs/savedrecs.xlsx`.
- **Seçim ölçütü:** PatchCore'u MVTec AD'nin 15 ürününde kendisi çalıştırıp AUROC veren makaleler sayısal karşılaştırmaya alındı. Dört makale bu ölçütü sağladı.

| Çalışma | Dergi (SCIE) | Görüntü AUROC | Piksel AUROC |
|---|---|---:|---:|
| Feng vd. (2026), HR-Pro; bizimle aynı omurga ve coreset %10 | IEEE Access | 99,0 | 97,4 |
| Jiang vd. (2024), FR-PatchCore; resmî kodla | Sensors | 98,7 | 97,5 |
| Jeon vd. (2025), ViT-Core+ | IEEE Access | 98,7 | 97,6 |
| Ishida vd. (2023), SA-PatchCore; en çok atıf alan (37) | IEEE Access | 98,6 | — |
| **Bu proje** | — | **97,9** | **97,9** |

- **Dergi makalelerindeki aralık:** Aynı yöntem farklı ekiplerce çalıştırılınca sonuç **98,6 ile 99,0** arasında çıkıyor.
- **Bizim yerimiz:** En düşük değerin **0,7 puan altındayız.** Bizimle aynı kurulumu kullanan HR-Pro'nun 1,1 puan gerisindeyiz. Nedenleri küçük test bölmesi ve bilinçli olarak hafif kurulum.
- **Piksel düzeyi:** Üç dergi yeniden üretiminin de (97,4–97,6) **üzerindeyiz.**
- **Işık duyarlılığı:** Taramadaki Vo vd. (2026, IEEE Access), ışık değişiminde PatchCore kararlarının %16,5–%32,6'sının değiştiğini ölçmüş ve çözüm olarak **alan kayması tespiti** önermiş. Bizim Görüntü Bekçimiz tam olarak bunu yapıyor.
- **Kayma ölçümü:** Taramadaki Chen vd. (2026, Measurement Science and Technology) da kaymayı ölçüp kademeli yanıt veren bir çerçeve kurmuş. Bekçinin vakayı insana göndermesi aynı ilkeye dayanıyor.
- **Kullanılmayanlar:** Kalan 14 makalenin neden kullanılmadığı kaynak belgesinde tek tek yazıyor (ör. değerleri orijinal makaleden aktaranlar, farklı görev ya da veri seti, erişilemeyen tam metin).

## H.3 En önemli uyarı: aynı görüntüler değil

MVTec AD'nin resmî bölünmesinde 3.629 sağlam eğitim görüntüsü ve **1.725 test görüntüsü** var. Literatür sonucu bu 1.725 görüntünün **tamamında** raporlar ve eşik seçmez; yalnız AUROC verir.

Biz eşik seçmek ve deney yapmak için etiketli veriye ihtiyaç duyduk. Bu yüzden resmî test setini üçe böldük (`split_v1`):

| Bölme | Görüntü | Ne için |
|---|---:|---|
| `dev_search` | 695 | Eşik seçimi ve deneyler |
| `dev_confirm` | 342 | Ayarlamada kullanılmayan doğrulama |
| `final_test` | 688 | Kilitli final (resmî test setinin %40'ı) |

Bu yüzden tablo **yan yana bir okumadır, yarış değildir.** Jüri "makaleden kötüsünüz" derse ilk cevabın bu: "Aynı görüntülerde ölçülmedi; biz daha küçük ve kilitli bir bölmede, eşiği ayrı seçerek ölçtük."

## H.4 Kurulum farkları: neden "daha hafif" bir PatchCore?

| | Makale | Bu proje |
|---|---|---|
| Omurga ve katmanlar | WideResNet-50-2, layer2 + layer3 | Aynı |
| Özellik boyutu | 1024 | **512** |
| Girdi | 256'ya boyutlandır, 224 merkez kırp | 256 × 256, **kırpma yok** |
| Bellek bankası | Açgözlü coreset (%25 / %10 / %1) | Açgözlü coreset %10, en fazla 20.000 patch |
| Görüntü skoru | En uzak patch mesafesi + komşuluğa göre **yeniden ağırlıklandırma** (Denklem 7) | En uzak patch mesafesi (yeniden ağırlıklandırma yok) |
| Donanım | GPU (faiss) | **Yalnız CPU** |
| Hız | 0,22 sn/görüntü (%10, GPU) | Yaklaşık 1 sn/vaka, 28 ajanlık zincir dahil |

Neden böyle? Tezin iddiası "doğrulukta en iyi" değil; **güvenilirlik, tekrarlanabilirlik ve düşük maliyet.**
- **Daha yüksek doğruluk için de denendi.** Daha büyük girdi ve ensemble (DEC-016) AUROC'u yalnız 0,9880'den 0,9896'ya çıkardı ama dengeli doğruluğu düşürdü; terfi kuralı sağlanmadığı için model değişmedi.
- **Girdi boyutu da ön kayıtlı bir aramayla seçildi** (DEC-010): en yüksek ortalamaya 0,005'ten yakın olan en hızlı aday, yani 256.

## H.5 Ürün başına görüntü AUROC (%)

| Ürün | Makale %10 | anomalib | **Proje final** (görüntü) | Fark (proje − makale) |
|---|---:|---:|---:|---:|
| Şişe | 100,0 | 100,0 | **100,0** (33) | ±0,0 |
| Kablo | 99,4 | 99,0 | **100,0** (60) | +0,6 |
| Kapsül² | 97,8 | 98,2 | **99,5** (52) | +1,7 |
| Halı | 98,7 | 98,4 | **99,5** (48) | +0,8 |
| Izgara | 97,9 | 95,9 | **98,9** (30) | +1,0 |
| Fındık | 100,0 | 100,0 | **100,0** (44) | ±0,0 |
| Deri | 100,0 | 100,0 | **100,0** (51) | ±0,0 |
| Metal somun | 100,0 | 99,4 | **100,0** (46) | ±0,0 |
| Hap | 96,0 | 92,4 | **94,9** (67) | −1,1 |
| Vida | 97,0 | 96,0 | **97,3** (64) | +0,3 |
| Fayans² | 98,9 | 100,0 | **100,0** (45) | +1,1 |
| Diş fırçası | 99,7 | 93,3 | **81,7** (17) | **−18,0** |
| Transistör | 100,0 | 100,0 | **100,0** (40) | ±0,0 |
| Ahşap | 99,0 | 98,9 | **99,5** (31) | +0,5 |
| Fermuar² | 99,5 | 98,2 | **97,5** (60) | −2,0 |
| **Ortalama** | **99,0** | **98,0** | **97,9** (688) | **−1,1** |

² Kapsül, fayans ve fermuar finalleri daha önce v1 ile bir kez görülmüştü; v3 sonucu bunlarda "ikinci değerlendirme"dir (DEC-014).

Kaynaklar: makale ek Tablo S1 (ortalama Tablo 1), anomalib PatchCore README'si (WRN-50, seed 42), proje `final_v3_all.md`. Makalenin %25 ve %1 sütunları ile projenin `dev_confirm` sütunu ayrıntılı belgede.

**Tabloyu nasıl anlatırsın?**
- **7 üründe önde, 5'inde eşit, 3'ünde gerideyiz** (diş fırçası, fermuar, hap).
- **Diş fırçası ortalamayı tek başına yaklaşık 1,2 puan düşürüyor.** Final testte yalnız 17 görüntü var; %95 güven aralığı [0,53; 1,00]. Aynı ürün `dev_confirm`de 100,0. Yani sorun büyük olasılıkla küçük örneklem.
- Diş fırçası çıkarılınca proje 99,1, makale 98,9. **Bunu "aslında daha iyiyiz" diye kullanma.** Yalnız farkın nerede toplandığını gösterir; tezde raporlanan sayı yine 97,9.
- **Hapta herkes zorlanıyor:** makale 96,0, anomalib 92,4, biz 94,9.

## H.6 Piksel düzeyi ve bölge düzeyi

| Ölçü (ortalama) | Makale %10 | anomalib | Proje (`dev_confirm`) |
|---|---:|---:|---:|
| Piksel AUROC | 98,1 | 98,0 | 97,9 |
| PRO / AUPRO | 93,5 | raporlanmadı | 92,4 |

- **Piksel AUROC**, ısı haritasının kusurlu pikselleri ne kadar iyi gösterdiğini ölçer. **PRO**, büyük ve küçük kusurları eşit ağırlıkla sayar.
- Projede bu iki ölçü **finalden değil, `dev_confirm`den**; çünkü final ısı haritaları saklanmadı.
- Belirgin geri kaldığımız tek ürün **ahşap** (piksel AUROC 89,4; makale 95,1). anomalib de ahşapta geride (93,4). Merkez kırpma yapmamamız doku kenarlarında yanlış alarmı artırıyor olabilir; bu bir tahmin, ayrıca ölçülmedi.

## H.7 Kaynaklar nereden bulundu?

Hocan sorarsa:
- **Dergi makaleleri Web of Science'tan.** Web of Science Core Collection'da `TS=(PatchCore) AND TS=(MVTec*)` sorgusuyla, *Article* ve *SCI-EXPANDED* süzgeçleriyle tarama yapıldı. 21 sonuç çıktı ve sonuç listesi `docs/savedrecs.xlsx` olarak dışa aktarıldı.
- **Seçim ölçütleri açık.** PatchCore'u MVTec AD'nin 15 ürününde kendisi çalıştırıp sonuç veren makaleler alındı. Değerleri orijinal makaleden aktaranlar alınmadı. Kullanılmayan 14 makalenin her birinin nedeni kaynak belgesinde yazıyor.
- **Makaleler tam metinden okundu.** Sayılar, yayıncı sitelerindeki (IEEE Xplore, MDPI) açık erişimli tam metinlerin tablolarından aktarıldı.
- **Orijinal makale ve anomalib taramanın dışında.** İkisi de konferans bildirisi; *Article* süzgeci bunları dışarıda bırakıyor. Yöntemin asıl kaynağı oldukları için başvuru noktası olarak kullanıldılar.

**Okunacak ana kaynaklar:**

| Kaynak | Bağlantı |
|---|---|
| PatchCore makalesi, ücretsiz hakemli sürüm (CVF) | https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf |
| PatchCore makalesi, ekleri içeren sürüm (arXiv; Tablo S1, S2) | https://arxiv.org/abs/2106.08265 |
| PatchCore, yayıncı kaydı (IEEE, DOI) | https://doi.org/10.1109/CVPR52688.2022.01392 |
| HR-Pro, IEEE Access (açık erişim, DOI) | https://doi.org/10.1109/ACCESS.2026.3725847 |
| FR-PatchCore, Sensors (açık erişim, DOI) | https://doi.org/10.3390/s24051368 |
| ViT-Core+, IEEE Access (açık erişim, DOI) | https://doi.org/10.1109/ACCESS.2025.3618462 |
| SA-PatchCore, IEEE Access (açık erişim, DOI) | https://doi.org/10.1109/ACCESS.2023.3234745 |
| Işık ve tekrarlanabilirlik çalışması (Vo vd.), IEEE Access (DOI) | https://doi.org/10.1109/ACCESS.2026.3735579 |
| DomainShield-AD, Measurement Science and Technology (DOI) | https://doi.org/10.1088/1361-6501/ae8e9b |
| anomalib PatchCore sonuç tablosu | https://github.com/open-edge-platform/anomalib/blob/main/src/anomalib/models/image/patchcore/README.md |

**Künye (kaynakça için):** Roth, K., Pemula, L., Zepeda, J., Schölkopf, B., Brox, T., Gehler, P. (2022). Towards Total Recall in Industrial Anomaly Detection. *IEEE/CVF CVPR*, s. 14298–14308. DOI: 10.1109/CVPR52688.2022.01392

## H.8 Hocaya kısa cevap

> "Modelimiz PatchCore'un CPU'da çalışan, daha hafif bir uygulaması. Makalenin aynı ayarı MVTec AD'de %99,0 görüntü AUROC'u raporluyor; bizim kilitli final testimizde %97,9. Web of Science'ta `PatchCore` ve `MVTec` sorgusuyla 21 SCIE makalesi bulduk; PatchCore'u kendisi çalıştıran dördünde sonuç 98,6 ile 99,0 arasında. Biz bu aralığın 0,7 puan altındayız, piksel düzeyinde ise üçünün de üzerindeyiz. Farkın büyük kısmı yalnız 17 görüntülü diş fırçasından geliyor; 15 ürünün 12'sinde makaleyle aynı ya da öndeyiz. Ölçümler aynı görüntülerde yapılmadı: makaleler resmî test setinin tamamını kullanıyor; biz eşiği ayrı bir bölmede seçip sonucu test setinin %40'ı olan, bir kez açılan kilitli bir bölmede raporluyoruz."

## H.9 Kendini sına

1. Karşılaştırmada hangi dört grup sonuç yan yana konuldu? anomalib neden eklendi?
2. Makalenin %99,0'ı ile bizim %97,9 neden doğrudan yarıştırılmamalı? İki neden söyle.
3. Makaleyle kurulum farklarımızdan üçünü say. Neden daha hafif kurduk?
4. Farkın çoğu hangi üründen geliyor? Bu üründe neden kesin bir yargıya varılamaz?
5. "Diş fırçası hariç 99,1'iz" cümlesini neden iddia olarak kullanmamalısın?
6. Piksel AUROC sonucumuz neden finalden değil? Hangi üründe belirgin geri kalıyoruz?
7. Kaynakları nereden buldun? Web of Science taramasını nasıl yaptın, makaleleri nasıl seçtin?
8. Web of Science taramasından sayısal karşılaştırmaya giren makaleler hangileri, PatchCore'a ne sonuç veriyorlar? Biz neredeyiz?
9. Taramadaki hangi iki makale Görüntü Bekçisi'ni destekliyor? Nasıl?

## H.10 Cevaplar

**1.** Dört grup: PatchCore'un orijinal makalesi (Roth vd., CVPR 2022), Web of Science taramasındaki dört dergi makalesi, anomalib kütüphanesi ve projenin kilitli final testi. anomalib, makalenin sayısını bağımsız bir yazılımın tekrarladığında ne çıktığını gösterdiği için eklendi. Orada %98,0 çıkıyor; bizim %97,9'umuz buna çok yakın.

**2.**
- **Görüntüler farklı.** Makale resmî test setinin tamamını (1.725 görüntü) kullanıyor; biz onun %40'ı olan 688 görüntülük kilitli final bölmesini.
- **Yöntem farklı.** Makale eşik seçmeden yalnız AUROC raporluyor; biz eşiği ayrı bir bölmede (`dev_search`) seçiyoruz ve finale dokunmuyoruz.
- **Örneklem küçük.** Bizim bölmemizde bazı ürünlerde görüntü sayısı çok az (diş fırçası 17); bu da sonucu oynak yapıyor.

**3.** Özellik boyutu 512 (makale 1024), merkez kırpma yok (makale 224 kırpıyor), skor yeniden ağırlıklandırması yok, yalnız CPU (makale GPU ve faiss). Nedeni tezin iddiası: güvenilirlik, tekrarlanabilirlik ve düşük maliyet. Daha büyük girdi ve ensemble de denendi (DEC-016); ön kayıtlı terfi kuralını geçemedi.

**4.** Diş fırçası: final 81,7, makale 99,7. Final testte yalnız 17 diş fırçası görüntüsü var; %95 güven aralığı [0,53; 1,00], yani çok geniş. Aynı ürün `dev_confirm`de 100,0.

**5.** Çünkü bir ürünü sonradan çıkarmak, sonucu beğenilen yöne çekmek olur (seçici raporlama). Bu hesap yalnız farkın nerede toplandığını gösterir. Tezde raporlanan sayı 15 ürünün tamamıyla 97,9'dur.

**6.** Final ısı haritaları saklanmadı. Final yeniden açılamayacağı için piksel ölçüleri ayarlamada kullanılmamış `dev_confirm`den alındı. Belirgin geri kalınan ürün ahşap: 89,4, makalede 95,1. anomalib de ahşapta geride (93,4).

**7.** Web of Science Core Collection'da `TS=(PatchCore) AND TS=(MVTec*)` sorgusuyla, belge türü *Article* ve dizin *SCI-EXPANDED* süzgeçleriyle tarama yapıldı. 21 makale çıktı, liste `docs/savedrecs.xlsx` olarak dışa aktarıldı. Seçim ölçütü: PatchCore'u MVTec AD'nin 15 ürününde kendisi çalıştırıp AUROC veren makaleler. Dördü bu ölçütü sağladı. Değerleri orijinal makaleden aktaranlar (WEDGE-Net, FastADnet) alınmadı. Sayılar yayıncı sitelerindeki açık erişimli tam metinlerin tablolarından okundu. Orijinal PatchCore makalesi ve anomalib konferans bildirisi olduğu için taramada çıkmıyor; başvuru noktası olarak ayrıca kullanıldı.

**8.** HR-Pro (Feng vd., *IEEE Access* 2026): 99,0; bizimle aynı omurga ve coreset %10. FR-PatchCore (Jiang vd., *Sensors* 2024): 98,7. ViT-Core+ (Jeon vd., *IEEE Access* 2025): 98,7. SA-PatchCore (Ishida vd., *IEEE Access* 2023): 98,6. Aralık 98,6–99,0; biz 97,9 ile en düşüğün 0,7 puan altındayız. Piksel düzeyinde 97,9 ile üç yeniden üretimin de (97,4–97,6) üzerindeyiz.

**9.** Vo vd. (2026, *IEEE Access*): ışık değişiminde PatchCore kararlarının %16,5–%32,6'sı değişiyor; yazarlar güvenilir kullanım için alan kayması tespiti öneriyor. Chen vd. (2026, *Measurement Science and Technology*): kaymayı ölçüp izle / ayarla / durdur biçiminde kademeli yanıt veren bir çerçeve. Görüntü Bekçisi de görüntünün normal çekimlere benzemediğini fark edip vakayı insana gönderiyor; yani iki makalenin önerdiği şeyi yapıyor.
