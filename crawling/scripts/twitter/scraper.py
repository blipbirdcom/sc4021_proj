import time
import requests
from collections import Counter

from config import BASE_URL, HEADERS
from filters import keep_tweet
from helpers import extract_image_urls, detect_tools, normalize_text_for_dedup, is_near_duplicate
from storage import save_progress


MAX_ZERO_KEEP_BATCHES = 3
MAX_DUP_HEAVY_BATCHES = 3
DUP_RATIO_THRESHOLD = 0.7


def search_tweets(query, target, all_results, seen_ids, seen_norm, rejection_counter, process_logger):
    if not HEADERS.get("X-API-Key"):
        print("Skipping X search: no API key configured.")
        return
    cursor = ""
    seen_cursors = set()

    zero_keep_streak = 0
    dup_heavy_streak = 0
    batch_num = 0

    print(f"\nQuery: {query}")

    while True:
        current_count = sum(1 for r in all_results if r["query"] == query)
        remaining = max(0, target - current_count)
        pct = (current_count / target * 100) if target else 0

        print(
            f"Progress for this query: {current_count}/{target} kept "
            f"({pct:.1f}%) | {remaining} left | overall total: {len(all_results)}"
        )

        if current_count >= target:
            print("Target reached for this query.")
            break

        params = {
            "query": query,
            "queryType": "Latest",
            "cursor": cursor,
        }

        try:
            resp = requests.get(BASE_URL, headers=HEADERS, params=params, timeout=15, allow_redirects=False)
            if resp.status_code != 200:
                print(f"Search stopped: HTTP {resp.status_code}")
                break
            data = resp.json()
        except Exception as e:
            print(f"Request error: {e}")
            break

        tweets = data.get("tweets", [])
        if not tweets:
            print("No more tweets.")
            break

        batch_num += 1
        batch_counter = Counter()
        batch_kept = 0
        batch_fetched = len(tweets)

        for t in tweets:
            tid = t.get("id", "")
            text = t.get("text", "").strip()

            if not tid or tid in seen_ids:
                rejection_counter["duplicate_id"] += 1
                batch_counter["duplicate_id"] += 1
                process_logger.log_rejected(t, query, "duplicate_id")
                continue

            keep, reason = keep_tweet(text)
            if not keep:
                rejection_counter[reason] += 1
                batch_counter[reason] += 1
                process_logger.log_rejected(
                    t,
                    query,
                    reason,
                    normalized_text=normalize_text_for_dedup(text)
                )
                continue

            norm = normalize_text_for_dedup(text)
            if is_near_duplicate(norm, seen_norm):
                rejection_counter["near_duplicate_text"] += 1
                batch_counter["near_duplicate_text"] += 1
                process_logger.log_rejected(
                    t,
                    query,
                    "near_duplicate_text",
                    normalized_text=norm
                )
                continue

            seen_ids.add(tid)
            seen_norm.add(norm)

            tools = detect_tools(text)
            image_urls = extract_image_urls(t)

            process_logger.log_kept(
                t,
                query,
                normalized_text=norm,
                tools=tools
            )

            all_results.append({
                "id": tid,
                "author": t.get("author", {}).get("userName", ""),
                "text": text,
                "created_at": t.get("createdAt", ""),
                "like_count": t.get("likeCount", 0),
                "retweet_count": t.get("retweetCount", 0),
                "reply_count": t.get("replyCount", 0),
                "tools": tools,
                "query": query,
                "image_urls": image_urls
            })

            batch_kept += 1

        print(f"Total collected: {len(all_results)}")

        current_count = sum(1 for r in all_results if r["query"] == query)
        remaining = max(0, target - current_count)
        pct = (current_count / target * 100) if target else 0

        print(
            f"Query progress after batch: {current_count}/{target} kept "
            f"({pct:.1f}%) | {remaining} left"
        )

        batch_rejected = batch_fetched - batch_kept
        dup_count = batch_counter["duplicate_id"] + batch_counter["near_duplicate_text"]
        dup_ratio = (dup_count / batch_fetched) if batch_fetched else 0

        print(
            f"Batch {batch_num}: fetched={batch_fetched} | kept={batch_kept} | "
            f"rejected={batch_rejected} | duplicates={dup_count} ({dup_ratio:.1%})"
        )
        print("Batch rejection reasons:", batch_counter.most_common(8))
        print("Top rejection reasons overall:", rejection_counter.most_common(8))

        save_progress(all_results)

        # ---- Early stop logic ----
        if batch_kept == 0:
            zero_keep_streak += 1
        else:
            zero_keep_streak = 0

        if dup_ratio >= DUP_RATIO_THRESHOLD:
            dup_heavy_streak += 1
        else:
            dup_heavy_streak = 0

        if zero_keep_streak >= MAX_ZERO_KEEP_BATCHES:
            print(
                f"Stopping query early: {MAX_ZERO_KEEP_BATCHES} consecutive batches "
                f"with zero kept tweets."
            )
            break

        if dup_heavy_streak >= MAX_DUP_HEAVY_BATCHES:
            print(
                f"Stopping query early: duplicate-heavy batches reached "
                f"{MAX_DUP_HEAVY_BATCHES} in a row (threshold {DUP_RATIO_THRESHOLD:.0%})."
            )
            break

        if not data.get("has_next_page"):
            print("Reached last page.")
            break

        cursor = data.get("next_cursor", "")
        if not isinstance(cursor, str) or not cursor or cursor in seen_cursors:
            print("Missing or repeated search cursor. Stopping this query.")
            break
        seen_cursors.add(cursor)
        time.sleep(0.5)