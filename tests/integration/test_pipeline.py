from datetime import UTC, datetime

import pytest

from adapt_vision.data.bundle import build_research_bundle, extract_bundle, open_bundle
from adapt_vision.data.pipeline import PrepareConfig, prepare_mvtec
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import ArtifactMismatch

AT = datetime(2026, 11, 10, 12, 38, tzinfo=UTC)


def _config(**kw):
    base = dict(categories=("bottle", "metal_nut"), archive_sha256="c" * 64, acquired_at=AT,
                seed=42, max_distance=4, split_id="split_t1")
    base.update(kw)
    return PrepareConfig(**base)


def test_prepare_end_to_end_and_idempotent(mvtec_settings):
    s1 = prepare_mvtec(mvtec_settings, _config(), trace_id="t1", now=AT)
    s2 = prepare_mvtec(mvtec_settings, _config(), trace_id="t2", now=AT)
    assert s1.locked == s2.locked and s1.research_version == s2.research_version
    assert s1.n_images == 12 and s1.n_quarantined == 0
    assert s1.split_counts["train"] == 5
    assert (s1.report_dir / "summary.md").is_file()
    assert s1.research_version.parent_version == s1.raw_version.id


def test_bundle_excludes_final_test_and_verifies(mvtec_settings, tmp_path):
    summary = prepare_mvtec(mvtec_settings, _config(), trace_id="t", now=AT)
    zip_path = build_research_bundle(mvtec_settings, "split_t1")
    contents = extract_bundle(zip_path, tmp_path / "colab")
    research_ids = {a.asset_id for a in contents.view.split.assignments}
    assert set(contents.index.asset_id) == research_ids
    assert contents.view.split.assets_in(Split.FINAL_TEST) == ()
    with pytest.raises(KeyError):
        summary.locked.view.split.split_of("never")
    victim = contents.root / contents.manifest.entries[0].path
    victim.write_bytes(b"tampered")
    with pytest.raises(ArtifactMismatch):
        open_bundle(tmp_path / "colab")


def test_derived_research_files_never_contain_final_ids(mvtec_settings):
    """needs §5.3/§19.2: veri kökündeki türev dosyalar ve paket final kimliği içermez.

    Kapsam dışı: değiştirilemeyen ham alan (`raw/`) ve sistem kaydı `metadata.sqlite`
    (veri sorumlusu düzeyi; araştırma araçları bu kayda doğrudan erişmez).
    """
    from adapt_vision.data.split_lock import load_full_split

    prepare_mvtec(mvtec_settings, _config(), trace_id="t", now=AT)
    zip_path = build_research_bundle(mvtec_settings, "split_t1")
    final_ids = load_full_split(mvtec_settings, "split_t1").assets_in(Split.FINAL_TEST)
    assert final_ids, "fixture en az bir final örneği üretmeli"
    root = mvtec_settings.data_root
    scanned = [p for p in root.rglob("*")
               if p.is_file() and p.relative_to(root).parts[0] != "raw"
               and p.name != "metadata.sqlite"]
    assert zip_path in scanned and len(scanned) > 8
    for path in scanned:
        data = path.read_bytes()
        leaked = [fid for fid in final_ids if fid.encode() in data]
        assert not leaked, f"{path.relative_to(root)} final kimliği içeriyor: {leaked}"
    full_reports = mvtec_settings.final_root / "reports" / "split_t1"
    assert (full_reports / "dedup_groups.parquet").is_file()
