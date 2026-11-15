# Definition of Done (Tamamlanma Tanımı)

Bir iş ancak aşağıdakilerin hepsi doğruysa "bitti" sayılır.

## Her iş (backlog maddesi)

- [ ] Kod yazıldı ve önce testi yazıldı (test → başarısız → kod → başarılı).
- [ ] `uv run pytest` ve `uv run ruff check .` temiz. Arayüz değiştiyse `npm test` ve `npm run build` de temiz.
- [ ] Veri tabanı ile ilgili testler **gerçek PostgreSQL**'de koştu (SQLite yok).
- [ ] Şema değiştiyse yeni bir migration var ve ORM modelleriyle uyum testi geçiyor.
- [ ] Kullanıcıya görünen metinler sade Türkçe; teknik terim ilk geçtiğinde açıklandı.
- [ ] Gizli değer (parola, anahtar) koda, loga veya git'e girmedi.
- [ ] Büyük veri (`data/raw`, `artifacts`, `cache`) git'e girmedi.
- [ ] Commit mesajı ne yapıldığını söylüyor.

## Her sprint (needs §29.1)

- [ ] Açılıp kullanılabilen bir demo ürün var. Önceki sprintlerin akışları hâlâ çalışıyor.
- [ ] 5–10 dakikalık demo senaryosu `demo/sprint-0N.md` dosyasında.
- [ ] Sürüm notu ve kabul kaydı `releases/sprint-0N/` klasöründe; bilinen eksikler açıkça yazılı.
- [ ] Gerçek ekran görüntüleri `releases/sprint-0N/screenshots/` klasöründe. Ekran görüntüsü çalışan uygulamanın yerine geçmez.
- [ ] Ölçülen kaynak kullanımı (RAM, süre) kayıtlı.
- [ ] Sprint review ve retro yazıldı.
- [ ] `graphify update .` çalıştırıldı.
- [ ] Git etiketi `sprint-0N-demo` atıldı.
