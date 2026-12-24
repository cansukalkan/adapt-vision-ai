# PatchCore Karşılaştırması: Kaynaklar ve Bağlantılar

- **Proje:** ADAPT-Vision AI (bitirme tezi)
- **Tarih:** 24 Aralık 2026
- **İlgili belge:** "PatchCore: Literatürdeki Sonuçlar ile Projenin Sonuçlarının Karşılaştırılması"
- Bu belge, karşılaştırmada kullanılan çalışmaları, erişim bağlantılarını ve her değerin alındığı tabloyu listeler. Dergi makaleleri Web of Science Core Collection taramasıyla belirlenmiştir.

## Kaynakların belirlenmesi

**1. Web of Science taraması**

| | |
|---|---|
| Veri tabanı | Web of Science Core Collection (https://www.webofscience.com) |
| Sorgu (gelişmiş arama) | `TS=(PatchCore) AND TS=(MVTec*)` |
| Süzgeçler | Belge türü: *Article*; dizin: *Science Citation Index Expanded (SCI-EXPANDED)* |
| Zaman aralığı | 1970–2026 (tümü) |
| Tarama tarihi | 24 Aralık 2026 |
| Sonuç | 21 makale; toplam 106 atıf; ortalama 5,05 atıf; h-indeksi 5 |
| Dışa aktarma | Atıf raporu (*Citation Report*), Excel biçiminde (`savedrecs.xlsx`) |

`TS` alanı başlık, özet ve anahtar sözcüklerde arama yapar. Sorgu, PatchCore'u MVTec AD ile birlikte ele alan dergi makalelerini bulmak için seçilmiştir. Süzgeçler nedeniyle sonuçların tamamı Web of Science Core Collection'da SCIE kapsamındaki dergilerde yayımlanmış hakemli makalelerdir.

**2. Seçim ölçütleri.** Bir makale, aşağıdaki iki koşulu birlikte sağladığında sayısal karşılaştırmaya alınmıştır:
1. PatchCore'u MVTec AD'nin 15 ürününün tamamında, tam eğitim kümesiyle çalıştırıp görüntü ya da piksel düzeyi AUROC sonucunu vermesi;
2. Bu değerin, orijinal makaledeki değerlerin aktarımı değil, yazarların kendi çalıştırmasının sonucu olması ya da en azından aktarım olduğunun belirtilmemiş olması.

**3. Doğrulama.**
- **Bibliyografik bilgi:** Künye, cilt, sayfa ve DOI bilgileri Web of Science kaydından alınmış, yayıncı sayfalarıyla karşılaştırılmıştır.
- **Sayısal değerler:** Her değer, ilgili makalenin yayıncı sitesindeki açık erişimli tam metninde yer alan tablodan alınmıştır.
- **Atıf sayıları:** Web of Science Core Collection'daki sayılardır (24 Aralık 2026).

---

## A. Web of Science taramasında bulunan ve karşılaştırmada kullanılan makaleler

### A1. HR-Pro (sayısal karşılaştırma; projeyle aynı kurulum)

**Künye:** Feng, S., Hu, Y., Ma, Y., Zhao, Y., He, X. (2026). HR-Pro: Hierarchical Residual Prototype Memory for Efficient Industrial Anomaly Detection. *IEEE Access*, 14, 134267–134284. DOI: 10.1109/ACCESS.2026.3725847

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, DOI) | https://doi.org/10.1109/ACCESS.2026.3725847 |
| IEEE Xplore sayfası | https://ieeexplore.ieee.org/document/11661333 |

**Kullanılan değerler:**
- **Tablo 2:** Aynı omurga karşılaştırması. PatchCore, WideResNet-50, coreset %10 → MVTec AD görüntü / piksel AUROC 99,0 / 97,4; saniyede 1,43 görüntü (A100 GPU).
- **Tablo 5:** Ürün başına değerler; yalnızca ResNet-50 omurgası için (ortalama 98,9 / 97,4).
- **Deney düzeni:** 256'ya boyutlandırma, 224 merkez kırpma; temel modeller aynı protokolle yeniden çalıştırılmıştır.

### A2. FR-PatchCore (sayısal karşılaştırma)

**Künye:** Jiang, Z., Zhang, Y., Wang, Y., Li, J., Gao, X. (2024). FR-PatchCore: An Industrial Anomaly Detection Method for Improving Generalization. *Sensors*, 24(5), 1368. DOI: 10.3390/s24051368

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, DOI) | https://doi.org/10.3390/s24051368 |
| Yayıncı sayfası | https://www.mdpi.com/1424-8220/24/5/1368 |

**Kullanılan değerler:** Tablo 1, "PatchCore" sütunu. Yazarlar PatchCore'u resmî kaynak koduyla yeniden çalıştırmıştır. Ürün başına görüntü ve piksel AUROC; ortalama 98,69 ve 97,51. Web of Science atıf sayısı: 20.

### A3. ViT-Core+ (sayısal karşılaştırma)

**Künye:** Jeon, B.-U., Suh, D.-J., Kim, J.-C., Chung, K. (2025). ViT-Core+: Lightweight Anomaly Detection Using Cut-Paste and Transformer-Based Feature Extractor. *IEEE Access*, 13, 177352–177365. DOI: 10.1109/ACCESS.2025.3618462

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, DOI) | https://doi.org/10.1109/ACCESS.2025.3618462 |
| IEEE Xplore sayfası | https://ieeexplore.ieee.org/document/11194149 |

**Kullanılan değerler:**
- **Tablo 9:** PatchCore ortalama görüntü AUROC 0,9865, piksel AUROC 0,9755. Yazarlar kendi yöntemlerini bu değerlere karşı istatistiksel anlamlılık testiyle karşılaştırmıştır.
- **Tablo 10:** Ürün başına görüntü ve piksel AUROC.
- **Deney düzeni:** ResNet tabanlı omurga (iki ara katman), 256'ya boyutlandırma ve 224 merkez kırpma, RTX 3090 GPU.

### A4. SA-PatchCore (sayısal karşılaştırma; yalnızca ortalama)

**Künye:** Ishida, K., Takena, Y., Nota, Y., Mochizuki, R., Matsumura, I., Ohashi, G. (2023). SA-PatchCore: Anomaly Detection in Dataset With Co-Occurrence Relationships Using Self-Attention. *IEEE Access*, 11, 3232–3240. DOI: 10.1109/ACCESS.2023.3234745

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, DOI) | https://doi.org/10.1109/ACCESS.2023.3234745 |
| IEEE Xplore sayfası | https://ieeexplore.ieee.org/document/10007829 |
| Kaynak kodu ve veri seti | https://github.com/IshidaKengo/SA-PatchCore |

**Kullanılan değerler:** Tablo 5, MVTec AD'de PatchCore görüntü AUROC 98,6. Değerin nasıl elde edildiği belirtilmemiştir. Taramadaki en çok atıf alan makaledir (Web of Science atıf sayısı: 37).

### A5. Eğitimsiz anomali konumlandırmada ışık ve tekrarlanabilirlik (dayanıklılık)

**Künye:** Vo, V. P., Pham, L. P. C., Pham, T. D., Nguyen, P. N. (2026). Beyond Benchmark Scores: An Analysis of Resolution, Spatial Structure, Illumination, and Seed Sensitivity in Training-Free Industrial Anomaly Localization on MVTec AD 2. *IEEE Access*, 14, 145972–145991. DOI: 10.1109/ACCESS.2026.3735579

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, DOI) | https://doi.org/10.1109/ACCESS.2026.3735579 |
| IEEE Xplore sayfası | https://ieeexplore.ieee.org/document/11701006 |

**Kullanılan değerler:**
- **Tablo 3:** PatchCore tarzı WideResNet modeli, MVTec AD 2 ortalaması: görüntü AUROC 0,705, piksel AUROC 0,855; ışık değişiminde karar değişim oranı %16,5 (açık küme) ve %32,6 (gizli küme).
- **Tartışma bölümü:** Güvenilir kullanım için alan kayması tespiti ve ışık açısından çeşitli normal örnekler önerilmektedir.

### A6. DomainShield-AD (alan kayması ölçümü ve kademeli yanıt)

**Künye:** Chen, Y., Sun, B., Huang, J., Huang, G. (2026). DomainShield-AD: a multi-dimensional domain shift measurement framework with graded response for industrial anomaly detection. *Measurement Science and Technology*, 37, 325402. DOI: 10.1088/1361-6501/ae8e9b

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (DOI) | https://doi.org/10.1088/1361-6501/ae8e9b |
| Yayıncı sayfası | https://iopscience.iop.org/article/10.1088/1361-6501/ae8e9b |

**Kullanım:** Işık değişimi, sensör bozulması ve malzeme farkından doğan alan kaymasını ölçen ve izle / ayarla / durdur biçiminde kademeli yanıt veren bir çerçeve. Kayma eşiklerinin bir PatchCore modelinin bozulmaya başladığı noktalarla örtüştüğü gösterilmiştir (özet). Projedeki dağılım dışı görüntü denetimiyle aynı ilkeye dayandığı için tartışmada kullanılmıştır.

### A7. Gömülü donanımda PatchCore (hız)

**Künye:** Wachirathama, W., Pao-La-Or, P. (2026). The Precision Consistency Gap: A Hardware-in-the-Loop Evaluation of INT8 PatchCore on Hailo-8. *IEEE Access*, 14, 179619–179647. DOI: 10.1109/ACCESS.2026.3752523

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, DOI) | https://doi.org/10.1109/ACCESS.2026.3752523 |
| IEEE Xplore sayfası | https://ieeexplore.ieee.org/document/11789587 |

**Kullanım:** WideResNet-50 tabanlı PatchCore, MVTec AD ve VisA'nın 27 ürününde, fiziksel bir Hailo-8 hızlandırıcısında ölçülmüştür. Gömülü ana bilgisayar aşamasındaki sürenin %94–97'sinin en yakın komşu aramasından kaynaklandığı raporlanmıştır (özet ve Tablo 6). Makale doğruluğu AUROC yerine piksel AUPRC ile verdiği için sayısal doğruluk tablolarında kullanılmamıştır.

---

## B. Web of Science taramasında bulunan ancak kullanılmayan makaleler

Taramadaki 21 makaleden 7'si Bölüm A'da kullanılmıştır. Kalan 14 makale ve kullanılmama nedenleri aşağıdadır.

| # | Makale | Dergi | WoS atıf | Kullanılmama nedeni |
|---:|---|---|---:|---|
| 1 | Xie, S., Wu, X., Wang, M. Y. (2025). Semi-Patchcore: A Novel Two-Staged Method for Semi-Supervised Anomaly Detection and Localization. DOI: 10.1109/TIM.2025.3527588 | IEEE Transactions on Instrumentation and Measurement, 74 | 24 | Yarı denetimli kurulum (etiketsiz kusurlu örnekler de kullanılır). Tam metin abonelik gerektirdiğinden incelenemedi. |
| 2 | Wahyudi, V. vd. (2025). A computer vision system for recognition and defect detection for reusable containers. DOI: 10.1007/s00138-024-01636-x | Machine Vision and Applications, 36(2) | 7 | Belirli bir uygulamaya (yeniden kullanılabilir kaplar) yönelik sistem; konu ön elemesinde kapsam dışı bırakıldı. |
| 3 | Na, D., Yoo, Y. (2025). FastADnet: Fast Anomaly Detection via Core-Feature Centered Cluster Reconstruction Network. DOI: 10.1109/ACCESS.2025.3540435 | IEEE Access, 13 | 5 | PatchCore değerleri (Tablo 1) metinde orijinal makalenin belirlediği temel çizgi olarak sunulmaktadır; bağımsız yeniden üretim olarak değerlendirilmedi. |
| 4 | Zhang, Y. vd. (2025). Rail-PatchCore: unsupervised learning-based detection of visual anomalies in the railway-turnout environment. DOI: 10.1007/s10489-025-06294-8 | Applied Intelligence, 55(6) | 4 | Demiryolu makası uygulaması; konu ön elemesinde kapsam dışı bırakıldı. |
| 5 | Hu, Z. vd. (2024). Efficient Defect Detection of Rotating Goods under the Background of Intelligent Retail. DOI: 10.3390/s24020467 | Sensors, 24(2) | 3 | Perakende uygulaması; konu ön elemesinde kapsam dışı bırakıldı. |
| 6 | Park, J.-M., Kim, G.-Y. (2026). WEDGE-Net: Wavelet-Driven Memory-Efficient Anomaly Detection for Industrial Edge Computing. DOI: 10.3390/s26072154 | Sensors, 26(7) | 1 | PatchCore sütunu tabloda "official reported" olarak orijinal makaleden aktarılmıştır; bağımsız yeniden üretim değildir. |
| 7 | Zhu, Y. vd. (2026). Online unsupervised industrial anomaly detection with adaptive resonance patch prototype memory and multi-level views. DOI: 10.1371/journal.pone.0362092 | PLOS ONE, 21(11) | 0 | Çevrimiçi (ardışık) öğrenme kurulumu; konu ön elemesinde kapsam dışı bırakıldı. |
| 8 | Lopez, S. V. vd. (2026). PC-Reg: Modeling Spatial Dependencies for Logical Anomaly Detection. DOI: 10.3390/electronics15215109 | Electronics, 15(21) | 0 | Mantıksal anomali tespiti; görev farklıdır. |
| 9 | Tang, X. vd. (2026). Industrial Product Surface Defect Detection via Memory-Bank Feature Matching and Lightweight Diffusion Reconstruction. DOI: 10.3390/pr14213566 | Processes, 14(21) | 0 | Verilen PatchCore değerleri (görüntü AUROC %90,2–%90,4) standart MVTec AD kurulumuyla eşleştirilemedi. |
| 10 | Verma, O. P. vd. (2026). A reproducible and edge-oriented industrial visual anomaly inspection framework. DOI: 10.1007/s00371-026-04746-x | The Visual Computer, 42(13) | 0 | Yayıncı sayfası tarama sırasında yanıt vermediğinden tam metin incelenemedi. Konusu (tekrarlanabilir ve uç cihaza yönelik muayene) projeyle ilgilidir. |
| 11 | Zhu, W. vd. (2026). Embodied Intelligence-Driven Active Perception and Detection Strategy Learning for Display Defects in Electric Metering Devices. DOI: 10.1142/S0218001426510158 | International Journal of Pattern Recognition and Artificial Intelligence | 0 | Elektrik sayacı ekranı uygulaması; konu ön elemesinde kapsam dışı bırakıldı. |
| 12 | Zhang, W., Wang, L., Li, W. (2026). Rethinking the prior guided vision transformer for industrial anomaly class discovery. DOI: 10.1016/j.asoc.2026.116078 | Applied Soft Computing, 203 | 0 | Anomali sınıfı keşfi; görev farklıdır. |
| 13 | Tu, W. (2026). Few-Shot Anomaly Detection on MVTec AD 2: A Systematic Study and a Strong Frozen Baseline. DOI: 10.1109/ACCESS.2026.3733273 | IEEE Access, 14 | 0 | Az örnekli kurulum ve farklı veri seti (MVTec AD 2). |
| 14 | Wadood, A. vd. (2026). SGPM-Net: A Self-Evolving Generative Memory Framework for Unsupervised Rare Event Detection via Latent Dynamics-Based Augmentation. DOI: 10.1109/ACCESS.2026.3706653 | IEEE Access, 14 | 0 | Standart MVTec AD yerine MVTec AD-R kullanılmıştır (özet). |

*"Konu ön elemesi", makalenin başlığına göre yapılan elemedir; bu makalelerin tam metinleri incelenmemiştir.*

---

## C. Başvuru kaynakları (taramanın dışında)

Aşağıdaki kaynaklar Web of Science taramasının sonuçları arasında değildir. Yöntemin ve veri setinin asıl kaynakları oldukları için başvuru noktası olarak kullanılmıştır.

### C1. PatchCore'un orijinal makalesi (asıl kaynak)

**Künye:** Roth, K., Pemula, L., Zepeda, J., Schölkopf, B., Brox, T., Gehler, P. (2022). Towards Total Recall in Industrial Anomaly Detection. *2022 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 14298–14308. DOI: 10.1109/CVPR52688.2022.01392

| Ne | Bağlantı |
|---|---|
| Yayıncı sayfası (IEEE Xplore, DOI) | https://doi.org/10.1109/CVPR52688.2022.01392 |
| CVF açık erişim sayfası | https://openaccess.thecvf.com/content/CVPR2022/html/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.html |
| CVF açık erişim PDF | https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf |
| CVF ek dosya PDF | https://openaccess.thecvf.com/content/CVPR2022/supplemental/Roth_Towards_Total_Recall_CVPR_2022_supplemental.pdf |
| Ekleri içeren tam sürüm (arXiv) | https://arxiv.org/abs/2106.08265 |
| Resmî kaynak kodu | https://github.com/amazon-science/patchcore-inspection |

*Not:* IEEE Xplore kaydında sayfalar 14298–14308, CVF açık erişim sürümünde 14318–14328'dir. İki kayıt aynı makaleye aittir. Makale bir konferans bildirisi olduğundan, belge türü *Article* ile süzülen Web of Science taramasında yer almamaktadır.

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

### C2. anomalib kütüphanesi (bağımsız yazılım uygulaması)

**Künye:** Akcay, S., Ameln, D., Vaidya, A., Lakshmanan, B., Ahuja, N., Genc, U. (2022). Anomalib: A Deep Learning Library for Anomaly Detection. *2022 IEEE International Conference on Image Processing (ICIP)*, 1706–1710. DOI: 10.1109/ICIP46576.2022.9897283

| Ne | Bağlantı |
|---|---|
| Yayıncı sayfası (IEEE Xplore, DOI) | https://doi.org/10.1109/ICIP46576.2022.9897283 |
| Ön baskı (arXiv) | https://arxiv.org/abs/2202.08341 |
| PatchCore sonuç tablosu | https://github.com/open-edge-platform/anomalib/blob/main/src/anomalib/models/image/patchcore/README.md |

**Kullanılan değerler:** Sonuç tablosundaki MVTec AD, WRN-50 satırları (tohum 42). Görüntü AUROC ortalaması 0,980, piksel AUROC ortalaması 0,980.

### C3. MVTec AD veri seti

**Dergi sürümü:** Bergmann, P., Batzner, K., Fauser, M., Sattlegger, D., Steger, C. (2021). The MVTec Anomaly Detection Dataset: A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection. *International Journal of Computer Vision*, 129(4), 1038–1059. DOI: 10.1007/s11263-020-01400-4

**Bildiri sürümü:** Bergmann, P., Fauser, M., Sattlegger, D., Steger, C. (2019). MVTec AD — A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection. *2019 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 9584–9592. DOI: 10.1109/CVPR.2019.00982

| Ne | Bağlantı |
|---|---|
| Dergi sürümü (açık erişim, CC BY 4.0, DOI) | https://doi.org/10.1007/s11263-020-01400-4 |
| Bildiri sürümü (IEEE Xplore, DOI) | https://doi.org/10.1109/CVPR.2019.00982 |
| Veri setinin resmî sayfası | https://www.mvtec.com/company/research/datasets/mvtec-ad |

**Kullanım:** Veri setinin tanımı ve resmî bölünmesi (toplam 5.354 görüntü). Projedeki bölünmenin toplamı bu sayıyla aynıdır.

---

## D. Tezin genel literatür bölümündeki diğer çalışmalar

Bu çalışmalar PatchCore karşılaştırma tablolarında kullanılmamıştır; tezin genel literatür değerlendirmesinde yer almaktadır.

| Çalışma | Yayın yeri | Bağlantı |
|---|---|---|
| Xie, G. vd. (2024). IM-IAD: Industrial Image Anomaly Detection Benchmark in Manufacturing | IEEE Transactions on Cybernetics, 54(5), 2720–2733 | https://doi.org/10.1109/TCYB.2024.3357213 |
| Cui, Y., Liu, Z., Lian, S. (2023). A Survey on Unsupervised Anomaly Detection Algorithms for Industrial Images | IEEE Access, 11, 55297–55315 | https://doi.org/10.1109/ACCESS.2023.3282993 |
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
