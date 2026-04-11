import re

def extract_image_urls(tweet: dict) -> list:
    images = []
    media = tweet.get("extendedEntities", {}).get("media", [])
    for m in media:
        if m.get("type") == "photo":
            url = m.get("media_url_https")
            if url:
                images.append(url)
    return images


def detect_tools(text: str) -> list:
    t = text.lower()
    tools = []
    if "chatgpt" in t or "gpt" in t:
        tools.append("ChatGPT")
    if "claude" in t:
        tools.append("Claude")
    if "gemini" in t:
        tools.append("Gemini")
    if "copilot" in t:
        tools.append("Copilot")
    if "grok" in t:
        tools.append("Grok")
    return tools if tools else ["Other"]


def normalize_text_for_dedup(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    text = re.sub(r"#\w+", "", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def hashtag_count(text: str) -> int:
    return len(re.findall(r"#\w+", text))


def mention_count(text: str) -> int:
    return len(re.findall(r"@\w+", text))


def url_count(text: str) -> int:
    return len(re.findall(r"http\S+|www\.\S+", text))


def is_near_duplicate(normalized_text: str, seen_normalized: set) -> bool:
    return normalized_text in seen_normalized