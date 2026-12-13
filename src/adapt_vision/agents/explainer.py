"""Açıklama ajanı (DEC-019 §3): kararı VERMEZ, yalnız kararı insana Türkçe anlatır.

Varsayılan arka uç **şablondur** (LLM yok): skor, eşik, oran, ısı haritasının en sıcak
bölgesi, kalite uyarıları ve yönlendirme nedenleri cümleye çevrilir. Aynı girdi her zaman
aynı metni verir.

İsteğe bağlı **LLM arka ucu** varsayılan olarak kapalıdır (``ADAPT_EXPLAIN_LLM=1`` ve
kullanıcının kendi Anthropic kimlik bilgisi gerekir; ``anthropic`` paketi ayrıca kurulur).
LLM'e yalnız sayılar ve etiketler gider (görüntü, dosya yolu, kişisel bilgi gitmez). LLM'in
metni hiçbir karara, duruma ya da yönlendirmeye girdi olmaz; hata olursa şablona düşülür.
Böylece DEC-005/DEC-011'in "LLM karar döngüsünde yok" kuralı korunur.
"""

from __future__ import annotations

from typing import Any

EXPLAINER_VERSION = "explainer_v1"
LLM_MODEL = "claude-opus-5-5"
CATEGORY_TR = {"bottle": "şişe", "cable": "kablo", "capsule": "kapsül", "carpet": "halı",
               "grid": "ızgara", "hazelnut": "fındık", "leather": "deri",
               "metal_nut": "metal somun",
               "pill": "hap", "screw": "vida", "tile": "fayans", "toothbrush": "diş fırçası",
               "transistor": "transistör", "wood": "ahşap", "zipper": "fermuar"}
FLAG_TR = {"blur_warning": "bulanık", "underexposed": "çok karanlık", "overexposed": "çok parlak",
           "low_contrast": "düşük kontrast"}
DEFAULT_GRID = 32  # pc256: 256 / 8


def _region(position: list[int] | None, shape: list[int] | None) -> str | None:
    """Isı haritasının en sıcak hücresi → "sol üst", "orta" … (3×3 bölge)."""
    if not position or len(position) != 2:
        return None
    rows, cols = (shape or [DEFAULT_GRID, DEFAULT_GRID])[:2]
    r = min(2, int(3 * position[0] / max(rows, 1)))
    c = min(2, int(3 * position[1] / max(cols, 1)))
    vertical = ("üst", "orta", "alt")[r]
    horizontal = ("sol", "orta", "sağ")[c]
    if vertical == "orta" and horizontal == "orta":
        return "ortası"
    if vertical == "orta":
        return f"{horizontal} kenarının ortası"
    if horizontal == "orta":
        return f"{vertical} ortası"
    return f"{horizontal} {vertical} köşesi"


def facts_for(category: str | None, score: float, threshold: float,
              details: dict[str, Any] | None = None, quality_flags: list[str] | None = None,
              triage: dict[str, Any] | None = None, verdict: str | None = None) -> dict[str, Any]:
    """Açıklamanın tek girdisi: yalnız sayılar ve etiketler (görüntü yok, yol yok)."""
    details = details or {}
    ratio = score / threshold if threshold else None
    return {
        "category": category, "category_tr": CATEGORY_TR.get(category or "", category),
        "score": round(float(score), 4), "threshold": round(float(threshold), 4),
        "ratio": round(ratio, 3) if ratio is not None else None,
        "decision": "defect" if threshold and score > threshold else "normal",
        "hot_region": _region(details.get("grid_max_position"), details.get("grid_shape")),
        "quality_flags": [f for f in (quality_flags or []) if f in FLAG_TR],
        "route": (triage or {}).get("route"),
        "route_reasons": list((triage or {}).get("reasons") or []),
        "verdict": verdict,
    }


def _num(x: float, digits: int = 2) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def template_text(f: dict[str, Any]) -> str:
    product = f["category_tr"] or "ürün"
    parts = []
    if f["ratio"] is None:
        return "Bu vaka için karar eşiği yok; açıklama üretilemedi."
    word = "kusurlu" if f["decision"] == "defect" else "sağlam"
    parts.append(f"Model bu {product} görüntüsünü **{word}** buldu: anomali skoru "
                 f"{_num(f['score'], 3)}, karar eşiği {_num(f['threshold'], 3)} "
                 f"(oran {_num(f['ratio'])}).")
    if f["decision"] == "defect":
        strength = ("eşiğin çok üstünde" if f["ratio"] >= 1.5 else "eşiğin belirgin üstünde"
                    if f["ratio"] > 1.15 else "eşiğe çok yakın")
        parts.append(f"Skor {strength}.")
        if f["hot_region"]:
            parts.append(f"Isı haritasında normalden en çok sapan bölge görüntünün "
                         f"{f['hot_region']}; kusur büyük olasılıkla orada.")
    else:
        strength = ("eşiğin çok altında" if f["ratio"] <= 0.6 else "eşiğin belirgin altında"
                    if f["ratio"] < 0.85 else "eşiğe çok yakın")
        parts.append(f"Skor {strength}; normal örneklere benziyor.")
        if f["hot_region"] and f["ratio"] >= 0.85:
            parts.append(f"Yine de en çok sapan bölge görüntünün {f['hot_region']}; "
                         "oraya bakmakta yarar var.")
    if f["quality_flags"]:
        parts.append("Görüntü kalitesi uyarısı: " + ", ".join(FLAG_TR[x] for x in
                                                              f["quality_flags"])
                     + "; skor bundan etkilenmiş olabilir.")
    if f["verdict"] == "insufficient_evidence":
        parts.append("Denetçi kanıtı yetersiz buldu: analizler birbirini tutmuyor.")
    if f["route"] == "human":
        parts.append("Bu yüzden karar sana bırakıldı: " + " ".join(f["route_reasons"]))
    elif f["route"] == "auto":
        parts.append("Vaka net olduğu için otomatik karar aldı; istersen açıp düzeltebilirsin.")
    parts.append("(Bu açıklama kararı değiştirmez; karar modelin skoru ve eşiğidir.)")
    return " ".join(parts)


SYSTEM_PROMPT = (
    "Bir endüstriyel görsel muayene sisteminin kararını, fabrika çalışanına Türkçe ve sade bir "
    "dille açıklıyorsun. Karar zaten verildi; kararı değiştiremez, yeni karar öneremezsin. "
    "Yalnız verilen sayılara ve etiketlere dayan; görüntüyü görmüyorsun, görmüş gibi yazma. "
    "En fazla 4 kısa cümle yaz. Ondalık ayırıcı olarak virgül kullan.")


def llm_text(f: dict[str, Any], client: Any = None) -> str:
    """İsteğe bağlı LLM açıklaması. Yalnız ``f`` içindeki sayılar ve etiketler gönderilir."""
    import json

    if client is None:
        import anthropic  # isteğe bağlı paket; kurulu değilse ImportError

        client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=LLM_MODEL, max_tokens=2048,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        output_config={"effort": "low"},
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": "Vaka bilgisi (JSON):\n"
                   + json.dumps(f, ensure_ascii=False, sort_keys=True)}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("LLM yanıt vermeyi reddetti.")
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    if not text:
        raise RuntimeError("LLM boş yanıt döndü.")
    return text


def explain(f: dict[str, Any], use_llm: bool = False, client: Any = None) -> dict[str, Any]:
    """Açıklama. LLM kapalıysa ya da hata verirse şablon döner (``source`` hangisi)."""
    base = {"version": EXPLAINER_VERSION, "decision_input": False, "facts": f}
    if use_llm:
        try:
            return {**base, "text": llm_text(f, client), "source": "llm", "model": LLM_MODEL}
        except Exception as exc:  # noqa: BLE001 — açıklama hiçbir zaman zinciri bozmaz
            return {**base, "text": template_text(f), "source": "template",
                    "note": f"LLM açıklaması alınamadı ({type(exc).__name__}); şablon kullanıldı."}
    return {**base, "text": template_text(f), "source": "template"}
