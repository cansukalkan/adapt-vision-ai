# Sürüm Notu: Sprint 2 (`sprint-02-demo`)

**Ajanlar bölümü, gerçek ajan zinciri, CPU görsel muayene ve tek komutluk Docker demosu** · 15 Kasım 2026

![Ajanlar: container'daki gerçek ajanlar çalışırken](screenshots/docker-canli-13s.png)

## Bu sürümde neler var?

- **İki bölüm:**
  - **Muayene:** görüntü seç, vaka aç, sonucu gör.
  - **Ajanlar:** 5 departmanlı 3D ofiste ajanların çalışmasını canlı izle.
- **Gerçek ajanlar:** Vaka açılınca kural tabanlı ajanlar sırayla çalışır: Koordinatör → Veri Uzmanı → Görsel Analist → Denetçi → İnsan Onay Masası. İşini bitiren ajan dosyayı yürüyerek bir sonrakine götürür.
- **Görsel model:** MobileNetV3-Small özellikleri + patch-NN. Isı haritası, skor ve normal referans aralığı üretir. Derin öğrenme kullanmayan klasik bir karşılaştırma modeli de var.
- **Ölçülmüş başarı:** capsule, tile ve zipper kategorilerinde geliştirme ölçümleri yapıldı; Muayene ekranında sade dille gösteriliyor.
- **Güvenilir deney altyapısı:**
  - Split kilitlendi; final test görüntülerine araştırma kodu erişemiyor.
  - İş kuyruğu çökme ve kapanmalardan sonra kaldığı yerden devam ediyor.
- **Tek komutla demo:** `docker compose --profile demo up -d --build` → http://127.0.0.1:8000

## Ekran görüntüleri

| Görüntü | Ne gösteriyor? |
|---|---|
| [docker-canli-13s](screenshots/docker-canli-13s.png) | Docker'daki ürün, CANLI: Veri Uzmanı dosyayı Görsel Analist'e götürüyor |
| [docker-muayene-model-kalitesi](screenshots/docker-muayene-model-kalitesi.png) | Muayene: ısı haritası, skor, modelin ölçülmüş başarısı (AUROC ve güven aralığı), kalite ölçümleri, ajan izi |
| [canli-11s](screenshots/canli-11s.png), [canli-16s](screenshots/canli-16s.png) | Görev devri anları ("📁 → Veri Uzmanı", "Masasına dönüyor") |
| [sentetik-30s](screenshots/sentetik-30s.png), [sentetik-60s](screenshots/sentetik-60s.png) | Sentetik demo: bütün departmanlar (turuncu kesikli rozet) |
| [ajan-sureci-kapali](screenshots/ajan-sureci-kapali.png) | Ajan süreci kapalıyken sarı uyarı |

## Yenilikler (Sprint 1'e göre)

| Alan | Yenilik |
|---|---|
| Veri | `split_v1` kilidi ([DEC-003](../../docs/decisions/DEC-003-category-and-split-lock.md)); final test kapısı; `adapt data lock-split` / `export-final` |
| Model | `vision/` (encoder, banka, ısı haritası, analizci), `vision/classic.py` |
| Ölçüm | `evaluation/` (AUROC, AUPRC, pixel-AUROC, bootstrap GA); `adapt eval dev` |
| Ajanlar | `agents/` (zincir, veri kontrolleri, denetçi); `adapt worker` |
| Veri tabanı | Migration 0002–0003: adım sonuçları, tahminler, iş alanları, NOTIFY, worker kalp atışı |
| API | SSE canlı akış, analiz başlatma, ısı haritası, ajan izi, model kalitesi |
| Arayüz | Muayene + Ajanlar sekmeleri; departmanlı ofis; canlı / kayıt / sentetik modlar |
| Paketleme | `docker/app/Dockerfile`, `compose.yaml` `demo` profili |

## Sürüm kimlikleri

| | |
|---|---|
| Git etiketi | `sprint-02-demo` |
| Şema | Alembic `0003` |
| Split | `split_v1`, içerik özeti `d3aec4edee3c6bc5…` |
| Model | `mobilenet_v3_small-IMAGENET1K_V1-features9-224-letterbox-v1+patchnn-v1`; ağırlık SHA-256 `047dcff4…94f4e1f` |
| Klasik model | `classic-color-gradhist8-cell16-224-letterbox-v1` |
| Kalite kuralları | `quality_rules_v1` |
| İmajlar | `postgres:16.6-alpine`, `python:3.12.7-slim-bookworm`, `node:24.15.0-alpine`, `ghcr.io/astral-sh/uv:0.11.8` |

## Nasıl çalıştırılır?

- **Tek komut (Docker):**
  ```powershell
  docker compose --profile demo up -d --build
  ```
  Sonra http://127.0.0.1:8000 adresini aç. Kapatmak için `docker compose --profile demo stop` (veriler korunur).
- **Geliştirme (yerel):** [README → Her gün kullanım](../../README.md#her-gün-kullanım)
- **Demo senaryosu:** [demo/sprint-02.md](../../demo/sprint-02.md)

## Bilinen eksikler

[acceptance.md → Bilinen eksikler](acceptance.md#bilinen-eksikler-ve-sonraki-sprinte-taşınanlar)
