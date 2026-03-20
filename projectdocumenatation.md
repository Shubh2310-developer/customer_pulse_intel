# AI-Powered Customer Pulse & Process Intelligence System
### Project Structure + Documentation
> Built for D2C Operations, Logistics & CX Teams

---

## 📁 Project File Structure

```
pilgrim_ai_pulse/
│
├── app.py                          # Main Streamlit dashboard entry point
├── requirements.txt                # Python dependencies (all free/pip-installable)
├── README.md                       # Project documentation
│
├── data/
│   └── customer_feedback.csv       # Sample dataset (50–100 rows, D2C beauty/logistics)
│
└── modules/
    ├── __init__.py                 # Makes modules a Python package
    ├── sentiment.py                # Sentiment classifier (VADER — free, no API key)
    ├── insights.py                 # Issue extraction + KPI computation
    ├── report_generator.py         # Weekly Pulse Report builder (template-based)
    └── automation.py               # Rule-based automation suggestion engine
```

### File Responsibilities at a Glance

| File | Role | Free Tool Used |
|---|---|---|
| `app.py` | Streamlit UI, routing, layout | Streamlit (free) |
| `data/customer_feedback.csv` | Static seed dataset | Hand-crafted CSV |
| `modules/sentiment.py` | Positive / Neutral / Negative classification | VADER (nltk — free) |
| `modules/insights.py` | Issue keyword mapping + KPI maths | Pure Python + Pandas |
| `modules/report_generator.py` | Structured text report generation | Jinja2 templates (free) |
| `modules/automation.py` | Threshold-based automation suggestions | Rule engine (pure Python) |

---

---

# README.md

---

## 1. Project Overview

**AI-Powered Customer Pulse & Process Intelligence System** is a lightweight internal analytics tool built for D2C operations teams. It ingests customer feedback (ratings, text reviews, delivery data), runs automated sentiment and issue analysis, and surfaces a structured weekly "Pulse Report" with actionable automation suggestions — all inside a single Streamlit dashboard.

No paid APIs. No database. Runs locally in under 5 minutes.

---

## 2. Problem Statement

Fast-growing D2C brands like Pilgrim India receive hundreds of post-purchase feedback entries every week across channels — app reviews, delivery surveys, support tickets. Today this data:

- Sits in scattered CSVs with no structured analysis
- Requires a human analyst 3–4 hours per week to produce a summary report
- Offers no early-warning signal for operational issues (e.g. a surge in Mumbai delivery delays)
- Never feeds back into process improvement workflows automatically

The result: problems are discovered late, resolutions are reactive, and customer satisfaction scores drift without clear ownership.

This system fixes that by automating the full pipeline from raw feedback → insight → action suggestion in a single, lightweight tool.

---

## 3. Features

**Sentiment Analysis**
Classifies each customer feedback entry as Positive, Neutral, or Negative using VADER (Valence Aware Dictionary and sEntiment Reasoner) — a free, offline NLP tool from the nltk library, tuned for short consumer text.

**Issue Extraction**
Maps feedback text to operational issue categories using a keyword dictionary:
- Late Delivery
- Damaged Product
- Wrong Item Shipped
- Packaging Issue
- Poor Customer Support

Outputs a frequency breakdown showing which issues dominate in any given period.

**KPI Computation**
Automatically calculates:
- CSAT Score (average star rating)
- NPS Approximation (Promoters = ratings 4–5, Detractors = ratings 1–2, Passives = 3)
- Sentiment Distribution (% Positive / Neutral / Negative)
- Issue Frequency Table (count + %)

**Weekly Pulse Report**
Generates a structured, human-readable text report summarising:
- Top 3 issues this week and their frequency
- CSAT score with directional indicator
- Region with highest complaint volume
- Key insight paragraph
- 3–5 recommended actions

Built using Jinja2 templates — no LLM API key required.

**Automation Suggestion Engine**
Rule-based engine that reads detected issue patterns and recommends workflow automations:
- High late delivery rate → suggest proactive SMS/WhatsApp delivery alert workflow
- High damage rate → suggest packaging audit + warehouse QC checkpoint
- Wrong item rate above threshold → suggest SKU mapping audit + pick-pack checklist
- High negative sentiment volume → suggest escalation queue automation in support CRM

**Streamlit Dashboard**
Clean single-page UI with:
- File uploader (or loads default dataset automatically)
- KPI metric cards (CSAT, NPS, sentiment %)
- Sentiment distribution bar chart (Plotly)
- Issue breakdown pie chart (Plotly)
- Region-wise complaint heatmap (Plotly)
- Pulse Report text block (exportable)
- Automation suggestions panel

---

## 4. Tech Stack

| Layer | Tool | Cost |
|---|---|---|
| UI Framework | Streamlit | Free |
| Data Processing | Pandas | Free |
| Sentiment Analysis | VADER via nltk | Free |
| Charts & Visualisation | Plotly Express | Free |
| Report Templating | Jinja2 | Free |
| Automation Rules | Pure Python logic | Free |
| Dataset | CSV (static seed data) | Free |
| Runtime | Python 3.9+ | Free |

No cloud services. No paid APIs. No Docker required.

---

## 5. How to Run

**Step 1 — Clone or download the project**
```
git clone <repo-url>
cd pilgrim_ai_pulse
```

**Step 2 — Create a virtual environment (recommended)**
```
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

**Step 3 — Install dependencies**
```
pip install -r requirements.txt
```

**Step 4 — Download NLTK VADER data (one-time, ~1MB)**
```
python -c "import nltk; nltk.download('vader_lexicon')"
```

**Step 5 — Launch the dashboard**
```
streamlit run app.py
```

**Step 6 — Open in browser**
```
http://localhost:8501
```

Total setup time: under 5 minutes on a standard laptop.

---

## 6. Dataset Schema

File: `data/customer_feedback.csv`

| Column | Type | Description | Example |
|---|---|---|---|
| `order_id` | string | Unique order identifier | ORD-10042 |
| `customer_feedback` | string | Raw review / feedback text | "Package arrived 3 days late and was dented" |
| `rating` | integer (1–5) | Star rating given by customer | 2 |
| `delivery_time` | integer (days) | Actual delivery time in days | 8 |
| `issue_type` | string (optional) | Pre-labelled issue category if available | Late Delivery |
| `region` | string | City / delivery zone | Mumbai |

The seed CSV includes 75 rows spanning 6 cities (Mumbai, Delhi, Bangalore, Chennai, Hyderabad, Pune) with realistic D2C beauty product feedback reflecting common logistics and product issues.

---

## 7. Sample Output

**KPI Cards**
```
CSAT Score       NPS Score       % Negative
   3.6 / 5          -12             38%
```

**Top Issues Detected**
```
1. Late Delivery          — 34%
2. Damaged Packaging      — 22%
3. Wrong Item             — 14%
4. Poor Support Response  — 11%
5. Other                  — 19%
```

**Sample Pulse Report (Week of March 17–23)**
```
WEEKLY CUSTOMER PULSE REPORT
Period: March 17 – March 23, 2025
Generated: Automatically

TOP ISSUES THIS WEEK
  → Late Delivery         34%  ▲ +6% vs last week
  → Damaged Packaging     22%  ▲ +3% vs last week
  → Wrong Item Shipped    14%  — stable

CSAT: 3.6 / 5.0   ↓ from 3.8 last week

KEY INSIGHT
Delivery delays are concentrated in Mumbai and Pune, 
likely linked to last week's courier partner SLA breach.
Damaged packaging complaints correlate with orders using 
the older poly-mailer format — flagged for ops review.

RECOMMENDED ACTIONS
  1. Escalate SLA breach report to courier partner for Mumbai zone
  2. Switch high-value orders to rigid box packaging immediately
  3. Enable proactive "order delayed" WhatsApp notification trigger
  4. Audit pick-pack station 3 for wrong item dispatch pattern
  5. Brief CX team on elevated ticket volume expected this week
```

**Automation Suggestions Panel**
```
⚡ AUTOMATION OPPORTUNITY DETECTED

[HIGH PRIORITY]
Issue: Late Delivery rate at 34% (threshold: 25%)
Suggestion: Trigger automated WhatsApp/SMS delay notification 
            when order crosses Day 5 without delivery scan.
Estimated manual effort saved: ~120 CX tickets/week

[MEDIUM PRIORITY]
Issue: Damaged packaging at 22%
Suggestion: Auto-flag orders from warehouse zone B for QC hold.
            Route to packaging audit queue before dispatch.
Estimated impact: Reduce damage complaints by ~40%
```

---

## 8. Business Impact

**Process Excellence**
Eliminates 3–4 hours of manual weekly reporting by automating the full pipeline from raw CSV to structured insight. Standardises how operational issues are categorised and tracked over time.

**Customer Satisfaction**
Provides an early-warning system for satisfaction drops, enabling the CX team to act proactively — reaching out to affected customers before they escalate or churn. NPS and CSAT trend visibility drives accountability.

**Workforce Optimisation**
CX agents and operations managers no longer manually read through hundreds of feedback entries. The system surfaces what matters, so human effort is directed at resolution — not data wrangling. Estimated weekly savings: 5–8 person-hours across ops and CX roles.

**Automation of Repetitive Workflows**
The automation suggestion engine maps detected issue patterns directly to workflow triggers — creating a feedback loop between customer data and operational processes. Each suggestion is scoped, prioritised, and estimated for impact, making it immediately actionable without requiring a separate analysis cycle.

**Scalability**
The system is designed to accept any CSV export from existing tools (Shopify, Freshdesk, Typeform, Google Forms). No integration work required — upload and go. As data volume grows, the same pipeline scales without architectural changes.

---

## 9. Limitations & Future Roadmap

**Current Limitations**
- VADER sentiment accuracy is lower than transformer-based models for nuanced feedback
- No persistent storage — analysis resets on each session
- Report comparison (week-over-week) requires manual CSV uploads for both periods
- Region mapping relies on feedback data containing city names explicitly

**Future Enhancements (Phase 2)**
- Replace VADER with a free HuggingFace model (e.g. `cardiffnlp/twitter-roberta-base-sentiment`) for higher accuracy
- Add SQLite backend for trend persistence across sessions
- Connect directly to Shopify/Freshdesk API for live data pull
- Email Pulse Report auto-delivery via SMTP
- Slack/WhatsApp alert webhook for high-priority issue spikes

---

*Built as a portfolio-grade internal tool demonstrating AI + process intelligence applied to real D2C operations problems.*