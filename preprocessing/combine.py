import json
import pandas as pd
import re
from collections import defaultdict
import sys
from pathlib import Path

ROOT = Path(__file__).resolve()
while not (ROOT / ".git").exists():
    ROOT = ROOT.parent

sys.path.append(str(ROOT))

from config import DATA_DIR, LABEL_DIR

JSON_FILES = [
    DATA_DIR / "cleaned_reddit_data.json",
    DATA_DIR / "cleaned_twitter_data.json",
    DATA_DIR / "cleaned_youtube_data.json",
    DATA_DIR / "cleaned_google_articles.json",
]

CSV_FILE = LABEL_DIR / "eval.csv"
OUTPUT_FILE = LABEL_DIR / "unlabeled_data.json"
MISSING_FILE = LABEL_DIR / "missing.json"
DUPLICATE_FILE = LABEL_DIR / "duplicates_from_eval.json"

# ================================
# 2. NORMALIZE FUNCTION
# ================================
def normalize(text):
    text = str(text).lower()

    text = text.replace("’", "'").replace("“", '"').replace("”", '"')
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"[^a-z0-9\s]", "", text)
    text = re.sub(r"\s+", " ", text).strip()

    return text

# ================================
# 3. LOAD JSON FILES
# ================================
all_data = []

for file in JSON_FILES:
    if not file.exists():
        print(f"⚠️ Missing file: {file}")
        continue

    with open(file, "r", encoding="utf-8") as f:
        data = json.load(f)
        print(f"Loaded {len(data)} from {file.name}")
        all_data.extend(data)

print(f"\nTotal combined JSON records: {len(all_data)}")

# ================================
# 4. LOAD CSV (EVAL DATA)
# ================================
df = pd.read_csv(CSV_FILE)

csv_texts = set(df["text"].apply(normalize))

print(f"CSV records: {len(csv_texts)}")

# ================================
# 5. FILTER JSON DATA
# ================================
filtered_data = []
removed_count = 0

for item in all_data:
    text = normalize(item.get("text", ""))

    if text in csv_texts:
        removed_count += 1
    else:
        filtered_data.append(item)

print(f"\nRemoved {removed_count} overlapping records")
print(f"Final dataset size: {len(filtered_data)}")

# ================================
# 6. SAVE FILTERED OUTPUT
# ================================
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(filtered_data, f, indent=2, ensure_ascii=False)

print(f"Saved filtered data to {OUTPUT_FILE}")

# ================================
# 7. FIND CSV TEXTS NOT IN JSON
# ================================
json_texts = set(
    normalize(item.get("text", ""))
    for item in all_data
)

missing_csv = []

for _, row in df.iterrows():
    text = normalize(row["text"])

    if text not in json_texts:
        missing_csv.append(row.to_dict())

print(f"\nCSV NOT FOUND in JSON: {len(missing_csv)}")

with open(MISSING_FILE, "w", encoding="utf-8") as f:
    json.dump(missing_csv, f, indent=2, ensure_ascii=False)

print(f"Saved missing CSV records to {MISSING_FILE}")

# ================================
# 8. FIND DUPLICATES FROM JSON
# ================================
json_map = defaultdict(list)

for item in all_data:
    text = normalize(item.get("text", ""))
    json_map[text].append(item)

duplicates = []

for text in csv_texts:
    items = json_map.get(text, [])
    
    if len(items) > 1:
        duplicates.extend(items)

print(f"\nTotal duplicate records found: {len(duplicates)}")

with open(DUPLICATE_FILE, "w", encoding="utf-8") as f:
    json.dump(duplicates, f, indent=2, ensure_ascii=False)

print(f"Saved duplicates to {DUPLICATE_FILE}")