# ADAPT-Vision AI

**Veri Farkındalıklı Çok Ajanlı Yapay Zekâ ile Endüstriyel Görsel Anomali Tespitinde Adaptif Deney Planlama ve Güvenilir Veri Yönetimi**
*Data-Aware Multi-Agent Adaptive Experimentation and Reliable Data Management for Industrial Visual Anomaly Detection*

Bu depo bir bitirme tezi prototipidir.

![3D ajan ofisi](releases/sprint-01/screenshots/01-ofis-genel-gorunum.png)

## Bu proje ne yapıyor? (kısaca)

1. **Fotoğrafa bakar:** Fabrika parçalarının fotoğraflarında olağan dışı izleri (çatlak, büküntü, çizik gibi **anomalileri**) bulur ve nerede olduklarını bir ısı haritasıyla gösterir.
2. **Kararı insana bırakır:** Sistem "bu parça bozuk" demez; "şurası incelenmeli" der. Son kararı yetkili kişi verir.
3. **Kendi deneylerini akıllıca seçer:** Sistemin kalitesi iki yoldan artırılabilir: veriyi düzeltmek (ör. bulanık görüntüleri temizlemek) ya da modeli ayarlamak. Bilgisayar zamanı sınırlıdır. Tezin önerdiği **D-BADE** yöntemi, bu bütçe içinde bir sonraki deneyin hangisi olacağını seçer.
4. **Ne yaptığını gösterir:** Sistemin içindeki rolleri (**ajanları**) tarayıcıda küçük bir **3D ofiste** görürsün. Her avatarın ne yaptığı, backend'in kaydettiği gerçek olaylardan gelir.

> **Önemli sınırlar:** Anomali skoru bir arıza olasılığı değildir. Görüntüdeki çatlak benzeri bir iz, parçanın arızalanacağını kanıtlamaz. Sistem bakım emri vermez, yalnız inceleme önerir (needs §2.1).

## Şu an ne çalışıyor? (Sprint 1)

| Özellik | Durum |
|---|---|
| 3D ofis: tek oda, 4 masa, 4 avatar, ortak pano | ✅ |
| Görüntü seçip **vaka** oluşturma; vaka PostgreSQL'e kaydedilir | ✅ |
| Sunucu ve veri tabanı kapatılıp açıldığında vakaların durması | ✅ |
| Bağlantı koptuğunda bunun ekranda açıkça yazması | ✅ |
| MVTec AD veri seti (4,9 GB) parmak izi manifestiyle projede | ✅ |
| Görsel model ile analiz (ısı haritası, skor) | ⏳ Sprint 2 |
| Ajanların gerçekten çalışması | ⏳ Sprint 4 |

Bütün plan: [Sprint takvimi](#sprint-takvimi).

## Kurulum (ilk sefer)

**Gerekenler:** Windows 10/11, [Docker Desktop](https://www.docker.com/products/docker-desktop/), [uv](https://docs.astral.sh/uv/) (Python araç yöneticisi), [Node.js 20+](https://nodejs.org/) ve Git.

PowerShell'de proje klasöründe çalıştır:

```powershell
# 1) Ayar dosyasını oluştur (içindeki parolalar yalnız yerel geliştirme içindir)
Copy-Item .env.example .env

# 2) Python ortamını OneDrive DIŞINDA tut (OneDrive sanal ortam dosyalarını bozabilir)
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
uv sync --extra vision

# 3) Veri tabanını başlat (Docker Desktop açık olmalı)
docker compose up -d db

# 4) Tabloları oluştur ve demo görüntülerini kaydet
uv run adapt db upgrade
uv run adapt db seed

# 5) 3D ofisi derle
cd frontend; npm install; npm run build; cd ..
```

**Veri seti:** MVTec AD, `data/raw/mvtec_ad/` klasöründe durur. Boyutu nedeniyle git'e girmez; OneDrive'da yedeklenir. Klasörün sağlam olduğunu kontrol etmek için:

```powershell
uv run adapt data verify
```

Ayrıntılar: [veri kartı](docs/data_card.md).

## Her gün kullanım

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
docker compose up -d db        # veri tabanı
uv run adapt serve             # API + 3D ofis
```

Tarayıcıda **http://127.0.0.1:8000** adresini aç. Kapatmak için:
1. Terminalde `Ctrl+C`.
2. `docker compose stop`. Veriler silinmez.

> ⚠️ `docker compose down -v` komutu veri tabanını **siler**. Normal kapatmada kullanma.

Demo akışı adım adım: [demo/sprint-01.md](demo/sprint-01.md).

## Testler

```powershell
uv run pytest                  # Python testleri (veri tabanı testleri gerçek PostgreSQL'de koşar)
uv run ruff check .            # kod stili
cd frontend; npm test          # arayüz testleri
```

## Proje yapısı

```text
src/adapt_vision/
├── config.py        # ayarlar (.env / ortam değişkenleri)
├── data/            # veri seti: manifest, tarama, kapsam matrisi, split, demo örnekleri
├── storage/         # PostgreSQL tabloları, oturum, kayıt işlemleri
├── domain/          # hata kodları ve API veri şemaları
├── office/          # ofis rolleri ve avatar durumu
└── interfaces/      # komut satırı (adapt) ve HTTP API (FastAPI)
frontend/            # 3D ofis (TypeScript + Three.js)
migrations/          # veri tabanı şema sürümleri (Alembic)
configs/             # roller, veri eşlemeleri
manifests/           # veri parmak izleri ve split taslağı
demo/                # lisanslı küçük demo görüntüleri ve demo senaryoları
docs/                # veri kartı, kararlar, pilot raporları, Scrum kayıtları
releases/            # her sprintin sürüm notu, kabul kaydı ve ekran görüntüleri
scripts/             # ekran görüntüsü ve CPU pilotu betikleri
tests/               # unit · integration (gerçek PostgreSQL)
```

## Sözlük

| Terim | Anlamı |
|---|---|
| Anomali | Normal görüntülerden belirgin biçimde farklı olan bölge (kusur olabilir) |
| Vaka | İncelenmek üzere açılmış bir görüntü kaydı |
| Ajan | Sistemin içinde belli bir işi yapan yazılım rolü (veri uzmanı, görsel analiz uzmanı…) |
| Split | Görüntülerin eğitim, geliştirme ve final test gruplarına ayrılması |
| Final test | Tezin son karşılaştırması için kilitli tutulan, deney sırasında hiç bakılmayan görüntüler |
| SHA-256 | Bir dosyanın içeriğinden hesaplanan parmak izi; dosya değişirse parmak izi de değişir |
| Migration | Veri tabanı tablolarının sürümlü olarak oluşturulması ve güncellenmesi |
| D-BADE | Tezde önerilen, bütçe içinde veri ya da model deneyi seçen yöntem |

## Sprint takvimi

6 sprint, her biri 2 hafta. Her sprint sonunda çalışan bir demo teslim edilir (needs §29).

| Sprint | Tarih | Demo ürün | Durum |
|---|---|---|---|
| S1 | 16–29 Kasım 2026 | 3D ofis iskeleti + vaka kaydı | ✅ [sürüm notu](releases/sprint-01/release_notes.md) |
| S2 | 30 Kasım–13 Aralık | CPU görsel muayene: ısı haritası, skor, duraklat/devam | ⏳ |
| S3 | 14–27 Aralık | Veri sağlığı ve deney masası, 60 dakikalık oturum kuralı, yedekleme | ⏳ |
| S4 | 28 Aralık–10 Ocak | Gerçek ajanlarla çalışan 3D ofis | ⏳ |
| S5 | 11–24 Ocak 2027 | D-BADE araştırma konsolu | ⏳ |
| S6 | 25 Ocak–7 Şubat | Tez ve sunuma hazır bütünleşik ürün | ⏳ |

Gereksinimler: [needs.md](needs.md) · Tasarım: [docs/superpowers/specs](docs/superpowers/specs/2026-11-15-adapt-vision-v3-design.md) · Kararlar: [docs/decisions](docs/decisions/) · Scrum: [docs/scrum](docs/scrum/)

## Veri seti ve lisans

MVTec AD — Bergmann, Fauser, Sattlegger, Steger, CVPR 2019. Lisans: **CC BY-NC-SA 4.0** (ticari olmayan kullanım), [`data/LICENSE-mvtec_ad.txt`](data/LICENSE-mvtec_ad.txt). Demo görüntüleri bu veri setinden atıfla alınmıştır.
