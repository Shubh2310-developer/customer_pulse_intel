"""modules/report_generator.py

Weekly Pulse Report builder using Jinja2 templates.

Generates a structured, human-readable text report summarising:
- Top operational issues and their frequencies
- CSAT and NPS scores
- Region with highest complaint volume
- Key insight paragraph
- 3–5 recommended actions

No LLM API required — all content is derived from computed KPIs
and issue breakdowns using Jinja2 template rendering.

Typical usage::

    generator = ReportGenerator()
    report = generator.build(kpis, breakdown, period_label="March 17–23")
    print(report.text)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Final

from jinja2 import BaseLoader, Environment

from modules.insights import IssueBreakdown, KPIResult

logger = logging.getLogger(__name__)

# ── Report template ───────────────────────────────────────────────────────────
_REPORT_TEMPLATE: Final[str] = """
╔══════════════════════════════════════════════════════════════════╗
║          WEEKLY CUSTOMER PULSE REPORT                           ║
╚══════════════════════════════════════════════════════════════════╝

Period      : {{ period }}
Generated   : {{ generated_date }}
Total Records Analysed: {{ total_records }}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 KPI SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  CSAT Score      : {{ csat }} / 5.0  ({{ csat_label }})
  NPS Score       : {{ nps }}
  Promoters       : {{ promoter_pct }}%   |  Passives: {{ passive_pct }}%   |  Detractors: {{ detractor_pct }}%

  Sentiment Breakdown:
    ✅ Positive   : {{ positive_pct }}%
    ➡️  Neutral    : {{ neutral_pct }}%
    ❌ Negative   : {{ negative_pct }}%

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔥 TOP ISSUES THIS WEEK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{% for rank, issue, count, pct in top_issues %}
  {{ rank }}. {{ '%-28s'|format(issue) }} {{ '%3d'|format(count) }} cases  ({{ pct }}%)
{%- endfor %}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📍 REGION WITH HIGHEST COMPLAINT VOLUME: {{ top_region }}

  Regional Breakdown:
{% for region, count in region_counts.items() %}
    • {{ '%-20s'|format(region) }} : {{ count }} entries
{%- endfor %}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 KEY INSIGHT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{{ insight }}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ RECOMMENDED ACTIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{% for i, action in recommended_actions %}
  {{ i }}. {{ action }}
{%- endfor %}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Report generated automatically by Customer Pulse Intel
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""".strip()

# ── Action library (keyed by issue type) ──────────────────────────────────────
_ACTION_LIBRARY: Final[dict[str, list[str]]] = {
    "Late Delivery": [
        "Escalate SLA breach report to courier partner immediately",
        "Enable proactive 'order delayed' WhatsApp/SMS notification trigger",
        "Review courier partner SLA for high-delay regions",
    ],
    "Damaged Product": [
        "Switch high-value orders to rigid box packaging immediately",
        "Audit pick-pack stations for improper handling",
        "File damage incident report with warehouse operations team",
    ],
    "Wrong Item Shipped": [
        "Audit SKU mapping database for high-mismatch product lines",
        "Enforce barcode scan confirmation at all pick-pack stations",
        "Add secondary verification step before dispatch for multi-SKU orders",
    ],
    "Packaging Issue": [
        "Mandate padded inserts and bubble-wrap for all glass bottles",
        "Run supplier compliance audit on packaging materials",
        "Retire poly-mailer format for fragile product categories",
    ],
    "Poor Customer Support": [
        "Brief CX team on elevated ticket volume expected this week",
        "Implement automated escalation queue for tickets open > 4 hours",
        "Deploy chat-bot triage system to handle top 10 FAQs",
    ],
    "Other": [
        "Review all 'Other' category tickets manually for emerging patterns",
        "Update issue keyword dictionary with newly observed complaint types",
    ],
}

_DEFAULT_ACTIONS: Final[list[str]] = [
    "Continue monitoring weekly KPI trends in the Pulse dashboard",
    "Review courier partner SLAs quarterly",
    "Conduct monthly packaging quality checks",
    "Maintain regular CX team briefings on emerging complaint patterns",
]


# ── Data structures ───────────────────────────────────────────────────────────
@dataclass
class PulseReport:
    """The generated Weekly Pulse Report.

    Attributes:
        period: Human-readable time period label.
        generated_date: Date the report was generated.
        text: Full rendered report text.
        kpis: The :class:`~modules.insights.KPIResult` used to build this report.
        breakdown: The :class:`~modules.insights.IssueBreakdown` used to build this report.
    """

    period: str
    generated_date: date
    text: str
    kpis: KPIResult
    breakdown: IssueBreakdown


# ── Core generator ────────────────────────────────────────────────────────────
class ReportGenerator:
    """Builds a structured Weekly Pulse Report from KPIs and issue breakdowns.

    Uses a Jinja2 template (no LLM) to produce a consistent, human-readable
    text report every time.

    Example::

        gen = ReportGenerator()
        report = gen.build(kpis, breakdown, period_label="March 17–23, 2025")
        print(report.text)
    """

    def __init__(self, template: str | None = None) -> None:
        """Initialise with an optional custom Jinja2 template string.

        Args:
            template: Override the default report template.
        """
        env = Environment(loader=BaseLoader(), autoescape=False)  # noqa: S701
        self._template = env.from_string(template or _REPORT_TEMPLATE)
        logger.debug("ReportGenerator initialised.")

    # ── Public API ────────────────────────────────────────────────────────────

    def build(
        self,
        kpis: KPIResult,
        breakdown: IssueBreakdown,
        period_label: str | None = None,
    ) -> PulseReport:
        """Render the Weekly Pulse Report.

        Args:
            kpis: Computed KPIs from :class:`~modules.insights.InsightsEngine`.
            breakdown: Issue frequency data from :class:`~modules.insights.InsightsEngine`.
            period_label: Human-readable period, e.g. ``"March 17–23, 2025"``.
                          Defaults to the current week.

        Returns:
            A :class:`PulseReport` containing the rendered text and metadata.
        """
        today = date.today()
        period = period_label or f"Week ending {today.strftime('%B %d, %Y')}"

        top_issues = [
            (i + 1, issue, count, pct)
            for i, (issue, count, pct) in enumerate(breakdown.top_issues[:5])
        ]

        insight = self._build_insight(kpis, breakdown)
        recommended_actions = self._build_actions(breakdown)

        text = self._template.render(
            period=period,
            generated_date=today.strftime("%Y-%m-%d"),
            total_records=kpis.total_records,
            csat=f"{kpis.csat_score:.1f}",
            csat_label=kpis.csat_label(),
            nps=kpis.nps_score,
            promoter_pct=kpis.promoter_pct,
            passive_pct=kpis.passive_pct,
            detractor_pct=kpis.detractor_pct,
            positive_pct=kpis.sentiment_distribution.get("Positive", 0.0),
            neutral_pct=kpis.sentiment_distribution.get("Neutral", 0.0),
            negative_pct=kpis.sentiment_distribution.get("Negative", 0.0),
            top_issues=top_issues,
            top_region=kpis.top_region,
            region_counts=kpis.region_counts,
            insight=insight,
            recommended_actions=list(enumerate(recommended_actions, start=1)),
        )

        return PulseReport(
            period=period,
            generated_date=today,
            text=text,
            kpis=kpis,
            breakdown=breakdown,
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    def _build_insight(self, kpis: KPIResult, breakdown: IssueBreakdown) -> str:
        """Compose a contextual insight paragraph from the computed data.

        Args:
            kpis: KPI result object.
            breakdown: Issue breakdown object.

        Returns:
            Multi-sentence insight string.
        """
        parts: list[str] = []
        top = breakdown.top_issues

        if top:
            top_issue, top_count, top_pct = top[0]
            parts.append(
                f"The dominant operational issue this week is '{top_issue}', "
                f"accounting for {top_pct}% of all feedback entries ({top_count} cases)."
            )

        if kpis.top_region and kpis.region_counts:
            top_count_region = kpis.region_counts.get(kpis.top_region, 0)
            parts.append(
                f"The highest complaint concentration is in {kpis.top_region} "
                f"with {top_count_region} entries — flagged for immediate regional review."
            )

        if kpis.csat_score < 3.5:
            parts.append(
                f"CSAT score of {kpis.csat_score:.1f}/5.0 is below the healthy threshold of 3.5. "
                "Immediate corrective action is recommended to prevent customer churn."
            )
        elif kpis.csat_score >= 4.0:
            parts.append(
                f"CSAT score of {kpis.csat_score:.1f}/5.0 reflects a satisfactory overall experience, "
                "though targeted improvements in the above issue categories will drive further gains."
            )

        neg_pct = kpis.sentiment_distribution.get("Negative", 0.0)
        if neg_pct >= 35.0:
            parts.append(
                f"Negative sentiment at {neg_pct}% is critically elevated. "
                "A proactive customer recovery campaign is strongly recommended."
            )

        if len(top) >= 2:
            _, _, second_pct = top[1]
            parts.append(
                f"Secondary issue '{top[1][0]}' at {second_pct}% warrants monitoring "
                "to prevent further escalation."
            )

        return " ".join(parts) if parts else (
            "Overall feedback patterns appear stable this week. "
            "Continue routine monitoring and maintain current operational standards."
        )

    def _build_actions(self, breakdown: IssueBreakdown) -> list[str]:
        """Build a de-duplicated, ranked list of recommended actions.

        Args:
            breakdown: Issue breakdown with top issues list.

        Returns:
            Up to 5 recommended action strings.
        """
        actions: list[str] = []
        seen: set[str] = set()

        for issue, _count, _pct in breakdown.top_issues[:3]:
            for action in _ACTION_LIBRARY.get(issue, []):
                if action not in seen:
                    actions.append(action)
                    seen.add(action)

        # Pad with defaults if fewer than 3 actions
        for action in _DEFAULT_ACTIONS:
            if len(actions) >= 5:
                break
            if action not in seen:
                actions.append(action)
                seen.add(action)

        return actions[:5]
