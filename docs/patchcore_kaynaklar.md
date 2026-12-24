# PatchCore Karşılaştırması: Kaynaklar ve Bağlantılar

- **Proje:** ADAPT-Vision AI (bitirme tezi)
- **Tarih:** 24 Aralık 2026
- **İlgili belge:** "PatchCore: Literatürdeki Sonuçlar ile Projenin Sonuçlarının Karşılaştırılması"
- Bu belge, karşılaştırmada kullanılan çalışmaları, erişim bağlantılarını, Web of Science dizin bilgilerini ve her değerin alındığı tabloyu listeler.

## Kaynakların belirlenmesi ve doğrulanması

1. **Web of Science dizin bilgisi:** Dergilerin Web of Science Core Collection kapsamı, Clarivate'in herkese açık *Master Journal List* kaydından ISSN ile kontrol edilmiştir (24 Aralık 2026). Her dergi için kontrol bağlantısı tabloda verilmiştir.
2. **Bibliyografik bilgi:** DOI, cilt, sayı, sayfa ve yayın yeri, DOI'lerin resmî kayıt kurumu Crossref'ten ve yayıncı sayfalarından doğrulanmıştır.
3. **Sayısal değerler:** Her değer, ilgili yayının tam metnindeki tablodan alınmıştır.
4. **Ön baskı bağlantıları:** arXiv numaraları ve başlıklar arXiv'in kendi kaydından doğrulanmıştır.

---

## A. Web of Science Core Collection'da dizinlenen dergi yayınları

Aşağıdaki dergilerin tamamı Web of Science Core Collection'da **Science Citation Index Expanded (SCIE)** kapsamındadır.

| Dergi | ISSN | Web of Science kapsamı | Kontrol bağlantısı (Master Journal List) |
|---|---|---|---|
| IEEE Transactions on Cybernetics | 2168-2267 | SCIE | https://mjl.clarivate.com/search-results?issn=2168-2267 |
| Sensors | 1424-8220 | SCIE | https://mjl.clarivate.com/search-results?issn=1424-8220 |
| Electronics | 2079-9292 | SCIE | https://mjl.clarivate.com/search-results?issn=2079-9292 |
| IEEE Access | 2169-3536 | SCIE | https://mjl.clarivate.com/search-results?issn=2169-3536 |
| International Journal of Computer Vision | 0920-5691 | SCIE | https://mjl.clarivate.com/search-results?issn=0920-5691 |

### A1. IM-IAD: tek tip karşılaştırma çalışması

**Künye:** Xie, G., Wang, J., Liu, J., Lyu, J., Liu, Y., Wang, C., Zheng, F., Jin, Y. (2024). IM-IAD: Industrial Image Anomaly Detection Benchmark in Manufacturing. *IEEE Transactions on Cybernetics*, 54(5), 2720–2733. DOI: 10.1109/TCYB.2024.3357213

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (IEEE Xplore, DOI) | https://doi.org/10.1109/TCYB.2024.3357213 |
| Açık erişimli ön baskı (arXiv) | https://arxiv.org/abs/2301.13359 |
| Karşılaştırma ortamının kodu | https://github.com/M-3LAB/open-iad |

**Kullanılan değerler:**
- **Tablo VI:** MVTec AD'de PatchCore görüntü AUROC 0,992, piksel AUROC 0,994, PRO 0,943.
- **Tablo V:** Deney ayarları; PatchCore için girdi 256 piksel.

Değerler, dergi sürümü abonelik gerektirdiğinden açık erişimli ön baskıdan okunmuştur.

### A2. FR-PatchCore

**Künye:** Jiang, Z., Zhang, Y., Wang, Y., Li, J., Gao, X. (2024). FR-PatchCore: An Industrial Anomaly Detection Method for Improving Generalization. *Sensors*, 24(5), 1368. DOI: 10.3390/s24051368

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, DOI) | https://doi.org/10.3390/s24051368 |
| Yayıncı sayfası | https://www.mdpi.com/1424-8220/24/5/1368 |

**Kullanılan değerler:** Tablo 1, "PatchCore" sütunu. Yazarlar PatchCore'u resmî kaynak koduyla yeniden çalıştırmıştır. Ürün başına görüntü ve piksel AUROC; ortalama 98,69 ve 97,51.

### A3. Bozulmaya dayanıklılık çalışması

**Künye:** Titko, R., Serackis, A., Sledevič, T., Raudonis, V., Matuzevičius, D. (2026). Robustness of Unsupervised Anomaly Detection to Image Degradation: A Controlled Study on All MVTec AD Categories. *Electronics*, 15(24), 5878. DOI: 10.3390/electronics15245878

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, DOI) | https://doi.org/10.3390/electronics15245878 |
| Yayıncı sayfası | https://www.mdpi.com/2079-9292/15/24/5878 |

**Kullanılan değerler:**
- **Tablo 5:** PatchCore (anomalib 2.5.0 varsayılanları, 3 tohum) temiz görüntü AUROC 0,983, piksel AUROC 0,979.
- **Tablo 8:** Parlaklık ve kontrast artışında görüntü AUROC kaybı (−0,100 ve −0,106).

### A4. Endüstriyel görüntülerde denetimsiz anomali tespiti taraması

**Künye:** Cui, Y., Liu, Z., Lian, S. (2023). A Survey on Unsupervised Anomaly Detection Algorithms for Industrial Images. *IEEE Access*, 11, 55297–55315. DOI: 10.1109/ACCESS.2023.3282993

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, DOI) | https://doi.org/10.1109/ACCESS.2023.3282993 |

**Kullanım:** PatchCore'u bellek bankası tabanlı yöntemler arasında ayrıntılı olarak açıklayan tarama makalesi. Yöntemin literatürdeki yerini göstermek için listelenmiştir; sayısal değerleri karşılaştırma tablolarında kullanılmamıştır.

### A5. MVTec AD veri seti (dergi sürümü)

**Künye:** Bergmann, P., Batzner, K., Fauser, M., Sattlegger, D., Steger, C. (2021). The MVTec Anomaly Detection Dataset: A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection. *International Journal of Computer Vision*, 129(4), 1038–1059. DOI: 10.1007/s11263-020-01400-4

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, CC BY 4.0, DOI) | https://doi.org/10.1007/s11263-020-01400-4 |
| Veri setinin resmî sayfası | https://www.mvtec.com/company/research/datasets/mvtec-ad |

**Kullanım:** Veri setinin tanımı ve resmî bölünmesi (toplam 5.354 görüntü). Projedeki bölünmenin toplamı bu sayıyla aynıdır.

---

## B. Hakemli konferans bildirileri

Bu bildiriler IEEE Xplore'da yayımlanmıştır.

### B1. PatchCore'un orijinal makalesi (asıl kaynak)

**Künye:** Roth, K., Pemula, L., Zepeda, J., Schölkopf, B., Brox, T., Gehler, P. (2022). Towards Total Recall in Industrial Anomaly Detection. *2022 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 14298–14308. DOI: 10.1109/CVPR52688.2022.01392

| Ne | Bağlantı |
|---|---|
| Yayıncı sayfası (IEEE Xplore, DOI) | https://doi.org/10.1109/CVPR52688.2022.01392 |
| CVF açık erişim sayfası | https://openaccess.thecvf.com/content/CVPR2022/html/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.html |
| CVF açık erişim PDF | https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf |
| CVF ek dosya PDF | https://openaccess.thecvf.com/content/CVPR2022/supplemental/Roth_Towards_Total_Recall_CVPR_2022_supplemental.pdf |
| Ekleri içeren tam sürüm (arXiv) | https://arxiv.org/abs/2106.08265 |
| Resmî kaynak kodu | https://github.com/amazon-science/patchcore-inspection |

*Not:* IEEE Xplore kaydında sayfalar 14298–14308, CVF açık erişim sürümünde 14318–14328'dir. İki kayıt aynı makaleye aittir.

**Kullanılan tablolar** (numaralar arXiv sürümüne göredir):

| Tablo | İçerik |
|---|---|
| Tablo 1 | Görüntü AUROC ortalaması: coreset %25 / %10 / %1 → 99,1 / 99,0 / 99,0 |
| Tablo 2 | Piksel AUROC ortalaması: 98,1 / 98,1 / 98,0 |
| Tablo 3 | PRO ortalaması: 93,4 / 93,5 / 93,1 |
| Tablo 4 | Topluluk modeli ve büyük girdi: 99,6 / 98,2 / 94,9 |
| Tablo 5 | Görüntü başına süre: coreset %10 → 0,22 sn, %1 → 0,17 sn |
| Ek Tablo S1 | Ürün başına görüntü AUROC |
| Ek Tablo S2 | Ürün başına piksel AUROC |
| Ek A | Uygulama ayrıntıları: WRN-50, blok 2 ve 3; 256'ya boyutlandırma ve 224 merkez kırpma |
| Bölüm 3.3, Denklem 7 | Görüntü skorunun yeniden ağırlıklandırılması |

### B2. anomalib kütüphanesi (bağımsız yeniden üretim)

**Künye:** Akcay, S., Ameln, D., Vaidya, A., Lakshmanan, B., Ahuja, N., Genc, U. (2022). Anomalib: A Deep Learning Library for Anomaly Detection. *2022 IEEE International Conference on Image Processing (ICIP)*, 1706–1710. DOI: 10.1109/ICIP46576.2022.9897283

| Ne | Bağlantı |
|---|---|
| Yayıncı sayfası (IEEE Xplore, DOI) | https://doi.org/10.1109/ICIP46576.2022.9897283 |
| Ön baskı (arXiv) | https://arxiv.org/abs/2202.08341 |
| PatchCore sonuç tablosu | https://github.com/open-edge-platform/anomalib/blob/main/src/anomalib/models/image/patchcore/README.md |

**Kullanılan değerler:** Sonuç tablosundaki MVTec AD, WRN-50 satırları (tohum 42). Görüntü AUROC ortalaması 0,980, piksel AUROC ortalaması 0,980.

### B3. MVTec AD veri seti (bildiri sürümü)

**Künye:** Bergmann, P., Fauser, M., Sattlegger, D., Steger, C. (2019). MVTec AD — A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection. *2019 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 9584–9592. DOI: 10.1109/CVPR.2019.00982

| Ne | Bağlantı |
|---|---|
| Yayıncı sayfası (IEEE Xplore, DOI) | https://doi.org/10.1109/CVPR.2019.00982 |

---

## C. Tezin genel literatür bölümündeki diğer çalışmalar

Bu çalışmalar PatchCore karşılaştırma tablolarında kullanılmamıştır; tezin genel literatür değerlendirmesinde yer almaktadır.

| Çalışma | Yayın yeri | Bağlantı |
|---|---|---|
| Defard vd. (2021). PaDiM: A Patch Distribution Modeling Framework for Anomaly Detection and Localization | ICPR 2020 çalıştayları, Lecture Notes in Computer Science, 475–489 | https://doi.org/10.1007/978-3-030-68799-1_35 |
| Zagoruyko ve Komodakis (2016). Wide Residual Networks | BMVC | https://arxiv.org/abs/1605.07146 |
| Liu, Z. vd. (2023). SimpleNet: A Simple Network for Image Anomaly Detection and Localization | CVPR | https://arxiv.org/abs/2303.15140 |
| Batzner vd. (2024). EfficientAD: Accurate Visual Anomaly Detection at Millisecond-Level Latencies | WACV | https://arxiv.org/abs/2303.14535 |
| Gu vd. (2024). AnomalyGPT: Detecting Industrial Anomalies Using Large Vision-Language Models | AAAI | https://arxiv.org/abs/2308.15366 |
| Zou vd. (2022). SPot-the-Difference Self-Supervised Pre-training for Anomaly Detection and Segmentation (VisA veri seti) | ECCV | https://arxiv.org/abs/2207.14315 |
| Wang vd. (2024). Real-IAD: A Real-World Multi-View Dataset for Benchmarking Versatile Industrial Anomaly Detection | CVPR | https://arxiv.org/abs/2403.12580 |
| Cohen ve Hoshen (2020). Sub-Image Anomaly Detection with Deep Pyramid Correspondences (SPADE) | Ön baskı | https://arxiv.org/abs/2005.02357 |
| Liu, J. vd. (2023). Deep Industrial Image Anomaly Detection: A Survey | Ön baskı | https://arxiv.org/abs/2301.11514 |
| Heckler-Kram vd. (2025). The MVTec AD 2 Dataset: Advanced Scenarios for Unsupervised Anomaly Detection | Ön baskı | https://arxiv.org/abs/2503.21622 |
| Ji vd. (2025). AutoIAD: Manager-Driven Multi-Agent Collaboration for Automated Industrial Anomaly Detection | Ön baskı | https://arxiv.org/abs/2508.05503 |
| Tan vd. (2026). IndusAgent: Agentic Reinforcement Learning for Cross-Category Industrial Anomaly Detection | Ön baskı | https://arxiv.org/abs/2605.20682 |
