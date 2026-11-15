# Sprint 3 Bulguları: Veri Sağlığı ve Deney Kampanyası Pilotu

- **Tarih:** 15 Kasım 2026
- **Bölüm:** Yalnız araştırmaya açık bölümler (`train`, `dev_search`, `dev_confirm`). Final test kapalı (`split_v1`).
- **Ham sayılar:** [pilot_s3_capsule.md](pilot_s3_capsule.md) (`adapt experiment report` ile veri tabanından üretildi), `reports/health/*.json`
- **Önceden yazılan kurallar:** [DEC-004](../decisions/DEC-004-action-catalog-and-guardrails.md). Katalog, kabul kapısı ve bütçe ilk aday denenmeden önce commit edildi.

> **Bu belge bir tez sonucu değildir.** Sayılar geliştirme ölçümüdür. Her kampanya tek seed'dir ve `dev_search` küçüktür (capsule: 54 görüntü). Seçiciler arasında "hangisi daha iyi" sonucu çıkarılmaz. Amaç altyapının doğru çalıştığını göstermek ve Sprint 5 deney tasarımı için ders çıkarmaktır.

## 1. Veri sağlığı

### 1.1 Gerçek veri (capsule, tile, zipper)

| Kategori | Taranan | Engelleyici | Uyarı | Karantina | Bölümler arası çakışma | Deney açılabilir mi? |
|---|---:|---:|---:|---:|---:|---|
| capsule | 299 | 0 | 0 | 0 | 0 | Evet |
| tile | 302 | 0 | 0 | 0 | 0 | Evet |
| zipper | 331 | 0 | 0 | 0 | 0 | Evet |

MVTec AD temiz bir veri setidir; gerçek veride sorun bulunmaması beklenen sonuçtur. Kontrollerin gerçekten çalıştığını göstermek için aşağıdaki hata enjeksiyonu yapıldı.

### 1.2 Yakın tekrar ölçüsü ve güvenilirlik kontrolü

İlk sürüm (dHash, 64 bit) capsule ve zipper görüntülerinin neredeyse tamamını birbirinin "kopyası" saydı. Bu ürünler aynı açıdan, aynı ışıkta çekildiği için görüntüler gerçekten çok benzer. Bu bulgudan sonra ölçü değiştirildi:

- 64×64 gri küçük resim, ortalama ve sapma ile normalize edilir; uzaklık ortalama mutlak farktır.
- Eşik her kategoride **kalibre edilir**: 20 görüntünün zararsız kopyası alınır (parlaklık ×1,04 + JPEG 90) ve eşik, en uzak kopya mesafesinin 2 katıdır.
- **Güvenilirlik kontrolü:** Görüntülerin %25'inden fazlasının eşik altında bir eşi varsa ölçü o kategori için "güvenilir değil" sayılır. Kayıt yazılmaz, deney engellenmez ve en yakın 20 çift rapora yazılır.

| Kategori | Eşik | Eşi olan görüntü oranı | Sonuç |
|---|---:|---:|---|
| capsule | 0,0284 | %92 | **Güvenilir değil.** Kayıt yazılmadı, deney engellenmedi. Arayüzde açıkça gösteriliyor. |
| tile | 0,0332 | %0 | Güvenilir, tekrar yok |
| zipper | 0,0090 | %0 | Güvenilir, tekrar yok |

**Ders:** Çok benzer seri üretim görüntülerinde piksel tabanlı yakın tekrar ölçüsü ayırt edici değildir. Bu durumda ölçünün sessizce "her şey kopya" demesi yerine güvenilmez olduğunu söylemesi gerekir. Capsule için split çakışması kontrolü bu sınırlamayla birlikte raporlanmalıdır.

### 1.3 Hata enjeksiyonu (kontrollerin yakalama oranı)

Her kategoriden 10 geliştirme görüntüsünden kontrollü bozuk kopyalar türetildi (`data/derived/health_fixture/`, git dışı).

| Tür | capsule recall / precision | tile recall / precision |
|---|---|---|
| Kesik dosya | 1,00 / 1,00 | 1,00 / 1,00 |
| Yanlış boyut | 1,00 / 1,00 | 1,00 / 1,00 |
| Bulanık | 1,00 / **0,50** | 1,00 / **0,50** |
| Karanlık | 1,00 / 1,00 | 1,00 / 1,00 |
| Yakın tekrar | 1,00 / 1,00 | 1,00 / 1,00 |
| Temiz kopya (yanlış alarm) | 0 / 10 | 0 / 10 |

**Bulanıklık precision'ı 0,50:** Karanlık kopyalar da "bulanık" bayrağı alıyor. Karanlıkta kenar keskinliği (Laplace varyansı) düşer; kural bunu bulanıklıktan ayıramıyor. Bu bir hata değil, ölçünün bilinen sınırıdır. İleride parlaklığa göre normalize edilmiş keskinlik ölçüsü düşünülebilir (backlog'a not edildi).

## 2. Kampanya pilotu (capsule, 3 seçici × 3 koşul, seed 0)

### 2.1 Özet

| Seçici | Temiz | Aydınlatma kayması | Bulanıklık |
|---|---|---|---|
| B0 sabit sıra | 0,852 → 0,919 (+0,067) | 0,679 → 0,946 (+0,267) | 0,812 → 0,914 (+0,101) |
| B1 rastgele | 0,852 → 0,884 (+0,032) | 0,679 → 0,862 (+0,183) | 0,812 → 0,859 (+0,047) |
| B6 kural | 0,852 → 0,852 (+0,000) | 0,679 → 0,862 (+0,183) | 0,812 → 0,899 (+0,086) |

Başlangıç değerleri (E0) bütün seçicilerde aynıdır: aynı model, aynı görüntüler. Bu, karşılaştırmanın adil kurulduğunu gösterir.

### 2.2 Ne gördük?

1. **Bozulmalar modeli gerçekten zayıflatıyor.** Aydınlatma kayması AUROC'u 0,852'den 0,679'a, bulanıklık 0,812'ye düşürüyor. Bunlar kontrollü ve tekrarlanabilir bozulmalardır (`conditions-v1`).
2. **Eylemlerin etkisi sıraya bağlı (toplamsal değil).** Örnekler:
   - "Banka 10.000 patch", B0'da çözünürlük 320'den sonra kabul edildi (+0,037). B6'da temiz koşulda ilk denendiğinde reddedildi.
   - "Bankaya parlaklık çeşitlemesi" tek başına sık sık zarar veriyor (en kötü −0,131). B1'de ise 3 komşu denemesinden sonra kabul edildi.

   Bu nedenle "hangi eylem iyi" sorusu, eylemin hangi sırada denendiğinden bağımsız cevaplanamaz. Sprint 5'teki D-BADE bu yüzden incumbent'a göre karar vermelidir.
3. **B6 kural seçicisinin temiz koşulda zayıf noktası:** Kalite sinyali sorun göstermeyince kural önce model eylemlerini deniyor. Üçü de reddedildi; sabır (3) dolunca kampanya kazanımsız bitti. B0 ise aynı koşulda çözünürlük 320 ile +0,067 buldu. Kural, ön kayıtlı haliyle bırakıldı; DEC-004 sonuç görüldükten sonra değiştirilmez.
4. **Kabul kapısı işini yapıyor.** Bütün aday kararları önceden yazılmış eşiklerle verildi: 35 adayın 16'sı kabul, 19'u ret, 0 hata. Temiz koşulda 0,01'den fazla düşüren aday kabul edilmedi.

### 2.3 Maliyet ölçümü hakkında dürüstlük notu

Kampanyalar aynı özellik önbelleğini paylaşıyor. Önce çalışan kampanya bir yapılandırmanın özelliklerini hesaplar; sonraki kampanya aynı yapılandırmayı önbellekten neredeyse bedavaya ölçer. Örneğin "Bankaya parlaklık çeşitlemesi" ilk denemede 20 sn, sonrakilerde 1 sn sürdü. **Bu yüzden pilottaki süreler seçiciler arasında maliyet karşılaştırması için kullanılamaz.** Sprint 5'te şu iki yoldan biri seçilecek:
- her kampanya soğuk önbellekle çalışır;
- veya maliyet, önbellekten bağımsız "nominal" bir değer olarak (ilk hesaplama süresi) yazılır.

Bu karar ön kayda yazılacak.

### 2.4 Sınırlar

- Tek seed, tek kategori, küçük geliştirme bölümü (54 görüntü). Güven aralığı geniştir: başlangıç 0,852 için %95 GA [0,714–0,960].
- Aynı `dev_search` üzerinde çok sayıda aday denendi. Bu, seçim yanlılığı (geliştirme verisine aşırı uyum) riski taşır. Kabul edilen yapılandırmalar ileride `dev_confirm` üzerinde doğrulanacaktır; `dev_confirm` bu sprintte hiç kullanılmadı.
- Ajanlar kural tabanlıdır, LLM kullanılmadı.
