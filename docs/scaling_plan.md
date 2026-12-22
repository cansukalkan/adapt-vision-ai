# Ölçeklenme Planı: Tek Makineden Çok Makineye

Bugünkü sistem tek bir bilgisayarda çalışır: bir API süreci, bir ajan süreci (worker) ve
PostgreSQL. Bu belge, aynı kod tabanıyla birden fazla makineye nasıl geçileceğini ve bunun için
**neyin zaten hazır**, **neyin eklenmesi gerektiğini** ayırarak anlatır. Bu bir plandır;
ölçülmüş bir çok makineli kurulum yoktur.

## 1. Bugün hazır olanlar

| Özellik | Nerede | Neden çok makineye uygun |
|---|---|---|
| API ile worker ayrı süreç | `interfaces/api.py`, `execution/worker.py` | Bağımsız başlatılır; ayrı makinelere konabilir. |
| İş kuyruğu PostgreSQL'de | `storage/jobs.py` (`FOR UPDATE SKIP LOCKED`, kira süresi) | Birden fazla worker aynı kuyruktan güvenle iş alır. Testle doğrulanmış: iki worker aynı işi asla almaz, kirası dolan iş kuyruğa döner, yeniden başlayan worker kendi yarım işini geri alır (`tests/integration/test_jobs.py`). |
| Adım sonuçları kalıcı | `agent_results` (iş + adım tekil) | Bir worker düşerse başka bir worker işi tamamlanmış adımları tekrarlamadan sürdürür. |
| Bildirim | `LISTEN/NOTIFY adapt_jobs` | Yeni iş bütün worker'lara aynı anda duyurulur. |
| Veri tabanı kopması | worker yeniden bağlanma döngüsü (1→30 sn) | Geçici kopmada süreç kapanmaz. |
| Sağlık uçları | `/api/health/live`, `/api/health/ready` | Yük dengeleyici ve orkestratör (ör. Kubernetes) bu uçları kullanır. |
| Yapılandırılmış log | `ADAPT_LOG_FORMAT=json`, `X-Request-ID` | Birden fazla makinenin logu tek yerde birleştirilebilir. |
| İki imaj | `docker/app/Dockerfile` (`api` torch'suz, `worker` torch'lu) | API makineleri hafif kalır; model yalnız worker makinelerinde. |

## 2. Geçiş adımları (sırayla)

1. **Yönetilen PostgreSQL.** Veri tabanını ayrı bir sunucuya (veya bulut hizmetine) taşı;
   `ADAPT_DATABASE_URL` ile bütün süreçler oraya bağlanır. Yedekleme betiği
   (`storage/backup.py`) `pg_dump` ile aynen çalışır.
2. **Ortak dosya deposu.** Bugün ham görüntüler, ısı haritaları ve model önbelleği yerel
   diskte (`data/raw`, `artifacts/`, `cache/`). Çok makinede bunlar ortak bir depoda olmalı
   (NFS ya da S3 uyumlu nesne deposu). Ham veri salt-okunur bağlanır (compose'da zaten öyle).
   *Eklenmesi gereken:* `artifacts/` yazma ve okuma yolunu nesne deposuna soyutlayan küçük bir
   katman.
3. **Birden fazla worker.** Her worker makinesi aynı imajla başlar; kuyruk paylaşımı hazırdır.
   Model bankaları içerik özetiyle (`registry.json`, `content_sha256`) doğrulandığı için her
   worker kendi önbelleğini kurabilir veya ortak önbellekten okuyabilir; ikisi aynı sonucu verir.
4. **Birden fazla API süreci.** API durumsuzdur (oturum veri tabanında); bir yük dengeleyicinin
   arkasına çoğaltılabilir. *Eklenmesi gereken:* istek sınırı bugün süreç içi bellektedir
   (`interfaces/guards.py`); çok API sürecinde sınır, ters vekil sunucuda (ör. nginx
   `limit_req`) veya ortak bir depoda tutulmalıdır.
5. **Model çıkarımının ayrı servise alınması (isteğe bağlı).** Yük artarsa özellik çıkarma ve
   skorlama, worker'dan ayrı bir çıkarım servisine taşınabilir. Bugün ajan zincirinde bu adımlar
   tek bir araç arayüzünün (`agents/case_tools.py`, `CaseTools`) arkasındadır; servise geçişte
   yalnız bu arayüzün uzak çağrı yapan bir sürümü yazılır, ajanlar değişmez.
6. **İzleme.** JSON logları bir toplayıcıya (Loki, Elasticsearch), `/api/health/ready` ve kuyruk
   uzunluğu (`/api/office/state`) bir izleme panosuna bağlanır.

## 3. Bilinçli olarak ertelenenler

- **Redis veya ayrı bir mesaj kuyruğu:** PostgreSQL kuyruğu bu ölçekte (saniyede birkaç vaka)
  yeterlidir ve kuyruk ile sonuçları aynı işlemde (transaction) yazmayı sağlar. Saniyede yüzlerce
  vaka gerektiğinde değerlendirilmelidir.
- **Çok makineli yük testi:** Tez kapsamında tek makinede ölçüldü. Kuyruk mantığının eşzamanlılık
  doğruluğu testlerle gösterilmiştir; çok makineli verim (throughput) ölçülmemiştir.

## 4. Güvenlik notu

Çok makineye geçildiğinde API artık yalnız `127.0.0.1`'de olmayacağı için:
`ADAPT_API_KEY` mutlaka ayarlanmalı, okuma uçları da kimlik doğrulamanın arkasına alınmalı
(bugün okuma uçları açıktır, çünkü sunucu yalnız yerel makineden erişilebilir) ve süreçler arası
bağlantı TLS ile şifrelenmelidir. Ajan mesajlarının Ed25519 imzaları makineler arasında da
geçerlidir; özel anahtarlar `secrets/` yerine bir sır yöneticisinde tutulmalıdır.
