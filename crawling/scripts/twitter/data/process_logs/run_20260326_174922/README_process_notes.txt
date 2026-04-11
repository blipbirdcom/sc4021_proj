Process Logger Output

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
