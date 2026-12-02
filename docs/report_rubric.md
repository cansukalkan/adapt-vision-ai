# Vaka Raporu Değerlendirme Rubriği ve İnsan İnceleme Yönergesi

needs §8.3 ve teslim paketi madde 7. Her vaka raporunun yedi bölümü vardır:

1. gözlenen bulgu;
2. model çıktısı;
3. olası açıklamalar;
4. destekleyen ya da çürüten kanıt;
5. eksik kanıt;
6. önerilen ek inceleme;
7. insan kararı.

İnceleyen kişi bu yönergeye göre karar verir.

## İncelerken neye bakılır?

| # | Soru | Nerede görünür |
|---|---|---|
| 1 | Fotoğrafta gözle görülen bir kusur var mı? | Orijinal görüntü |
| 2 | Isı haritasının kırmızı bölgesi gerçekten o kusurun üstünde mi? | Isı haritası |
| 3 | Model kararı (KUSURLU / SAĞLAM) gözlemle uyuşuyor mu? | Anomali skoru kutusu |
| 4 | Kalite uyarıları ve rota mantıklı mı? Örneğin karanlık görüntüde kalite rotası. | Veri Uzmanı, Yönlendirici |
| 5 | Rapordaki her iddianın dayanağı var mı? "Kanıt yok" yazan iddia var mı? | Kanıt ve öneri |
| 6 | Hakem DoD'yi karşıladı mı? | Hakem kutusu |

## Hangi düğme ne demek?

| Düğme | Anlamı |
|---|---|
| **Onayla** | Model kararı doğru; ısı haritası kusuru (varsa) doğru yerde gösteriyor; rapor yanıltıcı değil. |
| **Reddet** | Model kararı yanlış: kusur var ama "sağlam" dedi, ya da kusur yok ama "kusurlu" dedi. Veya ısı haritası açıkça yanlış yeri gösteriyor. |
| **Ek kanıt iste** | Fotoğraftan emin olamıyorum; daha yakın çekim ya da uzman gerekir. |

**Not alanı:** Kısa gerekçe yaz. Örnekler: "çizik sağ altta, harita doğru", "kusur yok ama kusurlu dedi", "ışık yetersiz".

**Önemli:** Veri setinin etiketi ("veri seti etiketi: kusurlu") ekranda görünür. Kararı **önce fotoğrafa bakarak** ver; etiketi yalnız sonra karşılaştır. Rapor, senin kararını hem model kararıyla hem gerçek etiketle ayrı ayrı karşılaştırır.

## Sonuç raporu (`scripts/human_review_report.py`)

- **İnsan–model uyumu:** "Onayla" oranı ve Cohen kappa (insan "model doğru" dedi mi / model gerçekten doğru mu).
- **Hata türleri:**
  - modelin kaçırdığı kusurlar;
  - yanlış alarmlar;
  - "ek kanıt" istenen vakalar.
- **Kanıt kalitesi:**
  - dayanaklı iddia oranı;
  - "kanıt yok" iddia sayısı;
  - Hakem DoD geçme oranı.
