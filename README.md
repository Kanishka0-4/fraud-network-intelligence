# Fraud Network Intelligence Platform

An intelligent fraud investigation platform for identifying and analyzing coordinated fraud networks from cybercrime complaint data. 

The project transforms unstructured complaint narratives into structured, linked fraud intelligence by parsing suspicous infrastructure (phones, UPIs, bank accounts, and URLs), constructing graph-based networks, and presenting them in a premium glassmorphic investigator dashboard with Gemini AI-generated summaries and case briefs.

---

## Architecture & Features

1. **Unified Graph Processing Pipeline (`src/pipeline.py`)**:
   - Parses phone numbers, UPI IDs, bank accounts, and URLs using regex and sanitization rules.
   - Leverages **Gemini API** (`gemini-3.5-flash`) for category classification, impersonated authority extraction, and on-demand complaint summaries.
   - Builds real-time connectivity graphs (using NetworkX) to group complaints with shared infrastructure.
   - Computes prioritize risk scoring (scoring from 0 to 100) categorization into `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL` risk networks.
   
2. **REST Web Server (`src/main.py`)**:
   - Built with **FastAPI** to serve the single-page application and expose network analytical endpoints.
   - `/api/dashboard/stats`: Returns aggregated platform metrics (total loss, cases, networks, entities).
   - `/api/networks`: Lists detected fraud networks.
   - `/api/networks/{id}`: Detailed view of a network (risk explanation, connected complaints, shared entities).
   - `/api/complaints/{id}`: Complaint detail API with on-demand generated and cached AI Case Briefs.
   - `/api/complaints/ingest`: Processes single complaint text inputs.
   - `/api/complaints/upload`: Bulk CSV processing pipeline.

3. **Investigator Dashboard (`static/`)**:
   - **Main Dashboard**: Metric KPI counters, category distribution graphs, and a real-time table of recent complaints with multi-field searching (filtering by ID, category, or location) and a Delete action.
   - **Network Explorer**: Interactive D3.js force-directed graph depicting top multi-complaint coordination rings. Clicking nodes reveals narrative descriptions and their individual AI Case Brief popup cards.
   - **Geospatial map**: Leaflet.js interactive maps showing geospatial clustering of cases based on location narratives.
   - **Investigation Queue**: Tabular list of fraud clusters sorted by risk score. Displays AI operational patterns, freeze actions, and sub-graphs inside slide-out drawers.
   - **Ingest Form**: Web interface for submitting new narratives or uploading bulk CSV datasets.

---

## Quick Start & Installation

### 1. Prerequisites
- **Python 3.10+** installed on your system.

### 2. Setup Workspace
Clone the repository (if not already cloned) and install the dependencies:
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

## Project Structure

```text
fraud-network-intelligence/
│
├── data/
│   └── processed/
│       ├── fraud_network_realistic_1000.csv  # 1,000 complaint benchmark
│       └── fraud_intelligence.db            # SQLite database file (auto-generated)
│
├── src/
│   ├── database.py       # DB initialization & seeding scripts
│   ├── pipeline.py       # Graph parsing, Gemini briefs & NetworkX clustering logic
│   └── main.py           # FastAPI REST API endpoints
│
├── static/               # Glassmorphic frontend dashboard
│   ├── index.html        # App layout templates
│   ├── style.css         # Custom animations & responsive design tokens
│   └── app.js            # Leaflet, D3, Chart.js & API event bindings
│
├── requirements.txt      # Dependency list
├── verify.py             # Pipeline validation & seed runner script
└── README.md             # Project documentation
```