import json
import re
from collections import Counter

INPUT_FILE = "../final_data/cleaned_reddit_data.json"

# ✅ filter obvious non-tools
STOPWORDS = {
    "The","You","This","And","But","That","What","They","There","For",
    "Not","Just","Yes","How","When","Also","Why","Hey","From","While",
    "Thank","Then"
}

def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    tool_counter = Counter()
    candidate_counter = Counter()
    missing_count = 0

    # ===== TOOL DISTRIBUTION =====
    for doc in data:
        tools = doc.get("tool")

        if tools:
            if isinstance(tools, list):
                for t in tools:
                    tool_counter[t] += 1
            else:
                tool_counter[tools] += 1
        else:
            missing_count += 1

    print("\n===== TOOL DISTRIBUTION =====")
    for tool, count in tool_counter.most_common(20):
        print(f"{tool}: {count}")

    print("\n===== MISSING TOOL COUNT =====")
    print(f"No tool detected: {missing_count}")

    print("\n===== TOTAL DOCS =====")
    print(len(data))

    # ===== UNKNOWN TOOL MINING =====
    for doc in data:
        if not doc.get("tool"):  # only missing ones
            text = doc.get("text", "")

            matches = re.findall(r"\b[A-Z][A-Za-z0-9\.-]{2,}\b", text)

            for m in matches:
                # ✅ filter noise
                if m in STOPWORDS:
                    continue
                if len(m) < 3:
                    continue
                if m.isupper():  # filters "API", "LLM"
                    continue

                candidate_counter[m] += 1

    print("\n===== TOP UNKNOWN CANDIDATES =====")
    for c, count in candidate_counter.most_common(30):
        print(f"{c}: {count}")


if __name__ == "__main__":
    main()