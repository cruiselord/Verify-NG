import json
from pathlib import Path


def evaluate_extraction(labels_dir: str, predictions: list[dict]) -> dict:
    label_dir = Path(labels_dir)
    total = 0
    correct = {field: 0 for field in ["surname", "firstname", "nin", "date_of_birth", "gender"]}
    field_total = {field: 0 for field in correct}

    pred_map = {p.get("id") or p.get("filename"): p for p in predictions}

    for label_path in sorted(label_dir.glob("*.json")):
        with open(label_path) as f:
            label = json.load(f)

        pred = pred_map.get(label_path.stem, {})
        if not pred:
            continue

        for field in correct:
            gt = label.get(field, "").strip().upper()
            pv = pred.get(field, {}).get("value", "").strip().upper() if isinstance(pred.get(field), dict) else str(pred.get(field, "")).strip().upper()
            field_total[field] += 1
            if gt and pv and gt == pv:
                correct[field] += 1

        total += 1

    accuracy = {}
    for field in correct:
        accuracy[field] = round(correct[field] / max(field_total[field], 1) * 100, 1)

    overall = sum(correct.values()) / max(sum(field_total.values()), 1) * 100 if sum(field_total.values()) > 0 else 0

    return {"overall_accuracy": round(overall, 1), "per_field": accuracy, "samples": total}


if __name__ == "__main__":
    import sys
    labels_dir = sys.argv[1] if len(sys.argv) > 1 else "./datasets/nin/test/labels"
    preds_file = sys.argv[2] if len(sys.argv) > 2 else None

    predictions = []
    if preds_file:
        with open(preds_file) as f:
            predictions = json.load(f)

    result = evaluate_extraction(labels_dir, predictions)
    print(json.dumps(result, indent=2))
