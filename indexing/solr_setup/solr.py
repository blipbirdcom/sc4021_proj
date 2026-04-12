import os
import json
import requests
import uuid
import sys
from pathlib import Path

# ===== SET ROOT =====
ROOT = Path(__file__).resolve()
while not (ROOT / ".git").exists():
    ROOT = ROOT.parent

sys.path.append(str(ROOT))

import os
os.chdir(ROOT)


from config import SOLR_BASE, LABELED_DIR

DATA_FOLDER = LABELED_DIR

def add_field(core_name, field_name):
    print(f"Adding missing field: {field_name}")

    schema_url = f"{SOLR_BASE}/{core_name}/schema"

    # simple type inference
    if "count" in field_name:
        field_type = "pint"
    elif field_name == "sentiment_score":
        field_type = "pfloat"
    elif field_name in ["subjectivity", "polarity", "platform"]:
        field_type = "string"
    else:
        field_type = "string"
    # special case
    if field_name == "text":
        field_type = "text_general"

    payload = {
        "add-field": {
            "name": field_name,
            "type": field_type,
            "stored": True,
            "indexed": True,
            "docValues": True,  
            "multiValued": field_name == "tool"
        }
    }

    response = requests.post(schema_url, json=payload)

    if response.status_code == 200:
        print(f"Field '{field_name}' added")
    else:
        print(f" Failed to add field {field_name}")
        print(response.text)
# ================================
# CREATE CORE
# ================================
def create_collection(name):
    print(f"\nEnsuring collection exists: {name}")

    url = f"{SOLR_BASE}/admin/collections"

    # check existing collections
    status = requests.get(url, params={"action": "LIST"}).json()

    if name in status.get("collections", []):
        print(f"Collection '{name}' already exists")
        return

    # create collection
    response = requests.get(url, params={
        "action": "CREATE",
        "name": name,
        "numShards": 1,
        "replicationFactor": 1,
        "collection.configName": "_default"
    })

    if response.status_code == 200:
        print(f" Collection '{name}' created")
    else:
        print(" Failed to create collection")
        print(response.text)


# ================================
# TRANSFORM
# ================================
def transform(doc):
    return {
        "id": doc.get("id") or str(uuid.uuid4()),
        "text": doc.get("text"),
        "platform": doc.get("platform"),
        "source": doc.get("source"),
        "created_at": doc.get("created_at"),

        "tool": (
            doc.get("tool") if isinstance(doc.get("tool"), list)
            else ([doc.get("tool")] if doc.get("tool") else [])
        ),

        "like_count": doc.get("like_count") or 0,
        "retweet_count": doc.get("retweet_count") or 0,
        "reply_count": doc.get("reply_count") or 0,

        "sentiment_label": doc.get("sentiment_label"),
        "sentiment_score": doc.get("sentiment_score"),

        "subjectivity": doc.get("subjectivity"),
        "polarity": doc.get("polarity"),
    }


# ================================
# INDEX FILE
def index_file(file_path, core_name, update_url):
    print(f"\nIndexing: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    docs = []

    for doc in data:
        clean_doc = transform(doc)

        if not clean_doc["text"]:
            continue

        docs.append({"doc": clean_doc})

    if not docs:
        print("No valid documents")
        return

    payload = {"add": docs}

    while True:
        response = requests.post(update_url, json=payload)

        if response.status_code == 200:
            print(f"Success ({len(docs)} docs)")
            break

        error_text = response.text
        print(" Error detected")

        # ========================
        # PARSE UNKNOWN FIELD
        # ========================
        if "unknown field" in error_text:
            try:
                field_name = error_text.split("unknown field '")[1].split("'")[0]
                print(f"Missing field detected: {field_name}")

                add_field(core_name, field_name)

                print("Retrying indexing...")
                continue

            except:
                print("Could not parse field error")
                print(error_text)
                break
        else:
            print(" Non-schema error")
            print(error_text)
            break


# ================================
# INDEX ALL
# ================================
def index_all_files(core_name):
    update_url = f"{SOLR_BASE}/{core_name}/update"

    for file_path in DATA_FOLDER.iterdir():
        if file_path.suffix == ".json":
            index_file(file_path, core_name, update_url)

    # commit
    print("\nCommitting...")
    response = requests.get(update_url + "?commit=true")

    if response.status_code == 200:
        print("Commit successful")
    else:
        print("Commit failed")
        print(response.text)

def list_collections():
    print("\nCurrent collections:")

    url = f"{SOLR_BASE}/admin/collections"

    response = requests.get(url, params={"action": "LIST"})

    if response.status_code != 200:
        print("Failed to fetch collections")
        print(response.text)
        return

    data = response.json()
    collections = data.get("collections", [])

    if not collections:
        print("No collections found")
        return

    for i, name in enumerate(collections, 1):
        print(f"{i}. {name}")
# ================================
# MAIN INTERFACE
# ================================
def main():
    print("\n===== SOLR INDEX TOOL =====")
    print("1. List collections")
    print("2. Create new collection")
    print("3. Update existing collection")
    print("4. Delete ALL documents")
    print("5. Delete entire collection")

    choice = input("\nEnter choice: ").strip()

    if choice == "1":
        list_collections()
        return

    core_name = input("Enter core name: ").strip()

    if not core_name:
        print("Core name cannot be empty")
        return

    if choice == "2":
        create_collection(core_name)
        index_all_files(core_name)
        run_tests(core_name)

    elif choice == "3":
        print(f"\nUpdating existing collection: {core_name}")
        index_all_files(core_name)
        run_tests(core_name)

    elif choice == "4":
        delete_all_docs(core_name)

    elif choice == "5":
        confirm = input("Are you sure? (yes/no): ").lower()
        if confirm == "yes":
            delete_collection(core_name)
        else:
            print("Cancelled")

    else:
        print("❌ Invalid choice")

    print("\n DONE")
    print(f"{SOLR_BASE}/{core_name}/select")


def delete_collection(core_name):
    print(f"\n Deleting collection: {core_name}")

    url = f"{SOLR_BASE}/admin/collections"

    response = requests.get(url, params={
        "action": "DELETE",
        "name": core_name
    })

    if response.status_code == 200:
        print(f" Collection '{core_name}' deleted")
    else:
        print(" Failed to delete collection")
        print(response.text)
def delete_all_docs(core_name):
    print(f"\n Deleting ALL documents in: {core_name}")

    update_url = f"{SOLR_BASE}/{core_name}/update"

    payload = {
        "delete": {
            "query": "*:*"
        }
    }

    response = requests.post(update_url, json=payload)

    if response.status_code != 200:
        print("❌ Delete failed")
        print(response.text)
        return

    # commit deletion
    commit_res = requests.get(update_url + "?commit=true")

    if commit_res.status_code == 200:
        print(" All documents deleted")
    else:
        print(" Commit failed")
        print(commit_res.text)

def run_tests(core_name):
    print("\n===== RUNNING SOLR TESTS =====")

    base_url = f"{SOLR_BASE}/{core_name}/select"

    def query(params):
        try:
            # MATCH YOUR FLASK CONFIG
            params["defType"] = "edismax"
            params["qf"] = "text tool platform"

            res = requests.get(base_url, params=params)
            return res.json()
        except Exception as e:
            print(" Request failed:", e)
            return None

    # ================================
    # TEST 1 — Basic search
    # ================================
    print("\n[TEST 1] Basic search (edismax)")
    data = query({"q": "chatgpt", "rows": 3})

    if data and data["response"]["numFound"] > 0:
        print(f" PASS — found {data['response']['numFound']} results")
    else:
        print(" FAIL — no results (query issue)")

    # ================================
    # TEST 2 — Check fields
    # ================================
    print("\n[TEST 2] Field structure")
    data = query({"q": "*:*", "rows": 1})

    if data and data["response"]["docs"]:
        doc = data["response"]["docs"][0]

        required_fields = ["text", "platform"]  # tool optional
        missing = [f for f in required_fields if f not in doc]

        if not missing:
            print("PASS — core fields exist")
        else:
            print(" FAIL — missing fields:", missing)
    else:
        print("❌ FAIL — no documents")

    # ================================
    # TEST 3 — Platform filter
    # ================================
    print("\n[TEST 3] Filter by platform")
    data = query({
        "q": "chatgpt",
        "fq": "platform:reddit",
        "rows": 3
    })

    if data and data["response"]["numFound"] > 0:
        print("PASS — platform filter works")
    else:
        print("WARNING — no reddit results")

    # ================================
    # TEST 4 — Tool filter
    # ================================
    print("\n[TEST 4] Filter by tool")
    data = query({
        "q": "chatgpt",
        "fq": "tool:ChatGPT",
        "rows": 3
    })

    if data and data["response"]["numFound"] > 0:
        print("PASS — tool filter works")
    else:
        print("WARNING — tool field may be sparse")

    # ================================
    # TEST 5 — Numeric filter
    # ================================
    print("\n[TEST 5] Numeric filter (like_count)")
    data = query({
        "q": "chatgpt",
        "fq": "like_count:[10 TO *]",
        "rows": 3
    })

    if data and data["response"]["numFound"] > 0:
        print("PASS — numeric filtering works")
    else:
        print("WARNING — numeric filtering may not work")

    # ================================
    # TEST 6 — Sentiment fields
    # ================================
    print("\n[TEST 6] Sentiment fields")
    data = query({
        "q": "chatgpt",
        "rows": 3,
        "fl": "polarity,subjectivity,text"
    })

    if data and data["response"]["docs"]:
        doc = data["response"]["docs"][0]

        if doc.get("polarity") is not None:
            print("PASS — polarity exists")
        else:
            print(" WARNING — polarity mostly null")

    else:
        print("FAIL — no data")

    # ================================
    # TEST 7 — Facet test
    # ================================
    print("\n[TEST 7] Facet test (platform)")
    data = query({
        "q": "chatgpt",
        "facet": "true",
        "facet.field": "platform"
    })

    if data and "facet_counts" in data:
        facets = data["facet_counts"]["facet_fields"].get("platform", [])
        if facets:
            print("PASS — facets working:", facets[:4])
        else:
            print("WARNING — facet empty")
    else:
        print("FAIL — facets not working")
    # ================================
    # TEST 8 — Subjectivity filter
    # ================================
    print("\n[TEST 8] Filter by subjectivity")
    data = query({
        "q": "chatgpt",
        "fq": "subjectivity:opinionated",
        "rows": 3
    })

    if data and data["response"]["numFound"] > 0:
        print("PASS — subjectivity filter works")
    else:
        print("FAIL — subjectivity filter not working")

    # ================================
    # TEST 9 — Polarity filter
    # ================================
    print("\n[TEST 9] Filter by polarity")
    data = query({
        "q": "chatgpt",
        "fq": "polarity:negative",
        "rows": 3
    })

    if data and data["response"]["numFound"] > 0:
        print("PASS — polarity filter works")
    else:
        print("FAIL — polarity filter not working")

    print("\n===== TESTING COMPLETE =====")
# ================================
# RUN
# ================================
if __name__ == "__main__":
    main()