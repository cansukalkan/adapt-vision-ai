# DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi

- **Durum:** Kabul edildi · 15 Kasım 2026
- **Karar veren:** Ürün sahibi
- **Sonuç görülmeden mi?** Evet. Arayüz ve kapsam kararıdır; model veya deney sonucuna dayanmıyor.
- **Etkilenen gereksinimler:** needs §18, §22, §28.1 (genişletme), §29

## Ürün sahibinin isteği

> "Ajanların çalışması 3D olarak anlık olacak ve projenin içinde değil farklı bölüm olarak konumlandırılmalı. 'Ajanlar' diyeceğiz bir kısma; oraya bastığım zaman hareket eden ve çalışan ajanlar kimlerse onları göreceğim. 3D ofis gibi departmanlara ayrılacak, basit kalmasını istemiyorum."

## Karar

1. Arayüz **Muayene** ve **Ajanlar** olarak iki sekmeye ayrılır. 3D ofis yalnız Ajanlar sekmesindedir.
2. Ofis **5 departmana** ayrılır. needs §28.1'deki "4 ana avatar" yerine §10'daki rollere karşılık gelen **9 avatar**, bir araç sunucusu ve bir İnsan Onay Masası bulunur. needs §28.1 ek avatarları COULD olarak tanımlar; bu karar onları kapsama alır.
3. Gerçek ajan zincirinin bir kısmı S4'ten S2'ye çekilir: kural tabanlı Supervisor, Veri Uzmanı, Görsel Analist ve Denetçi, ayrı bir worker'da çalışır.
4. Olaylar Server-Sent Events ile anlık iletilir.
5. Tüm ajanların hareketini göstermek için **etiketli sentetik demo** eklenir. Bu demo tarayıcıda çalışır, backend'e yazmaz ve tez sonuçlarına girmez.

## Korunan ilkeler

- Canlı modda avatar durumu yalnız backend olayından gelir. Ajan çalışmıyorsa "çalışıyor" animasyonu yoktur (AC-26).
- Henüz işi olmayan ajanlar "Henüz görevi yok" ve hangi sprintte bağlanacağını gösterir.
- Ajanlar LLM kullanmaz; bu, arayüzde ve raporlarda "kural tabanlı" olarak belirtilir.

## Sprint planına etkisi

Sprint 2'nin kapsamı "Ajanlar bölümü + gerçek ajan zinciri + CPU görsel muayene" olur. S4 bu temelin üzerine LLM'siz/LLM'li yönlendirme, insan kararı kaydı ve replay testlerini ekler.
