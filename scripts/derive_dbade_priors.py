"""D-BADE öncüllerini ortak yerel pilottan türetir (needs §11.3; DEC-005, DEC-006).

Kaynak: `docs/scrum/sprint-5/pilot_local.csv` (capsule, PatchCore-%1, seed 0, dev_search, CPU).
Her eylem için kazanım = eylemli ortalama dev AUROC − başlangıç ortalaması. Aile (D/M) başına
ortalama, örneklem standart sapması ve gözlem sayısı yazılır. Pilot ana koşulardan önce yapıldı.
`dbade_v1.json` (S3, T4) tarihsel kayıttır.
"""

import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "scrum" / "sprint-5" / "pilot_local.csv"
OUT = ROOT / "configs" / "policies" / "dbade_v2.json"

rows = [r for r in csv.DictReader(SOURCE.open(encoding="utf-8")) if r["family"] == "patchcore"]
base = next(float(r["mean_dev_auroc"]) for r in rows if r["action_id"] == "baseline")
gains: dict[str, list[float]] = {"D": [], "M": []}
for r in rows:
    family = r["action_id"][:1].upper()
    if family in gains and r["status"] == "ok":
        gains[family].append(float(r["mean_dev_auroc"]) - base)
params = {
    "version": "dbade_v2",
    "beta": 1.0,
    "epsilon": 0.05,
    "n0": 2.0,
    "explore": ["D", "M"],
    "priors": {f: {"mu": round(statistics.fmean(g), 6), "sigma": round(statistics.stdev(g), 6),
                   "n": len(g)} for f, g in gains.items()},
    "prior_source": "docs/scrum/sprint-5/pilot_local.csv (capsule, patchcore-%1, seed 0, "
                    "dev_search, CPU)",
}
if "--check" in sys.argv:
    sys.exit(0 if json.loads(OUT.read_text(encoding="utf-8")) == params else 1)
OUT.write_text(json.dumps(params, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
               newline="\n")
print(json.dumps(params["priors"]))
