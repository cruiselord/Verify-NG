import json
import os
import shutil
import random
from pathlib import Path


DATASET_DIR = Path(__file__).parent / "datasets"
SUPPORTED_DOC_TYPES = ["nin", "passport", "drivers_licence"]
SPLIT_RATIOS = {"train": 0.8, "val": 0.1, "test": 0.1}


def ensure_structure(doc_type: str):
    for split in SPLIT_RATIOS:
        split_dir = DATASET_DIR / doc_type / split / "images"
        split_dir.mkdir(parents=True, exist_ok=True)
        label_dir = DATASET_DIR / doc_type / split / "labels"
        label_dir.mkdir(parents=True, exist_ok=True)


def split_dataset(doc_type: str, shuffle: bool = True, seed: int = 42):
    images_dir = DATASET_DIR / doc_type / "images"
    labels_dir = DATASET_DIR / doc_type / "labels"

    if not images_dir.exists() or not labels_dir.exists():
        print(f"No raw data found for {doc_type}. Create {images_dir} and {labels_dir} with matching files.")
        return

    image_files = sorted(images_dir.glob("*"))
    label_files = {f.stem: f for f in labels_dir.glob("*.json")}

    pairs = []
    for img_path in image_files:
        stem = img_path.stem
        if stem in label_files:
            pairs.append((img_path, label_files[stem]))

    if not pairs:
        print(f"No matching image-label pairs found for {doc_type}.")
        return

    if shuffle:
        rng = random.Random(seed)
        rng.shuffle(pairs)

    total = len(pairs)
    train_end = int(total * SPLIT_RATIOS["train"])
    val_end = train_end + int(total * SPLIT_RATIOS["val"])

    splits = {
        "train": pairs[:train_end],
        "val": pairs[train_end:val_end],
        "test": pairs[val_end:],
    }

    for split_name, split_pairs in splits.items():
        for img_path, label_path in split_pairs:
            dest_img = DATASET_DIR / doc_type / split_name / "images" / img_path.name
            dest_label = DATASET_DIR / doc_type / split_name / "labels" / label_path.name
            shutil.copy2(img_path, dest_img)
            shutil.copy2(label_path, dest_label)

    print(f"{doc_type}: {total} samples split into train={len(splits['train'])}, val={len(splits['val'])}, test={len(splits['test'])}")


def prepare_nin_label(label_data: dict) -> dict:
    return {
        "surname": label_data.get("surname", ""),
        "firstname": label_data.get("firstname", ""),
        "middle_name": label_data.get("middle_name", ""),
        "nin": label_data.get("nin", ""),
        "date_of_birth": label_data.get("date_of_birth", ""),
        "gender": label_data.get("gender", ""),
        "address": label_data.get("address", ""),
        "issue_date": label_data.get("issue_date", ""),
        "expiry_date": label_data.get("expiry_date", ""),
        "tracking_id": label_data.get("tracking_id", ""),
    }


def prepare_passport_label(label_data: dict) -> dict:
    return {
        "surname": label_data.get("surname", ""),
        "given_names": label_data.get("given_names", ""),
        "passport_number": label_data.get("passport_number", ""),
        "nationality": label_data.get("nationality", ""),
        "date_of_birth": label_data.get("date_of_birth", ""),
        "gender": label_data.get("gender", ""),
        "place_of_birth": label_data.get("place_of_birth", ""),
        "issue_date": label_data.get("issue_date", ""),
        "expiry_date": label_data.get("expiry_date", ""),
    }


LABEL_PREPARERS = {
    "nin": prepare_nin_label,
    "passport": prepare_passport_label,
}


def validate_labels(doc_type: str):
    preparer = LABEL_PREPARERS.get(doc_type)
    if not preparer:
        print(f"No label validator for {doc_type}")
        return

    for split in SPLIT_RATIOS:
        label_dir = DATASET_DIR / doc_type / split / "labels"
        if not label_dir.exists():
            continue
        for label_path in label_dir.glob("*.json"):
            with open(label_path) as f:
                data = json.load(f)
            prepared = preparer(data)
            for key, value in prepared.items():
                if isinstance(value, str) and not value.strip():
                    print(f"Warning: {label_path.name} missing field '{key}'")


if __name__ == "__main__":
    for doc_type in SUPPORTED_DOC_TYPES:
        ensure_structure(doc_type)
        split_dataset(doc_type)
        validate_labels(doc_type)
