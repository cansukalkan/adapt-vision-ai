# Dönüşüm Altında Tutarlılık Kanıtı ("Ek kanıt iste", Öncelik 6 / A)

- **Tarih:** 13.12.2026
- **Model:** etkin v3 (PatchCore 256) ve kayıtlı ürün eşikleri. Hiçbir ayar bu ölçüme bakılarak seçilmedi.
- **Veri:** `dev_search` ve `dev_confirm`. Final test kullanılmadı.
- **Ham veri:** `reports/tta/tta_consistency.json` · dönüşüm sürümü `tta_v1`.

## Kısa sonuç

1. **Tutarsızlık hatanın işareti.** `dev_confirm`de modelin yanıldığı görüntülerde kopyaların tutarsız olma oranı %50 (7/14); doğru bildiği görüntülerde %19 (62/328). `dev_search`te %85'e karşı %20 (orada eşik de seçildiği için iyimser). Yani "tutarsız" uyarısı insanın dikkatini gerçekten hatalı vakalara yönlendiriyor.
2. **Ama özgül değil.** Doğru kararların da yaklaşık beşte birinde kopyalar tutarsız; en çok transistörde (12/20). Bu yüzden tutarsızlık kendi başına "hata" demek değildir, "insan baksın" demektir.
3. **Kopyaların ortalaması karar için kullanılmamalı.** Ortalama AUROC `dev_confirm`de 0,9880 → 0,9738 düştü; en çok vida (-0,245) ve ızgara (-0,025). Banka yalnız özgün yöndeki görüntülerden kurulduğu için döndürülmüş kopyalar bazı ürünlerde normali de "farklı" gösteriyor. Bu nedenle etkin modelin kararı değişmedi; kopyalar yalnız ek kanıt olarak gösteriliyor.

## Açık beyan: bu "farklı açı" değildir

MVTec AD'de her örnek **tek bir fotoğraftır**; aynı nesnenin başka açıdan çekilmiş hâli yoktur. Buradaki kopyalar aynı fotoğrafın döndürülmüş, aynalanmış ve hafifçe yakınlaştırılmış hâlleridir. Bu yüzden özellik "farklı açı" değil, **dönüşüm altında tutarlılık kanıtı** olarak adlandırıldı. Gerçek çok açılı kanıt için Real-IAD gibi çok açılı bir veri seti gerekir (B seçeneği).

## Dönüşümler

| Ürün grubu | Ürünler | Kopyalar |
|---|---|---|
| Yönü serbest | şişe, halı, ızgara, fındık, deri, vida, fayans, ahşap | özgün, yatay/dikey aynalama, 90°/180°/270°, 5°, %10 yakınlaştırma (8) |
| Yönü sabit, aynalanabilir | diş fırçası, fermuar | özgün, ±5°, %5 ve %10 yakınlaştırma, yatay aynalama (6) |
| Yönü sabit | kablo, kapsül, metal somun, hap, transistör | özgün, ±5°, %5 ve %10 yakınlaştırma (5) |

Neden: kapsüldeki yazı aynada ters okunur, kablodaki renk sırası aynada yer değiştirir (MVTec'te `cable_swap` kusuru), metal somunda aynalama `flip` kusurunun kendisidir. Küçük döndürmede boş köşe kalmasın diye görüntü merkezden kırpılır.

## `dev_search`

- Ortalama AUROC (15 ürün): tek görüntü **0,9885**, kopyaların ortalaması **0,9812**.
- Kopyaların tutarsız olma oranı: modelin yanıldığı görüntülerde **0,85** (17/20), doğru bildiği görüntülerde **0,20** (133/675).

| Ürün | n | AUROC tek | AUROC ortalama | Yayılım (CV) sağlam | Yayılım (CV) kusurlu | Tutarsız | Hatalı | Hatalı ve tutarsız |
|---|---|---|---|---|---|---|---|---|
| şişe | 34 | 1,000 | 1,000 | 0,126 | 0,032 | 8 | 0 | 0 |
| kablo | 60 | 0,996 | 0,996 | 0,024 | 0,015 | 5 | 1 | 0 |
| kapsül | 54 | 0,998 | 0,993 | 0,171 | 0,060 | 10 | 1 | 1 |
| halı | 46 | 0,971 | 0,995 | 0,048 | 0,047 | 4 | 2 | 2 |
| ızgara | 34 | 1,000 | 1,000 | 0,073 | 0,055 | 10 | 0 | 0 |
| fındık | 44 | 1,000 | 1,000 | 0,041 | 0,025 | 1 | 0 | 0 |
| deri | 48 | 1,000 | 1,000 | 0,172 | 0,044 | 13 | 0 | 0 |
| metal somun | 46 | 1,000 | 1,000 | 0,065 | 0,015 | 8 | 0 | 0 |
| hap | 67 | 0,969 | 0,961 | 0,059 | 0,026 | 16 | 3 | 3 |
| vida | 63 | 0,949 | 0,811 | 0,117 | 0,073 | 22 | 7 | 6 |
| fayans | 48 | 0,996 | 1,000 | 0,026 | 0,025 | 2 | 2 | 1 |
| diş fırçası | 17 | 0,967 | 0,983 | 0,102 | 0,032 | 5 | 2 | 2 |
| transistör | 40 | 1,000 | 1,000 | 0,083 | 0,022 | 24 | 0 | 0 |
| ahşap | 32 | 0,989 | 0,983 | 0,161 | 0,059 | 8 | 1 | 1 |
| fermuar | 62 | 0,994 | 0,997 | 0,140 | 0,044 | 14 | 1 | 1 |

## `dev_confirm`

- Ortalama AUROC (15 ürün): tek görüntü **0,9880**, kopyaların ortalaması **0,9738**.
- Kopyaların tutarsız olma oranı: modelin yanıldığı görüntülerde **0,50** (7/14), doğru bildiği görüntülerde **0,19** (62/328).

| Ürün | n | AUROC tek | AUROC ortalama | Yayılım (CV) sağlam | Yayılım (CV) kusurlu | Tutarsız | Hatalı | Hatalı ve tutarsız |
|---|---|---|---|---|---|---|---|---|
| şişe | 16 | 1,000 | 1,000 | 0,132 | 0,027 | 4 | 0 | 0 |
| kablo | 30 | 0,995 | 0,995 | 0,024 | 0,015 | 2 | 3 | 1 |
| kapsül | 26 | 0,971 | 1,000 | 0,131 | 0,055 | 4 | 1 | 0 |
| halı | 23 | 1,000 | 1,000 | 0,041 | 0,043 | 4 | 1 | 1 |
| ızgara | 14 | 0,975 | 0,950 | 0,089 | 0,050 | 4 | 1 | 0 |
| fındık | 22 | 1,000 | 1,000 | 0,051 | 0,027 | 1 | 0 | 0 |
| deri | 25 | 1,000 | 1,000 | 0,163 | 0,046 | 6 | 0 | 0 |
| metal somun | 23 | 1,000 | 1,000 | 0,067 | 0,014 | 2 | 0 | 0 |
| hap | 33 | 0,914 | 0,921 | 0,057 | 0,027 | 7 | 4 | 3 |
| vida | 33 | 0,985 | 0,740 | 0,117 | 0,060 | 8 | 2 | 1 |
| fayans | 24 | 1,000 | 1,000 | 0,025 | 0,031 | 3 | 0 | 0 |
| diş fırçası | 8 | 1,000 | 1,000 | 0,140 | 0,040 | 1 | 1 | 0 |
| transistör | 20 | 1,000 | 1,000 | 0,088 | 0,021 | 12 | 0 | 0 |
| ahşap | 16 | 0,979 | 1,000 | 0,166 | 0,054 | 5 | 1 | 1 |
| fermuar | 29 | 1,000 | 1,000 | 0,147 | 0,044 | 6 | 0 | 0 |

## Nasıl okunmalı

- **Tutarlı** (bütün kopyalar aynı kararı veriyor): karar küçük dönüşümlere dayanıklı. Bu, kararın **doğru** olduğunu kanıtlamaz; yalnız kırılgan olmadığını gösterir.
- **Tutarsız** (kopyalar farklı karar veriyor): skor eşiğe yakın, karar dönüşümle değişiyor. Bu vakada insan kararı ya da gerçek yeni bir fotoğraf gerekir.
- Tutarsızlık hatalı vakalarda doğru vakalardan daha sıksa, "ek kanıt" insana gerçekten bilgi veriyor demektir. Oranlar yukarıda; örnek sayısı küçük olduğu için yön göstericidir, kesin değildir.
- Kopyaların ortalama skoru etkin modelin kararını **değiştirmez**; vaka ekranında yalnız ek kanıt olarak gösterilir.

## Arayüzde

İnsan Onay Masası'nda **Ek kanıt iste** seçilince Isı Haritası Uzmanı bir `case_evidence` işi alır, kopyaları skorlar ve vaka ekranında ısı haritalarıyla yan yana gösterir (vaka başına 3–5 sn, CPU). Vaka durumu "Ek kanıt istendi" kalır; son karar insanındır.

![Izgara: 8 kopya, hepsi kusurlu (tutarlı)](figures/ek_kanit_izgara.png)
