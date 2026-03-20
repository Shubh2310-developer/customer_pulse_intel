"""modules/insights.py

Issue extraction and KPI computation engine.

Scans each feedback entry for issue keywords and computes high-level
customer-experience KPIs:

* **CSAT** — average star rating (1–5).
* **NPS approximation** — promoters (4–5), passives (3), detractors (1–2).
* **Sentiment distribution** — percentage Positive / Neutral / Negative.
* **Issue frequency** — count and percentage per operational issue category.
* **Region breakdown** — complaint volume per city/zone.

All computation is done with pure Python + Pandas — no external APIs.

Typical usage::

    engine = InsightsEngine()
    enriched_df = engine.extract_issues(df)
    kpis = engine.compute_kpis(enriched_df)
    issues = engine.issue_breakdown(enriched_df)
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Final

import pandas as pd

logger = logging.getLogger(__name__)

# ── Issue keyword dictionary ──────────────────────────────────────────────────
ISSUE_KEYWORDS: Final[dict[str, list[str]]] = {
    "Late Delivery": [
        "late", "delay", "delayed", "delayed delivery", "not arrived",
        "still waiting", "never received", "12 days", "11 days", "10 days",
        "9 days", "8 days", "7 days", "took long", "slow delivery",
        "tracking", "transit", "showed delivered", "not received",
        "where is my order", "delivered wrong", "left at neighbor",
    ],
    "Damaged Product": [
        "damaged", "broken", "cracked", "leaked", "leaking", "shattered",
        "crushed", "dented", "melted", "expired", "defect", "defective",
        "manufacturing defect", "pump doesn't work", "pump not working",
        "water damaged", "dried up", "not usable", "spilled",
    ],
    "Wrong Item Shipped": [
        "wrong item", "wrong product", "wrong shade", "wrong color",
        "wrong version", "received wrong", "sent wrong", "incorrect item",
        "missing item", "missing product", "only received", "missing from box",
        "ordered.*got", "different product",
    ],
    "Packaging Issue": [
        "packaging", "no padding", "no bubble wrap", "poorly packed",
        "re-sealed", "torn open", "shrink-wrapped", "glass broke",
        "inner seal broken", "hygiene", "damaged box", "crushed box",
        "no protection",
    ],
    "Poor Customer Support": [
        "support", "customer service", "rude", "no response", "no reply",
        "no callback", "no call back", "on hold", "hold", "chat bot",
        "timed out", "unresolved", "dismissed", "ignored", "useless",
        "not helpful", "dismissive", "45 minutes", "3 times",
    ],
}


# ── Data structures ───────────────────────────────────────────────────────────
@dataclass(frozen=True)
class IssueBreakdown:
    """Frequency breakdown of detected operational issues.

    Attributes:
        counts: Mapping of issue label → absolute count.
        percentages: Mapping of issue label → percentage of total rows.
        total_rows: Total number of feedback rows analysed.
    """

    counts: dict[str, int]
    percentages: dict[str, float]
    total_rows: int

    @property
    def top_issues(self) -> list[tuple[str, int, float]]:
        """Return issues sorted by frequency descending.

        Returns:
            List of ``(label, count, percentage)`` tuples.
        """
        return sorted(
            [
                (label, self.counts[label], self.percentages[label])
                for label in self.counts
            ],
            key=lambda x: x[1],
            reverse=True,
        )


@dataclass
class KPIResult:
    """Computed customer-experience KPIs for a given dataset.

    Attributes:
        csat_score: Average star rating (1.0–5.0).
        nps_score: Computed NPS in the range [-100, +100].
        promoter_pct: Percentage of ratings 4–5 (promoters).
        passive_pct: Percentage of ratings 3 (passives).
        detractor_pct: Percentage of ratings 1–2 (detractors).
        sentiment_distribution: Percentage per sentiment label.
        total_records: Number of records analysed.
        region_counts: Complaint count per region/city.
        top_region: Region with the highest complaint volume.
    """

    csat_score: float
    nps_score: int
    promoter_pct: float
    passive_pct: float
    detractor_pct: float
    sentiment_distribution: dict[str, float]
    total_records: int
    region_counts: dict[str, int]
    top_region: str

    def csat_label(self) -> str:
        """Return a qualitative label for the CSAT score."""
        if self.csat_score >= 4.5:
            return "Excellent"
        if self.csat_score >= 3.5:
            return "Good"
        if self.csat_score >= 2.5:
            return "Average"
        return "Poor"


# ── Core engine ───────────────────────────────────────────────────────────────
class InsightsEngine:
    """Extracts operational issues and computes KPIs from enriched feedback.

    Methods:
        extract_issues: Detect issue categories per feedback row.
        compute_kpis: Calculate CSAT, NPS, and sentiment distribution.
        issue_breakdown: Aggregate issue frequency statistics.
        region_complaint_counts: Complaint volume per region.
    """

    def __init__(
        self,
        keyword_map: dict[str, list[str]] | None = None,
    ) -> None:
        """Initialise the engine with an optional custom keyword map.

        Args:
            keyword_map: Override the default :data:`ISSUE_KEYWORDS` dict.
        """
        self._keywords: dict[str, list[str]] = keyword_map or ISSUE_KEYWORDS
        # Pre-compile regex patterns per issue category for performance
        self._patterns: dict[str, re.Pattern[str]] = {
            issue: re.compile(
                r"|".join(re.escape(kw) for kw in keywords),
                flags=re.IGNORECASE,
            )
            for issue, keywords in self._keywords.items()
        }
        logger.debug("InsightsEngine initialised with %d issue categories.", len(self._patterns))

    # ── Public API ────────────────────────────────────────────────────────────

    def extract_issues(
        self,
        df: pd.DataFrame,
        text_column: str = "customer_feedback",
        issue_column: str = "issue_type",
    ) -> pd.DataFrame:
        """Detect issue categories by scanning feedback text with regex.

        If the DataFrame already has a pre-labelled *issue_column*, that value
        is used as the primary label.  The detected label is always stored in
        ``detected_issue`` regardless.

        Args:
            df: Input DataFrame containing feedback rows.
            text_column: Column name with raw feedback text.
            issue_column: Optional pre-labelled issue column from the CSV.

        Returns:
            DataFrame with a new ``detected_issue`` column (and
            ``issue_type`` normalised if absent).
        """
        df = df.copy()

        def _detect(row: pd.Series) -> str:
            # Use existing label when available and not empty / "None"
            existing = str(row.get(issue_column, "")).strip()
            if existing and existing.lower() not in ("none", "nan", ""):
                return existing
            feedback = str(row.get(text_column, ""))
            for issue, pattern in self._patterns.items():
                if pattern.search(feedback):
                    return issue
            return "Other"

        df["detected_issue"] = df.apply(_detect, axis=1)
        return df

    def compute_kpis(self, df: pd.DataFrame) -> KPIResult:
        """Calculate CSAT, NPS, and sentiment distribution.

        Args:
            df: DataFrame enriched by :meth:`extract_issues` and
                :meth:`~modules.sentiment.SentimentAnalyser.analyse_dataframe`.

        Returns:
            A :class:`KPIResult` instance with all computed metrics.

        Raises:
            ValueError: If the required ``rating`` column is missing.
        """
        if "rating" not in df.columns:
            raise ValueError("DataFrame must contain a 'rating' column.")

        ratings = pd.to_numeric(df["rating"], errors="coerce").dropna()
        total = len(df)

        csat = round(float(ratings.mean()), 2) if len(ratings) > 0 else 0.0
        promoters = int((ratings >= 4).sum())
        passives = int((ratings == 3).sum())
        detractors = int((ratings <= 2).sum())
        nps = round((promoters - detractors) / total * 100) if total > 0 else 0

        promoter_pct = round(promoters / total * 100, 1) if total else 0.0
        passive_pct = round(passives / total * 100, 1) if total else 0.0
        detractor_pct = round(detractors / total * 100, 1) if total else 0.0

        # Sentiment distribution (requires sentiment_label column)
        sentiment_dist: dict[str, float] = {"Positive": 0.0, "Neutral": 0.0, "Negative": 0.0}
        if "sentiment_label" in df.columns:
            vcounts = df["sentiment_label"].value_counts(normalize=True) * 100
            for label in sentiment_dist:
                sentiment_dist[label] = round(float(vcounts.get(label, 0.0)), 1)

        # Region breakdown
        region_counts = self.region_complaint_counts(df)
        top_region = (
            max(region_counts, key=lambda r: region_counts[r])
            if region_counts
            else "Unknown"
        )

        return KPIResult(
            csat_score=csat,
            nps_score=int(nps),
            promoter_pct=promoter_pct,
            passive_pct=passive_pct,
            detractor_pct=detractor_pct,
            sentiment_distribution=sentiment_dist,
            total_records=total,
            region_counts=region_counts,
            top_region=top_region,
        )

    def issue_breakdown(self, df: pd.DataFrame) -> IssueBreakdown:
        """Compute issue frequency counts and percentages.

        Args:
            df: DataFrame enriched by :meth:`extract_issues`.

        Returns:
            An :class:`IssueBreakdown` with counts and percentages.
        """
        if "detected_issue" not in df.columns:
            df = self.extract_issues(df)

        total = len(df)
        counts_series = df["detected_issue"].value_counts()
        counts: dict[str, int] = {str(k): int(v) for k, v in counts_series.items()}
        percentages: dict[str, float] = {
            k: round(v / total * 100, 1) if total else 0.0
            for k, v in counts.items()
        }
        return IssueBreakdown(counts=counts, percentages=percentages, total_rows=total)

    def region_complaint_counts(
        self,
        df: pd.DataFrame,
        region_column: str = "region",
    ) -> dict[str, int]:
        """Count feedback entries per region / city.

        Args:
            df: Input DataFrame.
            region_column: Column name holding the city / zone label.

        Returns:
            Mapping of region name → entry count, sorted descending.
        """
        if region_column not in df.columns:
            logger.warning("Column '%s' not found. Returning empty dict.", region_column)
            return {}
        counts = df[region_column].value_counts()
        return {str(k): int(v) for k, v in counts.items()}
