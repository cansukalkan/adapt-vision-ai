"""configs/office/layout.json'ı 30 ajanlık kadrodan üretir (DEC-006).

Masa konumları hesapla yerleştirilir: her departmanda 3 (veya 4) sütun × 2 sıra. Sütunlar
arasında yürüme koridoru, sıralar arasında geçiş boşluğu vardır. Çalıştırma:

    uv run python scripts/build_office_layout.py
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "configs" / "office" / "layout.json"
COL_GAP = 2.9          # masa genişliği 1,7 + yan koridor
TOP_Z, BOTTOM_Z = -7.2, 7.2
DEPTH = 8.0
FAR_ROW, NEAR_ROW = 2.0, -1.2   # merkeze göre (dış duvara uzak sıra / koridora yakın sıra)

DEPARTMENTS = [
    # id, ad, zemin, vurgu, x, z, sütun, açıklama
    ("coordination", "Koordinasyon Merkezi", "#dbe4ff", "#4c6ef5", 0.0, TOP_Z, 3,
     "Vakaları kabul eder, uzmanları kuralla seçer, oturum, kuyruk ve bütçeyi yönetir."),
    ("data", "Veri Güvenilirliği", "#d3f9d8", "#2f9e44", -11.5, TOP_Z, 3,
     "Dosyanın sağlamlığını, görüntü kalitesini, tekrarları ve split kurallarını denetler."),
    ("vision", "Görsel Analiz", "#ffe8cc", "#e8590c", 11.5, TOP_Z, 3,
     "Normal bankayı kurar, özellik çıkarır, bölgeleri eşleştirir; skor ve ısı haritası üretir."),
    ("research", "Araştırma & Deney", "#f3d9fa", "#9c36b5", -10.0, BOTTOM_Z, 4,
     "Bozulma koşullarını uygular, deney adaylarını sıralar, maliyeti tahmin eder, yürütür."),
    ("evidence", "Kanıt & Doğrulama", "#ffe3e3", "#c92a2a", 11.0, BOTTOM_Z, 3,
     "Mesaj şemasını ve izinleri denetler, kabul kapısını uygular, desteksiz iddiaları ayıklar."),
]

# (rol, ad, backend rolü, görev, gerçek işe bağlandığı sprint, gömlek rengi)
ROSTER = {
    "coordination": [
        ("supervisor", "Koordinatör", "Supervisor",
         "Vakayı kabul eder, zinciri başlatır ve kapatır.", 2, "#4c6ef5"),
        ("router", "Yönlendirici", "Supervisor · rule_router_v2",
         "Her adımdan sonra hangi uzmanın çağrılacağına kuralla karar verir; çağrılmayanları "
         "gerekçeleriyle yazar.", 4, "#5c7cfa"),
        ("session_manager", "Oturum Yöneticisi", "Supervisor · oturum kapısı",
         "60 dakikalık oturumu izler; 55. dakikadan sonra yeni deneyi durdurur.", 4, "#3b5bdb"),
        ("queue_manager", "Kuyruk Sorumlusu", "Supervisor · iş kuyruğu",
         "İşleri sahiplenir, kirasını yeniler, yarım kalan işi kuyruğa geri alır.", 4, "#748ffc"),
        ("budget_keeper", "Bütçe Sorumlusu", "Supervisor · bütçe",
         "Rol aktivasyonu, yeniden analiz ve deney bütçesini sayar; sınırda durdurur.", 4,
         "#364fc7"),
        ("reporter", "Raporlayıcı", "Supervisor · rapor",
         "Adım sonuçlarını toplayıp vaka ve kampanya özetini yazar.", 4, "#91a7ff"),
    ],
    "data": [
        ("data_reliability", "Veri Uzmanı", "Data Reliability",
         "Kalite bulgusunu yorumlar; gerekirse izinli düzeltmeyle yeniden analiz ister.", 2,
         "#2f9e44"),
        ("integrity_checker", "Bütünlük Denetçisi", "Data Reliability · bütünlük",
         "Dosya var mı, parmak izi aynı mı, açılıyor mu, boyutu doğru mu kontrol eder.", 4,
         "#37b24d"),
        ("quality_inspector", "Kalite Ölçümcüsü", "Data Reliability · kalite",
         "Bulanıklık, pozlama ve kontrastı ölçer.", 4, "#2b8a3e"),
        ("duplicate_detector", "Tekrar Avcısı", "Data Reliability · yakın tekrar",
         "Yakın tekrarları ve bölümler arası çakışmayı arar.", 4, "#40c057"),
        ("split_guardian", "Split Bekçisi", "Data Reliability · split kapısı",
         "Görüntünün araştırmaya açık bölümde olduğunu doğrular; final teste erişimi engeller.",
         4, "#087f5b"),
        ("lineage_keeper", "Lineage Kayıtçısı", "Data Reliability · lineage",
         "Türetilmiş veri sürümlerini ve karantina kayıtlarını yazar.", 4, "#0ca678"),
    ],
    "vision": [
        ("vision_analyst", "Görsel Analist", "Vision Analysis",
         "Skoru normal referansla karşılaştırıp görsel bulguyu yazar.", 2, "#e8590c"),
        ("bank_keeper", "Banka Sorumlusu", "Vision Analysis · normal banka",
         "Kategorinin normal referans bankasını kurar veya önbellekten yükler.", 4, "#fd7e14"),
        ("feature_extractor", "Özellik Çıkarıcı", "Vision Analysis · encoder",
         "MobileNetV3 özelliklerini çıkarır (önbellekli).", 4, "#d9480f"),
        ("patch_matcher", "Patch Eşleştirici", "Vision Analysis · patch-NN",
         "Her bölgeyi en yakın normal bölgeyle karşılaştırıp skor üretir.", 4, "#f76707"),
        ("heatmap_artist", "Isı Haritası Uzmanı", "Vision Analysis · ısı haritası",
         "Isı haritasını ve bindirme görüntüsünü üretir.", 4, "#ff922b"),
        ("failure_analyst", "Hata Analisti", "Failure Analysis",
         "Belirsiz skorda klasik modelle ikinci görüş alır; kampanyada hata profilini çıkarır.",
         3, "#f08c00"),
    ],
    "research": [
        ("experiment_planner", "Deney Planlayıcı", "Hypothesis/Experiment Planner",
         "Hata profilinden izinli veri/model deney adaylarını hazırlar.", 3, "#9c36b5"),
        ("campaign_manager", "Kampanya Yöneticisi", "Experiment Planner · kampanya",
         "Kampanyayı açar, duraklatır ve kaldığı yerden sürdürür.", 4, "#862e9c"),
        ("condition_designer", "Koşul Tasarımcısı", "Experiment Planner · koşul",
         "Bozulma koşulunu tanımlar, kalite sinyalini ölçtürür.", 4, "#be4bdb"),
        ("policy_selector", "Seçici Uzmanı", "Experiment Planner · seçici",
         "B0 / B1 / B6 seçicisiyle aday sırasını üretir.", 4, "#cc5de8"),
        ("cost_estimator", "Maliyet Tahmincisi", "Experiment Planner · maliyet",
         "Adayın süresini tahmin eder ve oturum kapısına sorar.", 4, "#da77f2"),
        ("dbade_decision", "D-BADE Karar Uzmanı", "D-BADE Decision",
         "Bütçe ve beklenen faydaya göre bir sonraki deneyi seçer.", 5, "#ae3ec9"),
    ],
    "evidence": [
        ("validator", "Denetçi", "Validation/Critic",
         "Sonucun iddia sınırlarını denetler; desteksiz iddiayı reddeder.", 2, "#c2255c"),
        ("schema_gatekeeper", "Şema Kapısı", "Validation · şema",
         "Ajan mesajlarının şemasını denetler; bir düzeltme hakkı verir.", 4, "#e64980"),
        ("permission_gatekeeper", "İzin Kapısı", "Validation · izin",
         "Önerilen eylem rolün izinli listesinde mi bakar; değilse reddeder.", 4, "#a61e4d"),
        ("acceptance_judge", "Kabul Hakemi", "Validation · kabul kapısı",
         "Deney adayına önceden yazılmış kabul kapısını uygular.", 4, "#f06595"),
        ("evidence_researcher", "Kanıt Araştırmacısı", "Evidence Research",
         "Onaylı teknik belgelerde bulguyu destekleyen veya çürüten pasajları arar.", 5,
         "#e03131"),
        ("maintenance_advisor", "Bakım Danışmanı", "Maintenance Support",
         "Doğrulanmış bulgu ve kanıttan inceleme önceliği önerir; komut göndermez.", 5,
         "#c92a2a"),
    ],
}


def _columns(count: int) -> list[float]:
    start = -(count - 1) / 2 * COL_GAP
    return [round(start + i * COL_GAP, 2) for i in range(count)]


def build() -> dict:
    departments, agents, stations = [], [], []
    for dep_id, name, color, accent, cx, cz, cols, description in DEPARTMENTS:
        top = cz < 0
        width = cols * COL_GAP + 1.4
        edge = cz + (DEPTH / 2 if top else -DEPTH / 2)  # koridora bakan kenar
        departments.append({
            "department_id": dep_id, "name": name, "color": color, "accent": accent,
            "center": {"x": cx, "z": cz}, "size": {"w": round(width, 2), "d": DEPTH},
            "entrance": {"x": cx, "z": round(edge + (0.2 if top else -0.2), 2)},
            "description": description})
        sign = 1 if top else -1   # üst sıra +z'ye (koridora) bakar
        xs = _columns(cols)
        # Sıra düzeni: koridora yakın sıra önce (lider ortada), sonra uzak sıra.
        slots = [(x, cz - sign * NEAR_ROW) for x in xs] + [(x, cz - sign * FAR_ROW) for x in xs]
        if cols == 3:
            order = [1, 0, 2, 4, 3, 5]
        else:
            order = [1, 0, 2, 5, 4, 6]   # 4 sütun: ön sıranın 4. yeri Deney Sunucusu'na
        for (role, display, backend, duty, sprint, shirt), slot in zip(ROSTER[dep_id], order,
                                                                       strict=True):
            x, z = slots[slot]
            agents.append({"role_id": role, "display_name": display, "department_id": dep_id,
                           "backend_role": backend, "desk": {"x": round(cx + x, 2),
                                                             "z": round(z, 2)},
                           "facing": "+z" if top else "-z", "shirt": shirt,
                           "active_from_sprint": sprint, "duty": duty})
        if dep_id == "research":
            x, z = slots[3]
            stations.append({"role_id": "experiment_runner", "display_name": "Deney Sunucusu",
                             "department_id": "research", "kind": "server_rack",
                             "position": {"x": round(cx + x, 2), "z": round(z, 2)},
                             "active_from_sprint": 3,
                             "duty": "Onaylı deneyleri izole biçimde çalıştıran araç servisi. "
                                     "Bir ajan değildir."})
    stations.append({"role_id": "human_review", "display_name": "İnsan Onay Masası",
                     "department_id": None, "kind": "review_desk",
                     "position": {"x": 0.0, "z": 6.6}, "active_from_sprint": 2,
                     "duty": "Ajanların hazırladığı sonuç burada insan kararını bekler."})
    return {
        "schema_version": "2.0",
        "current_sprint": 5,
        "note": "Ajanlar ofisinin yerleşimi (DEC-002, DEC-006). scripts/build_office_layout.py "
                "ile üretilir; elle düzenleme. Birim metre; x sağa, z kameraya doğru.",
        "floor": {"width": 35, "depth": 25},
        "corridor_z": 0.0,
        "departments": departments, "agents": agents, "stations": stations,
    }


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Yazıldı: {OUT}")
