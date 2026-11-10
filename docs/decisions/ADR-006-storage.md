# ADR-006 — SQLite metadata, Parquet analitik, dosya tabanlı MLflow, JSONL olay günlüğü

- **Durum:** Kabul edildi · 2026-11-10
- **İlgili gereksinimler:** FR-04, FR-19, NFR-04, NFR-05; needs §6.1, §17, §19.1

## Karar
- **Metadata:** SQLite (`storage/metadata.py`); gövde kanonik JSON; idempotent `put_*` (aynı kayıt no-op, farklı içerik `IDEMPOTENCY_CONFLICT`); yabancı anahtarlar açık.
- **Görüntü/maske:** dosya sistemi; baytlar ilişkisel tabloya girmez.
- **Analitik tablolar:** Parquet. **Deney kaydı:** MLflow dosya deposu (S3'te eklenir).
- **Olay günlüğü:** append-only JSONL, her satırda fsync; çökmeyle yarım kalmış son satır yok sayılır, ortadaki bozulma hata verir.
- **Manifestler:** atomik yazım (geçici dosya → fsync → rename) ve dosya düzeyinde hash doğrulama.

## Reddedilen alternatifler
PostgreSQL, Kafka, DVC + lakeFS birlikte (needs §19.1: bu ölçek için zorunlu değil).
