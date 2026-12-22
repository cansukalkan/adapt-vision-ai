# DEC-023: İkinci Model Karşılaştırması (PaDiM, aynı özellikler) — Ön Kayıt

- **Tarih:** 2026-12-22
- **Durum:** Ön kayıt (sonuçlardan önce yazıldı ve commit edildi)
- **Bağlam:** Dış değerlendirme, model seçiminin daha güçlü savunulması için ikinci bir anomali
  tespit modeliyle karşılaştırma önerdi. Projede v1 MobileNetV3 ile PatchCore karşılaştırması
  zaten var ([model_v3_dev.md](../results/model_v3_dev.md)); literatürün standart ikinci
  karşılaştırma noktası olan **PaDiM** (Defard vd., 2021) eksikti. EfficientAD eğitim ve GPU
  gerektirdiği için kapsam dışıdır (tezin eğitimsiz, CPU iddiası; DEC-010).

## Karar

1. **Model:** PaDiM, PatchCore ile **aynı özellikler** üzerinde (WRN50-2, layer2+layer3, 256 px,
   512 boyut; özellik önbelleği ortaktır). Böylece fark yalnız *karar başlığından* gelir:
   PatchCore = bellek bankasında en yakın komşu; PaDiM = her patch konumunda çok değişkenli
   Gauss (ortalama + kovaryans) ve Mahalanobis uzaklığı. Görüntü skoru = en yüksek patch skoru.
2. **Sabit ayarlar (ayarlanmaz):** rastgele seçilmiş **d = 100** özellik boyutu (PaDiM'in
   ResNet18 ayarı; tohum 20261222), kovaryansa **ε = 0,01·I** düzenlemesi. Eğitim görüntüleri
   PatchCore bankasınınkiyle aynıdır (`split_train` banka kısmı). Hiçbir ayar geliştirme
   verisinde aranmaz.
3. **Veri:** 15 ürün; ölçüm yalnız **dev_confirm** bölümünde. `final_test` açılmaz
   (SplitGuard her görüntüde denetler).
4. **Ölçüler:** görüntü AUROC (ürün başına ve ortalama), ortalama farkın %95 bootstrap güven
   aralığı (ürün içinde tabakalı yeniden örnekleme, 2000 tekrar), skorlama süresi (özellik
   çıkarma hariç; ikisi için aynıdır) ve model boyutu.
5. **Ürüne etkisi yok:** Sonuç ne çıkarsa çıksın etkin model (v3.2 PatchCore) değişmez. Bu
   karşılaştırma yalnız model seçiminin gerekçesini güçlendirmek içindir. PaDiM daha iyi
   çıkarsa bu açıkça raporlanır ve ileri çalışmaya yazılır.

## Sınırlar (önceden)

- PaDiM'in özgün hâli üç katman ve 550 boyut kullanır; burada PatchCore'un özellikleri
  paylaşıldığı için "aynı özelliklerde PaDiM-tipi başlık" ölçülür, özgün makalenin sayısı değil.
- dev_confirm küçüktür (342 görüntü); güven aralıkları geniş olabilir.
