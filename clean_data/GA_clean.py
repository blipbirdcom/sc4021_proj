import json
import hashlib
import re
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict

# ===== CONFIG =====
INPUT_FILE = Path("../final_data/google_articles_raw/google_articles.jsonl")
OUTPUT_FILE = Path("../final_data/cleaned_google_articles.json")

EDA_DIR = Path("../final_data/EDA_files/google")
EDA_DIR.mkdir(parents=True, exist_ok=True)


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


# ===== TOOL PATTERNS =====
TOOL_PATTERNS = {
    "ChatGPT": r"\b(chatgpt|gpt[- ]?4|gpt)\b",
    "Claude": r"\bclaude\b",
    "Gemini": r"\b(gemini|bard)\b",
    "Perplexity": r"\bperplexity\b",
    "Midjourney": r"\bmidjourney\b",
    "Notion": r"\bnotion\b",
    "Grok": r"\bgrok\b",
    "LLaMA": r"\bllama[\w\.-]*\b",
    "Qwen": r"\bqwen[\w\.-]*\b",
    "DeepSeek": r"\bdeepseek[\w\.-]*\b",
    "Gemma": r"\bgemma[\w\.-]*\b",
}


# ===== TOOL EXTRACTION =====
def extract_tools(text):
    if not text:
        return []

    text = text.lower()
    return [tool for tool, pattern in TOOL_PATTERNS.items() if re.search(pattern, text)]


def normalize_tool(text):
    tools = extract_tools(text)
    return ", ".join(sorted(set(tools))) if tools else None


# ===== ID =====
def generate_id(r):
    date = r.get("created_at") or r.get("publishedAt") or r.get("date")
    ts = normalize_timestamp(date) or ""
    base = f"google_{r.get('title','')}_{ts}_{r.get('text','')}"
    return hashlib.md5(base.encode()).hexdigest()


# ===== MAIN =====
def main():
    data = []

    # ===== LOAD =====
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            data.append(json.loads(line))

    print(f"Loaded {len(data)} records")

    # ===== TRACKING =====
    raw_count = 0
    all_keys = Counter()
    lengths = []
    empty = 0
    text_map = defaultdict(list)

    # ===== FIRST PASS (EDA) =====
    for r in data:
        raw_count += 1
        all_keys.update(r.keys())

        title = r.get("title", "")
        description = r.get("description", "")
        text_raw = r.get("text", "")

        text = f"{title}. {description}. {text_raw}".strip()

        if not text:
            empty += 1
            continue

        lengths.append(len(text))

        norm_text = text.lower().strip()
        text_map[norm_text].append(r.get("title", "no_title"))

    duplicates = {k: v for k, v in text_map.items() if len(v) > 1}

    # ===== CLEANING =====
    seen_texts = set()
    cleaned = []

    for r in data:
        title = r.get("title", "")
        description = r.get("description", "")
        text_raw = r.get("text", "")
        date = r.get("created_at") or r.get("publishedAt") or r.get("date")

        text = f"{title}. {description}. {text_raw}".strip()

        if not text or len(text.split()) < 5:
            continue

        norm_text = text.lower().strip()

        # REMOVE DUPLICATES
        if norm_text in seen_texts:
            continue
        seen_texts.add(norm_text)

        new_doc = {
            "id": generate_id(r),

            "platform": "google",
            "source": r.get("source", "google_news"),

            "tool": normalize_tool(text),

            "text": text,
            "created_at": normalize_timestamp(date),

            "sentiment_label": None,
            "sentiment_score": None,

            "like_count": None,
            "retweet_count": None,
            "reply_count": None,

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

    print(f"Cleaned {len(cleaned)} records")
    print(f"Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()