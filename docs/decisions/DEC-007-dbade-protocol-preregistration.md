# DEC-007: D-BADE, Nominal Maliyet ve Ön Kayıt (Sprint 5)

- **Tarih:** 16 Kasım 2026
- **Durum:** Kabul edildi. Hiçbir Sprint 5 kampanyası çalıştırılmadan önce yazıldı.
- **Bağlam:** needs §11, §12, §13 · [s3_findings.md](../results/s3_findings.md) · PB-31, PB-32, PB-46, PB-47
- **Makinece okunur hâli:** `configs/protocol/protocol_v1.json`. Dondurulunca içerik özeti kaydedilir; dondurulmuş protokol olmadan matris çalışmaz.

## Açıklama: bu tasarım pilotu gördükten sonra yapıldı

Sprint 3 pilotu (capsule, B0/B1/B6, seed 0, varsayılan banka örneklemi) D-BADE tasarlanmadan önce çalıştı ve sonuçları görüldü. needs §11.3 parametrelerin "pilot geliştirme görevlerinde belirlenip dondurulmasına" izin verir. Yine de pilotun ana karşılaştırmaya sızmasını sınırlamak için:

1. D-BADE'nin ön bilgisi (prior) capsule'dan **alınmaz**; yalnız tile ve zipper pilot kategorilerinden hesaplanır.
2. Ana matris, pilotta kullanılmamış seed'lerle çalışır: **11, 12, 13**. Seed, banka ve referans görüntülerinin örneklemesini, kalite sinyali örneklemesini ve rastgele seçicinin sırasını belirler.
3. Sprint 3 pilot sonuçları ana tabloya girmez; yalnız "pilot" olarak anılır.

## Karar 1: Nominal maliyet (PB-46)

Pilotta süreler paylaşılan önbellekten etkilendi. Bundan sonra bütçe ve karşılaştırma **nominal maliyetle** yapılır.

- **Ortak önbellek (E0):** Başlangıç yapılandırmasının o koşuldaki ölçümü için gereken özellikler. Bütün yöntemlere eşit ve ücretsizdir (needs §12.2).
- **Nominal maliyet(aday, koşul)** = (E0'da olmayan yeni encoder ileri geçişi sayısı) × (o girdi boyutu ve dönüşüm için geçiş başına saniye) + (banka kurma ve arama saniyesi).
- Geçiş başına saniye ve arama saniyesi, soğuk önbellekle yapılan kısa bir kalibrasyonda ölçülür ve protokole yazılır. Katman 7 için katman 9'un süresi kullanılır (üst tahmin).
- Nominal maliyet deneyden **önce** tam olarak bilinir. Kampanyaların çalışma sırasından bağımsızdır.
- Gerçek duvar saati ve CPU saniyesi de kaydedilir ve ayrıca raporlanır.
- Başarısız deney nominal maliyetini öder.

**Bütçeye sığmayan aday (bütün seçicilerde aynı kural):** Kalan nominal bütçeye sığmayan aday atlanır ve aday hakkı harcamaz; seçici sıradaki adaya geçer. Sığan aday kalmazsa kampanya "bütçeye sığan aday kalmadı" diye durur. Bu kural ilk kampanyadan önce eklendi (16 Kasım 2026).

**Nominal bütçe:** Kampanya başına bütçe = başlangıçtan tek tek denenen altı eylemin temiz koşuldaki nominal maliyetleri toplamının **%60'ı**. Kalibrasyondan sonra, ilk kampanyadan önce sabitlenir. En fazla 4 aday ve sabır 3 kuralları sürer.

## Karar 2: D-BADE seçicisi (B5 / E4)

Her adımda, denenmemiş ve bütçeye sığan her aday `a` için:

```text
cost_fraction(a) = nominal_maliyet(a) / nominal_bütçe
score(a)         = [mu(a) + beta * sigma(a)] / [epsilon + cost_fraction(a)]
```

- `mu0(a | kova)`, `sigma0(a | kova)`: pilot kategorilerde (tile, zipper) başlangıçtan tek eylemle ölçülen AUROC değişiminin ortalaması ve standart sapması.
  - `kova`, Veri Uzmanı'nın kalite sinyalinden gelir:
    - `karanlık`: parlaklık oranı < 0,7;
    - `bulanık`: keskinlik oranı < 0,5 (karanlık değilse);
    - `normal`: diğerleri.
  - Eşikler DEC-004 kural seçicisiyle aynıdır.
- **Kampanya içi güncelleme:** `mu(a) = mu0(a) + w × (aynı ailedeki denenmiş adayların gözlenen − beklenen farkının ortalaması)`.
- **Sabitler:** `beta = 0,5`, `epsilon = 0,05`, `w = 0,5`, `sigma` tabanı 0,005.
- **Stop geçerli bir karardır:** En yüksek iyimser kazanım `mu + beta·sigma` < 0,005 ise kampanya "umut veren aday yok" diye durur. Bütçeyi tüketmek zorunlu değildir.
- Skor formülü bir sezgiseldir. Optimal politika veya nedensel teşhis iddiası yoktur.
- LLM kullanılmaz.

**Ablation'lar (needs §12.3):**
- `dbade_noq`: kalite sinyali maskelenir (tek, kovasız prior).
- `dbade_nocost`: maliyet terimi kaldırılır (skor = `mu + beta·sigma`); sert bütçe korunur.

## Karar 3: Deney matrisi

- **Kategori:** capsule. **Koşullar:** clean, illumination_s1, blur_s1. **Seed'ler:** 11, 12, 13.

| Kod | Seçici | Eylem kapsamı |
|---|---|---|
| E0 | — | Adaptasyon yok (başlangıç ölçümü) |
| E1 | `fixed_data` | Yalnız veri eylemleri, katalog sırası |
| E2 | `fixed_model` | Yalnız model eylemleri, katalog sırası |
| E3 / B0 | `fixed` | Karma, katalog sırası |
| B1 | `random` | Karma, seed'li rastgele sıra |
| B6 | `rule` | Karma, kalite sinyali kuralı |
| E4 / B5 | `dbade` | Karma, D-BADE |
| Ablation | `dbade_noq`, `dbade_nocost` | Karma |

- 8 seçici × 3 koşul × 3 seed = 72 kampanya, en fazla 288 aday değerlendirmesi.
- B2 (TPE), B3 (tek LLM) ve B4 (statik çok LLM ajan) **çalıştırılmaz** ve sınanmış gibi yazılmaz. Ürün sahibi LLM kullanmama kararı verdi (DEC-005); TPE kapsam dışı bırakıldı.
- Deterministik seçicilerde seed yalnız banka ve sinyal örneklemesini değiştirir. Bu, bağımsız veri tekrarı değildir; raporda öyle belirtilir.

## Karar 4: Ölçütler ve ana karşılaştırma

- **Ana ölçüt:** nominal maliyete karşı "o ana kadarki en iyi" AUROC eğrisinin altındaki alan, bütçeye bölünmüş (`AUC_norm`). Eğri başlangıç AUROC'undan başlar.
- **İkincil ölçütler:** son incumbent AUROC kazancı, harcanan nominal maliyet, kabul edilen aday sayısı, durma nedeni.
- **Ana karşılaştırma:** `dbade − fixed` farkı; 9 (koşul, seed) hücresinde eşleştirilmiş. Ortalama fark ve hücre düzeyinde bootstrap %95 güven aralığı raporlanır.
- `dbade − random` ve `dbade − rule` ikincil karşılaştırmalardır; üç karşılaştırmaya Holm düzeltmesi uygulanır. Diğer bütün karşılaştırmalar **keşifsel** etiketlenir.
- **Pratik anlamlı fark:** `AUC_norm`'da 0,005.
- 9 hücre ve 3 seed ile güçlü genelleme iddiası kurulmaz. Olumsuz veya belirsiz sonuç olduğu gibi yayımlanır.

## Karar 5: `dev_confirm` bir kez (PB-47)

- Matris bittikten sonra her kampanyanın son incumbent'ı ve E0, `dev_confirm` üzerinde **bir kez** ölçülür.
- Bu bir doğrulamadır; seçime geri bildirim vermez. İkinci kez çalıştırma kodla engellenir.
- `dev_confirm` küçüktür (26 görüntü). Bu yüzden yalnız "geliştirme kazancı doğrulamada yön değiştiriyor mu" sorusu için kullanılır; sıralama için kullanılmaz.
- Final test bu sprintte açılmaz.

## Karar 6: Kanıt koleksiyonu (ürün sahibi: açık yayınlar)

- Ürün sahibinin elinde teknik belge yok; açık kaynaklı yayınlar kullanılacak ve rol ertelenmeyecek.
- Her belge için kaynak adresi, lisans, erişim tarihi ve içerik özeti `configs/evidence/sources.json` dosyasına yazılır. Lisansı doğrulanamayan belge koleksiyona girmez.
- Depoda tam metin dağıtılmaz. Yalnız kaynak gösterilen kısa alıntılar (pasajlar) ve konum bilgisi tutulur; tam metin önbelleği git dışıdır.
- Kanıt Araştırmacısı LLM kullanmaz; pasajları anahtar sözcük (BM25) aramasıyla bulur. Bulamazsa "kanıt yok" der; kaynak uydurulmaz.
- Denetçi, rapordaki her iddia için pasaj kimliği arar. Pasajı olmayan iddia "desteksiz" işaretlenir.
- Bakım Danışmanı yalnız inceleme önceliği **önerir**; operasyonel komut göndermez (needs §8.3).
