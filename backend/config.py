"""Paths and source data shared by the API and command-line tests."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / 'data/datasets/north-campus-estimated-v3.json'


def load_dataset():
    from .hierarchy import validate_hierarchy
    dataset = json.loads(DATASET_PATH.read_text(encoding='utf-8'))
    validate_hierarchy(dataset)
    return dataset


def dataset_hash():
    return hashlib.sha256(DATASET_PATH.read_text(encoding='utf-8').encode('utf-8')).hexdigest()
