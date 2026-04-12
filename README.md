# SC4021 Project

Flask + Apache Solr search interface for exploring opinions and discussions about AI tools across multiple sources.

This README focuses on the practical setup flow after `git clone`, including:

- Python environment setup
- Apache Solr setup
- Index creation
- Running the Flask UI
- Optional data preparation / refresh steps

## Prerequisites

Install these first:

1. `git`
2. `python3`
3. `pip`
4. Java
5. Apache Solr

Notes:

- Solr requires Java. Use a Java version supported by the Solr release you install.
- This project expects Solr to be running at `http://localhost:8983/solr`.
- The Flask app uses the collection name `final_index`.

Official Solr references:

- Downloads: https://solr.apache.org/downloads.html
- Solr control script reference: https://solr.apache.org/guide/solr/latest/deployment-guide/solr-control-script-reference.html
- Installation / production guide: https://solr.apache.org/guide/solr/latest/deployment-guide/taking-solr-to-production.html

## Quick Start

If you just want to run the project locally with the data already in the repo, follow these steps.

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd sc4021_proj
```

### 2. Create and activate a Python virtual environment

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Install and start Solr

You have two practical options.

#### Option A: Local Solr install

1. Download a Solr binary release from the official downloads page.
2. Extract it.
3. Start Solr on port `8983`.

Typical local start command:

```bash
bin/solr start -p 8983
```

To verify Solr is running, open:

```text
http://localhost:8983/solr
```

#### Option B: Solr as a service

If you prefer a service install, follow the official installation guide. A typical service install flow from the Solr docs is:

```bash
tar xzf solr-<VERSION>.tgz solr-<VERSION>/bin/install_solr_service.sh --strip-components=2
sudo bash ./install_solr_service.sh solr-<VERSION>.tgz
```

After install, check status:

```bash
sudo service solr status
```

## 5. Create and index the Solr collection

This project includes an interactive indexing script.

From the project root:

```bash
python3 indexing/solr_setup/solr.py
```

You will see this menu:

```text
1. List collections
2. Create new collection
3. Update existing collection
4. Delete ALL documents
5. Delete entire collection
```

Recommended first-time flow:

1. Choose `2`
2. Enter collection name: `final_index`

What this does:

- creates the Solr collection if needed
- indexes all `*.json` files in `final_data/`
- auto-adds missing schema fields when Solr reports them
- commits the indexed documents
- runs built-in Solr tests

After indexing, the search endpoint used by the app is:

```text
http://localhost:8983/solr/final_index/select
```

## 6. Run the Flask app

From the project root:

```bash
python3 indexing/ui/app.py
```

Then open:

```text
http://127.0.0.1:5000
```

## Expected First Run

If setup is successful:

- the home page loads at `http://127.0.0.1:5000`
- platform/tool dropdown options are populated from Solr facets
- searches like `chatgpt` return results
- pagination and sorting work

## Common Development Workflow

After the initial setup, the normal workflow is:

1. Start Solr
2. Reindex if data changed
3. Start Flask

Example:

```bash
# terminal 1
python3 indexing/solr_setup/solr.py

# terminal 2
python3 indexing/ui/app.py
```

## Reindexing After Data Changes

If you change any files under `final_data/`, update the Solr index:

```bash
python3 indexing/solr_setup/solr.py
```

Then choose:

- `3` to update existing collection
- collection name: `final_index`

## Optional: Data Preparation Pipeline

This section is only needed if you want to regenerate or refresh the cleaned JSON files.

For most users, you can skip this because the repo already contains cleaned files in `final_data/`.

### A. Clean raw source data

Available cleaning scripts:

- `clean_data/reddit_clean.py`
- `clean_data/twitter_clean.py`
- `clean_data/ytube_clean.py`
- `clean_data/GA_clean.py`

These scripts read raw files from the `final_data/*_raw/` folders and write cleaned JSON files back into `final_data/`.

Run them from their directory or from the project root, for example:

```bash
python3 clean_data/reddit_clean.py
python3 clean_data/twitter_clean.py
python3 clean_data/ytube_clean.py
python3 clean_data/GA_clean.py
```

### B. Prepare unlabeled data pool

If you are working with manual labels and need to remove overlaps from the unlabeled pool:

```bash
python3 preprocessing/combine.py
```

This script uses:

- `final_data/manual_label_data/eval.csv`
- the cleaned JSON files in `final_data/`

It produces:

- `final_data/manual_label_data/unlabeled_data.json`
- `final_data/manual_label_data/missing.json`
- `final_data/manual_label_data/duplicates_from_eval.json`

### C. Merge labels back into the cleaned JSON files

To merge labels from `eval.csv` into the cleaned dataset:

```bash
python3 preprocessing/fix_data.py
```

What this currently does:

- reads `final_data/manual_label_data/eval.csv`
- normalizes text for matching
- merges `subjectivity` and `polarity` into matching JSON records in `final_data/`
- prints a summary of matched and unmatched labeled texts

Important limitation:

- this only merges labels found in `eval.csv`
- it does not classify the entire corpus
- if you want full polarity/subjectivity coverage, you still need full-model predictions written back into `final_data/`

### D. Reindex after merging labels

After updating the JSON files, reindex Solr:

```bash
python3 indexing/solr_setup/solr.py
```

Choose:

- `3` Update existing collection
- collection name: `final_index`

## Solr Test Checks

The indexing script automatically runs a small test suite after indexing.

It checks:

- basic search
- required fields
- platform filter
- tool filter
- numeric filtering
- sentiment field presence
- platform facets
- subjectivity filter
- polarity filter

If polarity/subjectivity tests fail, the most likely cause is missing labels in `final_data`, not broken Flask UI code.

## App Behavior Summary

The Flask app:

- loads facet values on `/` from Solr
- queries Solr at `http://localhost:8983/solr/final_index/select`
- supports:
  - full-text search
  - platform filter
  - tool filter
  - polarity filter
  - subjectivity filter
  - date range filter
  - sorting
  - pagination
  - facet display

## Troubleshooting

### Solr is not running

Symptoms:

- home page loads without facet values
- searches fail with an error message
- indexing script cannot connect

Check:

```bash
curl http://localhost:8983/solr
```

If Solr is down, start it first.

### `final_index` does not exist

Symptoms:

- Flask app runs, but search errors out
- Solr endpoint returns collection not found

Fix:

```bash
python3 indexing/solr_setup/solr.py
```

Choose `2` and create `final_index`.

### Search returns no results

Check these in order:

1. Solr is running
2. `final_index` exists
3. data was indexed successfully
4. the collection contains documents

Quick Solr check in browser:

```text
http://localhost:8983/solr/final_index/select?q=*:*&rows=5&wt=json
```

### Polarity and subjectivity filters are empty

This usually means the indexed documents do not contain `polarity` and `subjectivity` values yet.

What to do:

1. run `python3 preprocessing/fix_data.py`
2. reindex Solr
3. test again

If counts are still very low, that means only the manually labeled subset was merged. Full coverage requires classifier predictions for the entire dataset.

### Python command not found

Use:

```bash
python3
```

instead of:

```bash
python
```

### Flask module not found

Make sure your virtual environment is activated and dependencies are installed:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

## Minimal End-to-End Setup Checklist

If you want the shortest possible path:

1. `git clone <repo-url>`
2. `cd sc4021_proj`
3. `python3 -m venv .venv`
4. `source .venv/bin/activate`
5. `pip install -r requirements.txt`
6. install and start Solr on port `8983`
7. `python3 indexing/solr_setup/solr.py`
8. choose `2`, collection name `final_index`
9. `python3 indexing/ui/app.py`
10. open `http://127.0.0.1:5000`

## Notes

- The current UI is designed to degrade gracefully if some analytics fields are missing.
- The repo already includes cleaned data, so you do not need to rerun cleaning scripts just to demo the app.
- Full sentiment analytics depend on having `subjectivity` and `polarity` labels populated in the indexed JSON files.
