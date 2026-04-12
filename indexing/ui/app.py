from flask import Flask, request, render_template
import requests
import time
from datetime import datetime

app = Flask(__name__)

SOLR_URL = "http://localhost:8983/solr/final_index/select"
ROWS_PER_PAGE = 10


def parse_facets(facet_list):
    if not isinstance(facet_list, list):
        return []

    pairs = []
    for i in range(0, len(facet_list) - 1, 2):
        pairs.append((facet_list[i], facet_list[i + 1]))
    return pairs


def simplify(doc):
    clean = {}
    for k, v in doc.items():
        if isinstance(v, list) and len(v) == 1:
            clean[k] = v[0]
        else:
            clean[k] = v
    return clean


def default_template_context():
    return {
        "results": None,
        "duration": 0,
        "total": 0,
        "solr_time": 0,
        "page": 1,
        "rows": ROWS_PER_PAGE,
        "total_pages": 0,
        "platform_facets": [],
        "polarity_facets": [],
        "subjectivity_facets": [],
        "tool_facets": [],
        "selected_query": "",
        "selected_platform": "",
        "selected_tool": "",
        "selected_polarity": "",
        "selected_subjectivity": "",
        "selected_start_date": "",
        "selected_end_date": "",
        "selected_sort": "relevance",
        "error_message": None,
    }


def parse_page(value):
    try:
        page = int(value)
    except (TypeError, ValueError):
        return 1
    return max(page, 1)


def get_request_filters(args):
    return {
        "query": (args.get("q") or "").strip(),
        "page": parse_page(args.get("page", 1)),
        "platform": (args.get("platform") or "").strip(),
        "tool": (args.get("tool") or "").strip(),
        "polarity": (args.get("polarity") or "").strip(),
        "subjectivity": (args.get("subjectivity") or "").strip(),
        "start_date": (args.get("start_date") or "").strip(),
        "end_date": (args.get("end_date") or "").strip(),
        "sort": (args.get("sort") or "relevance").strip() or "relevance",
    }


def to_solr_date(value, end_of_day=False):
    try:
        parsed_date = datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError):
        return None

    time_suffix = "23:59:59Z" if end_of_day else "00:00:00Z"
    return f"{parsed_date.strftime('%Y-%m-%d')}T{time_suffix}"


def to_solr_date_range(start_date, end_date):
    start_value = to_solr_date(start_date, end_of_day=False) if start_date else None
    end_value = to_solr_date(end_date, end_of_day=True) if end_date else None

    if not start_value and not end_value:
        return None

    return f"created_at:[{start_value or '*'} TO {end_value or '*'}]"


def solr_escape_term(value):
    return value.replace("\\", "\\\\").replace('"', '\\"')


def build_filter_queries(filters):
    filter_queries = []

    if filters["platform"]:
        filter_queries.append(f'platform:"{solr_escape_term(filters["platform"])}"')

    if filters["tool"]:
        escaped_tool = solr_escape_term(filters["tool"])
        filter_queries.append(f'tool:"{escaped_tool}"')

    if filters["polarity"]:
        filter_queries.append(f'polarity:"{solr_escape_term(filters["polarity"])}"')

    if filters["subjectivity"]:
        filter_queries.append(f'subjectivity:"{solr_escape_term(filters["subjectivity"])}"')

    date_range = to_solr_date_range(filters["start_date"], filters["end_date"])
    if date_range:
        filter_queries.append(date_range)

    return filter_queries


def build_sort_param(selected_sort):
    sort_map = {
        "newest": "created_at desc",
        "oldest": "created_at asc",
        "most_liked": "like_count desc",
        "most_engaged": "like_count desc,reply_count desc,retweet_count desc",
    }
    return sort_map.get(selected_sort)


def parse_facet_field(facet_fields, field_name):
    raw_values = facet_fields.get(field_name, [])
    if not isinstance(raw_values, list):
        return []
    return parse_facets(raw_values)


def extract_facet_context(data):
    facet_counts = data.get("facet_counts", {})
    if not isinstance(facet_counts, dict):
        facet_counts = {}

    facet_fields = facet_counts.get("facet_fields", {})
    if not isinstance(facet_fields, dict):
        facet_fields = {}

    return {
        "platform_facets": parse_facet_field(facet_fields, "platform"),
        "polarity_facets": parse_facet_field(facet_fields, "polarity"),
        "subjectivity_facets": parse_facet_field(facet_fields, "subjectivity"),
        "tool_facets": parse_facet_field(facet_fields, "tool"),
    }


def load_home_facets():
    params = {
        "q": "*:*",
        "rows": 0,
        "wt": "json",
        "facet": "true",
        "facet.field": ["platform", "polarity", "subjectivity", "tool"],
    }

    try:
        response = requests.get(SOLR_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except (requests.exceptions.RequestException, ValueError):
        return {}

    return extract_facet_context(data)


def build_template_context(filters):
    context = default_template_context()
    context.update(
        {
            "page": filters["page"],
            "selected_query": filters["query"],
            "selected_platform": filters["platform"],
            "selected_tool": filters["tool"],
            "selected_polarity": filters["polarity"],
            "selected_subjectivity": filters["subjectivity"],
            "selected_start_date": filters["start_date"],
            "selected_end_date": filters["end_date"],
            "selected_sort": filters["sort"],
        }
    )
    return context


@app.route("/", methods=["GET"])
def home():
    context = default_template_context()
    context.update(load_home_facets())
    return render_template("index.html", **context)


@app.route("/search", methods=["GET"])
def search():
    # Parameter reading
    filters = get_request_filters(request.args)
    query = filters["query"]
    context = build_template_context(filters)

    if not query:
        return render_template("index.html", **context)

    page = filters["page"]
    rows = ROWS_PER_PAGE
    start = (page - 1) * rows

    # Filter construction
    filter_queries = build_filter_queries(filters)

    # Sort handling
    sort_param = build_sort_param(filters["sort"])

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
        "facet.field": ["platform", "polarity", "subjectivity", "tool"],
    }

    if filter_queries:
        params["fq"] = filter_queries

    if sort_param:
        params["sort"] = sort_param

    # Solr request
    start_time = time.time()
    try:
        response = requests.get(SOLR_URL, params=params, timeout=10)
        response.raise_for_status()
        duration = time.time() - start_time
        data = response.json()
    except requests.exceptions.RequestException:
        context.update(
            {
                "results": [],
                "duration": time.time() - start_time,
                "error_message": "Unable to reach Solr right now. Please try again shortly.",
            }
        )
        return render_template("index.html", **context)
    except ValueError:
        context.update(
            {
                "results": [],
                "duration": time.time() - start_time,
                "error_message": "Received an invalid response from Solr.",
            }
        )
        return render_template("index.html", **context)

    # Response parsing
    response_data = data.get("response")
    if not isinstance(response_data, dict):
        context.update(
            {
                "results": [],
                "duration": duration,
                "error_message": "Solr returned an unexpected response format.",
            }
        )
        return render_template("index.html", **context)

    raw_results = response_data.get("docs", [])
    if not isinstance(raw_results, list):
        raw_results = []

    results = [simplify(doc) for doc in raw_results if isinstance(doc, dict)]
    total = response_data.get("numFound", 0)
    if not isinstance(total, int):
        total = 0

    response_header = data.get("responseHeader", {})
    solr_time = response_header.get("QTime", 0) if isinstance(response_header, dict) else 0
    if not isinstance(solr_time, (int, float)):
        solr_time = 0

    facet_context = extract_facet_context(data)

    total_pages = (total + rows - 1) // rows

    # Template rendering
    context.update(
        {
            "results": results,
            "duration": duration,
            "total": total,
            "solr_time": solr_time,
            "page": page,
            "rows": rows,
            "total_pages": total_pages,
        }
    )
    context.update(facet_context)
    return render_template("index.html", **context)


if __name__ == "__main__":
    app.run(debug=True)
