"""modules/automation.py

Rule-based automation suggestion engine.

Reads detected issue frequencies and KPI thresholds, then surfaces
prioritised automation opportunities with estimated business impact.

No LLM required — purely deterministic threshold logic.

Typical usage::

    engine = AutomationEngine()
    suggestions = engine.generate(issue_breakdown, kpis)
    for s in suggestions:
        print(s.priority, s.title, s.description)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

from modules.insights import IssueBreakdown, KPIResult

logger = logging.getLogger(__name__)

# ── Type aliases ─────────────────────────────────────────────────────────────
Priority = Literal["HIGH", "MEDIUM", "LOW"]


# ── Data structures ───────────────────────────────────────────────────────────
@dataclass(frozen=True)
class AutomationSuggestion:
    """An actionable automation recommendation.

    Attributes:
        priority: Urgency level — ``"HIGH"``, ``"MEDIUM"``, or ``"LOW"``.
        issue: The detected operational issue driving this suggestion.
        title: Short headline for the suggestion.
        description: Detailed description of the recommended automation.
        estimated_impact: Estimated business impact text.
        trigger_value: The metric value that triggered this rule.
        threshold: The threshold at which this rule fires.
    """

    priority: Priority
    issue: str
    title: str
    description: str
    estimated_impact: str
    trigger_value: float
    threshold: float

    @property
    def priority_emoji(self) -> str:
        """Return an emoji representing the priority level."""
        return {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}[self.priority]


# ── Rule definitions ──────────────────────────────────────────────────────────
@dataclass(frozen=True)
class _Rule:
    """Internal representation of a single automation rule.

    Attributes:
        issue: Issue category this rule monitors.
        threshold: Percentage threshold above which the rule fires.
        priority: Urgency if the rule fires.
        title: Suggestion headline.
        description: Detailed action description.
        estimated_impact: Estimated business impact.
    """

    issue: str
    threshold: float
    priority: Priority
    title: str
    description: str
    estimated_impact: str


_DEFAULT_RULES: list[_Rule] = [
    _Rule(
        issue="Late Delivery",
        threshold=25.0,
        priority="HIGH",
        title="Proactive Delivery Delay Alert Automation",
        description=(
            "Trigger automated WhatsApp / SMS delay notification when an order "
            "crosses Day 5 without a delivery scan. Integrate with your courier "
            "partner API to pull real-time tracking events and send templated "
            "delay messages automatically."
        ),
        estimated_impact="~120 CX tickets saved per week, CSAT impact +0.3 pts",
    ),
    _Rule(
        issue="Damaged Product",
        threshold=15.0,
        priority="HIGH",
        title="Warehouse QC Hold & Packaging Audit Workflow",
        description=(
            "Auto-flag orders from high-damage warehouse zones for QC hold before "
            "dispatch. Route flagged SKUs to a packaging audit queue. Switch "
            "high-value orders to rigid box packaging immediately."
        ),
        estimated_impact="Estimated 40% reduction in damage complaints",
    ),
    _Rule(
        issue="Wrong Item Shipped",
        threshold=10.0,
        priority="HIGH",
        title="SKU Mapping Audit + Pick-Pack Checklist Enforcement",
        description=(
            "Trigger a full SKU mapping audit for high-mismatch product lines. "
            "Enforce barcode scan confirmation at pick-pack stations. Add a "
            "secondary verification step before dispatch for orders containing "
            "multiple SKUs."
        ),
        estimated_impact="~80% reduction in wrong-item dispatches",
    ),
    _Rule(
        issue="Packaging Issue",
        threshold=10.0,
        priority="MEDIUM",
        title="Packaging Standard Enforcement & Supplier Review",
        description=(
            "Flag all orders using the older poly-mailer format for immediate "
            "packaging review. Mandate padded inserts and bubble-wrap for glass "
            "bottles. Run a supplier compliance audit on packaging materials."
        ),
        estimated_impact="Estimated 50% reduction in packaging complaints",
    ),
    _Rule(
        issue="Poor Customer Support",
        threshold=10.0,
        priority="MEDIUM",
        title="Support Escalation Queue & SLA Bot Automation",
        description=(
            "Implement an automated escalation queue in the support CRM for "
            "tickets open > 4 hours without response. Deploy a chat-bot triage "
            "system to handle FAQs. Set up SLA breach alerts for senior agents."
        ),
        estimated_impact="Reduce average response time from 4hrs to <30 min",
    ),
]

# Sentiment-based rule (fires on negative sentiment %)
_HIGH_NEGATIVE_THRESHOLD: float = 35.0
_HIGH_NEGATIVE_RULE: _Rule = _Rule(
    issue="High Negative Sentiment",
    threshold=_HIGH_NEGATIVE_THRESHOLD,
    priority="HIGH",
    title="Proactive Customer Recovery Campaign",
    description=(
        "Trigger an automated recovery workflow for customers who left negative "
        "feedback: send a personalised apology message + a 10% discount voucher "
        "within 24 hours. Flag accounts for a follow-up call by the CX manager "
        "within 48 hours."
    ),
    estimated_impact="~25% improvement in recovery rate, reduces churn risk",
)


# ── Core engine ───────────────────────────────────────────────────────────────
class AutomationEngine:
    """Evaluates issue patterns against rule thresholds and returns suggestions.

    Example::

        engine = AutomationEngine()
        suggestions = engine.generate(issue_breakdown, kpis)
    """

    def __init__(self, rules: list[_Rule] | None = None) -> None:
        """Initialise the engine.

        Args:
            rules: Optional list of custom :class:`_Rule` objects.
                   Defaults to :data:`_DEFAULT_RULES`.
        """
        self._rules: list[_Rule] = rules or _DEFAULT_RULES
        logger.debug("AutomationEngine initialised with %d rules.", len(self._rules))

    # ── Public API ────────────────────────────────────────────────────────────

    def generate(
        self,
        breakdown: IssueBreakdown,
        kpis: KPIResult,
    ) -> list[AutomationSuggestion]:
        """Evaluate all rules and return triggered suggestions sorted by priority.

        Args:
            breakdown: Issue frequency data from :class:`~modules.insights.InsightsEngine`.
            kpis: Computed KPIs from :class:`~modules.insights.InsightsEngine`.

        Returns:
            List of :class:`AutomationSuggestion` objects, ordered
            ``HIGH → MEDIUM → LOW`` then by trigger value descending.
        """
        suggestions: list[AutomationSuggestion] = []

        # Evaluate issue-based rules
        for rule in self._rules:
            pct = breakdown.percentages.get(rule.issue, 0.0)
            if pct >= rule.threshold:
                suggestions.append(
                    AutomationSuggestion(
                        priority=rule.priority,
                        issue=rule.issue,
                        title=rule.title,
                        description=rule.description,
                        estimated_impact=rule.estimated_impact,
                        trigger_value=round(pct, 1),
                        threshold=rule.threshold,
                    )
                )
                logger.info(
                    "Rule fired: '%s' at %.1f%% (threshold: %.1f%%)",
                    rule.issue,
                    pct,
                    rule.threshold,
                )

        # Evaluate sentiment-based rule
        neg_pct = kpis.sentiment_distribution.get("Negative", 0.0)
        if neg_pct >= _HIGH_NEGATIVE_THRESHOLD:
            suggestions.append(
                AutomationSuggestion(
                    priority=_HIGH_NEGATIVE_RULE.priority,
                    issue=_HIGH_NEGATIVE_RULE.issue,
                    title=_HIGH_NEGATIVE_RULE.title,
                    description=_HIGH_NEGATIVE_RULE.description,
                    estimated_impact=_HIGH_NEGATIVE_RULE.estimated_impact,
                    trigger_value=round(neg_pct, 1),
                    threshold=_HIGH_NEGATIVE_THRESHOLD,
                )
            )

        # Sort: HIGH first, then MEDIUM, then LOW; within each, highest trigger first
        priority_order: dict[str, int] = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        suggestions.sort(
            key=lambda s: (priority_order[s.priority], -s.trigger_value)
        )
        return suggestions

    def no_suggestions_message(self) -> str:
        """Return a message when no automation thresholds are breached.

        Returns:
            Informational string to display in the UI.
        """
        return (
            "✅ All issue metrics are within healthy thresholds. "
            "No automation triggers required at this time. "
            "Continue monitoring weekly trends."
        )
