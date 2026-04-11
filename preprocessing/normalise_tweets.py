import json
import hashlib

INPUT_FILE = "../data/ai_tweets_clean.json"
OUTPUT_FILE = "../final_data/twitter_raw/twitter_rcz.json"

def generate_hash(item):
    base = f"twitter_{item.get('id','')}_{item.get('created_at','')}_{item.get('text','')}"
    return hashlib.md5(base.encode()).hexdigest()

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

new_data = []

for item in data:
    new_item = {}

    new_item["tweet_id"] = item.get("id")

    # NEW id (for Solr)
    new_item["id"] = generate_hash(item)

    # platform
    new_item["platform"] = "twitter"

    # tool / tools
    new_item["tool"] = item.get("tool")
    new_item["tools"] = item.get("tools", [])

    # created_at
    new_item["created_at"] = item.get("created_at")

    # engagement
    new_item["engagement"] = {
        "likes": int(item.get("likes", 0)),
        "retweets": int(item.get("retweets", 0)),
        "replies": int(item.get("replies", 0))
    }
    new_item["text"] = item.get("text", "")

    new_data.append(new_item)

# save
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(new_data, f, indent=2)

print("Done == id replaced with hash, original saved as tweet_id")