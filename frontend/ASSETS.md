# 3D Ofis — Varlık ve Lisans Envanteri

needs §28.7: Sahnedeki her model, doku ve animasyonun kaynağı ve lisansı burada kayıtlıdır.

| Varlık | Kaynak | Lisans | Dosya |
|---|---|---|---|
| Oda, departman zeminleri, cam bölmeler, koridor | Three.js temel geometrileri ile kodda üretildi (`src/agents/world.ts`) | Proje kodu | — |
| Masalar, ekranlar, sandalyeler, bitkiler, sunucu dolabı, onay masası, durum ekranı | Kodda kutu/silindir/küre geometrileri | Proje kodu | — |
| İnsansı avatarlar (bacak, gövde, kol, baş, saç) ve yürüme/yazma animasyonları | Kodda kutu ve küre; animasyon kodla (`src/agents/avatar.ts`) | Proje kodu | — |
| Durum ekranı yazıları, etiketler, tabelalar | Canvas'a çizilen metin ve HTML etiketler | Proje kodu | — |
| Ofis dekoru: beton zemin, şehir manzarası ve bilgisayar ekranı dokuları (canvas), pencereler, saksı bitkileri (paşa kılıcı, kauçuk ağacı, monstera, sukulent), siyah metal raflar ve klasörler, oturma köşesi, yazıcı, su sebili, duvar saati, siyah ayaklı ahşap masa, ofis sandalyesi, masa üstü bilgisayar seti ve çöp kutusu | Canvas'ta çizilen dokular ve kodda kutu/silindir geometrileri (`src/agents/decor.ts`) | Proje kodu | — |
| Oturma duruşu (masada oturur, görev devrinde kalkıp yürür) | Kodla (`src/agents/avatar.ts`) | Proje kodu | — |
| Başlık ikonları | Kodda sabit SVG çizgi ikonları, Lucide tarzı (`src/shared/icons.ts`) | Proje kodu | — |
| Demo görüntüleri | MVTec AD (sunucudan gelir, bkz. `demo/fixtures/fixtures.json`) | CC BY-NC-SA 4.0 | `demo/fixtures/mvtec_ad/` |

**Harici GLB, doku veya animasyon dosyası kullanılmadı.** Ajanlar sayfasının indirilen toplam boyutu yaklaşık 140 KB'tır (sıkıştırılmış JavaScript); needs §28.6'daki ≤10 MB hedefinin çok altındadır.

| Yazılım kütüphanesi | Sürüm | Lisans |
|---|---|---|
| three | 0.170.0 | MIT |
| @fontsource/poppins (Poppins yazı tipi, 400/500/600; Latin ve Latin-ext alt kümeleri) | 5.3.0 | SIL Open Font License 1.1 (yazı tipi), MIT (paket) |

Poppins, Muayene, Deneyler ve Proje sayfalarında kullanılır ve derlemeye gömülüdür; sunumda internet gerekmez. Ajanlar sayfası sistem yazı tipiyle kalır.
