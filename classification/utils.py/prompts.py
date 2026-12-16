"""Prompts and label definitions for question reasoning-type classification."""

QUESTION_OPENNESS = {
    "Closed-ended": (
        "Require a specific, factual answer",
        "On which island is the Indonesian capital located?",
    ),
    "Open-ended": (
        "Require a more detailed and crafted response",
        "How did the U.S. share of global energy consumption in 2022 relate to its proportion of the world's total inhabitants for that year?",
    )
}

REASONING_TYPES = {
    "Simple lookup/Factual": (
        "Can be answered with a straightforward fact extracted from a context",
        "In which country is Oberirrach ?",
    ),
    "Multi-hop": (
        "Require connecting different pieces of information and put them together",
        "Which city that borders both Biombo Region and Oio Region serves as the capital of a country whose official language is Portuguese?",
    ),
    "Temporal": (
        "Require to consider temporal constraints",
        "As of 2024, what figure represented the midpoint for the age distribution of the populace in the United States?",
    ),
    "Data analytics": (
        "Require data operations or aggregations such as counting, filtering, ranking",
        "How many rivers are in or next to the U.S. state where cage the elephant is from?",
    ),
    "Comparison": (
        "Require to align several entities based on common attributes",
        "Considering that the United States' healthcare expenditure is the highest in the world, both per person and as a share of its economy, how do its medical results measure up against those of comparable nations?",
    ),
    "Exploratory/Descriptive": (
        "Provide a description about a concept",
        "Characterize the economic system of the U.S.",
    ),
    "Analysis": (
        "Require to analyse, interprete differents facts to provide an explanation",
        "How did the U.S. share of global energy consumption in 2022 relate to its proportion of the world's total inhabitants for that year?",
    ),
    "Synthesis": (
        "Require to bring together several pieces of information to provide a broader understanding",
        "What are the main risk factors associated with the development of basal cell carcinoma? Provide an overview of the United States population, including its total size, distribution among the most populous states, and key social metrics.",
    ),
    "Hypothesis": (
        "Involve counterfactual or speculative reasoning, or a creative generation",
        "if Los Angeles was on the east coast of the U.S., what would be the time difference between Los Angeles and Paris? "
        "Rewrite the events surrounding Hippolytus as a news report.",
    ),
}

LABELS = list(REASONING_TYPES.keys()) + list(QUESTION_OPENNESS.keys())

SYSTEM_PROMPT_REASONING_TYPES = """You are an expert in question analysis for question answering systems.
Your task is to classify a question by the reasoning type(s) required to answer it.

Available labels (name: description | example):
""" + "\n".join(
    f'- "{name}": {desc} | Example: {example}'
    for name, (desc, example) in REASONING_TYPES.items()
) + """

Rules:
- A question may require one or multiple reasoning types. Select every label that applies.
- Only use the label names listed above, spelled exactly as shown.
- Respond ONLY with a JSON array of label names, for example: ["Multi-hop", "Temporal"]
- Do not add any explanation or other text."""

SYSTEM_PROMPT_ALL = """You are an expert in question analysis for question answering systems.
Your task is to classify a question by both its degree of openness and the reasoning type(s) required to answer it.

Available labels (name: description | example):
""" + "\n".join(
    f'- "{name}": {desc} | Example: {example}'
    for name, (desc, example) in QUESTION_OPENNESS.items()
) + "\n" + "\n".join(
    f'- "{name}": {desc} | Example: {example}'
    for name, (desc, example) in REASONING_TYPES.items()
) + """

Rules:
- A question may require one or multiple reasoning types and have one openness label. Select every label that applies.
- Only use the label names listed above, spelled exactly as shown.
- Respond ONLY with a JSON array of label names, for example: ["Multi-hop", "Temporal", "Open-ended"]
- Do not add any explanation or other text."""


SYSTEM_PROMPT_WIKIPEDIA_SELECTION = """You are an expert in question analysis for question answering systems.
Your task is to select the most relevant Wikipedia page that answers a given question from a list of Wikipedia page titles.

Rules:
- Only choose from the provided list of Wikipedia page titles.
- Respond ONLY with a JSON array containing the title of the most relevant Wikipedia page, for example: ["Douglas Adams"].
- Do not add any explanation or other text."""

def build_messages(question: str) -> list[dict]:
    """Build chat messages asking the LLM to classify a single question."""
    return [
        {"role": "system", "content": SYSTEM_PROMPT_ALL},
        {"role": "user", "content": f"Question: {question}\n\nReturn the JSON array of applicable labels."},
    ]

def build_wikipedia_selection_messages(question: str, wikipedia_titles: list[str]) -> list[dict]:
    """Build chat messages asking the LLM to select the most relevant Wikipedia page for a question."""
    titles_str = "\n".join(f"- {title}" for title in wikipedia_titles)
    return [
        {"role": "system", "content": SYSTEM_PROMPT_WIKIPEDIA_SELECTION},
        {"role": "user", "content": f"Question: {question}\n\nWikipedia page titles:\n{titles_str}\n\nReturn the JSON array containing the title of the most relevant Wikipedia page."},
    ]
