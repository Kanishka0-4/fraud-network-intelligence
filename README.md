# Fraud Network Intelligence Platform

An intelligent, interactive fraud investigation platform designed to identify, analyze, and prioritize coordinated cybercrime networks from unstructured complaint narratives.

The platform transforms raw text narratives into linked intelligence by automatically parsing suspicious infrastructure indicators (phone numbers, UPI IDs, bank accounts, and URLs), establishing graph-based relationship clusters, and visualizing them in a high-fidelity glassmorphic investigator dashboard complete with Gemini AI-generated summaries and briefs.

---

## 🚀 Key Features

* **Unified Graph Resolution Engine**: Leverages NetworkX to dynamically group individual complaints into disjoint subgraphs (networks) based on shared infrastructure indicators.
* **Prioritized Threat Scoring**: Computes dynamic risk indexes (0 to 100) categorization into `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL` risk tiers to highlight active syndicates.
* **Dual-Engine Semantic Extractor**: Extracts categories, entities, and locations using Gemini API (`gemini-3.5-flash`) with a rule-based offline fallback engine.
* **Premium Glassmorphic Investigator Dashboard**:
  * **Operational Overview**: Metric KPIs, live category breakdowns, and a real-time table of recent complaints with multi-field search and deletion controls.
  * **Network Explorer**: Interactive D3.js force-directed graph depicting shared entities. Click on nodes to load narratives and AI briefings.
  * **Geospatial Map**: Leaflet.js interactive maps showing geospatial clustering based on resolved coordinates.
  * **Investigation Queue**: Threat list sorted by risk score with operational sliding drawer profiles.
  * **Ingest Form**: Ingest single narrative reports or upload bulk CSV datasets with optimized database writes.

---

## 📂 Project Architecture

```text
fraud-network-intelligence/
│
├── data/
│   └── processed/
│       ├── fraud_network_realistic_1000.csv  # 1,000 complaint benchmark dataset
│       ├── extracted_entities.csv            # Pre-seeded indicators
│       ├── detected_networks.csv             # Pre-seeded clusters
│       └── fraud_intelligence.db            # SQLite database file (auto-generated)
│
├── src/
│   ├── database.py       # SQLite schemas, connection factory & benchmark seeding
│   ├── pipeline.py       # Regular expressions, Gemini extraction, & NetworkX clustering
│   └── main.py           # FastAPI REST API serving dashboards and data endpoints
│
├── static/               # Glassmorphic frontend dashboard
│   ├── index.html        # Single-page template structures
│   ├── style.css         # Modern styling rules, custom scrollbars, animations
│   └── app.js            # Leaflet, D3, Chart.js & state handling logic
│
├── requirements.txt      # Pinned environment requirements
├── verify.py             # E2E integration test & database seed runner
├── DEVELOPER.md          # Comprehensive developer guide (schemas, scoring formulas)
├── EVALUATION.md         # System evaluation metrics (accuracy, recall, lead time)
└── README.md             # Project user guide
```

---

## 🛠️ Quick Start & Installation

### 1. Prerequisites
- **Python 3.10+** installed on your system.

### 2. Workspace Setup
Clone the repository and install the dependencies:
```bash
# Clone the repository
git clone https://github.com/Kanishka0-4/fraud-network-intelligence.git
cd fraud-network-intelligence

# Install Python requirements
pip install -r requirements.txt
```

### 3. Configure Gemini API Key
Create a `.env` file in the root directory and add your Gemini API Key:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
*(If no API key is specified, the application automatically uses its local rule-based heuristic fallback engine so that all summary features continue to work offline).*

### 4. Seed Database & Run Verification
Run the verification suite to create the SQLite database, seed the initial 1,000 benchmark complaints, and run an end-to-end ingestion/re-clustering test:
```bash
python verify.py
```

### 5. Launch the Web Server
Start the FastAPI server:
```bash
python -m src.main
```

The server will initialize and watch for file updates on **`http://127.0.0.1:8000/`**. Open this URL in your web browser to access the investigator dashboard.

---

## 📖 Documentation

* **[DEVELOPER.md](file:///d:/coding/hacka/DEVELOPER.md)**: Detailed technical specifications, database schemas, graph resolution algorithms, risk formulas, and REST API structures.
* **[EVALUATION.md](file:///d:/coding/hacka/EVALUATION.md)**: System performance evaluations covering scam category precision, network detection lead times, false positive rate metrics, and evidence admissibility.