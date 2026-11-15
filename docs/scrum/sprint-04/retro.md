# Sprint 4 Retrospektif

## İyi gidenler

- **Kuralları ölçümden önce yazmak.** Belirsizlik bandı (0,85–1,15) ve sınırlar, hiçbir vaka yönlendirilmeden DEC-005'te kayda geçti. İlk gerçek kapsül vakası tam bu banda düştü.
- **Kadroyu gerçek işle büyütmek.** 30 ajan dekor olmadı. Görsel analiz ve veri kontrolleri gerçekten aşamalara bölündü; her aşama önbellek üzerinden bağımsız ve yeniden çalıştırılabilir oldu.
- **Testin ofisi gerçek yerleşimde sınaması.** "Hiçbir yol masa üstünden geçmez" testi gerçek 30 ajanlık yerleşimde bütün rol çiftleri için koşuyor.
- **Ekran görüntüleri yine hata yakaladı:**
  - CANLI kutusunun 2D panoyu örtmesi;
  - gizli panonun 3D sahneyi örtmesi;
  - klasik skorun yanlış yuvarlanması ("0,18 ≤ 0,18").

## Zorlananlar

- **Doğrulamada eksik çıktı.** Kampanya rolleri ilk sayımda gerçek veride görülmedi (20/30), çünkü yeni kodla gerçek kampanya çalışmamıştı. Yalnız testte geçmek yetmedi; Docker'da gerçek bir kampanya koşturulunca 27/30 doğrulandı.
- **Windows'ta kabuk tırnakları.** Uzun düzeltme betikleri heredoc içinde bozuldu; betikler dosyaya yazılıp çalıştırıldı. PowerShell 5.1, Türkçe karakterli `.ps1` dosyalarını ancak BOM ile doğru okuyor.
- **Ağır yük ölçülemedi.** Sıcak önbellekle vaka 0,3 sn'de bitiyor; worker ve ofis aynı anda ağır yük altında ölçülemedi.
- **Docker derlemesi 34 dakika sürdü** (S2'de 5,5 dakika). Bağımlılık katmanlarının önbelleği kullanılamadı; nedeni araştırılmadı.

## Aksiyonlar

1. Her sprint sonunda "gerçek olayda görülen ajan / toplam ajan" sayımı kabul kaydında yer alacak.
2. Sprint 6 performans raporu: soğuk önbellekle kampanya çalışırken ofis FPS ve CPU ölçümü.
3. Docker derleme süresi ve imaj boyutu Sprint 6'da (PB-49 ile birlikte) ele alınacak.
