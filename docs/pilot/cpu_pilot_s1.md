# CPU Kaynak Pilotu — Sprint 1

**Ne ölçüldü?** Bu bilgisayarda küçük görsel modelin (MobileNetV3-Small) bir görüntüyü ne kadar sürede işlediği ve ne kadar bellek kullandığı. Bu bir **hız ve bellek** ölçümüdür; modelin kusurları ne kadar iyi bulduğunu ölçmez.

- **Tarih:** 15 Kasım 2026
- **Ham sonuçlar:** [`cpu_pilot_s1.json`](cpu_pilot_s1.json)
- **Betik:** [`scripts/cpu_pilot.py`](../../scripts/cpu_pilot.py)
- **Yeniden çalıştırma:** `uv run --extra vision python scripts/cpu_pilot.py`

## Ortam

| | |
|---|---|
| İşlemci | Intel Core Ultra 7 155H (16 fiziksel / 22 mantıksal çekirdek) |
| Bellek | 31,4 GB |
| GPU | Kullanılmadı (yalnız CPU) |
| Yazılım | Python 3.12, PyTorch (CPU) ve torchvision; sürümler JSON dosyasında |
| İş parçacığı | 4 (`torch.set_num_threads(4)`) |

## Yöntem

1. **Model:** MobileNetV3-Small, ImageNet ağırlıkları (`IMAGENET1K_V1`), **yeniden eğitim yok**.
   - Ağırlık dosyası `mobilenet_v3_small-047dcff4.pth`, SHA-256 `047dcff4…94f4e1f`.
   - Özellikler `features[:9]` katmanından alınır. Çıktı 48 kanallı 14×14'lük bir haritadır; haritadaki her nokta bir "patch" (görüntü parçası) özelliğidir.
2. **Veri:** `capsule` kategorisinin resmi eğitim kümesinden seed'li 25 normal görüntü. İlk 5'i ısınma için kullanıldı ve zamanlamaya katılmadı; ölçüm kalan 20 görüntüde yapıldı. Test ve final verisine dokunulmadı.
3. **Giriş:** 224×224 piksel, batch = 1.
4. **Patch bankası:** İlk 10 ölçüm görüntüsünden 1.960 patch alındı (üst sınır 5.000). Kalan 10 görüntünün her patch'i için bankadaki en yakın normal patch arandı (k=1, scikit-learn).

## Sonuçlar (20 görüntü)

| Adım | Ortalama | p50 | p95 | En kötü |
|---|---:|---:|---:|---:|
| Okuma + ön işleme | 32,1 ms | 31,4 ms | 35,1 ms | 40,9 ms |
| Özellik çıkarma (encoder) | 5,4 ms | 5,0 ms | 6,9 ms | 11,2 ms |
| En yakın komşu sorgusu | 13,5 ms | 8,6 ms | 36,4 ms | 57,7 ms |
| **Görüntü başına toplam** | **51,8 ms** | **44,9 ms** | **80,3 ms** | **95,9 ms** |

- Model yükleme: 7,8 s. Bu sürenin içinde ağırlık dosyasının ilk indirmesi de var; ölçümlere dahil değildir.
- Bankayı kurma (fit): 0,013 s.
- **Tepe bellek (pilot süreci):** 435 MB.

## Sistemin toplam bellek kullanımı (ölçüm anında)

| Bileşen | Bellek |
|---|---:|
| PostgreSQL container'ı | 49 MB |
| Docker/WSL sanal makinesi (`vmmemWSL`, container dahil) | ~1.770 MB |
| Docker Desktop arayüzü ve arka plan süreçleri | ~820 MB |
| API sunucusu (FastAPI) | 95 MB |
| Pilot / gelecekteki CPU worker | 435 MB |
| Tarayıcı (Edge) | ~240 MB |
| **Toplam (yaklaşık)** | **~3,4 GB** |

needs NFR-14 ve NFR-19 için başlangıç hedefi ≤ 8 GB'tır. Ölçülen toplam bu hedefin altındadır. En büyük pay Docker/WSL'nindir (needs §30.1'de öngörülen risk).

## Yorum ve kararlar

- Görüntü başına p95 80 ms, NFR-06 hedefinin (p95 ≤ 10 s) çok altındadır. Bu nedenle **küçültme gerekmedi**. needs §7.1'deki başlangıç profili (224×224, en fazla 5.000 patch, önce 100 normal eğitim görüntüsü) S2'de olduğu gibi kullanılabilir.
- En pahalı adım görüntüyü diskten okuma ve yeniden boyutlandırmadır (32 ms). Bu yüzden S2'de özellikler diske önbelleklenecek (needs §7.1): aynı görüntü için ağ tekrar çalıştırılmayacak.
- Ölçüm tek koşudur, 20 görüntü ve tek kategoriyle yapılmıştır. Başka uygulamalar açıkken süreler değişebilir. Bunlar garanti değil, plan için kaba değerlerdir.
- Düşük çözünürlük (224×224) ince çatlakları kaybettirebilir. Bu etki S2'deki doğruluk deneylerinde ayrıca incelenecek.
