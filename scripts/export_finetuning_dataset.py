from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from parenting_ai.config import AppConfig
from parenting_ai.data.ingestion import DocumentCatalogService


if __name__ == "__main__":
    config = AppConfig.from_env()
    source_path = Path(sys.argv[1]) if len(sys.argv) > 1 else config.document_path
    if not source_path.is_absolute():
        source_path = ROOT / source_path
    catalog = DocumentCatalogService(source_path)
    output = Path("data") / "finetuning_dataset.jsonl"
    count = catalog.export_finetuning_dataset(output)
    manifest = Path("data") / "document_manifest.csv"
    catalog.export_document_manifest(manifest)
    print(f"Source: {source_path}")
    print(f"Exported {count} JSONL rows to {output}")
    print(f"Exported manifest to {manifest}")