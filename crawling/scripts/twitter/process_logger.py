import json
from datetime import datetime
from pathlib import Path


class ProcessLogger:
    def __init__(self, base_dir):
        self.base_dir = Path(base_dir)
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_dir = self.base_dir / f"run_{self.run_id}"
        self.run_dir.mkdir(parents=True, exist_ok=True)

        self.kept_path = self.run_dir / "kept_tweets.jsonl"
        self.rejected_path = self.run_dir / "rejected_tweets.jsonl"
        self.summary_path = self.run_dir / "process_summary.json"
        self.readme_path = self.run_dir / "README_process_notes.txt"

        self.kept_count = 0
        self.rejected_count = 0
        self.rejection_reasons = {}
        self.queries_seen = set()

        self._write_readme()

    def _write_readme(self):
        notes = """Process Logger Output

This folder stores one scraping run.

Files:
- kept_tweets.jsonl
  One JSON object per kept tweet.

- rejected_tweets.jsonl
  One JSON object per rejected tweet, including rejection reason.

- process_summary.json
  Run-level summary including counts and metadata.

Useful fields:
- tweet_url:
  Direct URL to revisit the tweet later.

- normalized_text:
  Cleaned text used for near-duplicate checks.

- reason:
  Why a tweet was rejected.

- query:
  The search query that retrieved the tweet.

JSONL format:
Each line is a standalone JSON object, which is easier to inspect and append during scraping.
"""
        self.readme_path.write_text(notes, encoding="utf-8")

    def _safe_author(self, tweet: dict) -> str:
        author = tweet.get("author", {})
        return author.get("userName", "") or author.get("username", "") or ""

    def _tweet_url(self, tweet: dict) -> str:
        tweet_id = tweet.get("id", "")
        author = self._safe_author(tweet)
        if tweet_id and author:
            return f"https://x.com/{author}/status/{tweet_id}"
        return ""

    def _base_record(self, tweet: dict, query: str, normalized_text: str = "") -> dict:
        author = self._safe_author(tweet)

        return {
            "id": tweet.get("id", ""),
            "author": author,
            "tweet_url": self._tweet_url(tweet),
            "query": query,
            "text": tweet.get("text", "").strip(),
            "normalized_text": normalized_text,
            "created_at": tweet.get("createdAt", ""),
            "like_count": tweet.get("likeCount", 0),
            "retweet_count": tweet.get("retweetCount", 0),
            "reply_count": tweet.get("replyCount", 0),
            "lang": tweet.get("lang", ""),
            "source": tweet.get("source", ""),
            "bookmark_count": tweet.get("bookmarkCount", 0),
            "view_count": tweet.get("viewCount", 0),
            "quote_count": tweet.get("quoteCount", 0),
            "scraped_at": datetime.now().isoformat(),
        }

    def _append_jsonl(self, path: Path, record: dict):
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def log_kept(self, tweet: dict, query: str, normalized_text: str = "", tools=None):
        self.queries_seen.add(query)
        self.kept_count += 1

        record = self._base_record(tweet, query, normalized_text=normalized_text)
        record.update({
            "status": "kept",
            "reason": "keep",
            "tools": tools or [],
        })

        self._append_jsonl(self.kept_path, record)

    def log_rejected(self, tweet: dict, query: str, reason: str, normalized_text: str = ""):
        self.queries_seen.add(query)
        self.rejected_count += 1
        self.rejection_reasons[reason] = self.rejection_reasons.get(reason, 0) + 1

        record = self._base_record(tweet, query, normalized_text=normalized_text)
        record.update({
            "status": "rejected",
            "reason": reason,
        })

        self._append_jsonl(self.rejected_path, record)

    def save_summary(self, total_results: int, extra: dict | None = None) -> dict:
        summary = {
            "run_id": self.run_id,
            "run_dir": str(self.run_dir),
            "generated_at": datetime.now().isoformat(),
            "kept_count": self.kept_count,
            "rejected_count": self.rejected_count,
            "total_logged": self.kept_count + self.rejected_count,
            "total_results_saved": total_results,
            "unique_queries_seen": len(self.queries_seen),
            "queries_seen": sorted(self.queries_seen),
            "rejection_reasons": dict(sorted(self.rejection_reasons.items(), key=lambda x: (-x[1], x[0]))),
            "files": {
                "kept_tweets_jsonl": str(self.kept_path),
                "rejected_tweets_jsonl": str(self.rejected_path),
                "summary_json": str(self.summary_path),
                "readme_txt": str(self.readme_path),
            }
        }

        if extra:
            summary["extra"] = extra

        with open(self.summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

        return summary