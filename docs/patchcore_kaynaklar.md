# PatchCore karşılaştırması: kaynaklar ve bağlantılar

- **Tarih:** 24 Aralık 2026
- **Karşılaştırma belgesi:** [patchcore_karsilastirma.md](patchcore_karsilastirma.md)
- Bu belge, karşılaştırmada kullanılan çalışmaları, okunabilecekleri bağlantıları ve her sayının hangi tablodan alındığını listeler.

## Kaynaklar nereden bulundu?

Kaynaklar Web of Science ya da Google Scholar dışa aktarımından alınmadı. Şöyle bulunup doğrulandı:

1. **Makalelerin kendisi okundu.** arXiv sayfalarından ve arXiv'in HTML görünümü ar5iv'den. Sayılar makalelerin tablolarından elle aktarıldı.
2. **Yayın bilgisi yayıncı kaydından doğrulandı.** DOI, sayfa ve yayın yeri Crossref'ten (DOI'lerin resmî kayıt kurumu) kontrol edildi. Konferans bildirilerinin yayıncı sayfası IEEE Xplore, dergi makalesininki Springer.
3. **arXiv numaraları ve başlıklar arXiv'in kendi API'sinden kontrol edildi** (24 Aralık 2026).
4. **Kod ve yeniden üretim sonuçları GitHub'dan okundu.** Resmî PatchCore deposu ve anomalib kütüphanesi.

CVPR, ICIP ve ICPR bildirileri IEEE Xplore ve Springer'de yayımlanmış hakemli çalışmalardır. Web of Science'ta dizinlenip dizinlenmediğini üniversite kütüphanesi erişimiyle, makale adını arayarak kontrol edebilirsin; bunu ben kontrol edemedim. Her kaynak için aşağıda bir Google Scholar arama bağlantısı da var; atıf sayısı ve diğer sürümler oradan görülür.

---

## A. Karşılaştırma tablosundaki sayıların kaynakları

### A1. PatchCore'un orijinal makalesi (asıl kaynak)

**Künye:** Roth, K., Pemula, L., Zepeda, J., Schölkopf, B., Brox, T., Gehler, P. (2022). *Towards Total Recall in Industrial Anomaly Detection.* 2022 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), s. 14298–14308. DOI: 10.1109/CVPR52688.2022.01392

| Ne | Bağlantı |
|---|---|
| Yayıncı sayfası (IEEE Xplore, DOI üzerinden) | https://doi.org/10.1109/CVPR52688.2022.01392 |
| CVF açık erişim sayfası (ücretsiz, hakemli sürüm) | https://openaccess.thecvf.com/content/CVPR2022/html/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.html |
| CVF açık erişim PDF | https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf |
| CVF ek dosya (supplementary) PDF | https://openaccess.thecvf.com/content/CVPR2022/supplemental/Roth_Towards_Total_Recall_CVPR_2022_supplemental.pdf |
| arXiv sayfası (ekleri içeren tam sürüm) | https://arxiv.org/abs/2106.08265 |
| arXiv PDF | https://arxiv.org/pdf/2106.08265 |
| ar5iv HTML (tabloları okumak en kolay sürüm) | https://ar5iv.labs.arxiv.org/html/2106.08265 |
| Google Scholar araması | https://scholar.google.com/scholar?q=%22Towards+Total+Recall+in+Industrial+Anomaly+Detection%22 |

**Sayfa numarası notu:** IEEE Xplore kaydında sayfalar 14298–14308, CVF açık erişim sürümünde 14318–14328. İkisi aynı makale; kaynakçada IEEE sayfalarını kullanmak yeterli.

**Karşılaştırmada kullanılan tablolar** (numaralar arXiv sürümüne göre; ekler arXiv PDF'inin sonunda):

| Tablo | İçerik | Karşılaştırma belgesinde |
|---|---|---|
| Tablo 1 | Görüntü AUROC ortalaması: coreset %25 / %10 / %1 → 99,1 / 99,0 / 99,0; PaDiM 95,3 | Bölüm 1 ve 4, ortalama satırı |
| Tablo 2 | Piksel AUROC ortalaması: 98,1 / 98,1 / 98,0 | Bölüm 5, ortalama satırı |
| Tablo 3 | PRO ortalaması: 93,4 / 93,5 / 93,1 | Bölüm 6 |
| Tablo 4 | Ensemble ve büyük girdi: 99,6 / 98,2 / 94,9 | Bölüm 1 ve 6 |
| Tablo 5 | Görüntü başına süre: %10 → 0,22 sn, %1 → 0,17 sn | Bölüm 7 |
| Ek Tablo S1 | Ürün başına görüntü AUROC | Bölüm 4 |
| Ek Tablo S2 | Ürün başına piksel AUROC | Bölüm 5 |
| Ek A (uygulama ayrıntıları) | WRN-50, blok 2 ve 3; 256'ya boyutlandırma ve 224 merkez kırpma | Bölüm 2 |
| Bölüm 3.3, Denklem 7 | Görüntü skorunun yeniden ağırlıklandırılması | Bölüm 2 |

### A2. PatchCore'un resmî kodu

| Ne | Bağlantı |
|---|---|
| Resmî depo (Amazon Science, Apache-2.0 lisansı) | https://github.com/amazon-science/patchcore-inspection |

README'deki "Expected performance" tablosu: WRN-50 temel ayarı ortalama görüntü AUROC %99,2, piksel AUROC %98,1, PRO %94,4; ensemble 99,6 / 98,2 / 94,9. Kurulum karşılaştırmasındaki 1024 özellik boyutu da bu README'nin örnek komutlarından.

### A3. Bağımsız yeniden üretim: anomalib

**Künye:** Akcay, S., Ameln, D., Vaidya, A., Lakshmanan, B., Ahuja, N., Genc, U. (2022). *Anomalib: A Deep Learning Library for Anomaly Detection.* 2022 IEEE International Conference on Image Processing (ICIP), s. 1706–1710. DOI: 10.1109/ICIP46576.2022.9897283

| Ne | Bağlantı |
|---|---|
| PatchCore sonuç tablosu (kullanılan sayılar burada) | https://github.com/open-edge-platform/anomalib/blob/main/src/anomalib/models/image/patchcore/README.md |
| Kütüphanenin deposu | https://github.com/open-edge-platform/anomalib |
| Makale, yayıncı sayfası (DOI) | https://doi.org/10.1109/ICIP46576.2022.9897283 |
| Makale, arXiv | https://arxiv.org/abs/2202.08341 |
| Google Scholar araması | https://scholar.google.com/scholar?q=%22Anomalib%3A+A+Deep+Learning+Library+for+Anomaly+Detection%22 |

Kullanılan tablo: README'deki MVTec AD tablosu, WRN-50 satırları (görüntü AUROC ortalaması 0,980, piksel AUROC ortalaması 0,980; seed 42). Intel'in açık kaynak kütüphanesidir; PatchCore'u makaleden bağımsız olarak yeniden uyguluyor. Bu yüzden "makalenin sayısı başkası tarafından tekrarlanınca ne çıkıyor?" sorusunun cevabı olarak kullanıldı.

### A4. Veri seti: MVTec AD

Veri setinin iki yayını var: önce CVPR 2019 bildirisi, sonra genişletilmiş dergi sürümü.

| Ne | Bağlantı |
|---|---|
| Bergmann, P., Fauser, M., Sattlegger, D., Steger, C. (2019). *MVTec AD — A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection.* CVPR, s. 9584–9592 | https://doi.org/10.1109/CVPR.2019.00982 |
| Bergmann, P., Batzner, K., Fauser, M., Sattlegger, D., Steger, C. (2021). *The MVTec Anomaly Detection Dataset: A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection.* International Journal of Computer Vision, 129(4), s. 1038–1059 (açık erişim, CC BY 4.0) | https://doi.org/10.1007/s11263-020-01400-4 |
| Veri setinin resmî sayfası | https://www.mvtec.com/company/research/datasets/mvtec-ad |
| Google Scholar araması | https://scholar.google.com/scholar?q=%22MVTec+AD%22+Comprehensive+Real-World+Dataset+Unsupervised+Anomaly+Detection |

Dergi sürümü veri setinin 5.354 görüntüden oluştuğunu yazıyor; projedeki bölünme toplamıyla (5.354) aynı.

### A5. Omurga: WideResNet

| Ne | Bağlantı |
|---|---|
| Zagoruyko, S., Komodakis, N. (2016). *Wide Residual Networks.* BMVC | https://arxiv.org/abs/1605.07146 |

---

## B. Tezin literatür bölümündeki diğer çalışmalar

Bu çalışmalar PatchCore tablosunda kullanılmadı; tezin genel literatür karşılaştırmasında ([literature_matrix.md](literature_matrix.md)) yer alıyor. arXiv numaralarının hepsi arXiv API'sinden doğrulandı (24 Aralık 2026). Yayın yerleri tezin kaynakçasından ([thesis_outline.md](thesis_outline.md), Bölüm 5).

| Çalışma | Yayın yeri | Bağlantı |
|---|---|---|
| Defard vd. (2021). *PaDiM: A Patch Distribution Modeling Framework for Anomaly Detection and Localization* | ICPR Workshops, Lecture Notes in Computer Science, s. 475–489. DOI: 10.1007/978-3-030-68799-1_35 | https://doi.org/10.1007/978-3-030-68799-1_35 · https://arxiv.org/abs/2011.08785 |
| Cohen ve Hoshen (2020). *Sub-Image Anomaly Detection with Deep Pyramid Correspondences* (SPADE) | arXiv ön baskı | https://arxiv.org/abs/2005.02357 |
| Liu, Z. vd. (2023). *SimpleNet: A Simple Network for Image Anomaly Detection and Localization* | CVPR | https://arxiv.org/abs/2303.15140 |
| Batzner vd. (2024). *EfficientAD: Accurate Visual Anomaly Detection at Millisecond-Level Latencies* | WACV | https://arxiv.org/abs/2303.14535 |
| Gu vd. (2024). *AnomalyGPT: Detecting Industrial Anomalies Using Large Vision-Language Models* | AAAI | https://arxiv.org/abs/2308.15366 |
| Ji vd. (2025). *AutoIAD: Manager-Driven Multi-Agent Collaboration for Automated Industrial Anomaly Detection* | arXiv ön baskı | https://arxiv.org/abs/2508.05503 |
| Tan vd. (2026). *IndusAgent: Agentic Reinforcement Learning for Cross-Category Industrial Anomaly Detection* | arXiv ön baskı (v3) | https://arxiv.org/abs/2605.20682 |
| Liu, J. vd. (2023). *Deep Industrial Image Anomaly Detection: A Survey* (tarama makalesi) | arXiv | https://arxiv.org/abs/2301.11514 |
| Zou vd. (2022). *SPot-the-Difference Self-Supervised Pre-training for Anomaly Detection and Segmentation* (VisA veri seti) | ECCV | https://arxiv.org/abs/2207.14315 |
| Wang vd. (2024). *Real-IAD: A Real-World Multi-View Dataset for Benchmarking Versatile Industrial Anomaly Detection* | CVPR | https://arxiv.org/abs/2403.12580 |
| Heckler-Kram vd. (2025). *The MVTec AD 2 Dataset: Advanced Scenarios for Unsupervised Anomaly Detection* | arXiv | https://arxiv.org/abs/2503.21622 |

PaDiM'in DOI'si Crossref'ten doğrulandı. Diğerlerinin DOI'si bu belge için ayrıca kontrol edilmedi; arXiv bağlantıları her durumda makalenin tam metnine götürür.

## Okuma önerisi

Hocana önce şu ikisini ver:

1. **PatchCore makalesi:** CVF açık erişim PDF'i. Hakemli sürüm, ücretsiz. Ürün başına tablolar (S1, S2) arXiv sürümünün ekinde.
2. **anomalib PatchCore README'si:** Tek sayfalık sonuç tablosu; bağımsız yeniden üretimin sayıları.
