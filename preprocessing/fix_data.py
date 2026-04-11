import json
from pathlib import Path
import sys

# ===== SET ROOT =====
ROOT = Path(__file__).resolve()
while not (ROOT / ".git").exists():
    ROOT = ROOT.parent

sys.path.append(str(ROOT))
# !!!!!!just to add two new keys(subjectivity, polarity) to our json!!!
INPUT_FOLDER = Path("../final_data")  
OUTPUT_FOLDER = Path("../final_data")

# create output folder if not exists
OUTPUT_FOLDER.mkdir(exist_ok=True)

for file in INPUT_FOLDER.glob("*.json"):
    print(f"Processing: {file.name}")

    with open(file, "r", encoding="utf-8") as f:
        data = json.load(f)

    # handle both list and dict formats
    if isinstance(data, list):
        for item in data:
            item["subjectivity"] = None
            item["polarity"] = None

    elif isinstance(data, dict):
        # rare case: single object
        data["subjectivity"] = None
        data["polarity"] = None

    # save to output folder
    output_file = OUTPUT_FOLDER / file.name
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Saved: {output_file}")

print("\nDone.")