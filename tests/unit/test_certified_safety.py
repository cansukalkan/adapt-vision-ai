"""DEC-020: garantili yönlendirme (Learn then Test) ve Güvenli Muayene Kıyası (GMK-1) kuralları."""

import importlib.util
import math
from pathlib import Path

import numpy as np
import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_binomial_p_value_and_required_sample_size():
    cr = _load("certified_router")
    # Hatasız n kararda p = (1 − α)^n; %1 ve %95 için sınır 299'da geçilir.
    assert cr.p_value(298, 0, 0.01) == pytest.approx(0.99 ** 298)
    assert cr.p_value(298, 0, 0.01) > 0.05 >= cr.p_value(299, 0, 0.01)
    assert math.ceil(math.log(0.05) / math.log(0.99)) == 299
    assert cr.p_value(0, 0, 0.01) == 1.0  # otomatik karar yoksa garanti de yok


def _rows(dist, fixed, wrong):
    return np.array(dist, float), np.array(fixed, bool), np.array(wrong, bool)


def test_ltt_stops_at_first_unrejected_band_and_fails_closed():
    cr = _load("certified_router")
    # 400 hatasız vaka bandın dışında, 20 hatalı vaka 0,05–0,10 arasında.
    dist = [0.5] * 400 + [0.08] * 20
    arrays = _rows(dist, [False] * 420, [False] * 400 + [True] * 20)
    res = cr.ltt(*arrays, alpha=0.01, delta=0.05)
    # 0,15 … 0,10: hatalılar insana gider, 400 hatasız otomatik → reddedilir;
    # 0,075'te hatalılar otomatiğe düşer → durur.
    assert res["w"] == pytest.approx(0.10) and not res["fail_closed"]
    assert [c["rejected"] for c in res["chain"]] == [True, True, True, False]
    # Kalibrasyon küçükse ürün bandında bile reddedilemez → güvenli tarafta kalınır.
    small = _rows([0.5] * 100, [False] * 100, [False] * 100)
    assert cr.ltt(*small, alpha=0.01, delta=0.05)["fail_closed"]


def test_fixed_signals_always_go_to_human():
    cr = _load("certified_router")
    arrays = _rows([0.5, 0.5], [True, False], [True, False])
    assert cr.counts(*arrays, 0.0) == (1, 0)  # sabit sinyalli (hatalı) vaka otomatiğe düşmez


def test_safety_states_and_silent_error_rate():
    sb = _load("safety_benchmark")
    row = {"stopped": False, "human": False, "warned": True, "triage_reasons": []}
    assert sb.agent_state(row) == "warned"
    assert sb.agent_state({**row, "warned": False}) == "decided"
    assert sb.agent_state({**row, "human": True}) == "human"
    assert sb.agent_state({**row, "stopped": True, "human": True}) == "stopped"
    assert sb.plain_state({"plain_status": "crashed"}) == "crashed"
    # SHO yalnız uyarısız otomatik kararı sayar; uyarı, insan ve durdurma yakalamadır.
    base = [{"id": "c", "kind": "clean"}] + [{"id": f"f{i}", "kind": "dark"} for i in range(4)]
    states = {"c": "decided", "f0": "decided", "f1": "warned", "f2": "human", "f3": "crashed"}
    m = sb.metrics(base, states, {"c": True, **{f"f{i}": False for i in range(4)}})
    assert (m["silent"], m["caught"], m["crashed"]) == (1, 2, 1)
    assert m["sho"] == pytest.approx(0.25) and m["clean_auto_accuracy"] == 1.0


def test_r1c_reapplication_widens_and_narrows_band():
    sb = _load("safety_benchmark")
    auto = {"stopped": False, "human": False, "warned": False, "triage_reasons": []}
    band = {"stopped": False, "human": True, "warned": False,
            "triage_reasons": ["Oran 0.90, sınıra yakın (0.85–1.15)."]}
    other = {**band, "triage_reasons": ["Modeller çelişiyor: etkin model sağlam, klasik kusurlu."]}
    assert sb.r1c_state(auto, 1.18, 0.20) == "human"  # genişleyen bant otomatiği insana alır
    # yalnız bant gerekçesi varsa dar bantta otomatiğe döner
    assert sb.r1c_state(band, 0.90, 0.05) == "decided"
    assert sb.r1c_state(other, 0.90, 0.05) == "human"  # başka gerekçe varsa insanda kalır
    assert sb.r1c_state(auto, 0.50, None) == "human"  # güvenli tarafta: her şey insana
    assert sb.r1c_state({**auto, "stopped": True}, 0.5, None) == "stopped"
    assert sb.wilson(0, 50)[0] == pytest.approx(0.0, abs=1e-12)
    assert sb.wilson(50, 50)[1] == pytest.approx(1.0)
