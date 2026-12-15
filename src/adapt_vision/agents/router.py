"""Yönlendirici ``rule_router_v2`` (DEC-005): hangi uzman çağrılsın, hangisi çağrılmasın.

Saf fonksiyonlar; aynı girdi her zaman aynı kararı verir. LLM yoktur.

Rotalar:
- **standart:** kalite bayrağı yok; skor normal referanstan belirgin biçimde uzak.
- **kalite:** pozlama/kontrast bayrağı → ışık normalizasyonuyla yeniden analiz.
  Bulanıklık için izinli düzeltme yoktur → "belirsiz" notu.
- **belirsiz:** skor / referans oranı 0,85–1,15 → Hata Analisti klasik modelle ikinci görüş.
- **çelişki:** modeller veya iki analiz referansın farklı tarafında → ``insufficient_evidence``.

Sınırlar: en fazla 6 isteğe bağlı uzman aktivasyonu ve 2 yeniden analiz. Standart zincirin
alt adımları bu sayıma girmez; sınır, koşula bağlı çağrılan ek uzmanlar içindir.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from adapt_vision.domain import tags

ROUTER_VERSION = "rule_router_v2"
AMBIGUOUS_BAND = (0.85, 1.15)
FIXABLE_FLAGS = ("underexposed", "overexposed", "low_contrast")
MAX_OPTIONAL_ACTIVATIONS = 6
MAX_REANALYSES = 2

_ROLE = tags.allocation("case")  # görev dağıtım grafı (DEC-011 §8)
REANALYSIS_STEPS = [(s, _ROLE[s]) for s in ("reanalysis_features", "reanalysis_match",
                                             "reanalysis")]
SECOND_OPINION_STEPS = [("second_opinion", _ROLE["second_opinion"])]
LATER_ROLES = [
    {"role_id": "dbade_decision",
     "reason": "Muayene vakasında deney seçimi yok; D-BADE çağrılmadı."},
    {"role_id": "experiment_planner",
     "reason": "Bu bir muayene vakası, deney kampanyası değil."},
]


@dataclass
class Plan:
    route: str
    optional_steps: list[tuple[str, str]] = field(default_factory=list)
    called: list[str] = field(default_factory=list)
    not_called: list[dict[str, str]] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    proposed: list[str] = field(default_factory=list)  # izin kapısına gidecek eylemler

    def to_dict(self) -> dict[str, Any]:
        return {"router": ROUTER_VERSION, "route": self.route,
                "optional_steps": [s for s, _ in self.optional_steps],
                "called": self.called, "not_called": self.not_called, "reasons": self.reasons,
                "proposed_actions": self.proposed}


def is_ambiguous(ratio: float | None) -> bool:
    return ratio is not None and AMBIGUOUS_BAND[0] <= ratio <= AMBIGUOUS_BAND[1]


def boundary(analysis: dict) -> float:
    """Karar sınırı: kalibre edilmiş eşik varsa o (v3, DEC-010), yoksa normal referans."""
    value = analysis.get("decision_threshold")
    return float(value) if value is not None else float(analysis["normal_reference_max"])


def boundary_label(analysis: dict) -> str:
    source = analysis.get("threshold_source") or "normal_reference_max"
    return "normal referans aralığı" if source == "normal_reference_max" else "karar eşiği"


def below_word(analysis: dict) -> str:
    """Sınırın altında kalan skor için sözcük: referans "aralığının içinde", eşiğin "altında"."""
    source = analysis.get("threshold_source") or "normal_reference_max"
    return "içinde" if source == "normal_reference_max" else "altında"


def boundary_genitive(analysis: dict) -> str:
    """Tamlayan hâli: "normal referans aralığının" / "karar eşiğinin"."""
    source = analysis.get("threshold_source") or "normal_reference_max"
    return "normal referans aralığının" if source == "normal_reference_max" else "karar eşiğinin"


def plan_after_vision(flags: list[str], ratio: float | None) -> Plan:
    """Görsel bulgudan sonra: isteğe bağlı uzmanlar. Sırası: yeniden analiz, ikinci görüş."""
    plan = Plan(route="standart")
    fixable = [f for f in flags if f in FIXABLE_FLAGS]
    if fixable:
        plan.route = "kalite"
        plan.optional_steps += REANALYSIS_STEPS
        plan.proposed.append("request_reanalysis_illum_norm")
        plan.reasons.append(f"Kalite bayrağı ({', '.join(fixable)}): ışık normalizasyonuyla "
                            "yeniden analiz istendi.")
    elif "blur_warning" in flags:
        plan.route = "kalite"
        plan.reasons.append("Bulanıklık için izinli düzeltme yok; sonuç 'belirsiz' notu taşır.")
        plan.not_called.append({"role_id": "feature_extractor",
                                "reason": "Bulanıklık düzeltilemez; yeniden analiz yapılmadı."})
    if is_ambiguous(ratio):
        plan.route = "belirsiz" if plan.route == "standart" else plan.route + "+belirsiz"
        plan.optional_steps += SECOND_OPINION_STEPS
        plan.proposed.append("second_opinion_classic")
        plan.reasons.append(f"Skor/karar sınırı oranı {ratio:.2f}, sınıra yakın "
                            f"({AMBIGUOUS_BAND[0]}–{AMBIGUOUS_BAND[1]}): Hata Analisti "
                            "klasik modelle ikinci görüş alacak.")
    elif not plan.optional_steps:
        plan.not_called.append({"role_id": "failure_analyst",
                                "reason": f"Oran {ratio:.2f}, sınırdan belirgin biçimde uzak; "
                                          "ikinci görüş gerekmiyor." if ratio is not None
                                          else "Skor yok."})
    if not plan.optional_steps:
        plan.reasons.append("Temiz ve açık vaka: ek uzman çağrılmadı.")
    plan.called = sorted({r for _, r in plan.optional_steps})
    plan.not_called += LATER_ROLES
    return plan


TRIAGE_RULE = ("DEC-022 R1d: 0,85–1,15 bandı, model çelişkisi, kalite uyarısı, yakın tekrar "
               "veya Görüntü Bekçisi bayrağı → insan")
GUARD_REASONS = {"ood": "Görüntü Bekçisi: görüntü bu ürünün normal çekimlerine benzemiyor "
                        "(ışık, kontrast, ürün ya da çekim düzeni farklı olabilir).",
                 "memorized": "Görüntü Bekçisi: görüntü bir eğitim görüntüsüne fazla yakın "
                              "(sızıntı şüphesi).",
                 "error": "Görüntü Bekçisi bu görüntüyü denetleyemedi; güvenli tarafta "
                          "kalmak için insan görmeli."}
QUALITY_ROUTE_FLAGS = {"underexposed": "çok karanlık", "overexposed": "çok parlak",
                       "low_contrast": "düşük kontrast"}


def triage(analysis: dict[str, Any], classic: dict[str, Any] | None, verdict: dict[str, Any],
           flags: list[str], enabled: bool = True, duplicate: bool = False,
           guard: dict[str, Any] | None = None) -> dict[str, Any]:
    """Vaka insana mı gider, otomatik karar mı alır (DEC-018 R1, DEC-019 R1b, DEC-022 R1d)?

    İnsana gider: oran sınıra yakın (0,85–1,15), etkin model ile klasik model çelişiyor,
    Denetçinin hükmü "yetersiz kanıt", görüntü bulanık, pozlama/kontrast uyarısı var ya da
    görüntü bir eğitim görüntüsünün yakın kopyası ya da Görüntü Bekçisi bayrak koydu.
    Diğerleri otomatik karar alır.
    """
    limit = boundary(analysis)
    ratio = analysis["score"] / max(limit, 1e-9)
    above = analysis["score"] > limit
    reasons = []
    if not enabled:
        reasons.append("Otomatik yönlendirme kapalı: her vaka insana gider.")
    if is_ambiguous(ratio):
        reasons.append(f"Oran {ratio:.2f}, sınıra yakın ({AMBIGUOUS_BAND[0]}–{AMBIGUOUS_BAND[1]}).")
    classic_above = None if classic is None else bool(classic["above_reference"])
    if classic_above is not None and classic_above != above:
        reasons.append("Modeller çelişiyor: etkin model "
                       + ("kusurlu" if above else "sağlam") + ", klasik model "
                       + ("kusurlu" if classic_above else "sağlam") + " diyor.")
    if verdict.get("status") == "insufficient_evidence":
        reasons.append("Denetçi: yetersiz kanıt (analizler birbirini tutmuyor).")
    if "blur_warning" in flags:
        reasons.append("Görüntü bulanık.")
    quality = [label for flag, label in QUALITY_ROUTE_FLAGS.items() if flag in flags]
    if quality:  # R1b: ışık normalizasyonu skoru kurtarsa da insan görmeli
        reasons.append("Kalite uyarısı: " + ", ".join(quality) + ".")
    if duplicate:  # R1b: eğitim verisinin sızmış kopyası olabilir
        reasons.append("Görüntü bir eğitim görüntüsünün yakın kopyası (sızıntı şüphesi).")
    for flag in (guard or {}).get("flags", []):  # R1d: Görüntü Bekçisi (DEC-021 §A, DEC-022)
        if flag in GUARD_REASONS:
            reasons.append(GUARD_REASONS[flag])
    route = "human" if reasons else "auto"
    return {"route": route, "rule": TRIAGE_RULE, "ratio": round(ratio, 4),
            "decision": "defect" if above else "normal", "classic_above": classic_above,
            "reasons": reasons or [f"Oran {ratio:.2f}, sınırdan uzak ve modeller aynı tarafta."],
            "proposed_action": "call_role"}


def within_budget(plan: Plan, reanalyses_done: int = 0) -> tuple[bool, str]:
    activations = len(plan.optional_steps)
    reanalyses = reanalyses_done + (1 if any(s == "reanalysis" for s, _ in plan.optional_steps)
                                    else 0)
    if activations > MAX_OPTIONAL_ACTIVATIONS:
        return False, f"{activations} ek aktivasyon > sınır {MAX_OPTIONAL_ACTIVATIONS}"
    if reanalyses > MAX_REANALYSES:
        return False, f"{reanalyses} yeniden analiz > sınır {MAX_REANALYSES}"
    return True, (f"{activations}/{MAX_OPTIONAL_ACTIVATIONS} ek aktivasyon, "
                  f"{reanalyses}/{MAX_REANALYSES} yeniden analiz")


def verdict(primary: dict[str, Any], reanalysis: dict[str, Any] | None,
            classic: dict[str, Any] | None, flags: list[str]) -> dict[str, Any]:
    """Denetçinin sonucu: açık mı, yoksa yetersiz kanıt mı?"""
    above = primary["score"] > boundary(primary)
    name = primary.get("model_name", "MobileNetV3")
    sides = {name: above}
    if reanalysis is not None:
        sides[f"{name} (ışık normalizasyonlu)"] = reanalysis["score"] > boundary(reanalysis)
    if classic is not None:
        sides["klasik model"] = bool(classic["above_reference"])
    uncertainties = []
    if len(set(sides.values())) > 1:
        uncertainties.append("Analizler karar sınırına göre farklı tarafta: "
                             + ", ".join(f"{k} {'üstünde' if v else 'içinde'}"
                                         for k, v in sides.items()))
    if "blur_warning" in flags:
        uncertainties.append("Görüntü bulanık; izinli düzeltme yok.")
    conflict = len(set(sides.values())) > 1
    return {"status": "insufficient_evidence" if conflict else "clear",
            "reference_position": "above" if above else "within",
            "sides": sides, "uncertainties": uncertainties,
            "request": ("Ek fotoğraf veya uzman incelemesi gerekli." if conflict else None)}
