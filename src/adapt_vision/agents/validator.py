"""Denetçi (Validation/Critic): sonucun şemasını ve iddia sınırlarını denetler (needs §2.1, §10).

Reddettikleri:
- sayı olmayan veya negatif skor;
- diskte bulunmayan ısı haritası;
- "olasılık", "arıza" veya doğrulanmamış kusur türü gibi desteklenmeyen iddialar.

Onayladığı sonuca, kullanıcıya gösterilecek sınırlılık notlarını ekler.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from adapt_vision.agents.tools import ToolResult

FORBIDDEN_CLAIM_KEYS = ("probability", "failure_probability", "defect_label", "root_cause")
STANDARD_NOTES = [
    "Anomali skoru bir arıza olasılığı değildir.",
    "Eşik kalibre edilmedi; skor yalnız normal referans aralığıyla karşılaştırılır.",
    "Kusur türü (çatlak, korozyon vb.) iddia edilmez; ölçülen görev genel anomali tespitidir.",
]


def validate_result(project_root: Path, analysis: dict[str, Any]) -> ToolResult:
    problems = []
    score = analysis.get("score")
    if not isinstance(score, int | float) or not math.isfinite(score) or score < 0:
        problems.append("skor geçerli bir sayı değil")
    for key in ("heatmap_uri", "overlay_uri"):
        uri = analysis.get(key)
        if not uri or not (project_root / uri).is_file():
            problems.append(f"{key} dosyası yok")
    claims = [k for k in FORBIDDEN_CLAIM_KEYS if k in analysis]
    if claims:
        problems.append("desteklenmeyen iddia: " + ", ".join(claims))
    if problems:
        return ToolResult(False, "Sonuç reddedildi: " + "; ".join(problems) + ".",
                          {"problems": problems}, "INVALID_SCHEMA")
    reference = analysis.get("normal_reference_max")
    position = None
    if isinstance(reference, int | float) and reference > 0:
        position = "above" if score > reference else "within"
    return ToolResult(
        True, "Sonuç şemaya uygun; desteksiz iddia yok. Sınırlılık notları eklendi.",
        {"notes": STANDARD_NOTES, "reference_position": position},
    )
