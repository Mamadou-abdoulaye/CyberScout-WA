"""Pré-filtre par mots-clés (avant tout appel à Claude)."""
from __future__ import annotations

import re
import unicodedata

from config import KEYWORDS, STRONG_KEYWORDS


def normalize(text: str) -> str:
    """Minuscules, sans accents, apostrophes unifiées."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.lower().replace("’", "'")


def _compile(words: list[str]) -> re.Pattern:
    return re.compile(r"\b(" + "|".join(re.escape(normalize(k)) for k in words) + r")\b")


_PATTERN = _compile(KEYWORDS)
_STRONG_PATTERN = _compile(STRONG_KEYWORDS)


def matched_keywords(text: str) -> set[str]:
    return set(_PATTERN.findall(normalize(text)))


def is_relevant(text: str) -> bool:
    return _PATTERN.search(normalize(text)) is not None


def is_strongly_relevant(text: str) -> bool:
    """Pour un texte long (description) : mots-clés sans ambiguïté seulement."""
    return _STRONG_PATTERN.search(normalize(text)) is not None
