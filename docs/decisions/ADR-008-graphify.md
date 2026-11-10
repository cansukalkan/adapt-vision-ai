# ADR-008 — Sprint sonlarında graphify ile proje bilgi grafiği

- **Durum:** Kabul edildi · 2026-11-10
- **İlgili gereksinimler:** NFR-05, NFR-08; Definition of Done (sprint)

## Karar
Her sprint review öncesinde `graphify update .` çalıştırılır (kod çıkarımı LLM gerektirmez). `graphify-out/` altındaki grafik ve rapor commit'lenir; en bağlantılı düğümler (`graphify god-nodes`) review belgesine eklenir. Önbellek dizini git dışıdır.

## Gerekçe
Modüller arası bağımlılıkların sprintler boyunca nasıl evrildiğini görünür kılar, katman ihlallerini erken yakalamaya yardım eder ve tezin "Sistem mimarisi" bölümüne kanıt sağlar.
