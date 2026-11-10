import pytest

from adapt_vision.config import ConfigError, Settings, is_cloud_synced


def test_from_env_requires_data_root():
    with pytest.raises(ConfigError, match="ADAPT_DATA_ROOT"):
        Settings.from_env({})


def test_from_env_builds_layout_paths(tmp_path):
    s = Settings.from_env({"ADAPT_DATA_ROOT": str(tmp_path / "d")})
    assert s.raw_dir == tmp_path / "d" / "raw"
    assert s.quarantine_dir == tmp_path / "d" / "quarantine"
    assert s.metadata_db == tmp_path / "d" / "metadata.sqlite"
    assert s.final_root is None


def test_rejects_cloud_synced_data_root(tmp_path):
    with pytest.raises(ConfigError, match="senkronize"):
        Settings.from_env({"ADAPT_DATA_ROOT": str(tmp_path / "OneDrive" / "d")})


def test_synced_override_is_explicit(tmp_path):
    s = Settings.from_env(
        {"ADAPT_DATA_ROOT": str(tmp_path / "OneDrive" / "d"), "ADAPT_ALLOW_SYNCED": "1"}
    )
    assert is_cloud_synced(s.data_root)


def test_final_root_cannot_nest_with_data_root(tmp_path):
    with pytest.raises(ConfigError, match="iç içe"):
        Settings.from_env(
            {"ADAPT_DATA_ROOT": str(tmp_path / "d"), "ADAPT_FINAL_ROOT": str(tmp_path / "d" / "f")}
        )
