from pathlib import Path

def get_project_root():
    path = Path(__file__).resolve().parent
    
    while not (path / ".git").exists():
        if path.parent == path:
            raise Exception("Project root not found (.git not found)")
        path = path.parent
    
    return path

BASE_DIR = get_project_root()

# Directories
DATA_DIR = BASE_DIR / "final_data"
LABELED_DIR = BASE_DIR / "labelled_final_data"

CRAWL_DIR = BASE_DIR / "crawling"
PREPROCESS_DIR = BASE_DIR / "preprocessing"
INDEX_DIR = BASE_DIR / "indexing"
CLASSIFY_DIR = BASE_DIR / "classification"

SOLR_BASE = "http://localhost:8983/solr"