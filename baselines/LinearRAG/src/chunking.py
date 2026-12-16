import re

PARAGRAPH_SEPARATOR = re.compile(r"\n\s*\n")


def _split_long_paragraph(words, max_words, overlap_words):
    step = max_words - overlap_words
    chunks = []
    start = 0
    while True:
        end = min(start + max_words, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start += step
    return chunks


def chunk_text(text, max_words, overlap_words):
    """Split text into passages of about max_words words.

    Paragraphs are kept whole when they fit. Short paragraphs are merged until the
    passage reaches max_words. Paragraphs longer than max_words are cut with a
    sliding window that overlaps by overlap_words.
    """
    if not 0 <= overlap_words < max_words:
        raise ValueError("overlap_words must be >= 0 and < max_words")

    chunks = []
    buffer = []
    buffer_words = 0

    for raw_paragraph in PARAGRAPH_SEPARATOR.split(text):
        words = raw_paragraph.split()
        if not words:
            continue

        if len(words) > max_words:
            if buffer:
                chunks.append("\n".join(buffer))
                buffer, buffer_words = [], 0
            chunks.extend(_split_long_paragraph(words, max_words, overlap_words))
            continue

        if buffer_words + len(words) > max_words:
            chunks.append("\n".join(buffer))
            buffer, buffer_words = [], 0
        buffer.append(" ".join(words))
        buffer_words += len(words)

    if buffer:
        chunks.append("\n".join(buffer))
    return chunks
