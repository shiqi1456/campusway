"""Paths and source data shared by the API and command-line tests."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / 'data/datasets/north-campus-transfers-v5.json'


def load_dataset(path=DATASET_PATH):
    from .hierarchy import validate_hierarchy
    dataset = json.loads(path.read_text(encoding='utf-8'))
    validate_hierarchy(dataset)
    return dataset


def dataset_hash(path=DATASET_PATH):
    return hashlib.sha256(path.read_text(encoding='utf-8').encode('utf-8')).hexdigest()
