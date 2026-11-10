# Definition of Done

Bir backlog maddesi aşağıdakilerin **tamamı** sağlandığında `done` olur:

1. **Test önce yazıldı** ve kırmızıdan yeşile geçti (TDD); yeni davranışın her dalı en az bir testle kapsandı.
2. `uv run pytest` tamamen yeşil; `uv run ruff check .` hatasız.
3. İlgili gereksinim ID'si (FR/NFR/AC) test adında veya docstring'de anılıyor; izlenebilirlik korunuyor.
4. Domain sözleşmesi değiştiyse `schemas/` yeniden üretildi (`uv run python scripts/export_schemas.py`) ve sözleşme testi geçiyor.
5. Sızıntı kuralı korunuyor: `tests/leakage/` yeşil; final test verisine yeni erişim yolu açılmadı.
6. Gizli anahtar, ham görüntü veya kişisel veri loga/commit'e girmedi (NFR-09).
7. Kalıcı bir tasarım kararı alındıysa `docs/decisions/` altına ADR yazıldı.
8. Değişiklik açıklayıcı bir mesajla commit'lendi.

Bir **sprint** şunlar sağlandığında biter:

- Sprint hedefi ve çıkış kapısı karşılandı veya karşılanmayan maddeler gerekçesiyle backlog'a geri döndü.
- `graphify update .` çalıştırıldı; grafik özeti `review.md`'ye eklendi.
- **Temiz klon doğrulaması:** depo sıfırdan klonlanıp normal (editable olmayan) kurulumla kuruldu, tüm modüller içe aktarıldı ve testler geçti. Colab'a gidecek her kod bu kontrolden geçer (Sprint 2 dersi: `.gitignore` bir kaynak paketini sessizce dışlamıştı).
- `docs/scrum/sprint-N/review.md` ve `retro.md` yazıldı; `product_backlog.md` durumları güncellendi.
