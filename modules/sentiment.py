"""modules/sentiment.py

Sentiment classification using VADER (Valence Aware Dictionary and sEntiment
Reasoner) from the NLTK library.  VADER is specifically tuned for short,
social-media-style consumer text — making it ideal for post-purchase reviews.

No API keys, no cloud services.  Runs entirely offline after the one-time
NLTK data download.

Typical usage::

    analyser = SentimentAnalyser()
    result = analyser.classify("Delivery was super fast, loved it!")
    print(result.label)   # "Positive"
    print(result.score)   # 0.82
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Literal

import nltk
import pandas as pd
from nltk.sentiment.vader import SentimentIntensityAnalyzer

logger = logging.getLogger(__name__)

# ── Type aliases ─────────────────────────────────────────────────────────────
SentimentLabel = Literal["Positive", "Neutral", "Negative"]


def _ensure_vader_lexicon() -> None:
    """Download the VADER lexicon on first use if not already present."""
    try:
        nltk.data.find("sentiment/vader_lexicon.zip")
    except LookupError:
        logger.info("Downloading VADER lexicon …")
        nltk.download("vader_lexicon", quiet=True)


# ── Data structures ───────────────────────────────────────────────────────────
@dataclass(frozen=True, slots=True)
class SentimentResult:
    """Immutable result of a single sentiment classification.

    Attributes:
        text: The original feedback string analysed.
        label: Human-readable sentiment label.
        score: Compound VADER score in the range [-1.0, +1.0].
        positive: Proportion of positive sentiment (0-1).
        neutral: Proportion of neutral sentiment (0-1).
        negative: Proportion of negative sentiment (0-1).
    """

    text: str
    label: SentimentLabel
    score: float
    positive: float
    neutral: float
    negative: float

    def to_dict(self) -> dict[str, object]:
        """Serialise to a plain dict for DataFrame construction."""
        return {
            "text": self.text,
            "sentiment_label": self.label,
            "sentiment_score": self.score,
            "pos": self.positive,
            "neu": self.neutral,
            "neg": self.negative,
        }


# ── Core classifier ───────────────────────────────────────────────────────────
class SentimentAnalyser:
    """VADER-backed sentiment classifier for consumer feedback text.

    Thresholds (industry standard for VADER):
        - Compound ≥ 0.05  → Positive
        - Compound ≤ -0.05 → Negative
        - Otherwise        → Neutral

    Example::

        analyser = SentimentAnalyser()
        df = pd.DataFrame({"customer_feedback": ["Great product!", "Arrived late."]})
        enriched = analyser.analyse_dataframe(df)
    """

    # VADER compound score boundaries
    _POSITIVE_THRESHOLD: float = 0.05
    _NEGATIVE_THRESHOLD: float = -0.05

    def __init__(self) -> None:
        _ensure_vader_lexicon()
        self._sia: SentimentIntensityAnalyzer = SentimentIntensityAnalyzer()
        logger.debug("SentimentAnalyser initialised with VADER.")

    # ── Public API ────────────────────────────────────────────────────────────

    def classify(self, text: str) -> SentimentResult:
        """Classify a single feedback string.

        Args:
            text: Raw customer feedback text.

        Returns:
            A :class:`SentimentResult` with label, score and component scores.
        """
        scores = self._sia.polarity_scores(str(text))
        compound: float = scores["compound"]
        label: SentimentLabel = self._compound_to_label(compound)
        return SentimentResult(
            text=text,
            label=label,
            score=round(compound, 4),
            positive=round(scores["pos"], 4),
            neutral=round(scores["neu"], 4),
            negative=round(scores["neg"], 4),
        )

    def analyse_dataframe(
        self,
        df: pd.DataFrame,
        text_column: str = "customer_feedback",
    ) -> pd.DataFrame:
        """Classify every row of a DataFrame and append sentiment columns.

        Args:
            df: Input DataFrame containing feedback text.
            text_column: Name of the column holding raw feedback strings.

        Returns:
            A new DataFrame with extra columns:
            ``sentiment_label``, ``sentiment_score``, ``pos``, ``neu``, ``neg``.

        Raises:
            KeyError: If *text_column* is not found in *df*.
        """
        if text_column not in df.columns:
            raise KeyError(
                f"Column '{text_column}' not found. "
                f"Available columns: {list(df.columns)}"
            )

        results = df[text_column].apply(self.classify)
        sentiment_df = pd.DataFrame([r.to_dict() for r in results])

        # Drop duplicate text column from sentiment_df before concat
        sentiment_df = sentiment_df.drop(columns=["text"])

        return pd.concat([df.reset_index(drop=True), sentiment_df], axis=1)

    def distribution_summary(self, df: pd.DataFrame) -> dict[str, float]:
        """Compute percentage distribution of sentiment labels.

        Args:
            df: DataFrame already enriched by :meth:`analyse_dataframe`.

        Returns:
            Mapping of label → percentage (0–100, rounded to 1 dp).
        """
        if "sentiment_label" not in df.columns:
            raise ValueError(
                "DataFrame does not contain 'sentiment_label'. "
                "Run analyse_dataframe() first."
            )
        counts = df["sentiment_label"].value_counts(normalize=True) * 100
        return {
            label: round(float(counts.get(label, 0.0)), 1)
            for label in ("Positive", "Neutral", "Negative")
        }

    # ── Private helpers ───────────────────────────────────────────────────────

    def _compound_to_label(self, compound: float) -> SentimentLabel:
        """Map a VADER compound score to a human-readable label.

        Args:
            compound: Score in the range [-1.0, +1.0].

        Returns:
            ``"Positive"``, ``"Neutral"``, or ``"Negative"``.
        """
        if compound >= self._POSITIVE_THRESHOLD:
            return "Positive"
        if compound <= self._NEGATIVE_THRESHOLD:
            return "Negative"
        return "Neutral"
