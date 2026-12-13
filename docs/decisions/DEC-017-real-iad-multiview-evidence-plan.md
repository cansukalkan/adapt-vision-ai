# DEC-017: Gerçek Çok Açılı Ek Kanıt — Real-IAD (Plan)

- **Tarih:** 13 Aralık 2026
- **Durum:** **Yapılmadı — gelecek çalışma** (ürün sahibinin kararı, 13 Aralık 2026). Teslime yakın yeni veri seti, bölme ve final ölçümü eklemenin riski, getireceği farktan büyük görüldü. Lisans kontrolü ve plan, gelecek çalışma için kayıtta duruyor. Veri indirilmedi, hiçbir ölçüm yapılmadı.
- **Karar veren:** Ürün sahibi (Öncelik 6 / B: "çok açılı veri seti ekle; lisans koşullarını kontrol etmeden kullanma").
- **İlgili:** Öncelik 6 / A ([tta_consistency.md](../results/tta_consistency.md)): MVTec AD'de "ek kanıt" yalnız dönüşüm altında tutarlılık olabilir, çünkü her örnek tek fotoğraftır.

## Neden

MVTec AD'de aynı nesnenin başka açıdan çekilmiş görüntüsü yoktur. "Ek kanıt iste" bu yüzden şu an gerçek yeni bilgi getiremez; yalnız aynı fotoğrafın dönüştürülmüş kopyalarıyla kararın kırılgan olup olmadığını gösterir (A). Gerçek ek kanıt, **aynı ürünün başka kamera açılarından çekilmiş görüntüleridir**. Real-IAD (Wang vd., CVPR 2024) her ürün örneği için 5 farklı açıdan çekilmiş görüntü ve piksel maskeleri sunar.

## Lisans ve erişim (13 Aralık 2026'da kontrol edildi)

| Konu | Durum | Kaynak |
|---|---|---|
| Lisans | **CC BY-NC-SA 4.0** (atıf, ticari olmayan kullanım, aynı lisansla paylaşım) | Hugging Face veri kartı ve `LICENSE.txt` |
| Kullanım amacı | "Real-IAD is released for research purpose only." Tez ticari olmayan bir araştırmadır: **uygun**. | Hugging Face veri kartı |
| Erişim | Kapılı: Hugging Face hesabıyla giriş yapıp koşulları kabul etmek gerekir; onay otomatik. **Bu adımı yalnız ürün sahibi yapabilir.** | Hugging Face veri sayfası |
| Atıf | Wang, C. vd. (2024). Real-IAD: A Real-World Multi-View Dataset for Benchmarking Versatile Industrial Anomaly Detection. CVPR 2024, 22883–22892. | Proje sayfası |
| Paylaşım | Görüntüler depoya **konmaz** (`data/` git dışı). Tezde gösterilen Real-IAD görüntüleri ve türevleri (ısı haritası) CC BY-NC-SA 4.0 ve atıfla verilir. | Lisans koşulu |

## Önerilen kapsam (ölçümden önce yazıldı)

- **Çözünürlük:** `realiad_512` (ürün başına 0,3–0,55 GB). Tam çözünürlük 507 GB'tır, kullanılmaz.
- **Ürünler (3):** `toothbrush`, `zipper` (MVTec'te de olan ürünler; karşılaştırma kolay), `pcb` (çok parçalı, açıya duyarlı). Toplam ≈ 1,4 GB.
- **Bölme:** Real-IAD'in kendi `realiad_jsons` bölmesi (train / test). Test kısmı bizim kuralımızla geliştirme (`dev_search`, `dev_confirm`) ve final olarak **örnek düzeyinde** bölünür: aynı ürün örneğinin 5 açısı hep aynı bölmede kalır (sızıntı olmasın diye).
- **Model:** etkin v3 ayarı (PatchCore, WideResNet-50-2, 256, %10, k = 1), değiştirilmeden. Her açı için ayrı banka (açılar birbirine benzemez).
- **"Ek kanıt iste" akışı:** vaka tek açıyla açılır; ek kanıt istenince aynı örneğin **diğer 4 açısı** skorlanır ve ısı haritalarıyla gösterilir. Bu, A'daki dönüşüm kopyalarının yerini alan **gerçek** ek kanıttır.
- **Ön kayıtlı soru:** Tek açıya göre, 5 açının birlikte kullanılması (örnek skoru = açıların en yüksek z-skoru) örnek düzeyinde AUROC'u artırıyor mu? Ek kanıt istenen sınır vakalarda karar ne sıklıkla değişiyor? Eşik ve birleştirme kuralı `dev_search`'te seçilir; final bir kez.

## Yapılmayacaklar

- Erişim koşulları kabul edilmeden veri indirilmez.
- Real-IAD sonuçları MVTec sonuçlarıyla aynı tabloda "aynı deney" gibi sunulmaz.
- Görüntüler, maskeler ya da veri türevleri depoya yüklenmez.

## Ürün sahibinden beklenirdi (plan uygulanırsa)

1. Hugging Face hesabıyla <https://huggingface.co/datasets/Real-IAD/Real-IAD> sayfasında koşulları kabul etmek.
2. Yalnız okuma yetkili bir erişim anahtarı (token) oluşturup `secrets/hf_token.txt` dosyasına koymak (bu klasör git dışıdır). Anahtar sohbete yazılmaz.
