# İnsan İnceleme Sonuçları

Yönerge: [report_rubric.md](../report_rubric.md). Galeri görüntüleri geliştirme verisidir; bu tablo insan–model uyumunu gösterir, final başarısını değil.

- İncelenen: **18/18** · Onay 15, ret 3, ek kanıt 0
- Model kararının veri seti etiketiyle uyumu (bu sette): 100%
- İnsanın 'model doğru' yargısı ile gerçek doğruluğun uyumu: 83% · Cohen κ hesaplanamaz: model bu sette her vakada doğru olduğu için karşılaştırılacak çeşitlilik yok
- Hakem DoD geçme oranı: 100%

| # | Ürün | Kusur | Gerçek | Model | Denetçi | İnsan | Not | İddia | Hakem |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | metal_nut | good | sağlam | sağlam | clear | Onay |  | 2/2 | ✓ |
| 2 | zipper | split_teeth | kusurlu | kusurlu | clear | Onay |  | 2/2 | ✓ |
| 3 | capsule | good | sağlam | sağlam | clear | Ret |  | 2/2 | ✓ |
| 4 | tile | oil | kusurlu | kusurlu | clear | Onay |  | 2/2 | ✓ |
| 5 | zipper | fabric_border | kusurlu | kusurlu | clear | Onay |  | 2/2 | ✓ |
| 6 | tile | rough | kusurlu | kusurlu | clear | Onay | pürüzlü | 2/2 | ✓ |
| 7 | capsule | faulty_imprint | kusurlu | kusurlu | clear | Onay | ezilmiş | 2/2 | ✓ |
| 8 | capsule | scratch | kusurlu | kusurlu | clear | Onay | çizik | 2/2 | ✓ |
| 9 | zipper | good | sağlam | sağlam | clear | Ret | gerekli hata bulunamadı | 2/2 | ✓ |
| 10 | capsule | good | sağlam | sağlam | clear | Onay | gerekli hata yok | 2/2 | ✓ |
| 11 | metal_nut | good | sağlam | sağlam | clear | Onay |  | 2/2 | ✓ |
| 12 | capsule | crack | kusurlu | kusurlu | clear | Onay |  | 2/2 | ✓ |
| 13 | metal_nut | bent | kusurlu | kusurlu | clear | Onay |  | 2/2 | ✓ |
| 14 | tile | good | sağlam | sağlam | clear | Ret |  | 2/2 | ✓ |
| 15 | zipper | squeezed_teeth | kusurlu | kusurlu | clear | Onay |  | 2/2 | ✓ |
| 16 | metal_nut | bent | kusurlu | kusurlu | clear | Onay |  | 2/2 | ✓ |
| 17 | tile | crack | kusurlu | kusurlu | clear | Onay |  | 2/2 | ✓ |
| 18 | zipper | good | sağlam | sağlam | clear | Onay |  | 2/2 | ✓ |

## Uyuşmazlıklar (insan yargısı ≠ modelin gerçek doğruluğu)

- **#3** capsule · good: model sağlam dedi ve haklıydı; insan reddetti.
- **#9** zipper · good: model sağlam dedi ve haklıydı; insan reddetti (not: "gerekli hata bulunamadı").
- **#14** tile · good: model sağlam dedi ve haklıydı; insan reddetti.

Bütün uyuşmazlıklar modelin doğru biçimde **sağlam** dediği vakalarda. "Reddet" düğmesi "görüntüde kusur yok" anlamında kullanılmış olabilir; rubrikte ise "model kararı yanlış" demektir. Bu incelemeden sonra düğme metinleri açıklaştırıldı: "Onayla: model kararı doğru" / "Reddet: model kararı yanlış".
