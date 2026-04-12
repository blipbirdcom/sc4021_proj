from flask import Flask, request, render_template
import requests
import time
from datetime import datetime

app = Flask(__name__)

SOLR_URL = "http://localhost:8983/solr/final_index/select"


def parse_facets(facet_list):
    return [(facet_list[i], facet_list[i + 1]) for i in range(0, len(facet_list), 2)]


def simplify(doc):
    clean = {}
    for k, v in doc.items():
        if isinstance(v, list) and len(v) == 1:
            clean[k] = v[0]
        else:
            clean[k] = v
    return clean


@app.route("/", methods=["GET"])
def home():
    return render_template(
        "index.html",
        results=None,
        page=1,
        rows=10,
        total=0,
        total_pages=0,
        duration=0,
        solr_time=0,
        platform_facets=[],
        subjectivity_facets=[],
        polarity_facets=[],
        min_date=None,
        max_date=None,
        selected_platforms=[]
    )


@app.route("/search", methods=["GET"])
def search():
    query = request.args.get("q")
    subjectivity = request.args.get("subjectivity")
    polarity = request.args.get("polarity")
    selected_platforms = request.args.getlist("platform")

    if not query:
        return render_template(
            "index.html",
            results=None,
            page=1,
            rows=10,
            total=0,
            total_pages=0,
            duration=0,
            solr_time=0,
            platform_facets=[],
            subjectivity_facets=[],
            polarity_facets=[],
            min_date=None,
            max_date=None,
            selected_platforms=selected_platforms
        )

    page = int(request.args.get("page", 1))
    rows = 10
    start = (page - 1) * rows

    fq = []

    if subjectivity:
        fq.append(f"subjectivity:{subjectivity}")

    if polarity:
        fq.append(f"polarity:{polarity}")

    if selected_platforms:
        platform_filter = " OR ".join([f'platform:"{p}"' for p in selected_platforms])
        fq.append(f"({platform_filter})")

    params = {
        "q": query,
        "defType": "edismax",
        "qf": "text^2 tool^1 platform^0.5",
        "bf": "sum(log(sum(def(like_count,0),1)),log(sum(def(reply_count,0),1)),log(sum(def(retweet_count,0),1)))",
        "fl": "*,score",
        "wt": "json",
        "rows": rows,
        "start": start,
        "facet": "true",
        "facet.field": ["platform", "subjectivity", "polarity"],
        "fq": fq
    }

    start_time = time.time()
    response = requests.get(SOLR_URL, params=params)
    duration = time.time() - start_time

    data = response.json()

    if "response" not in data:
        return f"Solr error: {data}"

    raw_results = data["response"]["docs"]
    results = [simplify(doc) for doc in raw_results]

    total = data["response"]["numFound"]
    solr_time = data["responseHeader"]["QTime"]

    facet_data = data.get("facet_counts", {}).get("facet_fields", {})
    platform_facets = parse_facets(facet_data.get("platform", []))
    subjectivity_facets = parse_facets(facet_data.get("subjectivity", []))
    polarity_facets = parse_facets(facet_data.get("polarity", []))

    dates = []
    for doc in raw_results:
        d = doc.get("created_at")
        if d:
            try:
                if isinstance(d, list):
                    d = d[0]
                dates.append(datetime.fromisoformat(d.replace("Z", "")))
            except:
                pass

    min_date = min(dates).strftime("%Y-%m-%d") if dates else None
    max_date = max(dates).strftime("%Y-%m-%d") if dates else None

    total_pages = (total + rows - 1) // rows

    return render_template(
        "index.html",
        results=results,
        duration=duration,
        total=total,
        solr_time=solr_time,
        page=page,
        rows=rows,
        total_pages=total_pages,
        platform_facets=platform_facets,
        subjectivity_facets=subjectivity_facets,
        polarity_facets=polarity_facets,
        min_date=min_date,
        max_date=max_date,
        selected_platforms=selected_platforms
    )


if __name__ == "__main__":
    app.run(debug=True)