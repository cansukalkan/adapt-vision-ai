import subprocess
import sys

from tests.fixtures.experiments import ROOT


def test_protocol_freeze_manifest_is_current():
    """DEC-005: donmuş dosya, prompt veya deney kodu değişirse manifest bayatlar (needs §11.4)."""
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "freeze_protocol.py"),
                           "--check"], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
