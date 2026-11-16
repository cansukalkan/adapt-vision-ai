# Sprint 5 Kabul Kaydı

- **Tarih:** 16 Kasım 2026
- **Ortam:** Intel Core Ultra 7 155H, 31,4 GB RAM, Windows 11, Docker Desktop (PostgreSQL 16.6), Python 3.12, torch 2.15.0+cpu
- **Kapsam:** [Sprint 5 planı](../../docs/superpowers/plans/2026-11-16-sprint-05-dbade-research-console.md) · [DEC-007](../../docs/decisions/DEC-007-dbade-protocol-preregistration.md)
- **Bulgular:** [s5_findings.md](../../docs/results/s5_findings.md) · Ham tablo: [s5_matrix.md](../../docs/results/s5_matrix.md)

## Çıkış kapısı (needs §22 S5, §29.2)

| Ölçüt | Durum | Kanıt |
|---|---|---|
| D-BADE skorlayıcı, bütçe, kabul/durma kuralları (PB-31) | ✅ | `experiments/dbade.py`; "dur" geçerli karar; 8 unit + 3 entegrasyon testi |
| Ön kayıt ve protokol dondurma (PB-32) | ✅ | DEC-007 (`69921a2`) ilk kampanyadan önce; `protocol_v1` donduruldu (`6ce61c3`, özet `6f148b61…`); dondurulmamış protokolle matris çalışmıyor (test) |
| E0–E4 ve zorunlu seçiciler B0/B1/B6/B5 | ✅ | 8 seçici × 3 koşul × 3 seed = 72/72 kampanya; 163 aday; 0 başarısız |
| Eylem seçimi ve maliyeti; aday kabul/ret | ✅ | Her adayda karar izi (bütün adayların μ, σ, nominal maliyet, skor, karar); 40 kabul, 123 ret |
| Bütçeyi tüketmeden durma → devam | ✅ | D-BADE kampanyaların çoğunda "umut veren aday yok" diyerek bütçenin yarısından azını harcadı; 60 dakikalık oturum kuralı matris boyunca geçerliydi |
| Kalite–maliyet grafiği ve karar gerekçesi paneli (PB-33) | ✅ | Ekran 01 |
| Kanıt koleksiyonu ve iddia–kaynak doğrulayıcı (PB-34) | ✅ | Ekran 03; 5 kaynak, 31 pasaj (CC0); bulunamayan kanıt "kanıt yok" |
| Maliyet tanımı (PB-46) | ✅ | Nominal maliyet; soğuk kalibrasyon `configs/protocol/cost_calibration.json` |
| `dev_confirm` tek sefer (PB-47) | ✅ | 81 ölçüm; ikinci çalıştırma `zaten kullanıldı` hatasıyla reddedildi |
| Final test erişimi yok | ✅ | Değerlendirici yalnız `dev_search` / `dev_confirm` kabul ediyor; final test hiç açılmadı |
| Sonuç uydurulmaz | ✅ | Ana karşılaştırma **belirsiz** çıktı ve öyle raporlandı; olumsuz bulgular (son kazanç, kalite sinyali) yayımlandı |
| 30/30 ajan gerçek işte | ✅ | Gerçek olaylarda 30/30 rol görüldü (D-BADE, Kanıt Araştırmacısı, Bakım Danışmanı dahil); ekran 02 |
| B2 / B3 / B4 | — | Çalıştırılmadı: TPE kapsam dışı; LLM kullanılmıyor (DEC-005). Sınanmış gibi yazılmadı |

## Ön kayıtlı sonuç

| Karşılaştırma (AUC_norm) | Ortalama fark | %95 GA | p (Holm) |
|---|---:|---|---:|
| D-BADE − sabit sıra (ana) | +0,0089 | [−0,0014, +0,0201] | 0,56 |
| D-BADE − rastgele | +0,0084 | [−0,0019, +0,0199] | 0,56 |
| D-BADE − kural | +0,0042 | [−0,0033, +0,0123] | 0,56 |

**Sonuç: belirsiz.** D-BADE'nin üstünlüğü gösterilemedi. Hata modu (maliyet teriminin güçlü ama pahalı eylemi engellemesi) s5_findings.md §3'te.

## Kanıt koleksiyonu

| Kaynak | Lisans (kullanılan kısım) | Tam metin |
|---|---|---|
| PatchCore (arXiv 2106.08265) | CC0 (arXiv üst verisi) | depoda yok (arXiv dağıtım lisansı) |
| PaDiM (arXiv 2011.08785) | CC0 | depoda yok |
| SPADE (arXiv 2005.02357) | CC0 | depoda yok |
| Endüstriyel anomali tespiti taraması (arXiv 2301.11514) | CC0 | depoda yok (CC BY-NC-SA 4.0) |
| MVTec AD 2 (arXiv 2503.21622) | CC0 | depoda yok (CC BY-NC-SA 4.0) |

Lisans dayanağı: https://info.arxiv.org/help/license/index.html, "A Creative Commons CC0 1.0 Universal Public Domain Dedication will apply to all metadata" (erişim 16 Kasım 2026).

Gerçek vaka (karanlık karo kopyası): 4 iddianın 3'ü dayanaklı. Bulanıklık iddiası, koleksiyonda karşılığı olmadığı için "kanıt yok" olarak işaretlendi. Arama kuralı, yalnız genel bir kelime eşleşmesiyle başka konudaki bir pasajın destek sayılmasını engelliyor.

## Testler

- Python: **218 geçti** (unit + gerçek PostgreSQL), `ruff` temiz
- Arayüz: **26 geçti**, `tsc` temiz

## Bilinen sınırlar

- 1 kategori, 9 hücre, 3 seed; güçlü genelleme yok.
- D-BADE parametreleri Sprint 3 pilotundan sonra seçildi; prior yalnız iki kategoriden geldi.
- Docker demo paketi bu sprintte yeniden kabul testinden geçirilmedi.
- Kayıt oynatma, uzun zincirlerde (110 olay) kanıt adımlarına ancak yaklaşık 2 dakikada ulaşıyor. Oynatma hızı ayarı Sprint 6 backlog'unda.
