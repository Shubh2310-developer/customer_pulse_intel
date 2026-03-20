"""modules/__init__.py

Package initialiser for the Customer Pulse Intel modules.
Exposes the public API of each sub-module for convenient top-level imports.
"""

from __future__ import annotations

from modules.sentiment import SentimentAnalyser, SentimentResult
from modules.insights import InsightsEngine, KPIResult, IssueBreakdown
from modules.report_generator import ReportGenerator, PulseReport
from modules.automation import AutomationEngine, AutomationSuggestion

__all__ = [
    "SentimentAnalyser",
    "SentimentResult",
    "InsightsEngine",
    "KPIResult",
    "IssueBreakdown",
    "ReportGenerator",
    "PulseReport",
    "AutomationEngine",
    "AutomationSuggestion",
]
