import pytest

from adapt_vision.domain.policy import Tolerances
from adapt_vision.policies.objective import Outcome, accepts, outcome, target_conditions


def _m(status="ok", **aurocs):
    return {"status": status, "results": {
        n: {"image_auroc": v, "aupro": 0.9 if n == "clean" else None} for n, v in aurocs.items()}}


def test_target_conditions_use_dev_severities_only():
    """DEC-004 §2: Q(tür) = s1 ve s2 ortalaması; görülmemiş şiddet (3) dahil değil."""
    assert target_conditions("clean") == ("clean",)
    assert target_conditions("blur") == ("blur_s1", "blur_s2")


def test_outcome_means_target_severities_and_marks_invalid():
    o = outcome(_m(clean=0.95, lighting_s1=0.9, lighting_s2=0.8), "lighting")
    assert o.q == pytest.approx(0.85) and o.clean_auroc == 0.95 and o.aupro == 0.9 and o.valid
    assert not outcome(_m(clean=0.95, lighting_s1=None, lighting_s2=0.8), "lighting").valid
    assert not outcome(_m("failed", clean=0.95), "clean").valid


INIT = Outcome(q=0.80, clean_auroc=0.977, aupro=0.89)


@pytest.mark.parametrize(("cand", "incumbent", "ok"), [
    (Outcome(0.805, 0.977, 0.89), 0.80, True),     # tam 0,005 kazanım
    (Outcome(0.9823, 0.977, 0.89), 0.9773, True),  # kayan nokta payı (0,00499…)
    (Outcome(0.804, 0.977, 0.89), 0.80, False),    # kazanım < 0,005
    (Outcome(0.90, 0.966, 0.89), 0.80, False),     # temiz gerileme > 0,01
    (Outcome(0.90, 0.967, 0.87), 0.80, True),      # iki koruma sınırda
    (Outcome(0.90, 0.977, 0.869), 0.80, False),    # AUPRO düşüşü > 0,02
    (Outcome(0.90, 0.977, None), 0.80, False),     # E0'da AUPRO var, adayda yok
    (Outcome(None, 0.977, 0.89), 0.80, False),     # geçersiz
])
def test_acceptance_gate_dec004(cand, incumbent, ok):
    """DEC-004 §3: kazanım incumbent'a, korumalar E0'a göre ölçülür."""
    assert accepts(cand, incumbent_q=incumbent, initial=INIT, tol=Tolerances()) is ok


def test_gate_skips_aupro_when_e0_has_none():
    init = Outcome(0.8, 0.977, None)
    assert accepts(Outcome(0.9, 0.977, None), incumbent_q=0.8, initial=init, tol=Tolerances())
