# AI Opinion Search Engine

This project builds a search engine for AI-related opinions collected from multiple platforms such as Reddit, Twitter/X, YouTube, and Google article sources.

It combines:

- Keyword search with Apache Solr
- Sentiment-style labeling with subjectivity and polarity fields
- Faceted filtering by platform and sentiment
- Ranking improvements with field boosts and engagement-aware boosting
- A Flask web UI for interactive exploration


## What The Project Does

The pipeline is organized around five stages:

1. Crawl or gather raw AI-related posts and articles.
2. Clean and normalize them into a shared schema.
3. Add classification labels such as `subjectivity` and `polarity`.
4. Index the labeled data into Apache Solr.
5. Search the data through a Flask UI with filters and charts.

### Refreshing the X corpus

The existing exports and Solr search work without live X credentials. TwitterAPI.io has shut down. To use paid Blipbird search in `crawling/scripts/twitter/scraper.py`, set `OPINIONS_BLIPBIRD_KEY` before loading the crawler. It takes precedence over the legacy `TWITTER_API_KEY`. Remove the new variable to restore the previous selection, or unset both to skip X requests.

Each query may read multiple pages. Billing is based on results returned before filtering or deduplication, with a minimum for empty pages. The target number of kept opinions is not a spending cap.

## Repository Structure

```text
sc4021_prog/
├── crawling/              # Data collection scripts and raw exports
├── clean_data/            # Platform-specific cleaning + schema normalization
├── preprocessing/         # Helper scripts for preparing datasets
├── classification/        # Quick labeler + notebook-based model experiments
├── final_data/            # Cleaned datasets and supporting analysis files
├── labelled_final_data/   # Cleaned datasets with subjectivity/polarity labels
├── indexing/
│   ├── solr_setup/        # Solr collection creation, indexing, smoke tests
│   └── ui/                # Flask search UI
├── config.py              # Shared project paths and Solr base URL
├── requirements.txt
└── README.md
```

## Key Components

### Search and UI

- [`indexing/ui/app.py`](indexing/ui/app.py) serves the Flask application.
- [`indexing/ui/templates/index.html`](indexing/ui/templates/index.html) renders search, filters, and results.
- [`indexing/ui/static/js/charts.js`](indexing/ui/static/js/charts.js) draws the facet charts.

Current UI features include:

- Free-text search
- Platform filtering with checkboxes
- Subjectivity and polarity filtering
- Facet visualizations for platform and polarity
- Engagement-aware ranking signals using likes, replies, and retweets

### Classification

- [`classification/quick_label.py`](classification/quick_label.py) generates a lightweight baseline label set for:
  - `subjectivity`: `neutral` vs `opinionated`
  - `polarity`: `positive`, `negative`, or `neutral`
- [`classification/classification.ipynb`](classification/classification.ipynb) contains model experimentation, including transformer-based workflows.

### Solr Indexing

- [`indexing/solr_setup/solr.py`](indexing/solr_setup/solr.py) can:
  - list collections
  - create a collection
  - auto-add missing schema fields during indexing
  - index all JSON files in `labelled_final_data/`
  - run smoke tests against the indexed collection

## Setup Guide

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd sc4021_prog
```

### 2. Create a Python environment

Using Conda:

```bash
conda create -n sc4021_proj python=3.10
conda activate sc4021_proj
pip install -r requirements.txt
```

Or using `venv`:

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Install and start Apache Solr

Download Solr 9.x from the official site:

<https://solr.apache.org/downloads.html>

Then start it:

```bash
cd /path/to/solr-9.x.x
bin/solr start
```

Check that Solr is running:

<http://localhost:8983/solr>

## Running The Project

### Option A: Use the labeled data already in the repo

If you only want to launch the search engine, you can index the existing files under `labelled_final_data/` and skip the cleaning/classification pipeline.

### Option B: Regenerate classification labels first

The quick labeler writes labeled JSON files into `labelled_final_data/`.

Important: run this script from inside the `classification/` directory because it uses relative paths.

```bash
cd classification
python quick_label.py
cd ..
```

## Create and Populate the Solr Collection

The Flask UI is currently configured to query a Solr collection named `final_index`.

Run the Solr helper:

```bash
python indexing/solr_setup/solr.py
```

Then choose:

1. `2` to create a new collection
2. enter `final_index` as the core/collection name

The script will:

- create the collection if needed
- index every `.json` file in `labelled_final_data/`
- add missing schema fields automatically
- commit the index
- run a small set of Solr smoke tests

If `final_index` already exists, run the script again and choose option `3` to update the existing collection.

## Run the Flask App

From the repository root:

```bash
python indexing/ui/app.py
```

Open:

<http://127.0.0.1:5000>

## Search Behavior

The current Solr query in the Flask app uses `edismax` with field boosts:

```text
qf = text^2 tool^1 platform^0.5
```

It also applies a boost function based on engagement fields:

```text
sum(
  log(sum(def(like_count,0),1)),
  log(sum(def(reply_count,0),1)),
  log(sum(def(retweet_count,0),1))
)
```

In practice, this means:

- matches in `text` are most important
- `tool` and `platform` still contribute to ranking
- highly engaged posts can surface higher in results

## Data Notes

- `final_data/` stores cleaned datasets and supporting raw/EDA files.
- `labelled_final_data/` stores the same datasets after subjectivity/polarity labeling.
- Some cleaning scripts in `clean_data/` are platform-specific and intended for rebuilding datasets from raw exports.

## Current Feature Summary

- Keyword-based AI opinion search
- Solr-backed retrieval and faceting
- Platform filters for Reddit, Twitter, YouTube, and Google
- Sentiment-oriented filters using `subjectivity` and `polarity`
- Flask UI with summary charts
- Baseline heuristic labeling plus notebook-based model experimentation

## Troubleshooting

### The UI shows no results

Check these first:

- Solr is running on `http://localhost:8983`
- the collection name is `final_index`
- documents were indexed successfully

You can verify Solr manually at:

<http://localhost:8983/solr/final_index/select?q=*:*&rows=5&wt=json>

### I used a different Solr collection name

Update `SOLR_URL` in [`indexing/ui/app.py`](indexing/ui/app.py) to point to your collection.

### Classification script cannot find the input files

Run `quick_label.py` from inside the `classification/` folder, not from an arbitrary working directory.

## Suggested End-to-End Workflow

```text
raw data -> clean_data/ -> final_data/ -> classification/quick_label.py
-> labelled_final_data/ -> indexing/solr_setup/solr.py -> indexing/ui/app.py
```
