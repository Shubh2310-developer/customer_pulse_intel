# Customer Pulse Intel: AI-Powered Customer Pulse & Process Intelligence System

## 1. System Overview

**Customer Pulse Intel** is an offline, zero-dependency analytics engine built for D2C operations, logistics, and CX teams. It ingests post-purchase feedback, applies rule-based categorization alongside offline NLP sentiment analysis (VADER), and surfaces actionable intelligence.

The system is designed to run entirely locally without external API dependencies, operating as a deterministic pipeline that transforms unstructured feedback text into automated workflow suggestions.

## 2. Component Architecture

The system is structured as a modular data pipeline wrapped in a Streamlit presentation layer.

### System Components

1.  **Presentation Layer (`app.py`)**: A Streamlit dashboard that orchestrates the data pipeline, visualizes computed metrics via Plotly, and renders the intelligence report.
2.  **Sentiment Engine (`modules/sentiment.py`)**: Utilizes `nltk.sentiment.vader.SentimentIntensityAnalyzer` for offline text polarity classification.
3.  **Insights Engine (`modules/insights.py`)**: A pure-Python rules engine that applies regular expressions over text to extract operational issues and compute aggregate Key Performance Indicators (KPIs).
4.  **Automation Engine (`modules/automation.py`)**: A deterministic threshold-based system that maps detected issue distributions to actionable workflow suggestions.
5.  **Report Generator (`modules/report_generator.py`)**: A Jinja2-based templating engine that constructs a human-readable intelligence report from the extracted data constructs.

### Data Flow Diagram

```text
[ Raw CSV Feedback ] 
        ↓
( SentimentEngine ) → Appends Polarity (Positive/Neutral/Negative)
        ↓
( InsightsEngine )  → Applies Keyword Matching (Issue Extraction)
                    → Computes Aggregates (CSAT, NPS, Frequencies)
        ↓
( AutomationEngine) → Evaluates KPIs against Thresholds 
                    → Yields Targeted Action Recommendations
        ↓
( ReportGenerator ) → Compiles Text Report via Jinja2
        ↓
[ Presentation UI ] → Renders Dashboard (Plotly + Streamlit)
```

## 3. Applied Design Patterns

The codebase adheres strictly to object-oriented and data-driven design principles.

*   **Data Transfer Objects (DTOs)**: The system utilizes Python `@dataclass` extensively (e.g., `KPIResult`, `IssueBreakdown`, `AutomationSuggestion`) to ensure type safety and immutable state transfer between pipeline components.
*   **Strategy / Pipeline Pattern**: The analysis workflow is separated into distinct, stateless engines (`SentimentAnalyser`, `InsightsEngine`, `AutomationEngine`) that sequentially process dataframes.
*   **Template Method**: `ReportGenerator` relies on Jinja2 templates stored within the module to decouple presentation layout from analytical logic.
*   **Dependency Injection**: Engines are designed to accept custom configurations (like `keyword_map` in `InsightsEngine`) allowing for extensible rule definitions without modifying core logic.

## 4. Directory Structure

```text
customer_pulse_intel/
├── README.md                           # Architecture and execution documentation
├── requirements.txt                    # Explicit pip dependencies
├── app.py                              # Streamlit UI execution entrypoint
├── data/
│   └── customer_feedback.csv           # Seed dataset schema (order_id, feedback, rating, region)
└── modules/
    ├── __init__.py                     
    ├── automation.py                   # Rule-based threshold evaluation
    ├── insights.py                     # KPI calculation and issue extraction
    ├── report_generator.py             # Jinja2 text templating
    └── sentiment.py                    # VADER NLP classification
```

## 5. Deployment and Execution

### System Requirements
*   Python 3.9+
*   Local execution environment (No external API access required)

### Setup Instructions

1.  **Clone / Navigate** to the repository root.
2.  **Environment Setup**:
    ```bash
    python -m venv venv
    source venv/bin/activate  # (Linux/macOS)
    ```
3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
4.  **Initialize NLP Model**:
    Download the VADER lexicon (one-time local cache):
    ```bash
    python -c "import nltk; nltk.download('vader_lexicon')"
    ```
5.  **Execute the Application**:
    ```bash
    streamlit run app.py
    ```

The dashboard will securely instantiate at `http://localhost:8501`.

## 6. Constraints and Limitations

*   **Session State**: Analyzed data is not written to persistent storage. Refreshing the application reloads the default or uploaded dataset.
*   **Heuristic Extraction**: The `InsightsEngine` relies on regex keyword matching, which provides high determinism but lower contextual understanding than LLM-based approaches.
*   **Offline NLP**: VADER is optimized for short-text social/review data. Deeply nuanced or highly sarcastic feedback might be misclassified compared to transformer-based architectures.
