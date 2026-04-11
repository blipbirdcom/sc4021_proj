import json
import csv
from helpers import normalize_text_for_dedup
from config import OUTPUT_FILE

def load_existing():
    if OUTPUT_FILE.exists():
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        seen_ids = {item["id"] for item in data}
        seen_norm = {normalize_text_for_dedup(item["text"]) for item in data}
        print(f"Loaded {len(data)} existing tweets")
        return data, seen_ids, seen_norm
    return [], set(), set()


def save_progress(rows):
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(rows)} tweets")


def save_csv(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "id", "author", "text", "created_at",
        "like_count", "retweet_count", "reply_count",
        "tools", "query", "image_urls"
    ]

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for row in rows:
            row_copy = row.copy()
            row_copy["image_urls"] = ",".join(row_copy["image_urls"])
            row_copy["tools"] = ",".join(row_copy["tools"])
            writer.writerow(row_copy)

    print(f"Saved CSV -> {path}")


def save_json(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
    print(f"Saved JSON -> {path}")