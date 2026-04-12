import json
from pathlib import Path
from tqdm import tqdm

# =========================
# CONFIG
# =========================
INPUT_DIR = Path("../final_data")
OUTPUT_DIR = Path("../labelled_final_data")

FILES = [
    "cleaned_reddit_data.json",
    "cleaned_twitter_data.json",
    "cleaned_youtube_data.json",
    "cleaned_google_articles.json",
]

OUTPUT_DIR.mkdir(exist_ok=True)

def label_text(text):
    text = str(text).lower()

    # ---- SUBJECTIVITY ----
    if any(word in text for word in [
        "i think", "i feel", "i believe", "in my opinion",
        "should", "better", "worse"
    ]):
        subjectivity = "opinionated"
    else:
        subjectivity = "neutral"

    # ---- POLARITY ----
    if subjectivity == "opinionated":
        if any(word in text for word in [
            "good", "great", "amazing", "love", "best", "awesome"
        ]):
            polarity = "positive"
        elif any(word in text for word in [
            "bad", "terrible", "worst", "hate", "awful", "shit"
        ]):
            polarity = "negative"
        else:
            polarity = "neutral"
    else:
        polarity = "neutral"

    return {
        "subjectivity": subjectivity,
        "polarity": polarity
    }

for file_name in FILES:
    input_path = INPUT_DIR / file_name
    output_path = OUTPUT_DIR / file_name

    print(f"\nProcessing {file_name}...")

    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for item in tqdm(data):
        text = item.get("text", "")

        labels = label_text(text)

        item["subjectivity"] = labels["subjectivity"]
        item["polarity"] = labels["polarity"]

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print(f"Saved → {output_path}")

print("\nALL FILES LABELED")