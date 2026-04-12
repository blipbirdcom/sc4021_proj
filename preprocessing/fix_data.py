import csv
import json
import re
import sys
from pathlib import Path

# ===== SET ROOT =====
ROOT = Path(__file__).resolve()
while not (ROOT / ".git").exists():
    ROOT = ROOT.parent

sys.path.append(str(ROOT))

INPUT_FOLDER = ROOT / "final_data"
OUTPUT_FOLDER = ROOT / "final_data"
LABEL_FILE = ROOT / "final_data" / "manual_label_data" / "eval.csv"


def normalize_text(value):
    text = str(value or "").lower()
    text = text.replace("’", "'").replace("“", '"').replace("”", '"')
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"[^a-z0-9\s]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def is_missing(value):
    return value in (None, "", 0, "0")


def consensus_label(row, direct_key, first_key, second_key):
    direct_value = (row.get(direct_key) or "").strip()
    if direct_value:
        return direct_value

    first_value = (row.get(first_key) or "").strip()
    second_value = (row.get(second_key) or "").strip()

    if first_value and first_value == second_value:
        return first_value

    if first_value and not second_value:
        return first_value

    return ""


def load_label_map():
    if not LABEL_FILE.exists():
        print(f"No label file found at {LABEL_FILE}")
        return {}

    label_map = {}
    with open(LABEL_FILE, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)

        for row in reader:
            text_key = normalize_text(row.get("text"))
            if not text_key:
                continue

            subjectivity = consensus_label(
                row,
                "subjectivity",
                "1_subjectivity",
                "2_subjectivity",
            )
            polarity = consensus_label(
                row,
                "polarity",
                "1_polarity",
                "2_polarity",
            )

            if not subjectivity and not polarity:
                continue

            label_map[text_key] = {
                "subjectivity": subjectivity or None,
                "polarity": polarity or None,
            }

    print(f"Loaded {len(label_map)} labeled text entries from {LABEL_FILE.name}")
    return label_map


def merge_labels(item, label_map):
    item.setdefault("subjectivity", None)
    item.setdefault("polarity", None)

    labels = label_map.get(normalize_text(item.get("text")))
    if not labels:
        return False

    updated = False

    if labels["subjectivity"] and is_missing(item.get("subjectivity")):
        item["subjectivity"] = labels["subjectivity"]
        updated = True

    if labels["polarity"] and is_missing(item.get("polarity")):
        item["polarity"] = labels["polarity"]
        updated = True

    return updated


def process_file(file_path, label_map, matched_labels):
    print(f"Processing: {file_path.name}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    updated_count = 0

    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                text_key = normalize_text(item.get("text"))
                if text_key in label_map:
                    matched_labels.add(text_key)
                if merge_labels(item, label_map):
                    updated_count += 1
    elif isinstance(data, dict):
        text_key = normalize_text(data.get("text"))
        if text_key in label_map:
            matched_labels.add(text_key)
        if merge_labels(data, label_map):
            updated_count += 1

    output_file = OUTPUT_FOLDER / file_path.name
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Saved: {output_file} | updated labels: {updated_count}")
    return updated_count


def main():
    OUTPUT_FOLDER.mkdir(exist_ok=True)
    label_map = load_label_map()
    matched_labels = set()
    files_processed = 0
    total_updated = 0

    for file_path in INPUT_FOLDER.glob("*.json"):
        files_processed += 1
        total_updated += process_file(file_path, label_map, matched_labels)

    unmatched_labels = len(label_map) - len(matched_labels)

    print("\nSummary:")
    print(f"Files processed: {files_processed}")
    print(f"Records updated: {total_updated}")
    print(f"Matched labeled texts: {len(matched_labels)}")
    print(f"Unmatched labeled texts: {unmatched_labels}")
    print("\nDone.")


if __name__ == "__main__":
    main()
