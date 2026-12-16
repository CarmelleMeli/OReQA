#!/usr/bin/env python3
"""
Retrieve plain text content of Wikipedia pages from their titles,
save each page in a .txt file (normalized name) and produce a
JSON mapping file {original_title: filename.txt}.

Dependencies: pip install requests

"""

import hashlib
import json
import re
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter

API_URL = f"https://en.wikipedia.org/w/api.php"
OUTPUT_DIR = Path("../data/wiki_pages")
MAPPING_FILE = Path("../data/wiki_pages/title_to_filename.json")

USER_AGENT = "question-classification/1.0 (carmelle.meli.songuon@eurecom.fr)"

MAX_WORKERS = 5
MIN_INTERVAL = 0.05
MAX_RETRIES = 6
TIMEOUT = 30

class RateLimiter:

    def __init__(self, min_interval: float):
        self.min_interval = min_interval
        self._lock = threading.Lock()
        self._next_allowed = 0.0

    def wait(self):
        with self._lock:
            now = time.monotonic()
            sleep_for = self._next_allowed - now
            self._next_allowed = max(now, self._next_allowed) + self.min_interval
        if sleep_for > 0:
            time.sleep(sleep_for)


limiter = RateLimiter(MIN_INTERVAL)

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
adapter = HTTPAdapter(pool_connections=MAX_WORKERS, pool_maxsize=MAX_WORKERS)
session.mount("https://", adapter)


def normalize_filename(title: str, max_len: int = 150) -> str:
    """ normalize the filename for English Wikipedia pages 
        (remove punctuation, replace spaces with underscores)
    """
    name = unicodedata.normalize("NFC", title).strip()
    # garde uniquement lettres, chiffres, espaces, tirets et underscores
    name = re.sub(r"[^\w\s-]", "", name, flags=re.UNICODE)
    name = re.sub(r"[\s-]+", "_", name).strip("_")
    return (name or "page")[:max_len]


def build_unique_filenames(titles):
    """Avoids collisions by adding a short hash if necessary
    """
    mapping, used = {}, set()
    for title in sorted(titles):
        base = normalize_filename(title)
        fname = f"{base}.txt"
        if fname.lower() in used:
            digest = hashlib.md5(title.encode("utf-8")).hexdigest()[:6]
            fname = f"{base}_{digest}.txt"
        used.add(fname.lower())
        mapping[title] = fname
    return mapping


def fetch_page_text(title: str):
    """Returns the plain text of the page, or None if it doesn't exist."""
    params = {
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "prop": "extracts",
        "explaintext": 1,
        "redirects": 1,
        "titles": title,
        "maxlag": 5,
    }

    for attempt in range(MAX_RETRIES):
        limiter.wait()
        try:
            resp = session.get(API_URL, params=params, timeout=TIMEOUT)
        except requests.RequestException:
            time.sleep(2 ** attempt)
            continue

        if resp.status_code in (429, 503):
            retry_after = resp.headers.get("Retry-After")
            wait = int(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
            time.sleep(wait)
            continue

        if resp.status_code == 403:
            raise RuntimeError(
                "403 Forbidden: check your User-Agent (it must be explicit)."
            )

        if resp.status_code != 200:
            time.sleep(2 ** attempt)
            continue

        data = resp.json()

        # maxlag error returned by the API
        if data.get("error", {}).get("code") == "maxlag":
            time.sleep(5)
            continue

        pages = data.get("query", {}).get("pages", [])
        if not pages or pages[0].get("missing"):
            return None
        return pages[0].get("extract", "")

    raise RuntimeError(f"Failed after {MAX_RETRIES} attempts for: {title}")


def process_title(title: str, filename: str):
    path = OUTPUT_DIR / filename
    if path.exists() and path.stat().st_size > 0:
        return title, filename, "cached"

    text = fetch_page_text(title)
    if text is None:
        return title, None, "missing"

    path.write_text(text, encoding="utf-8")
    return title, filename, "ok"

def get_wikipedia_title_from_dataset():
    dataset_names = ["ifqa_class.jsonl", "kgqa_gen.jsonl", "qald_10_en.jsonl", "wildgraphbench.jsonl"]
    titles = set()
    for file in dataset_names:
        print(f"processing {file}")
        with open(f"../data/{file}", "r", encoding="utf-8") as f_in:
            for line in f_in:
                data = json.loads(line)
                for title in data["wikipedia_page_title"]:
                    titles.add(title)
    return titles

def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    TITLES = get_wikipedia_title_from_dataset()
    filenames = build_unique_filenames(TITLES)

    mapping, missing, errors = {}, [], {}

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {pool.submit(process_title, t, f): t for t, f in filenames.items()}
        for i, future in enumerate(as_completed(futures), 1):
            title = futures[future]
            try:
                _, fname, status = future.result()
                if status == "missing":
                    missing.append(title)
                else:
                    mapping[title] = fname
            except Exception as exc:
                errors[title] = str(exc)
            if i % 50 == 0 or i == len(futures):
                print(f"{i}/{len(futures)} processed")

    with MAPPING_FILE.open("w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)

    print(f"\nFinished: {len(mapping)} pages saved -> {MAPPING_FILE}")
    if missing:
        print(f"Missing pages ({len(missing)}) : {missing}")
    if errors:
        print(f"Errors ({len(errors)}) : {errors}")


if __name__ == "__main__":
    main()
