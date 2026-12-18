
import json
from pathlib import Path

from gdrive_uploader import (
    get_dataset_info,
    _dataset_title,
    _iter_dataset_files,
)

registry = Path("data_storage/dataset_registry.json")

if not registry.exists():
    print("ERROR: Dataset registry not found!")
    raise SystemExit(1)

data = json.loads(registry.read_text(encoding="utf-8"))
datasets = data.get("datasets", {})

if isinstance(datasets, dict):
    dataset_ids = list(datasets.keys())
else:
    dataset_ids = [
        str(item.get("dataset_id"))
        for item in datasets
        if isinstance(item, dict)
    ]

print(f"\nRegistered datasets: {len(dataset_ids)}")

for dataset_id in dataset_ids:
    info = get_dataset_info(dataset_id)
    domain = str(info.get("domain") or "unknown")
    title = _dataset_title(info)

    files = list(
        _iter_dataset_files(dataset_id, domain, title or None)
    )

    print("\n" + "=" * 55)
    print("Dataset ID:", dataset_id)
    print("Domain:", domain)
    print("Title:", title)
    print("Discovered files:", len(files))

    for file_type, path in files:
        print(f"  [{file_type}] {path}")
