import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torchvision")

from adapt_vision.vision.embedding import ImageEmbedder  # noqa: E402
from tests.fixtures.synthetic import smooth_rgb  # noqa: E402


def test_embedder_returns_fixed_size_deterministic_vectors():
    """needs §6.2: drift için sabit (eğitilmeyen) encoder embedding'i."""
    torch.manual_seed(0)
    emb = ImageEmbedder(pre_trained=False, image_size=32, batch_size=2, device="cpu")
    imgs = [smooth_rgb(0, (40, 30)), smooth_rgb(1, (20, 20)), smooth_rgb(2, (32, 32))]
    a = emb.embed(imgs)
    assert a.shape == (3, 512) and np.isfinite(a).all() and emb.id == "resnet18_random"
    assert np.array_equal(a, emb.embed(imgs))
    with pytest.raises(ValueError):
        emb.embed([])
