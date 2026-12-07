"""NLP sentiment (VADER + lexicon), readability, and linguistic metrics."""

from __future__ import annotations

import re
import string
from dataclasses import asdict, dataclass
from typing import Iterable

import nltk
from nltk.corpus import opinion_lexicon, stopwords
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from nltk.tokenize import sent_tokenize, word_tokenize

PRONOUN_PATTERN = re.compile(r"\b(?:I|we|my|ours|us)\b", flags=re.IGNORECASE)
VOWEL_GROUP_PATTERN = re.compile(r"[aeiouy]+", flags=re.IGNORECASE)
PUNCT_TRANSLATOR = str.maketrans("", "", string.punctuation + "“”‘’—–…")


@dataclass(frozen=True)
class TextMetrics:
    """Structured NLP analytics output for a single document."""

    positive_score: int
    negative_score: int
    polarity_score: float
    subjectivity_score: float
    vader_compound: float
    avg_sentence_length: float
    percentage_of_complex_words: float
    fog_index: float
    complex_word_count: int
    word_count: int
    syllable_per_word: float
    personal_pronouns: int
    avg_word_length: float

    def to_dict(self) -> dict[str, float | int]:
        return asdict(self)


def ensure_nltk_data() -> None:
    """Ensure required NLTK corpora and tokenizers are downloaded."""
    for resource, lookup in [
        ("punkt", "tokenizers/punkt"),
        ("punkt_tab", "tokenizers/punkt_tab"),
        ("stopwords", "corpora/stopwords"),
        ("opinion_lexicon", "corpora/opinion_lexicon"),
        ("vader_lexicon", "sentiment/vader_lexicon"),
    ]:
        try:
            nltk.data.find(lookup)
        except LookupError:
            nltk.download(resource, quiet=True)


def load_lexicons() -> tuple[set[str], set[str], set[str], SentimentIntensityAnalyzer]:
    """Load standard NLTK stopwords, opinion lexicons, and VADER analyzer."""
    ensure_nltk_data()
    sw = set(stopwords.words("english"))
    pos = {w.lower() for w in opinion_lexicon.positive() if w.lower() not in sw}
    neg = {w.lower() for w in opinion_lexicon.negative() if w.lower() not in sw}
    sia = SentimentIntensityAnalyzer()
    return sw, pos, neg, sia


def count_syllables(word: str) -> int:
    """Estimate syllable count using vowel groups with silent -e/-es/-ed rules."""
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1 if VOWEL_GROUP_PATTERN.search(w) else 0

    w_trimmed = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    groups = VOWEL_GROUP_PATTERN.findall(w_trimmed)
    return max(1, len(groups))


def clean_word_tokens(tokens: Iterable[str]) -> list[str]:
    """Strip punctuation and retain alphabetic word tokens."""
    cleaned: list[str] = []
    for tok in tokens:
        stripped = tok.translate(PUNCT_TRANSLATOR).strip()
        if stripped and any(ch.isalpha() for ch in stripped):
            cleaned.append(stripped)
    return cleaned


def analyze_text(
    text: str,
    stop_words: set[str] | None = None,
    pos_words: set[str] | None = None,
    neg_words: set[str] | None = None,
    sia: SentimentIntensityAnalyzer | None = None,
) -> TextMetrics:
    """Compute sentiment, VADER compound, readability, and linguistic metrics."""
    if stop_words is None or pos_words is None or neg_words is None or sia is None:
        default_sw, default_pos, default_neg, default_sia = load_lexicons()
        stop_words = stop_words if stop_words is not None else default_sw
        pos_words = pos_words if pos_words is not None else default_pos
        neg_words = neg_words if neg_words is not None else default_neg
        sia = sia if sia is not None else default_sia
    else:
        ensure_nltk_data()

    if not text.strip():
        return TextMetrics(0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0, 0.0, 0, 0.0)

    sentences = sent_tokenize(text)
    words = clean_word_tokens(word_tokenize(text))
    total_sentences = len(sentences)
    total_words = len(words)

    cleaned_words = [w.lower() for w in words if w.lower() not in stop_words]
    positive_score = sum(1 for w in cleaned_words if w in pos_words)
    negative_score = sum(1 for w in cleaned_words if w in neg_words)
    polarity_score = (positive_score - negative_score) / (
        (positive_score + negative_score) + 1e-6
    )
    subjectivity_score = (positive_score + negative_score) / (len(cleaned_words) + 1e-6)
    vader_compound = sia.polarity_scores(text)["compound"]

    avg_sentence_length = total_words / total_sentences if total_sentences > 0 else 0.0
    syllable_counts = [count_syllables(w) for w in words]
    complex_word_count = sum(1 for sc in syllable_counts if sc > 2)
    pct_complex = (complex_word_count / total_words) * 100.0 if total_words > 0 else 0.0
    fog_index = 0.4 * (avg_sentence_length + pct_complex)

    syllable_per_word = sum(syllable_counts) / total_words if total_words > 0 else 0.0
    personal_pronouns = sum(1 for m in PRONOUN_PATTERN.findall(text) if m != "US")
    avg_word_length = sum(len(w) for w in words) / total_words if total_words > 0 else 0.0

    return TextMetrics(
        positive_score=positive_score,
        negative_score=negative_score,
        polarity_score=round(polarity_score, 4),
        subjectivity_score=round(subjectivity_score, 4),
        vader_compound=round(vader_compound, 4),
        avg_sentence_length=round(avg_sentence_length, 2),
        percentage_of_complex_words=round(pct_complex, 2),
        fog_index=round(fog_index, 2),
        complex_word_count=complex_word_count,
        word_count=len(cleaned_words),
        syllable_per_word=round(syllable_per_word, 2),
        personal_pronouns=personal_pronouns,
        avg_word_length=round(avg_word_length, 2),
    )
