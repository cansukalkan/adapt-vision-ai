"""DEC-006 yerel pilotu: katalog v2 maliyetleri (CPU) ve D-BADE öncülleri için tek koşu.

capsule, seed 0, PatchCore; başlangıç + her pahalı eylem bir kez. Sonuçlar
`docs/scrum/sprint-5/pilot_local.csv`'ye yazılır. Katalog, ölçülen en kötü maliyet × 1,5 ile
`configs/action_catalog_v2.json` olarak dondurulur. Koşular ana önbelleğe de kopyalanır;
aynı yapılandırma ana deneylerde yeniden hesaplanmaz.
"""

import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

from adapt_vision.data.bundle import open_bundle
from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.execution.catalog import build_catalog, catalog_sha256, pilot_plan_keys
from adapt_vision.execution.evaluator import cache_path
from adapt_vision.execution.pilot import freeze_from_pilot, run_pilot

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(sys.argv[1] if len(sys.argv) > 1 else "C:/adapt-data/work")
contents = open_bundle(WORK / "bundle")
catalog = build_catalog()
table = run_pilot(contents, category="capsule", catalog=catalog, families=["patchcore"],
                  seed=0, out_dir=WORK / "pilot_v2", conditions=dev_conditions())
table.to_csv(ROOT / "docs" / "scrum" / "sprint-5" / "pilot_local.csv", index=False)
frozen = freeze_from_pilot(catalog, table, now=datetime.now(UTC), pilot_ref="pilot_local.csv",
                           families=["patchcore"])
(ROOT / "configs" / "action_catalog_v2.json").write_text(
    frozen.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n")
for action_id, key in pilot_plan_keys(catalog, "patchcore"):
    src = WORK / "pilot_v2" / "patchcore" / action_id
    dst = cache_path(WORK / "cache_v2", "capsule", 0, key)
    if (src / "metrics.json").exists() and not dst.exists():
        shutil.copytree(src, dst)
print("katalog v2:", catalog_sha256(frozen))
print(table[["action_id", "wall_seconds", "clean_auroc", "mean_dev_auroc"]].to_string())
