import json
import hashlib
import re
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime

# ===== CONFIG =====
INPUT_FILE = Path("../final_data/youtube_data_raw/youtube.json")
OUTPUT_FILE = Path("../final_data/cleaned_youtube_data.json")

EDA_DIR = Path("../final_data/EDA_files/youtube")
EDA_DIR.mkdir(parents=True, exist_ok=True)


# ===== LOAD =====
def load_data(file):
    with open(file, "r", encoding="utf-8") as f:
        content = f.read().strip()

        if content.startswith("["):
            return json.loads(content)
        else:
            return [json.loads(line) for line in content.splitlines() if line.strip()]


# ===== TIMESTAMP =====
def normalize_timestamp(ts):
    if not ts:
        return None

    if isinstance(ts, str) and "T" in ts:
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except:
            return None

    try:
        ts = int(ts)
        if ts > 1e12:
            ts = ts / 1000
        return datetime.utcfromtimestamp(ts).strftime("%Y-%m-%dT%H:%M:%SZ")
    except:
        return None


# ===== TOOL NORMALIZATION =====
def normalize_tool(tools):
    if not tools:
        return None

    if isinstance(tools, list):
        tools = [t.strip().title() for t in tools if t]
        return ", ".join(sorted(set(tools)))

    if isinstance(tools, str):
        return tools.strip().title()

    return None


# ===== ENGAGEMENT =====
def flatten_engagement(e):
    e = e or {}
    return {
        "like_count": e.get("likes"),
        "reply_count": e.get("replies"),
    }


# ===== SPAM FILTER =====
def is_spam(text):
    text_lower = text.lower()

    if "timestamps" in text_lower:
        return True

    if len(re.findall(r"\d{2}:\d{2}", text)) >= 3:
        return True

    if "http" in text_lower and len(text) > 200:
        return True

    if text_lower.count("http") >= 2:
        return True

    return False


# ===== ID =====
def generate_id(item):
    ts = normalize_timestamp(item.get("created_at")) or ""
    base = f"youtube_{item.get('id','')}_{ts}_{item.get('text','')}"
    return hashlib.md5(base.encode()).hexdigest()


# ===== MAIN =====
def main():
    data = load_data(INPUT_FILE)

    print(f"Total records (raw): {len(data)}")

    # ===== TRACKING =====
    raw_count = 0
    all_keys = Counter()
    lengths = []
    empty = 0
    text_map = defaultdict(list)

    # ===== REMOVE DUPLICATE IDs =====
    unique_by_id = {}
    for item in data:
        unique_by_id[item["id"]] = item

    data = list(unique_by_id.values())
    print(f"After ID dedup: {len(data)}")

    # ===== FIRST PASS (EDA) =====
    for item in data:
        raw_count += 1
        all_keys.update(item.keys())

        text = item.get("text", "").strip()

        if not text:
            empty += 1
            continue

        lengths.append(len(text))

        norm_text = text.lower().strip()
        text_map[norm_text].append(item["id"])

    duplicates = {k: v for k, v in text_map.items() if len(v) > 1}

    # ===== CLEANING =====
    seen_texts = set()
    cleaned = []

    for item in data:
        text = item.get("text", "").strip()

        if not text or len(text.split()) < 3:
            continue

        if is_spam(text):
            continue

        norm_text = text.lower().strip()

        if norm_text in seen_texts:
            continue
        seen_texts.add(norm_text)

        engagement = flatten_engagement(item.get("engagement"))

        new_doc = {
            "id": generate_id(item),

            "platform": "youtube",
            "source": "youtube",

            "tool": normalize_tool(item.get("tools")),

            "text": text,
            "created_at": normalize_timestamp(item.get("created_at")),

            "sentiment_label": None,
            "sentiment_score": None,

            "like_count": engagement["like_count"],
            "retweet_count": None,
            "reply_count": engagement["reply_count"],

            "rating": None
        }

        cleaned.append(new_doc)

    # ===== EDA SUMMARY =====
    eda_summary = {
        "raw_records": raw_count,
        "cleaned_records": len(cleaned),

        "empty_text": empty,
        "non_empty": len(lengths),

        "avg_length": sum(lengths)/len(lengths) if lengths else 0,
        "max_length": max(lengths) if lengths else 0,

        "duplicate_texts": sum(len(v)-1 for v in duplicates.values()),
        "duplicate_groups": len(duplicates),

        "key_distribution": dict(all_keys),
    }

    # ===== SAVE EDA =====
    with open(EDA_DIR / "summary.json", "w") as f:
        json.dump(eda_summary, f, indent=2)

    with open(EDA_DIR / "duplicates.json", "w") as f:
        json.dump(dict(list(duplicates.items())[:50]), f, indent=2)

    with open(EDA_DIR / "samples.json", "w") as f:
        json.dump(data[:50], f, indent=2)

    print("✅ EDA saved")

    # ===== SAVE CLEANED =====
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, indent=2, ensure_ascii=False)

    print(f"Final cleaned: {len(cleaned)}")
    print("Saved cleaned data")


if __name__ == "__main__":
    main()