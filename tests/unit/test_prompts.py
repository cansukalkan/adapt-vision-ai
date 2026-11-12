import json

import pytest
from pydantic import ValidationError

from adapt_vision.agents.prompts import PromptRegistry, PromptTemplate

PID = "data_reliability.summary"


def _write(root, version, *, user="Kalite: $quality", prompt_id=PID, file_version=None):
    path = root / prompt_id / f"{file_version or version}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"prompt_id": prompt_id, "version": version,
                                "role": "data_reliability", "system": "Sen bir veri ajanısın.",
                                "user": user}), encoding="utf-8")


def test_registry_picks_latest_or_pinned_version_and_hashes(tmp_path):
    """ADR-011 §3 / needs §12.4: sürümlü promptlar; dondurmada sürüm ve hash kaydı."""
    _write(tmp_path, "v1")
    _write(tmp_path, "v2", user="Kalite ($target): $quality")
    _write(tmp_path, "v10", user="Hedef $target; kalite $quality")
    reg = PromptRegistry(tmp_path)
    assert reg.versions(PID) == ["v1", "v2", "v10"] and reg.get(PID).version == "v10"
    assert PromptRegistry(tmp_path, pins={PID: "v1"}).get(PID).version == "v1"
    manifest = reg.manifest()
    assert set(manifest) == {f"{PID}@v1", f"{PID}@v2", f"{PID}@v10"}
    assert len(set(manifest.values())) == 3 and all(len(h) == 64 for h in manifest.values())
    with pytest.raises(KeyError):
        reg.get("yok.prompt")


def test_render_requires_exact_variables_and_keeps_json_braces(tmp_path):
    _write(tmp_path, "v1")
    p = PromptRegistry(tmp_path).get(PID)
    assert p.variables == {"quality"}
    assert p.render({"quality": '{"status": "drift"}'}) == 'Kalite: {"status": "drift"}'
    with pytest.raises(ValueError):
        p.render({})
    with pytest.raises(ValueError):
        p.render({"quality": "x", "extra": "y"})


def test_system_text_is_a_static_cache_prefix_and_file_names_must_match(tmp_path):
    """ADR-011 §5: sistem metni değişken içermez (önbellek öneki)."""
    with pytest.raises(ValidationError):
        PromptTemplate(prompt_id=PID, version="v1", role="judge", system="Merhaba $ad",
                       user="x")
    _write(tmp_path, "v2", file_version="v1")
    with pytest.raises(ValueError):
        PromptRegistry(tmp_path)
