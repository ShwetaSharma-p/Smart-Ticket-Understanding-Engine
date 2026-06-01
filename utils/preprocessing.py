"""NLP preprocessing helpers used by the model training and prediction pipeline."""

from __future__ import annotations

import re
import string
from functools import lru_cache
from pathlib import Path
from typing import Iterable, List

import nltk


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_NLTK_DATA = PROJECT_ROOT / "nltk_data"
LOCAL_NLTK_DATA.mkdir(parents=True, exist_ok=True)
if str(LOCAL_NLTK_DATA) not in nltk.data.path:
    nltk.data.path.insert(0, str(LOCAL_NLTK_DATA))

FALLBACK_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "have",
    "i",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "our",
    "that",
    "the",
    "this",
    "to",
    "was",
    "we",
    "were",
    "with",
    "you",
    "your",
}


NLTK_RESOURCES = {
    "punkt": "tokenizers/punkt",
    "punkt_tab": "tokenizers/punkt_tab",
    "stopwords": "corpora/stopwords",
    "wordnet": "corpora/wordnet",
    "omw-1.4": "corpora/omw-1.4",
    "vader_lexicon": "sentiment/vader_lexicon.zip",
}


def ensure_nltk_resources(download: bool = True) -> dict[str, bool]:
    """Ensure required NLTK corpora are available.

    The function is intentionally tolerant. In restricted environments NLTK
    downloads may fail, so preprocessing falls back to regex tokenization and a
    compact stopword list while still using NLTK when resources exist.
    """

    availability: dict[str, bool] = {}
    for package, resource in NLTK_RESOURCES.items():
        try:
            nltk.data.find(resource)
            availability[package] = True
        except LookupError:
            if not download:
                availability[package] = False
                continue
            try:
                availability[package] = bool(nltk.download(package, download_dir=str(LOCAL_NLTK_DATA), quiet=True))
            except Exception:
                availability[package] = False
    return availability


@lru_cache(maxsize=1)
def get_stopwords() -> set[str]:
    """Return English stopwords from NLTK, with a safe fallback."""

    try:
        from nltk.corpus import stopwords

        return set(stopwords.words("english"))
    except Exception:
        return FALLBACK_STOPWORDS


@lru_cache(maxsize=1)
def get_lemmatizer():
    """Return a WordNet lemmatizer when NLTK is available."""

    try:
        from nltk.stem import WordNetLemmatizer

        return WordNetLemmatizer()
    except Exception:
        return None


def normalize_text(text: str) -> str:
    """Lowercase text and remove punctuation, URLs, and extra whitespace."""

    value = str(text or "").lower()
    value = re.sub(r"https?://\S+|www\.\S+", " ", value)
    value = value.translate(str.maketrans("", "", string.punctuation))
    value = re.sub(r"\d+", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def tokenize(text: str) -> List[str]:
    """Tokenize text with NLTK, falling back to regex word matching."""

    try:
        from nltk.tokenize import word_tokenize

        return word_tokenize(text)
    except Exception:
        return re.findall(r"[a-zA-Z]+", text)


def lemmatize_tokens(tokens: Iterable[str]) -> List[str]:
    """Lemmatize tokens while remaining safe if WordNet is unavailable."""

    lemmatizer = get_lemmatizer()
    if lemmatizer is None:
        return list(tokens)

    output: List[str] = []
    for token in tokens:
        try:
            output.append(lemmatizer.lemmatize(token))
        except Exception:
            output.append(token)
    return output


def preprocess_text(text: str) -> str:
    """Run the full NLP preprocessing pipeline for model input."""

    normalized = normalize_text(text)
    tokens = tokenize(normalized)
    stop_words = get_stopwords()
    filtered = [token for token in tokens if token not in stop_words and len(token) > 1]
    lemmas = lemmatize_tokens(filtered)
    return " ".join(lemmas)


def combine_title_description(title: str, description: str) -> str:
    """Combine title and description with enough context for classifiers."""

    return f"{title or ''}. {description or ''}".strip()
