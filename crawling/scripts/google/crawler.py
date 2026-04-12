"""
AI Platform Corpus Crawler
Sources: Google Play reviews + Google News articles (via SerpAPI + trafilatura)
Tools:   ChatGPT, Gemini, Claude, Copilot, Perplexity
Schema:  team standardised format
"""

import os
import re
import json
import time
import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from tqdm import tqdm

try:
    import trafilatura
    HAS_TRAFILATURA = True
except ImportError:
    HAS_TRAFILATURA = False

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    _VADER = SentimentIntensityAnalyzer()
    HAS_VADER = True
except ImportError:
    HAS_VADER = False

try:
    from google_play_scraper import reviews as gp_reviews, Sort
    HAS_GP = True
except ImportError:
    HAS_GP = False

try:
    from serpapi import GoogleSearch
    HAS_SERPAPI = True
except ImportError:
    HAS_SERPAPI = False

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("crawler.log")],
)
log = logging.getLogger(__name__)

OUTPUT_DIR  = Path("corpus")
CORPUS_FILE = OUTPUT_DIR / "corpus.jsonl"
OUTPUT_DIR.mkdir(exist_ok=True)

# ── Tool registry ────────────────────────────────────────
AI_TOOLS = {
    "ChatGPT": {
        "play_app_id": "com.openai.chatgpt",
        "queries": [
            "ChatGPT review 2025",
            "ChatGPT vs Gemini comparison",
            "ChatGPT pros and cons",
        ],
    },
    "Gemini": {
        "play_app_id": "com.google.android.apps.bard",
        "queries": [
            "Google Gemini AI review 2025",
            "Gemini vs ChatGPT comparison",
            "Gemini AI pros cons",
        ],
    },
    "Claude": {
        "play_app_id": "com.anthropic.claude",
        "queries": [
            "Anthropic Claude AI review 2025",
            "Claude vs ChatGPT comparison",
            "Claude AI user experience",
        ],
    },
    "Copilot": {
        "play_app_id": "com.microsoft.copilot",
        "queries": [
            "Microsoft Copilot AI review 2025",
            "Copilot vs ChatGPT comparison",
        ],
    },
    "Perplexity": {
        "play_app_id": "ai.perplexity.app.android",
        "queries": [
            "Perplexity AI review 2025",
            "Perplexity AI vs ChatGPT",
        ],
    },
    "DeepSeek": {
        "play_app_id": "com.deepseek.chat",
        "queries": [
            "DeepSeek AI review 2025",
            "DeepSeek vs ChatGPT comparison",
        ],
    },
    "Grok": {
        "play_app_id": "ai.x.grok",
        "queries": [
            "Grok xAI review 2025",
            "Grok vs ChatGPT comparison",
        ],
    },
    "MetaAI": {
        "play_app_id": "com.meta.ai",
        "queries": [
            "Meta AI review 2025",
            "Meta AI vs ChatGPT comparison",
        ],
    },
    "Mistral": {
        "play_app_id": "com.mistral.ai",
        "queries": [
            "Mistral AI review 2025",
            "Mistral Le Chat review",
        ],
    },
}



# ── Sentiment ────────────────────────────────────────────
def score_sentiment(text: str) -> dict:
    if HAS_VADER:
        sc = _VADER.polarity_scores(text or "")
        c  = sc["compound"]
        label = "positive" if c >= 0.05 else ("negative" if c <= -0.05 else "neutral")
        return {"label": label, "compound": round(c, 4)}
    # fallback
    pos_words = {"great","excellent","amazing","love","best","helpful","useful",
                 "impressive","good","nice","enjoy","happy","satisfied","perfect"}
    neg_words = {"bad","terrible","awful","hate","worst","useless","poor","slow",
                 "wrong","broken","frustrating","annoying","disappointing","expensive"}
    words = re.findall(r"\b\w+\b", text.lower())
    pos = sum(1 for w in words if w in pos_words)
    neg = sum(1 for w in words if w in neg_words)
    total = pos + neg
    compound = round((pos - neg) / total, 4) if total else 0.0
    label = "positive" if compound >= 0.05 else ("negative" if compound <= -0.05 else "neutral")
    return {"label": label, "compound": compound}


# ── Schema builder — your team's exact format ────────────
def build_record(
    *,
    tool:         str,
    text:         str,
    source:       str,
    rating:       Optional[float] = None,
    author:       Optional[str]   = None,
    url:          Optional[str]   = None,
    created_at:   Optional[str]   = None,
    like_count:   int = 0,
    reply_count:  int = 0,
    retweet_count: int = 0,
    extra:        Optional[dict]  = None,
) -> dict:
    text = (text or "").strip()
    record_id = hashlib.sha1(f"{tool}|{source}|{text}".encode()).hexdigest()[:20]
    return {
        "id":         record_id,
        "platform":   "google",
        "tool":       tool,
        "text":       text,
        "created_at": created_at or datetime.now(timezone.utc).isoformat(),
        "engagement": {
            "like_count":    like_count,
            "retweet_count": retweet_count,
            "reply_count":   reply_count,
        },
        "sentiment": score_sentiment(text),
        # extra fields stored flat for reference — not part of team schema
        "_source":  source,
        "_rating":  rating,
        "_author":  author,
        "_url":     url,
        "_extra":   extra or {},
    }


# ── Save ─────────────────────────────────────────────────
def append_jsonl(records: list) -> None:
    with open(CORPUS_FILE, "a", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ── Google Play crawler ───────────────────────────────────
def crawl_play(tool: str, app_id: str, max_reviews: int = 300) -> list:
    if not HAS_GP:
        log.warning("google-play-scraper not installed")
        return []

    records, seen, token = [], set(), None
    fetched = 0

    with tqdm(total=max_reviews, desc=f"[Play] {tool:12s}", unit="review") as pbar:
        while fetched < max_reviews:
            count = min(100, max_reviews - fetched)
            try:
                result, token = gp_reviews(
                    app_id, lang="en", country="us",
                    sort=Sort.NEWEST, count=count,
                    continuation_token=token,
                )
            except Exception as e:
                log.error(f"[Play] {tool}: {e}")
                break

            if not result:
                break

            for r in result:
                text = (r.get("content") or "").strip()
                if not text:
                    continue
                key = hashlib.sha1(text.encode()).hexdigest()
                if key in seen:
                    continue
                seen.add(key)

                at = r.get("at")
                created = at.isoformat() if hasattr(at, "isoformat") else str(at or "")

                records.append(build_record(
                    tool=tool,
                    text=text,
                    source="google_play",
                    rating=r.get("score"),
                    author=r.get("userName"),
                    url=f"https://play.google.com/store/apps/details?id={app_id}",
                    created_at=created,
                    like_count=int(r.get("thumbsUpCount") or 0),
                    extra={"app_id": app_id, "app_version": r.get("appVersion")},
                ))
                fetched += 1
                pbar.update(1)

            if not token:
                pbar.total = fetched
                pbar.refresh()
                break
            time.sleep(0.8)

    log.info(f"[Play] {tool}: {len(records)} reviews")
    return records


# ── Article fetcher ───────────────────────────────────────
def fetch_article_text(url: str) -> str:
    if HAS_TRAFILATURA:
        try:
            downloaded = trafilatura.fetch_url(url)
            if downloaded:
                extracted = trafilatura.extract(
                    downloaded,
                    include_comments=False,
                    include_tables=False,
                    favor_precision=True,
                )
                return (extracted or "").strip()
        except Exception:
            pass
    try:
        resp = requests.get(url, timeout=8, headers={
            "User-Agent": "Mozilla/5.0 (compatible; AcademicCrawler/1.0)"
        })
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script","style","nav","footer","header"]):
            tag.decompose()
        return " ".join(p.get_text(" ", strip=True) for p in soup.find_all("p"))
    except Exception:
        return ""


# ── SerpAPI article crawler ───────────────────────────────
def crawl_articles(tool: str, queries: list, api_key: str) -> list:
    if not HAS_SERPAPI:
        log.warning("serpapi not installed")
        return []

    records, seen = [], set()

    for query in queries:
        try:
            result = GoogleSearch({
                "engine":  "google_news",
                "q":       query,
                "api_key": api_key,
                "hl":      "en",
                "gl":      "us",
            }).get_dict()
            items = result.get("news_results", []) or []
        except Exception as e:
            log.error(f"[SerpAPI] {tool}/{query}: {e}")
            continue

        for item in items:
            url = item.get("link") or item.get("url") or ""
            if not url or url in seen:
                continue
            seen.add(url)

            title   = (item.get("title") or "").strip()
            snippet = (item.get("snippet") or "").strip()
            body    = fetch_article_text(url)
            full    = " ".join(filter(None, [title, snippet, body]))[:4000]

            if len(full) < 60:
                continue

            src = item.get("source") or {}
            publisher = src.get("name") if isinstance(src, dict) else str(src or "")

            records.append(build_record(
                tool=tool,
                text=full,
                source="google_news",
                url=url,
                created_at=item.get("date"),
                extra={"title": title, "publisher": publisher, "query": query},
            ))
            time.sleep(0.5)

        time.sleep(1.2)

    log.info(f"[SerpAPI] {tool}: {len(records)} articles")
    return records


# ── Stats ─────────────────────────────────────────────────
def compute_stats(records: list) -> dict:
    all_words = []
    per_tool  = {}
    per_source = {}
    sentiment_dist = {"positive": 0, "neutral": 0, "negative": 0}

    for r in records:
        tokens = re.findall(r"\b[a-zA-Z]+\b", (r["text"] or "").lower())
        all_words.extend(tokens)

        t = r["tool"]
        per_tool.setdefault(t, {"records": 0, "words": 0})
        per_tool[t]["records"] += 1
        per_tool[t]["words"]   += len(tokens)

        s = r.get("_source", "unknown")
        per_source[s] = per_source.get(s, 0) + 1

        label = (r.get("sentiment") or {}).get("label", "neutral")
        sentiment_dist[label] = sentiment_dist.get(label, 0) + 1

    n = len(all_words)
    return {
        "total_records":          len(records),
        "total_words":            n,
        "unique_types":           len(set(all_words)),
        "type_token_ratio":       round(len(set(all_words)) / max(n, 1), 4),
        "per_tool":               per_tool,
        "per_source":             per_source,
        "sentiment_distribution": sentiment_dist,
    }


# ── Main ──────────────────────────────────────────────────
def run(mode: str = "play", limit: int = 300):
    key = os.environ.get("SERPAPI_KEY")

    if CORPUS_FILE.exists():
        CORPUS_FILE.unlink()

    all_records = []

    for tool, cfg in AI_TOOLS.items():

        # Google Play reviews
        if mode in ("play", "full"):
            recs = crawl_play(tool, cfg["play_app_id"], max_reviews=limit)
            append_jsonl(recs)
            all_records.extend(recs)
            time.sleep(1.5)

        # Google News articles
        if mode in ("articles", "full"):
            if not key:
                log.warning("SERPAPI_KEY not set — skipping articles")
            else:
                recs = crawl_articles(tool, cfg["queries"], api_key=key)
                append_jsonl(recs)
                all_records.extend(recs)
                time.sleep(2.0)

    stats = compute_stats(all_records)
    with open(OUTPUT_DIR / "stats.json", "w") as f:
        json.dump(stats, f, indent=2)

    print("\n" + "="*50)
    print("  CORPUS STATISTICS")
    print("="*50)
    print(f"  Total records : {stats['total_records']}")
    print(f"  Total words   : {stats['total_words']}")
    print(f"  Unique types  : {stats['unique_types']}")
    print(f"  TTR           : {stats['type_token_ratio']}")
    print(f"\n  Per tool:")
    for t, v in stats["per_tool"].items():
        print(f"    {t:12s}: {v['records']:>4} records | {v['words']:>6} words")
    print(f"\n  Per source:")
    for s, c in stats["per_source"].items():
        print(f"    {s:20s}: {c}")
    print(f"\n  Sentiment:")
    for label, c in stats["sentiment_distribution"].items():
        print(f"    {label:10s}: {c}")
    print("="*50)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["play","articles","full"], default="play")
    parser.add_argument("--limit", type=int, default=300)
    args = parser.parse_args()
    run(mode=args.mode, limit=args.limit)