import numpy as np
import pytest

torch = pytest.importorskip("torch")

from adapt_vision.vision.common import (  # noqa: E402
    IMAGENET_MEAN,
    padded_batches,
    resolve_device,
    seed_everything,
)


def test_padded_batches_resize_pad_and_optionally_normalize():
    imgs = [np.full((20, 40, 3), 255, np.uint8)] * 3
    raw = list(padded_batches(imgs, image_size=32, batch_size=2, device=torch.device("cpu"),
                              normalize=False))
    assert [x.shape[0] for x, _ in raw] == [2, 1] and raw[0][0].shape[1:] == (3, 32, 32)
    assert raw[0][1][0].pad_top == 8 and float(raw[0][0][0, 0, 16, 16]) == 1.0
    assert float(raw[0][0][0, 0, 0, 0]) == 0.0  # pad bölgesi
    norm = next(padded_batches(imgs, image_size=32, batch_size=2, device=torch.device("cpu"),
                               normalize=True))[0]
    assert float(norm[0, 0, 16, 16]) == pytest.approx((1.0 - IMAGENET_MEAN[0]) / 0.229)


def test_seed_everything_fixes_numpy_global_and_torch():
    seed_everything(3)
    a = (np.random.rand(), float(torch.rand(1)))  # noqa: NPY002
    seed_everything(3)
    assert a == (np.random.rand(), float(torch.rand(1)))  # noqa: NPY002
    assert resolve_device("cpu").type == "cpu"
