"""schemas/ dizinindeki JSON Schema dosyalarını yeniden üretir."""

from pathlib import Path

from adapt_vision.contracts import export_json_schemas

if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "schemas"
    for path in export_json_schemas(out):
        print(path.relative_to(out.parent))
