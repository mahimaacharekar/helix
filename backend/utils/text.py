"""
utils/text.py — Text processing utilities shared across retrieval and LLM modules.
"""
import re

# Pre-compiled for performance
_MARKDOWN_BLOCK = re.compile(r"```[\w]*\n?|```")
_XML_TAG = re.compile(r"<[^>]+>")


def reconstruct_abstract(index: dict | None) -> str | None:
    """
    Rebuild a plain text abstract from the OpenAlex inverted index format.

    The inverted index maps each word to a list of positions in the abstract.
    Returns None if *index* is empty or missing.
    """
    if not index:
        return None

    words: list[str] = []
    for word, positions in index.items():
        for pos in positions:
            while len(words) <= pos:
                words.append("")
            words[pos] = word

    return " ".join(words).strip() or None


def clean_llm_text(text: str, fallback: str = "") -> str:
    """
    Strip common LLM formatting noise from a text response.

    Removes:
      - Markdown fenced code blocks (```...```)
      - XML/HTML tags (<tag>, </tag>)
      - Surrounding quotes

    Returns *fallback* if the result is empty.
    """
    text = _MARKDOWN_BLOCK.sub("", text)
    text = _XML_TAG.sub("", text)
    text = text.strip().strip('"').strip("'").strip()
    return text if text else fallback
