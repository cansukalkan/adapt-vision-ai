from datetime import UTC, datetime

from adapt_vision.config import Settings
from adapt_vision.data.publish import publish_dataset_version
from adapt_vision.storage.manifest import read_manifest, verify_manifest_files
from adapt_vision.storage.metadata import MetadataStore

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_publish_writes_manifest_and_record(tmp_path):
    settings = Settings(data_root=tmp_path / "data")
    root = settings.raw_dir
    (root / "x").mkdir(parents=True)
    (root / "x" / "1.png").write_bytes(b"1")
    kwargs = dict(version_id="ds_r1", root=root, relative_paths=["x/1.png"],
                  license_summary=("L",), now=NOW, parent_version="ds_raw",
                  metadata={"root": "raw"})
    with MetadataStore(settings.metadata_db) as store:
        dv = publish_dataset_version(settings, store, **kwargs)
        assert store.get_dataset_version("ds_r1") == dv
        again = publish_dataset_version(settings, store, **kwargs)
    assert again == dv and dv.manifest_uri == "manifests/ds_r1.json"
    manifest_path = settings.data_root / dv.manifest_uri
    manifest = read_manifest(manifest_path, expected_sha256=dv.manifest_sha256)
    assert verify_manifest_files(manifest, root) == [] and manifest.metadata["root"] == "raw"
