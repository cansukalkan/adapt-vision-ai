# 3D Ofis — Varlık ve Lisans Envanteri

needs §28.7: Sahnedeki her model, doku ve animasyonun kaynağı ve lisansı burada kayıtlıdır.

| Varlık | Kaynak | Lisans | Dosya |
|---|---|---|---|
| Oda, duvarlar, zemin | Three.js temel geometrileri ile kodda üretildi (`src/office/scene.ts`) | Proje kodu | — |
| Masalar ve ekranlar | Kodda kutu geometrileri | Proje kodu | — |
| Avatarlar (gövde + baş) | Kodda silindir ve küre | Proje kodu | — |
| Ortak pano yazıları | Tarayıcıda canvas'a çizilen metin | Proje kodu | — |
| Demo görüntüleri | MVTec AD (sunucudan gelir, bkz. `demo/fixtures/fixtures.json`) | CC BY-NC-SA 4.0 | `demo/fixtures/mvtec_ad/` |

**Harici GLB, doku veya animasyon dosyası kullanılmadı.** İlk sahnenin indirilen toplam boyutu yaklaşık 130 KB'tır (sıkıştırılmış JavaScript); needs §28.6'daki ≤10 MB hedefinin çok altındadır.

| Yazılım kütüphanesi | Sürüm | Lisans |
|---|---|---|
| three | 0.170.0 | MIT |
