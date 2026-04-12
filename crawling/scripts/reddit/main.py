from scrapling.fetchers import StealthyFetcher
import time
import json
import os
import datetime
from config import *

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

# ---------------------------------------
# SAVE FUNCTION
# ---------------------------------------

def save_post_jsonl(subreddit, record):
    filepath = os.path.join(DATA_DIR, f"{subreddit}.jsonl")
    with open(filepath, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

# ---------------------------------------
# HEADERS
# ---------------------------------------

HEADERS = {"User-Agent": "Mozilla/5.0"}

# ---------------------------------------
# Fetch page
# ---------------------------------------

def fetch_page(url):
    return StealthyFetcher.fetch(
        url,
        headless=True,
        network_idle=True,
        headers=HEADERS
    )

# ---------------------------------------
# NLP FORMAT
# ---------------------------------------

def format_nlp_record(subreddit, text, created_at, post_id, score=None):
    return {
        "id": post_id,
        "platform": "reddit",
        "tool": subreddit,
        "text": text,
        "created_at": created_at,
        "engagement": {
            "score": score
        },
        "sentiment": None
    }

# ---------------------------------------
# Parse post page
# ---------------------------------------

def parse_post_page(post_url):

    print("  Getting post page:", post_url)

    page = fetch_page(post_url)

    post_text = None

    post_bodies = page.css("div.usertext-body div.md")

    if post_bodies:
        first_body = post_bodies[0]
        paras = first_body.css("p")
        text_parts = [p.text for p in paras]
        joined = " ".join(text_parts).strip()

        if joined and joined not in ["[deleted]", "[removed]"]:
            post_text = joined

    comments = page.css("div.comment")

    print(f"   Found {len(comments)} comment nodes")

    results = []

    for c in comments:

        if c.attrib.get("data-type") == "more":
            continue

        class_attr = c.attrib.get("class", "")

        if "deleted" in class_attr:
            continue

        body = c.css("div.usertext-body div.md")

        if not body:
            continue

        paras = body[0].css("p")
        text_parts = [p.text for p in paras]
        text = " ".join(text_parts).strip()

        if not text or text in ["[deleted]", "[removed]"]:
            continue

        score_el = c.css("span.score")
        score = None

        time_el = c.css("time")
        comment_time = None

        if time_el:
            comment_time = time_el[0].attrib.get("datetime")

        if score_el:
            score = score_el[0].text.strip()
            score = score.replace(" points", "").replace(" point", "")

        results.append({
            "score": score,
            "time": comment_time,
            "text": text
        })

    print(f"   Extracted {len(results)} real comments")

    return {
        "post_text": post_text,
        "comments": results
    }

# ---------------------------------------
# Parse posts from subreddit page
# ---------------------------------------

def parse_posts(page):

    posts = page.css("div.thing")

    results = []
    print("Number of posts gotten", len(posts))

    for post in posts:

        if post.attrib.get("data-stickied") == "true":
            continue

        title_el = post.css("a.title")
        score_el = post.css("div.score")

        title = title_el[0].text if title_el else None
        url = title_el[0].attrib["href"] if title_el else None

        if url and url.startswith("/"):
            url = "https://old.reddit.com" + url

        score_text = score_el[0].text if score_el else None

        time_el = post.css("time")
        post_time = None

        if time_el:
            post_time = time_el[0].attrib.get("datetime")

        results.append({
            "title": title,
            "score": score_text,
            "post_url": url,
            "post_time": post_time
        })

    return results[:MAX_POSTS_PER_SUB]

# ---------------------------------------
# Next page
# ---------------------------------------

def get_next_page(page):

    next_btn = page.css("span.next-button a")

    if next_btn:
        return next_btn[0].attrib["href"]

    return None

# ---------------------------------------
# Crawl subreddit
# ---------------------------------------

def crawl_subreddit(subreddit):

    url = f"https://old.reddit.com/r/{subreddit}/"

    for i in range(PAGES_PER_SUB):

        print(f"\n Crawling r/{subreddit} page {i+1}")

        page = fetch_page(url)
        posts = parse_posts(page)

        print(f"   Found {len(posts)} posts")

        for p in posts:

            post_id = None

            if p.get("post_url") and "/comments/" in p["post_url"]:
                post_id = p["post_url"].split("/comments/")[1].split("/")[0]

            if "reddit.com" in p["post_url"]:
                p["post_url"] = p["post_url"].replace(
                    "https://www.reddit.com",
                    "https://old.reddit.com"
                )

            if "reddit.com" not in p["post_url"]:
                continue

            try:
                parsed = parse_post_page(p["post_url"])
                post_text = parsed["post_text"]
                comments = parsed["comments"]

            except Exception as e:
                print("Failed post page parse:", e)
                continue

            # ✅ SAVE POST
            if post_text:
                record = format_nlp_record(
                    subreddit=subreddit,
                    text=post_text,
                    created_at=p.get("post_time"),
                    post_id=post_id,
                    score=p.get("score")
                )
                save_post_jsonl(subreddit, record)

            # ✅ SAVE COMMENTS
            for c in comments:
                record = format_nlp_record(
                    subreddit=subreddit,
                    text=c["text"],
                    created_at=c.get("time"),
                    post_id=post_id,
                    score=c.get("score")
                )
                save_post_jsonl(subreddit, record)

            time.sleep(REQUEST_DELAY)

        url = get_next_page(page)

        if not url:
            break

        time.sleep(PAGE_DELAY)

# ---------------------------------------
# Main
# ---------------------------------------

def main():

    print("\nUsing subreddits:\n")

    subreddits = POPULAR_AI_SUBREDDITS

    for s in subreddits:
        print(" -", s)

    for sub in subreddits:

        try:
            crawl_subreddit(sub)

        except Exception as e:
            print("Failed subreddit:", sub, e)

        time.sleep(PAGE_DELAY)

# ---------------------------------------

if __name__ == "__main__":
    main()