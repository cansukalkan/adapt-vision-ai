import pytest

from adapt_vision.config import Settings
from tests.fixtures.synthetic import make_mvtec_tree


@pytest.fixture
def mvtec_root(tmp_path):
    return make_mvtec_tree(tmp_path / "mvtec")


@pytest.fixture
def mvtec_settings(tmp_path):
    settings = Settings(data_root=tmp_path / "data", final_root=tmp_path / "final")
    make_mvtec_tree(settings.raw_dir / "mvtec_ad")
    return settings
