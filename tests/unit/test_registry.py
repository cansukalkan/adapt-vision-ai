import pytest

from adapt_vision.domain.errors import AppError
from adapt_vision.experiments.evaluate import ModelConfig
from adapt_vision.vision import registry


class FakeBank:
    def __init__(self, key):
        self.meta = {"key": key}


class FakeAnalyzer:
    """Bankayı ``cache/banks`` altına içerik = yapılandırma olacak şekilde yazar."""

    def __init__(self, root, config, corrupt=None):
        self.config = config
        self.corrupt = corrupt or {}

        class Paths:
            cache_dir = root / "cache"
        self.paths = Paths()

    def bank_for(self, category):
        key = f"{self.config.input_size}{self.config.max_patches}"
        file = self.paths.cache_dir / "banks" / f"{category}_{key}.npz"
        if not file.is_file():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(self.corrupt.get(category, f"{category}:{key}"), encoding="utf-8")
        return FakeBank(key)


def _factory(root, corrupt=None):
    return lambda config: FakeAnalyzer(root, config, corrupt)


def test_register_promote_and_rollback_with_hash_verification(tmp_path):
    path = tmp_path / "registry.json"
    registry.register("v1", ModelConfig(), "temel", _factory(tmp_path), tmp_path, path,
                      ("capsule",))
    registry.register("v2", ModelConfig(input_size=320), "aday", _factory(tmp_path), tmp_path,
                      path, ("capsule",))
    assert registry.load(path)["active"] == "v1"
    assert registry.promote("v2", _factory(tmp_path), tmp_path, path)["to"] == "v2"
    assert registry.active_config(path).input_size == 320
    back = registry.rollback(_factory(tmp_path), tmp_path, path)
    assert (back["from"], back["to"], back["ok"]) == ("v2", "v1", True)
    actions = [h["action"] for h in registry.load(path)["history"]]
    assert actions == ["register", "promote", "register", "promote", "rollback"]


def test_rollback_is_refused_when_the_bank_does_not_match_its_hash(tmp_path):
    path = tmp_path / "registry.json"
    registry.register("v1", ModelConfig(), "temel", _factory(tmp_path), tmp_path, path,
                      ("capsule",))
    registry.register("v2", ModelConfig(max_patches=10000), "aday", _factory(tmp_path),
                      tmp_path, path, ("capsule",))
    registry.promote("v2", _factory(tmp_path), tmp_path, path)
    (tmp_path / "cache/banks/capsule_2245000.npz").write_text("bozuk", encoding="utf-8")
    with pytest.raises(AppError, match="özeti uyuşmuyor"):
        registry.rollback(_factory(tmp_path), tmp_path, path)
    assert registry.load(path)["active"] == "v2"  # geçiş yapılmadı


def test_missing_bank_is_rebuilt_and_must_reproduce_the_same_hash(tmp_path):
    path = tmp_path / "registry.json"
    registry.register("v1", ModelConfig(), "temel", _factory(tmp_path), tmp_path, path,
                      ("capsule",))
    (tmp_path / "cache/banks/capsule_2245000.npz").unlink()
    result = registry.verify("v1", _factory(tmp_path), tmp_path, path)
    assert result["ok"] and result["rebuilt"] == ["capsule"]
    (tmp_path / "cache/banks/capsule_2245000.npz").unlink()
    bad = registry.verify("v1", _factory(tmp_path, {"capsule": "farklı"}), tmp_path, path)
    assert not bad["ok"] and bad["mismatched"] == ["capsule"]


def test_without_a_registry_the_frozen_sprint_2_model_is_used(tmp_path):
    assert registry.active_config(tmp_path / "yok.json") == ModelConfig()
