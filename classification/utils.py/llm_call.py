import openai
import os
import re
import json
import argparse
import sys
from dotenv import load_dotenv

from prompts import LABELS, build_messages, build_wikipedia_selection_messages


load_dotenv()

API_KEY = os.environ.get("LLMPROXY_API_KEY")
API_URL = os.environ.get("LLMPROXY_BASE_URL")
MODEL = os.environ.get("LLMPROXY_MODEL_GPT")

client = openai.OpenAI(
    api_key=API_KEY,
    base_url=API_URL
)

def call_llm(messages: list[dict], timeout: int) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        timeout=timeout,
        temperature=0,
    )
    return response.choices[0].message.content

def parse_labels(reply: str) -> list[str]:
    """Extract valid label names from the LLM reply, ignoring unknown labels."""
    match = re.search(r"\[.*?\]", reply, re.DOTALL)
    if not match:
        return []
    try:
        candidates = json.loads(match.group(0))
    except json.JSONDecodeError:
        return []
    return [label for label in candidates if label in LABELS]


def classify_question(question: str, timeout: int = 120) -> list[str]:
    """Classify one question, retrying on request failures or unparseable replies."""
    for attempt in range(2):
        try:
            reply = call_llm(build_messages(question), timeout)
            labels = parse_labels(reply)
            if labels:
                return labels
            print(f"  attempt {attempt}: no valid labels in reply: {reply!r}", file=sys.stderr)
        except Exception as exc:  # network errors, HTTP errors, malformed responses
            print(f"  attempt {attempt}: request failed: {exc}", file=sys.stderr)
    return []

def select_wikipedia_page(question: str, wikipedia_titles: list[str], timeout: int = 120) -> str:
    """Select the most relevant Wikipedia page for a question, retrying on request failures."""
    for attempt in range(2):
        try:
            reply = call_llm(build_wikipedia_selection_messages(question, wikipedia_titles), timeout)
            match = re.search(r"\[.*?\]", reply, re.DOTALL)
            if match:
                try:
                    candidates = json.loads(match.group(0))
                except json.JSONDecodeError:
                    candidates = []
                valid_titles = [title for title in candidates if title in wikipedia_titles]
                if valid_titles:
                    #print(f"validated title {valid_titles}")
                    return valid_titles
            print(f"  attempt {attempt}: invalid reply: {reply!r}", file=sys.stderr)
        except Exception as exc:
            print(f"  attempt {attempt}: request failed: {exc}", file=sys.stderr)
    return []

#let make a simple test
if __name__ == "__main__":
    question = "Regarding the United States military's international footprint, how many installations does it run in other nations, and in how many countries does it station a force of over 100 active members?"
    timeout = 120
    labels = classify_question(question, timeout)
    print(f"Question: {question}")
    print(f"Labels: {labels}")