import json
import hashlib
import re
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict

# ===== CONFIG =====
INPUT_DIR = Path("../final_data/reddit_data_raw")
OUTPUT_FILE = Path("../final_data/cleaned_reddit_data.json")

EDA_DIR = Path("../final_data/EDA_files/reddit")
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

STOPWORDS = {
    "The","You","This","And","But","That","What","They","There","For",
    "Not","Just","Yes","How","When","Also","Why","Hey","From","While",
    "Thank","Then","Has","Its","Like","Yeah","Thanks","Maybe"
}

VALID_KEYWORDS = {
    "gpt", "claude", "gemini", "llama", "qwen",
    "phi", "glm", "mistral", "deepseek", "gemma", "grok"
}


# ===== TOOL EXTRACTION =====
def extract_tools(text):
    if not text:
        return []

    text = text.lower()
    found = []

    for tool, pattern in TOOL_PATTERNS.items():
        if re.search(pattern, text):
            found.append(tool)

    return found


def extract_candidates(text):
    if not text:
        return []

    matches = re.findall(r"\b[A-Z][A-Za-z0-9\.-]{2,}\b", text)

    results = []
    for m in matches:
        if m in STOPWORDS:
            continue
        if len(m) < 3:
            continue
        if m.isupper():
            continue
        if not any(k in m.lower() for k in VALID_KEYWORDS):
            continue

        results.append(m)

    return results


# ===== ENGAGEMENT =====
def safe_int(value):
    try:
        return int(str(value).replace(",", ""))
    except:
        return None


def flatten_engagement(record):
    engagement = record.get("engagement", {}) or {}

    return {
        "like_count": safe_int(engagement.get("score")),
        "retweet_count": None,
        "reply_count": safe_int(engagement.get("num_comments")),
    }


# ===== ID =====
def generate_id(d):
    ts = normalize_timestamp(d.get("created_at")) or ""
    base = f"reddit_{d.get('id','')}_{ts}_{d.get('text','')}"
    return hashlib.md5(base.encode()).hexdigest()


# ===== TOOL NORMALIZATION =====
def normalize_tool(text):
    tools = extract_tools(text)
    candidates = extract_candidates(text)

    combined = []
    for t in tools + candidates:
        if t not in combined:
            combined.append(t)

    if not combined:
        return None

    return ", ".join(combined[:5])


# ===== MAIN =====
def main():
    files = list(INPUT_DIR.glob("*.jsonl"))
    print(f"Found {len(files)} files")

    all_data = []
    raw_count = 0

    # ===== EDA tracking =====
    all_keys = Counter()
    lengths = []
    empty = 0
    text_map = defaultdict(list)

    # 🔥 NEW: for duplicate removal
    seen_texts = set()

    for file in files:
        subreddit_name = file.stem

        with open(file, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue

                d = json.loads(line)

                raw_count += 1  

                all_keys.update(d.keys())

                text = d.get("text", "").strip()

                if not text:
                    empty += 1
                    continue

                lengths.append(len(text))

                # 🔥 FIX: normalized duplicate detection
                norm_text = text.lower().strip()
                text_map[norm_text].append(d.get("id"))

                # ===== FILTER SHORT TEXT =====
                if len(text.split()) < 3:
                    continue

                # 🔥 REMOVE DUPLICATES (CORE FIX)
                if norm_text in seen_texts:
                    continue
                seen_texts.add(norm_text)

                engagement = flatten_engagement(d)

                new_doc = {
                    "id": generate_id(d),
                    "reddit_id": d.get("id"),

                    "platform": "reddit",
                    "source": subreddit_name,

                    "tool": normalize_tool(text),

                    "text": text,
                    "created_at": normalize_timestamp(d.get("created_at")),

                    "sentiment_label": None,
                    "sentiment_score": None,

                    "like_count": engagement["like_count"],
                    "retweet_count": None,
                    "reply_count": engagement["reply_count"],

                    "rating": None
                }

                all_data.append(new_doc)

        print(f"Processed: {file.name}")

    # ===== DUPLICATES (EDA) =====
    duplicates = {k: v for k, v in text_map.items() if len(v) > 1}

    eda_summary = {
        "raw_records": raw_count,                 # before any filtering
        "cleaned_records": len(all_data),         # after dedup + filtering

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

    sample_dups = dict(list(duplicates.items())[:50])
    with open(EDA_DIR / "duplicates.json", "w") as f:
        json.dump(sample_dups, f, indent=2)

    with open(EDA_DIR / "samples.json", "w") as f:
        json.dump(all_data[:50], f, indent=2)

    print("✅ EDA saved")

    # ===== SAVE CLEANED =====
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=2, ensure_ascii=False)

    print(f"\nSaved: {OUTPUT_FILE}")
    print(f"Final records (after dedup): {len(all_data)}")


if __name__ == "__main__":
    main()