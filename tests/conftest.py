import pytest

from tests.fixtures.synthetic import make_mvtec_tree


@pytest.fixture
def mvtec_root(tmp_path):
    return make_mvtec_tree(tmp_path / "mvtec")
