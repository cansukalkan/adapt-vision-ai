# Sprint 2 Kabul Kaydı

- **Tarih:** 15 Kasım 2026
- **Ortam:** Intel Core Ultra 7 155H, 31,4 GB RAM, Windows 11, Docker Desktop 29.7 (WSL2), PostgreSQL 16.6, Python 3.12, torch 2.15.0+cpu
- **Kapsam:** [DEC-002](../../docs/decisions/DEC-002-agents-section-departments.md) ile değişen Sprint 2: Ajanlar bölümü + gerçek ajan zinciri + CPU görsel muayene + split kilidi + ölçümler + Docker demo paketi
- Ara teslim kanıtları (ajan zinciri, çökme/devam, canlı ofis): [progress.md](progress.md)

## Çıkış kapısı (needs §22 S2, §29.2)

| Ölçüt | Durum | Kanıt |
|---|---|---|
| Dondurulmuş küçük encoder + patch-NN | ✅ | MobileNetV3-Small `features[:9]`, yeniden eğitim yok |
| Klasik referans | ✅ | `vision/classic.py` (renk + kenar yönü), aynı banka ve referans görüntüleri |
| Hash anahtarlı önbellek | ✅ | `cache/features/<encoder>/<sha256>.npy`; aynı girdiyle ikinci kurulum ağı çalıştırmaz (test) |
| Kalıcı iş, checkpoint, duraklat/kapat/devam | ✅ | Zorla öldürme ve `docker stop` testleri (aşağıda ve progress.md) |
| Tam Compose demo profili (AC-32) | ✅ | `docker compose --profile demo up -d --build` |
| Gerçek model çıktısı, kaynak/hash, veri kalıcılığı | ✅ | Muayene ekranı, `predictions` tablosu, restart testleri |
| Split kilidi; final test erişimi araştırmadan ayrık (FR-14, AC-14) | ✅ | `split_v1` (özet `d3aec4ed…`), `SPLIT_VIOLATION` testleri, ayrı değerlendirme alanı |

## Split kilidi ve final test kapısı

| Kontrol | Sonuç |
|---|---|
| Kategori kararı sonuç ölçülmeden, önceden yazılmış ölçütlerle | ✅ [DEC-003](../../docs/decisions/DEC-003-category-and-split-lock.md); karar commit'i (`d254bf1`) kilitten ve ölçümlerden önce |
| Kilitli split'te elle değişiklik algılanıyor | ✅ test: bir final görüntüyü dev'e kaydırınca `ARTIFACT_MISMATCH` |
| Görsel model final test görüntüsünü analiz etmiyor | ✅ test |
| Final test maskesi de korunuyor (maske yoluyla sızıntı yok) | ✅ test |
| API final test görüntüsünden vaka açmıyor, görüntüyü sunmuyor | ✅ gerçek `split_v1` ile entegrasyon testi (403) |
| Ölçüm aracı yalnız `dev_search` ölçüyor | ✅ `dev_confirm` ve `final_test` reddediliyor (test) |
| Final test ayrı alanda | ✅ 1.190 dosya (688 görüntü + maskeler) → `C:/adapt-final/v3` + manifest |

## Ölçümler (dev_search, geliştirme sonucu; final değil)

Ayrıntı: [docs/results/dev_baseline_s2.md](../../docs/results/dev_baseline_s2.md)

| Kategori | MobileNetV3 AUROC [%95 GA] | Klasik AUROC [%95 GA] | MobileNetV3 pixel-AUROC |
|---|---|---|---:|
| capsule (ana) | **0,852** [0,714–0,960] | 0,706 [0,536–0,857] | 0,983 |
| tile | **0,956** [0,888–1,000] | 0,905 [0,802–0,980] | 0,927 |
| zipper | **0,947** [0,871–0,994] | 0,856 [0,738–0,943] | 0,962 |

Normal örnek sayısı az (9–13) olduğu için aralıklar geniştir. Bu sayılar tez sonucu değildir; protokol dondurulmadan önceki geliştirme ölçümleridir.

## Docker demo paketi

Kayıt: [demo_profile_acceptance.log](demo_profile_acceptance.log)

| # | Test | Sonuç |
|---|---|---|
| 1 | İlk derleme | 331 sn; imaj 3,47 GB (torch 2.15.0+cpu, CUDA yok); model ağırlığının SHA-256'sı derlemede doğrulandı |
| 2 | Tek komutla başlatma | 13 sn'de API sağlıklı; `migrate` şemayı kurdu (0003), seed çoğaltmadı (0/6) |
| 3 | Container'daki ajan süreci gerçek vaka | 12 sn'de tamamlandı; skor 16,25 / ref 7,18. Yerel çalıştırmayla **birebir aynı** |
| 4 | Ham veri salt-okunur | Container içinden yazma: `Read-only file system` |
| 5 | `stop` → `start` | 7 vaka korundu |
| 6 | `down` (container'lar silindi) → `up` | 7 vaka korundu, ısı haritası hâlâ sunuluyor (200) |
| 7 | İş ortasında `docker compose stop worker` | Çalışan adım bitti, iş kuyruğa bırakıldı (`job_paused`, deneme hakkı harcanmadı). Yeniden açılınca yalnız kalan 2 adım çalıştı |
| 8 | Bellek (boşta) | API 80 MB, worker 133 MB, DB 27 MB |

Not: Kayıttaki `cikis=True` ifadesi PowerShell'in `$?` değişkenini yerinde doldurmasından kaynaklanan bir yan çıktıdır. Asıl kanıt, aynı satırdaki `Read-only file system` hata mesajıdır.

## Testler

| Paket | Sonuç |
|---|---|
| `uv run pytest` | **115 geçti**: 53 unit, 55 entegrasyon (gerçek PostgreSQL), 7 sızıntı |
| `npm test` (vitest) | **22 geçti** |
| `uv run ruff check .`, `tsc --noEmit` | Temiz |
| `uv run adapt data verify` | Ham veri manifestle birebir aynı |

## Bilinen eksikler ve sonraki sprinte taşınanlar

- İnsan Onay Masası'nda onay/ret kaydı yok (S4, PB-30).
- Ajan rotası sabit kuraldır; duruma göre farklı uzman çağırma S4'te (PB-25).
- Canlıdan kopma geçişinin otomatik tarayıcı testi ve 3D FPS ölçümü (S4, PB-28/29).
- Kalibre eşik yok; skor normal referans aralığıyla karşılaştırılır.
- capsule çatlağında AUROC 0,844; 224×224 çözünürlüğün ince kusurlara etkisi S3'te deney konusu.
