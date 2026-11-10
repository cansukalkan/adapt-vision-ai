import json
from pathlib import Path

import pytest

from adapt_vision.contracts import EXPORTED_MODELS, export_json_schemas

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schemas"


@pytest.mark.parametrize("name", sorted(EXPORTED_MODELS))
def test_committed_schema_matches_model(name):
    path = SCHEMA_DIR / f"{name}.schema.json"
    assert path.is_file(), f"{path} eksik: uv run python scripts/export_schemas.py"
    committed = json.loads(path.read_text(encoding="utf-8"))
    assert committed == EXPORTED_MODELS[name].model_json_schema(), (
        f"{name} sözleşmesi değişti; şemaları yeniden üretin"
    )


def test_every_schema_forbids_additional_properties():
    for name, model in EXPORTED_MODELS.items():
        assert model.model_json_schema().get("additionalProperties") is False, name


def test_export_writes_one_file_per_model(tmp_path):
    written = export_json_schemas(tmp_path)
    assert sorted(p.name for p in written) == sorted(f"{n}.schema.json" for n in EXPORTED_MODELS)
