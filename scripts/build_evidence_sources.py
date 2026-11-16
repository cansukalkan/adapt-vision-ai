"""configs/evidence/sources.json'ı üretir (DEC-007 Karar 6).

Kanıt koleksiyonu yalnız arXiv **üst verisinden** (başlık ve özet) oluşur. arXiv lisans
sayfasına göre bütün üst veriye CC0 1.0 uygulanır
(https://info.arxiv.org/help/license/index.html, erişim 16 Kasım 2026). Makalelerin tam
metinleri farklı lisanslıdır (arXiv dağıtım lisansı veya CC BY-NC-SA 4.0); depoya **girmez**.
Her özet cümlesi bir pasajdır ve konumu kayıtlıdır. Çalıştırma:

    uv run python scripts/build_evidence_sources.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "configs" / "evidence" / "sources.json"
ACCESSED = "2026-11-16"
METADATA_LICENSE = {"id": "CC0-1.0", "scope": "arXiv üst verisi (başlık, yazarlar, özet)",
                    "evidence": "https://info.arxiv.org/help/license/index.html"}

SOURCES = [
    {"source_id": "arxiv_2106_08265",
     "title": "Towards Total Recall in Industrial Anomaly Detection",
     "authors": ["Karsten Roth", "Latha Pemula", "Joaquin Zepeda", "Bernhard Schölkopf",
                 "Thomas Brox", "Peter Gehler"], "year": 2021,
     "url": "https://arxiv.org/abs/2106.08265", "doi": "10.48550/arXiv.2106.08265",
     "fulltext_license": "http://arxiv.org/licenses/nonexclusive-distrib/1.0/",
     "abstract": "Being able to spot defective parts is a critical component in large-scale "
     "industrial manufacturing. A particular challenge that we address in this work is the "
     "cold-start problem: fit a model using nominal (non-defective) example images only. "
     "While handcrafted solutions per class are possible, the goal is to build systems that "
     "work well simultaneously on many different tasks automatically. The best performing "
     "approaches combine embeddings from ImageNet models with an outlier detection model. In "
     "this paper, we extend on this line of work and propose PatchCore, which uses a maximally "
     "representative memory bank of nominal patch-features. PatchCore offers competitive "
     "inference times while achieving state-of-the-art performance for both detection and "
     "localization. On the challenging, widely used MVTec AD benchmark PatchCore achieves an "
     "image-level anomaly detection AUROC score of up to 99.6%, more than halving the error "
     "compared to the next best competitor. We further report competitive results on two "
     "additional datasets and also find competitive results in the few samples regime."},
    {"source_id": "arxiv_2011_08785",
     "title": "PaDiM: a Patch Distribution Modeling Framework for Anomaly Detection and "
              "Localization",
     "authors": ["Thomas Defard", "Aleksandr Setkov", "Angelique Loesch", "Romaric Audigier"],
     "year": 2020, "url": "https://arxiv.org/abs/2011.08785",
     "doi": "10.48550/arXiv.2011.08785",
     "fulltext_license": "http://arxiv.org/licenses/nonexclusive-distrib/1.0/",
     "abstract": "We present a new framework for Patch Distribution Modeling, PaDiM, to "
     "concurrently detect and localize anomalies in images in a one-class learning setting. "
     "PaDiM makes use of a pretrained convolutional neural network (CNN) for patch embedding, "
     "and of multivariate Gaussian distributions to get a probabilistic representation of the "
     "normal class. It also exploits correlations between the different semantic levels of CNN "
     "to better localize anomalies. PaDiM outperforms current state-of-the-art approaches for "
     "both anomaly detection and localization on the MVTec AD and STC datasets. To match "
     "real-world visual industrial inspection, we extend the evaluation protocol to assess "
     "performance of anomaly localization algorithms on non-aligned dataset. The "
     "state-of-the-art performance and low complexity of PaDiM make it a good candidate for "
     "many industrial applications."},
    {"source_id": "arxiv_2005_02357",
     "title": "Sub-Image Anomaly Detection with Deep Pyramid Correspondences",
     "authors": ["Niv Cohen", "Yedid Hoshen"], "year": 2020,
     "url": "https://arxiv.org/abs/2005.02357", "doi": "10.48550/arXiv.2005.02357",
     "fulltext_license": "http://arxiv.org/licenses/nonexclusive-distrib/1.0/",
     "abstract": "Nearest neighbor (kNN) methods utilizing deep pre-trained features exhibit "
     "very strong anomaly detection performance when applied to entire images. A limitation "
     "of kNN methods is the lack of segmentation map describing where the anomaly lies inside "
     "the image. In this work we present a novel anomaly segmentation approach based on "
     "alignment between an anomalous image and a constant number of the similar normal images. "
     "Our method, Semantic Pyramid Anomaly Detection (SPADE) uses correspondences based on a "
     "multi-resolution feature pyramid. SPADE is shown to achieve state-of-the-art performance "
     "on unsupervised anomaly detection and localization while requiring virtually no training "
     "time."},
    {"source_id": "arxiv_2301_11514", "title": "Deep Industrial Image Anomaly Detection: A Survey",
     "authors": ["Jiaqi Liu", "Guoyang Xie", "Jinbao Wang", "Shangnian Li", "Chengjie Wang",
                 "Feng Zheng", "Yaochu Jin"], "year": 2023,
     "url": "https://arxiv.org/abs/2301.11514", "doi": "10.1007/s11633-023-1459-z",
     "fulltext_license": "http://creativecommons.org/licenses/by-nc-sa/4.0/",
     "abstract": "The recent rapid development of deep learning has laid a milestone in "
     "industrial Image Anomaly Detection (IAD). In this paper, we provide a comprehensive "
     "review of deep learning-based image anomaly detection techniques, from the perspectives "
     "of neural network architectures, levels of supervision, loss functions, metrics and "
     "datasets. In addition, we extract the new setting from industrial manufacturing and "
     "review the current IAD approaches under our proposed our new setting. Moreover, we "
     "highlight several opening challenges for image anomaly detection. The merits and "
     "downsides of representative network architectures under varying supervision are "
     "discussed. Finally, we summarize the research findings and point out future research "
     "directions."},
    {"source_id": "arxiv_2503_21622",
     "title": "The MVTec AD 2 Dataset: Advanced Scenarios for Unsupervised Anomaly Detection",
     "authors": ["Lars Heckler-Kram", "Jan-Hendrik Neudeck", "Ulla Scheler", "Rebecca König",
                 "Carsten Steger"], "year": 2025,
     "url": "https://arxiv.org/abs/2503.21622", "doi": "10.1007/s11263-026-02743-0",
     "fulltext_license": "http://creativecommons.org/licenses/by-nc-sa/4.0/",
     "abstract": "In recent years, performance on existing anomaly detection benchmarks like "
     "MVTec AD and VisA has started to saturate in terms of segmentation AU-PRO, with "
     "state-of-the-art models often competing in the range of less than one percentage point. "
     "This lack of discriminatory power prevents a meaningful comparison of models and thus "
     "hinders progress of the field, especially when considering the inherent stochastic "
     "nature of machine learning results. We present MVTec AD 2, a collection of eight anomaly "
     "detection scenarios with more than 8000 high-resolution images. It comprises challenging "
     "and highly relevant industrial inspection use cases that have not been considered in "
     "previous datasets, including transparent and overlapping objects, dark-field and back "
     "light illumination, objects with high variance in the normal data, and extremely small "
     "defects. We provide comprehensive evaluations of state-of-the-art methods and show that "
     "their performance remains below 60% average AU-PRO. Additionally, our dataset provides "
     "test scenarios with lighting condition changes to assess the robustness of methods under "
     "real-world distribution shifts."},
]


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text) if s.strip()]


def build() -> dict:
    sources = []
    for source in SOURCES:
        passages = [{"passage_id": f"{source['source_id']}#abs{i + 1}", "text": text,
                     "location": f"özet, cümle {i + 1}"}
                    for i, text in enumerate(sentences(source["abstract"]))]
        sources.append({**{k: v for k, v in source.items() if k != "abstract"},
                        "accessed": ACCESSED, "metadata_license": METADATA_LICENSE,
                        "included": "yalnız özet (CC0); tam metin depoda yok",
                        "passages": passages})
    return {"collection_id": "evidence_v1", "decision": "DEC-007 Karar 6",
            "approved_by": "ürün sahibi: açık kaynaklı yayınlar (16 Kasım 2026)",
            "language": "en", "sources": sources}


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    data = json.loads(OUT.read_text(encoding="utf-8"))
    print(f"Yazıldı: {OUT} · {len(data['sources'])} kaynak · "
          f"{sum(len(s['passages']) for s in data['sources'])} pasaj")
