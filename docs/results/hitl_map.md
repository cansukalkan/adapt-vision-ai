# HITL Haritası: İnsanın Karar Verdiği Her Nokta (Öncelik 7, DEC-018 §4)

![HITL haritası](figures/hitl_map.png)

Turuncu kutular **insan kararıdır**, mavi kutular **otomatik kapı ya da ajandır**, yeşil kutu **otomatik sonuçtur**. Final test hiçbir otomatik adımda kullanılmaz.

## İnsan karar noktaları

| # | Nokta | Kim, nerede | Ne olur |
|---|---|---|---|
| 1 | Çalışma oturumunu başlatma | Ürün sahibi, Ajanlar ekranı | Worker yalnız açık oturumda iş alır (en çok 60 dk). |
| 2 | **İnsan Onay Masası** (onay / ret / ek kanıt) | Muayeneci, Muayene ekranı | Yalnız **insana yönlendirilen** vakalar kuyruğa girer: oran 0,85–1,15 bandında, v3 ile klasik model çelişiyor, Denetçi "yetersiz kanıt" diyor ya da görüntü bulanık. "Ek kanıt iste" dönüşüm altında tutarlılık işini başlatır. |
| 3 | Otomatik geçen vakayı düzeltme | Muayeneci, Muayene ekranı | Net vaka "Otomatik karar" durumuyla kapanır; insan isterse açıp onaylar ya da reddeder. |
| 4 | **Aday kuyruğu** | Ürün sahibi, Proje ekranı | Modelin "kusurlu" dediği vaka "aslında sağlam" diye reddedilince görüntü buraya gelir. Onay → banka güncelleme işi; geri çevirme → hiçbir şey değişmez. |
| 5 | Model sürümü terfi / geri alma | Ürün sahibi, `adapt model promote / rollback` | Araştırma modelleri yalnız insan komutuyla etkin olur. Geri beslemede yeni sürüm, `dev_confirm` güvenlik kapısını geçerse otomatik etkin olur; geri alma her zaman insanın elindedir. |
| 6 | Ön kayıt ve dondurma | Ürün sahibi + geliştirici, `docs/decisions` | Her ölçümün kuralı ölçümden önce yazılır ve commit edilir (DEC-007 … DEC-018). |
| 7 | Final açılışı | Ürün sahibi, `adapt final run` | Dondurulmuş paket başına **bir kez**; final görüntüleri başka hiçbir yoldan açılamaz (SplitGuard). |

## Otomatik kapılar (insan değil)

SplitGuard (final test yasak), bütünlük ve kalite denetimi, şema kapısı, İzin Kapısı (rol başına izinli eylemler), bütçe, Hakem (DoD), Denetçi ve iddia denetimi, **Yönlendirme** (DEC-018 R1) ve geri beslemedeki `dev_confirm` güvenlik kapısı.

## Akış (metin)

```mermaid
flowchart TD
  S[1. Oturum başlat]:::h --> U[Vaka aç]:::h --> G[Otomatik kapılar]:::a --> M[v3 + klasik model]:::a --> J[Hakem / Denetçi]:::a --> T{Yönlendirme}:::a
  T -- net --> A[Otomatik karar]:::d --> F[3. İstersen düzelt]:::h
  T -- belirsiz / çelişki --> D[2. Onay Masası]:::h
  D <--> E[Ek kanıt: tutarlılık]:::a
  D -- ret: aslında sağlam --> Q[4. Aday kuyruğu]:::h
  F -- ret --> Q
  Q -- onay --> B[Banka + eşik + dev_confirm kapısı]:::a --> P[5. Terfi / geri alma]:::h
  R[6. Ön kayıt]:::h --> X[7. Final açılışı]:::h
  classDef h fill:#fde7c8,stroke:#c26a00;
  classDef a fill:#dbe8f7,stroke:#2f5f98;
  classDef d fill:#e3f2e6,stroke:#2e7d4f;
```

Şema `uv run python scripts/hitl_map.py` ile çizilir.
