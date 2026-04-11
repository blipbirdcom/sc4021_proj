import re
from config import MIN_WORDS, MAX_HASHTAGS, MAX_MENTIONS, MAX_URLS
from helpers import (
    word_count,
    hashtag_count,
    mention_count,
    url_count,
    normalize_text_for_dedup,
    detect_tools,
)

def is_too_short(text: str) -> bool:
    return word_count(text) < MIN_WORDS


def is_too_symbolic(text: str) -> bool:
    letters = sum(c.isalpha() for c in text)
    return letters < 15


def has_too_many_hashtags(text: str) -> bool:
    return hashtag_count(text) > MAX_HASHTAGS


def has_too_many_mentions(text: str) -> bool:
    return mention_count(text) > MAX_MENTIONS


def has_too_many_urls(text: str) -> bool:
    return url_count(text) > MAX_URLS


def is_spam(text: str) -> bool:
    t = text.lower()
    spam_keywords = [
        "apply now", "job opening", "hiring", "dm me", "check my bio",
        "link in bio", "buy now", "discount", "promo", "affiliate",
        "sign up", "subscribe", "free trial", "telegram", "whatsapp",
        "airdrop", "giveaway", "course", "ebook", "http://", "https://"
    ]
    return any(k in t for k in spam_keywords)


def is_explicit_ad(text: str) -> bool:
    t = text.lower()
    ad_patterns = [
        "use my prompt",
        "follow for more",
        "get the prompt in the comments",
        "my agency",
        "my product",
        "my service",
        "we have solved",
        "book a demo",
        "schedule a call",
    ]
    return any(p in t for p in ad_patterns)


def mentions_target_ai(text: str) -> bool:
    t = text.lower()
    target_terms = [
        "chatgpt", "claude", "gemini", "gpt", "ai assistant", "ai chatbot"
    ]
    return any(term in t for term in target_terms)


def has_opinion_cue(text: str) -> bool:
    t = text.lower()
    opinion_words = [
        "think", "feel", "love", "hate", "like", "dislike",
        "good", "bad", "better", "worse", "best", "worst",
        "useful", "useless", "amazing", "terrible", "awful",
        "great", "impressed", "disappointed", "recommend",
        "prefer", "worth", "overrated", "underrated"
    ]
    return any(w in t for w in opinion_words)


def has_comparison_structure(text: str) -> bool:
    t = text.lower()
    patterns = [
        "better than", "worse than", "prefer", "vs", "versus",
        "compared to", "ahead of", "behind", "more than", "less than"
    ]
    return any(p in t for p in patterns)


def is_question_only(text: str) -> bool:
    t = text.lower().strip()
    flat = re.sub(r"[^\w\s]", "", t)
    weak_question_starts = [
        "is ", "are ", "what ", "why ", "how ", "does ", "do ", "did ", "am "
    ]
    return t.endswith("?") and any(flat.startswith(q.strip()) for q in weak_question_starts) and not has_opinion_cue(t)


def is_vague_low_information(text: str) -> bool:
    t = text.lower().strip()
    vague_patterns = [
        "this is crazy",
        "this is wild",
        "what is this",
        "how is this a good thing",
        "literally everyone",
        "rare",
        "so funny",
        "lowkey funny",
        "lmao",
        "lol",
        "😭",
        "😂"
    ]
    return any(p in t for p in vague_patterns) and not has_comparison_structure(t)


def is_mostly_prompt_dump(text: str) -> bool:
    t = text.lower()
    return (
        "here’s the image prompt" in t
        or "here's the image prompt" in t
        or "full-body shot captures" in t
        or "fill in each section in the prompt" in t
    )


def is_hard_to_label_mixed_multi_tool(text: str) -> bool:
    tools = detect_tools(text)
    t = text.lower()

    positive_cues = ["good", "better", "best", "love", "useful", "amazing", "great", "prefer"]
    negative_cues = ["bad", "worse", "worst", "hate", "useless", "terrible", "awful", "disappointed"]

    has_pos = any(c in t for c in positive_cues)
    has_neg = any(c in t for c in negative_cues)

    return len(tools) >= 2 and has_pos and has_neg


def keep_tweet(text: str):
    norm = normalize_text_for_dedup(text)

    if not mentions_target_ai(text):
        return False, "not_about_target_ai"

    if is_too_short(text):
        return False, "too_short"

    if is_too_symbolic(text):
        return False, "too_symbolic"

    if has_too_many_hashtags(text):
        return False, "too_many_hashtags"

    if has_too_many_mentions(text):
        return False, "too_many_mentions"

    if has_too_many_urls(text):
        return False, "too_many_urls"

    if is_spam(text):
        return False, "spam"

    if is_explicit_ad(text):
        return False, "advertisement"

    if is_mostly_prompt_dump(text):
        return False, "prompt_dump"

    if is_question_only(text):
        return False, "question_only"

    if not (has_opinion_cue(text) or has_comparison_structure(text)):
        return False, "not_opinionated_enough"

    if is_vague_low_information(text):
        return False, "vague_low_information"

    if is_hard_to_label_mixed_multi_tool(text):
        return False, "mixed_multi_tool"

    return True, "keep"