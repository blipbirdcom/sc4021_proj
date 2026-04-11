import json
import hashlib
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime

# ===== CONFIG =====
FILE_1 = Path("../final_data/twitter_raw/twitter_v.json")
FILE_2 = Path("../final_data/twitter_raw/twitter_rcz.json")
OUTPUT_FILE = Path("../final_data/cleaned_twitter.json")

EDA_DIR = Path("../final_data/EDA_files/twitter")
EDA_DIR.mkdir(parents=True, exist_ok=True)

TOOL_KEYWORDS = {
    "ChatGPT": ["chatgpt", "gpt"],
    "Claude": ["claude", "anthropic"],
    "Gemini": ["gemini", "bard"],
    "Notion": ["notion"],
    "Midjourney": ["midjourney"],
    "Perplexity": ["perplexity"],
    "Cursor": ["cursor"],
}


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


# ===== TOOL EXTRACTION =====
def extract_tools(text):
    if not text:
        return []

    text_lower = text.lower()
    found = []

    for tool, keywords in TOOL_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                found.append(tool)
                break

    return found


# ===== ENGAGEMENT FLATTEN =====
def flatten_engagement(item):
    engagement = item.get("engagement", {}) or {}

    return {
        "like_count": engagement.get("like_count", engagement.get("likes")),
        "retweet_count": engagement.get("retweet_count", engagement.get("retweets")),
        "reply_count": engagement.get("reply_count", engagement.get("replies")),
    }


# ===== LOAD =====
def load_data(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ===== UNIQUE ID =====
def generate_hash(item):
    ts = normalize_timestamp(item.get("created_at")) or ""
    base = f"twitter_{item.get('id','')}_{ts}_{item.get('text','')}"
    return hashlib.md5(base.encode()).hexdigest()


# ===== NORMALIZE ID =====
def normalize(item):
    new_item = item.copy()

    if "tweet_id" in new_item:
        new_item["created_at"] = normalize_timestamp(new_item.get("created_at"))
        return new_item

    original_id = new_item.get("id")

    new_item["tweet_id"] = original_id
    new_item["id"] = generate_hash(new_item)
    new_item["created_at"] = normalize_timestamp(new_item.get("created_at"))

    return new_item


# ===== TOOL NORMALIZATION =====
def normalize_tool(item):
    tools = item.get("tools", [])
    tool = item.get("tool")

    extracted = []
    if not tools or tool == "multiple":
        extracted = extract_tools(item.get("text", ""))

    final_tools = []

    if isinstance(tool, list):
        final_tools.extend(tool)
    elif isinstance(tool, str):
        final_tools.append(tool)

    if isinstance(tools, list):
        final_tools.extend(tools)
    elif isinstance(tools, str):
        final_tools.append(tools)

    if extracted:
        final_tools.extend(extracted)

    final_tools = sorted(set(t for t in final_tools if t))

    if not final_tools:
        return None

    return ", ".join(final_tools)


# ===== FINAL SCHEMA =====
def enforce_schema(item):
    engagement = flatten_engagement(item)
    sentiment = item.get("sentiment") or {}

    return {
        "id": item.get("id"),
        "tweet_id": item.get("tweet_id"),

        "platform": "twitter",
        "source": "twitter",

        "tool": normalize_tool(item),

        "text": item.get("text"),
        "created_at": item.get("created_at"),

        "sentiment_label": sentiment.get("label"),
        "sentiment_score": sentiment.get("compound"),

        "like_count": engagement["like_count"],
        "retweet_count": engagement["retweet_count"],
        "reply_count": engagement["reply_count"],

        "rating": None
    }


# ===== MAIN =====
def main():
    data1 = load_data(FILE_1)
    data2 = load_data(FILE_2)

    combined = data1 + data2

    print(f"Loaded {len(combined)} raw records")

    raw_count = 0
    all_keys = Counter()
    lengths = []
    empty = 0
    text_map = defaultdict(list)

    # ===== FIRST PASS (EDA) =====
    for item in combined:
        raw_count += 1
        all_keys.update(item.keys())

        text = (item.get("text") or "").strip()

        if not text:
            empty += 1
            continue

        lengths.append(len(text))

        norm_text = text.lower().strip()
        text_map[norm_text].append(item.get("id"))

    duplicates = {k: v for k, v in text_map.items() if len(v) > 1}

    # ===== CLEANING =====
    seen_texts = set()
    normalized = []

    for item in combined:
        item = normalize(item)

        text = (item.get("text") or "").strip()
        if not text or len(text.split()) < 3:
            continue

        norm_text = text.lower().strip()

        if norm_text in seen_texts:
            continue
        seen_texts.add(norm_text)

        item = enforce_schema(item)
        normalized.append(item)

    # ===== EDA SUMMARY =====
    eda_summary = {
        "raw_records": raw_count,
        "cleaned_records": len(normalized),

        "empty_text": empty,
        "non_empty": len(lengths),

        "avg_length": sum(lengths) / len(lengths) if lengths else 0,
        "max_length": max(lengths) if lengths else 0,

        "duplicate_texts": sum(len(v) - 1 for v in duplicates.values()),
        "duplicate_groups": len(duplicates),

        "key_distribution": dict(all_keys),
    }

    # ===== SAVE EDA =====
    with open(EDA_DIR / "summary.json", "w", encoding="utf-8") as f:
        json.dump(eda_summary, f, indent=2, ensure_ascii=False)

    with open(EDA_DIR / "duplicates.json", "w", encoding="utf-8") as f:
        json.dump(dict(list(duplicates.items())[:50]), f, indent=2, ensure_ascii=False)

    with open(EDA_DIR / "samples.json", "w", encoding="utf-8") as f:
        json.dump(combined[:50], f, indent=2, ensure_ascii=False)

    print("EDA saved")

    # ===== SAVE CLEANED =====
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(normalized, f, indent=2, ensure_ascii=False)

    print(f"Cleaned {len(normalized)} records")
    print(f"Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()