"""
Utility functions for dataset creation such as retrieving wikipedia and wikidata items
"""
import json
import urllib.parse
import urllib.request
import pandas as pd
import time
import random
import re
import ast

WIKIPEDIA_API_URL = "https://en.wikipedia.org/w/api.php"
WIKIDATA_API_URL = "https://www.wikidata.org/w/api.php"
HEADERS = {"User-Agent": "question-classification/1.0 (carmelle.meli.songuon@eurecom.fr)"}


def get_wikidata_qids(titles):
    """Return {original_title: wikidata_qid or None} for the given Wikipedia titles."""
    qids = {}
    unique_titles = list(dict.fromkeys(titles))
    for start in range(0, len(unique_titles), 50):
        batch = unique_titles[start:start + 50]
        params = urllib.parse.urlencode({
            "action": "query",
            "format": "json",
            "redirects": 1,
            "titles": "|".join(batch),
            "prop": "pageprops",
            "ppprop": "wikibase_item",
        })
        request = urllib.request.Request(
            f"{WIKIPEDIA_API_URL}?{params}",
            headers=HEADERS
        )
        try:
            with urllib.request.urlopen(request) as response:
                query = json.load(response).get("query", {})
        except Exception as e:
            print(f"Error fetching Wikidata QIDs for batch {batch}: {e}")
            query = {}

        normalized = {n["from"]: n["to"] for n in query.get("normalized", [])}
        redirects = {r["from"]: r["to"] for r in query.get("redirects", [])}
        qid_by_page_title = {
            page["title"]: page.get("pageprops", {}).get("wikibase_item")
            for page in query.get("pages", {}).values()
        }
        for title in batch:
            resolved = redirects.get(normalized.get(title, title), normalized.get(title, title))
            qids[title] = qid_by_page_title.get(resolved)
    return qids


def get_wikidata_labels(qids):
    """Return {qid: english_label or None} for the given Wikidata QIDs."""
    labels = {}
    unique_qids = [q for q in dict.fromkeys(qids) if q]
    for start in range(0, len(unique_qids), 50):
        batch = unique_qids[start:start + 50]
        params = urllib.parse.urlencode({
            "action": "wbgetentities",
            "format": "json",
            "ids": "|".join(batch),
            "props": "labels",
            "languages": "en",
        })
        request = urllib.request.Request(
            f"{WIKIDATA_API_URL}?{params}",
            headers=HEADERS
        )
        try:
            with urllib.request.urlopen(request) as response:
                entities = json.load(response.read().decode("utf-8")).get("entities", {})
        except Exception as e:
            print(f"Error fetching Wikidata labels for batch {batch}: {e}")
            entities = {}
        for qid in batch:
            labels[qid] = entities.get(qid, {}).get("labels", {}).get("en", {}).get("value")
    return labels


def get_wikipedia_titles(qids):
    """Return {qid: wikipedia_title or None} for the given Wikidata QIDs."""
    titles = {}
    unique_qids = [q for q in dict.fromkeys(qids) if q]
    for start in range(0, len(unique_qids), 50):
        batch = unique_qids[start:start + 50]
        params = urllib.parse.urlencode({
            "action": "wbgetentities",
            "format": "json",
            "ids": "|".join(batch),
            "props": "sitelinks",
            "sitefilter": "enwiki",
        })
        request = urllib.request.Request(
            f"{WIKIDATA_API_URL}?{params}",
            headers=HEADERS
        )
        try:
            with urllib.request.urlopen(request) as response:
                entities = json.load(response.read().decode("utf-8")).get("entities", {})
        except Exception as e:
            print(f"Error fetching Wikipedia titles for batch {batch}: {e}")
            entities = {}
        for qid in batch:
            titles[qid] = entities.get(qid, {}).get("sitelinks", {}).get("enwiki", {}).get("title")
    return titles


def get_wikipedia_url(title, lang='en'):
    return f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(title)}"


def get_wikipedia_page_content(title):
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "prop": "extracts",
        "explaintext": True,
        "titles": title,
    })
    request = urllib.request.Request(
        f"{WIKIPEDIA_API_URL}?{params}",
        headers=HEADERS
    )
    try:
        with urllib.request.urlopen(request) as response:
            pages = json.load(response.read().decode("utf-8")).get("query", {}).get("pages", {})
            page = next(iter(pages.values()), {})
            content = page.get("extract")
    except Exception as e:
        print(f"Error fetching Wikipedia content for page {title}: {e}")
        content = ""
    return content

def parse_data_type(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return value
    try:
        parsed = ast.literal_eval(value)
        return parsed
    except (ValueError, SyntaxError):
        text = str(value).strip()
        if text.startswith("[") and text.endswith("]"):
            text = text[1:-1].strip()
            if not text:
                return []
            return [part.strip().strip("'\"") for part in text.split(",") if part.strip()]
        if text.startswith("{") and text.endswith("}"):
            text = text[1:-1].strip()
            if not text:
                return {}
            items = [part.strip().strip("'\"") for part in text.split(",") if part.strip()]
            result = {}
            for item in items:
                if ":" in item:
                    key, value = item.split(":", 1)
                    result[key.strip().strip("'\"")] = value.strip().strip("'\"")
            return result
    return value
    

def jsonl_2_xlsx(jsonl_file):
    df = pd.read_json(f"{jsonl_file}.jsonl", lines=True)
    df.to_excel(f"{jsonl_file}.xlsx", index=False)

def xlsx_2_jsonl(xlsx_file):
    df = pd.read_excel(f"{xlsx_file}.xlsx")
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].apply(lambda x: parse_data_type(x) if isinstance(x, str) else x)
    df.to_json(f"{xlsx_file}.jsonl", orient="records", lines=True, force_ascii=False)


# def dataset_sample(k, jsonl_file):
#     with open(f"{jsonl_file}.jsonl", "r") as f:
#         data = [json.loads(line) for line in f]
#     return random.sample(data, k)


def find_wikipedia_page(query, limit=5):
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "list": "search",
        "srsearch": query,
        "srlimit": limit
    })
    request = urllib.request.Request(
        f"{WIKIPEDIA_API_URL}?{params}",
        headers=HEADERS
    )
    try:
        with urllib.request.urlopen(request) as response:
            data = json.loads(response.read().decode("utf-8"))
            return [item["title"] for item in data["query"]["search"]]
    except Exception as e:
        print(f"Error searching Wikipedia for query '{query}': {e}")
        return []

def get_most_relevant_wikipedia_page(context, k = 3):
    sentences = re.split(r'(?<=[.!?]) +', context)
    sentences = [s[:300] for s in sentences]
    titles = {}
    for sentence in sentences:
        for title in find_wikipedia_page(sentence):
            titles[title] = titles.get(title, 0) + 1
    if not titles:
        return None
    sorted_titles = sorted(titles.items(), key=lambda x: x[1], reverse=True)
    return sorted_titles[:k]