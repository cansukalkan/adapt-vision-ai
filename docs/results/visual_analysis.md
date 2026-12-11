# Görsel Analiz: 15 Ürünlük Izgara, Kusur Türü Kırılımı ve Başarı / Başarısızlık Örnekleri

Güncelleme: 11 Aralık 2026. Model: v3.2 (PatchCore 256; v3 ile aynı model ve eşikler).
Isı haritaları arayüzdekiyle aynıdır: patch ızgarası → σ = 4 Gauss → orijinal boyut; renk ölçeğinin üst sınırı karar eşiğinin 2 katıdır.

## 1. 15 ürün: sağlam, kusurlu, gerçek maske, ısı haritası

![15 ürünlük ızgara](figures/category_grid.png)

- **Üreten:** `scripts/make_category_grid.py`. Görüntüler vaka galerisinden (dev_search; eğitim bankasında ve final testte yok).
- **Okuma:** Her satırın solunda iki görüntünün skoru ve modelin kararı var. Kırmızı = yanlış karar.
- **Sonuç:** 30 görüntünün 29'unda karar doğru. Tek hata **hapta çatlak**: skor 0,56, eşik 0,63 → "sağlam". Bu, final testteki hap/çatlak zayıflığıyla tutarlıdır (§2). Gizlemek için başka örnek seçilmedi.
- Isı haritası, kusurun yerini çoğu üründe doğru gösteriyor: fındık baskısı, şişe kırığı, fayans çatlağı, halı metal kirlenmesi.
- Ahşapta küçük deliklerin haritası soluktur. Bu, ahşabın piksel düzeyindeki en düşük sonucuyla (P-AUROC 0,894, [metrics_extended.md](metrics_extended.md) §2) uyumludur.

## 2. Kusur türüne göre yakalama oranı (final)

Tam tablo: [metrics_extended.md §1b](metrics_extended.md). 15 ürünün final skorlarından, dondurulmuş eşikte.
%80'in altında kalan kusur türleri:

| Ürün | Kusur türü | Yakalanan / toplam |
|---|---|---:|
| Diş fırçası | defective | 5 / 12 |
| Vida | manipulated_front (bozuk ön yüz) | 6 / 10 |
| Hap | crack (çatlak) | 7 / 10 |
| Ahşap | hole (delik) | 3 / 4 |
| Kablo | poke_insulation (yalıtımda delik) | 3 / 4 |
| Kapsül | scratch (çizik) | 7 / 9 |
| Metal somun | scratch (çizik) | 7 / 9 |

Ortak özellik: **küçük, ince ya da düşük kontrastlı** kusurlar (çizik, ince çatlak, küçük delik). Büyük ve belirgin kusurlar (kırık, kirlenme, eksik parça, renk) hemen her üründe tam yakalanıyor. Kusur türü başına örnek sayısı küçüktür (çoğunda 3–10); tek tek oranlar geniş aralıkla okunmalıdır.

## 3. En iyi 3 ve en kötü 3 vaka

![Başarı ve başarısızlık örnekleri](figures/failure_cases.png)

- **Veri:** 15 ürünün `dev_confirm` bölmesi (342 görüntü; ayarlamada hiç kullanılmadı). Burada 4 yanlış pozitif, 10 yanlış negatif var.
- **Final hataları neden görsel olarak gösterilmiyor:** Final kayıtlarında görüntü yolu saklanmıyor. Final görüntülerine sonradan yeniden bakmak da tek-açılış kuralının dışında kalır. Final hataları §2'deki kusur türü tablosunda sayı olarak var.
- **Seçim:** skor / eşik oranına göre. En emin yanlış alarmlar en yüksek oranlı sağlamlar, en emin kaçırmalar en düşük oranlı kusurlular, en net tespitler en yüksek oranlı kusurlular.
- **Üreten:** `scripts/failure_analysis.py`. Sayılar: `failure_cases.json`.

### En kötü 3 yanlış pozitif (sağlam ama "kusurlu")

1. **Hap (oran 1,13×):** Sağlam hapın üstündeki kırmızı benekler bu üründe doğal desendir. Bu görüntüde beneklerin yoğunluğu ve dağılımı alışılmadık olduğu için harita beneklerin üstünde ısınıyor. Model "normalden farklı" olanı buluyor, ama bu fark bir kusur değil.
2. **Kapsül (1,10×):** Kapsülün üst tarafında küçük bir toz ya da leke noktası var, harita da orada hafifçe ısınıyor. Gerçek bir kusur değil ama gerçekten normal dışı bir iz.
3. **Vida (1,06×):** Vidanın duruş açısı ve konumu görüntüden görüntüye çok değişiyor. Belirgin bir sıcak bölge yok; skor eşiğin ancak %6 üstünde.

**Ortak nokta:** Üç yanlış alarmın üçü de **sınırın hemen üstünde** (eşiğin 1,06–1,13 katı). Eşikten uzak, emin bir yanlış alarm yok. Bunlar insan incelemesine düşmesi gereken sınır vakalarıdır; sistem de sınıra yakın skorlarda "ek kanıt / insan kararı" yoluna gidiyor.

### En kötü 3 yanlış negatif (kusurlu ama "sağlam")

1. **Diş fırçası (0,74×):** Kusur, kılların arasında küçük bir bölge. Kıl dokusu normal görüntülerde de çok değişken olduğundan harita bu bölgeyi öne çıkarmıyor. Ayrıca diş fırçasının eşiği, 5 sağlam görüntülü küçük bir geliştirme setinde seçildiği için yüksek kaldı. Finaldeki zayıflığın (%60,8 dengeli doğruluk) iki nedeni burada birlikte görünüyor.
2. **Izgara (0,86×):** Yapışkan lekesi, görüntünün en üst kenarında küçük bir nokta. Kenar bölgesi ve 256 piksellik girdide birkaç patch'lik bir alan; düzenli ızgara deseni içinde sinyal zayıf kalıyor.
3. **Hap (0,92×):** Hapın sol kenarında ince bir çatlak. Harita çatlağın üstünde ısınmıyor. İnce çatlak, modelin 8 piksellik patch adımına göre çok dar kalıyor. Final tablosundaki hap/çatlak (7/10) ile aynı örüntü.

**Ortak nokta:** Kaçırılan kusurlar **küçük, ince ya da kenarda**. Modelin çözünürlük sınırıyla açıklanıyor: girdi 256 × 256, patch adımı 8 piksel. 1024 piksellik bir görüntüde bu, 30 pikselden küçük kusurların tek bir patch içinde eriyebileceği anlamına geliyor.

### En iyi 3 (en net doğru tespit)

1. **Fermuar (2,46×):** Kumaş kenarında büyük bir yırtık ve dişlerde ikinci bir kusur. Harita iki bölgeyi de ayrı ayrı ve doğru yerde gösteriyor.
2. **Şişe (2,44×):** Şişe ağzına giren yabancı cisim. Harita maskeyle neredeyse birebir örtüşüyor.
3. **Deri (2,36×):** Deri yüzeyindeki yapışkan damlası. Harita tam damlanın üstünde.

**Ortak nokta:** Büyük, yüksek kontrastlı, normal dokudan açıkça farklı kusurlar. Model bunları eşiğin iki katından fazla skorla ve doğru konumla buluyor.

## 4. Sonuç ve gelecek çalışma

- Hatalar rastgele değil, iki net örüntüye ayrılıyor: **sınırdaki sağlamlar** (yanlış alarm) ve **küçük/ince kusurlar** (kaçırma).
- İlki için mevcut tasarım doğru yönde: sınıra yakın skorlar insana gidiyor.
- İkincisi için olası iyileştirmeler:
  - daha yüksek çözünürlük (DEC-010'da aday olan pc320, vidada dev_search AUROC 0,982 ile pc256'nın 0,949'unun üstündeydi; ince kusurlar için ayrı bir ölçüm yok);
  - çok ölçekli patch'ler;
  - küçük geliştirme setlerinde eşik yerine normal-referans eşiği.
- Bunların hiçbiri final verisine bakılarak yapılmadı. Yapılırsa yeni bir ön kayıt ve yeni bir test bölmesi gerekir.
