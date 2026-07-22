# 🛡️ Fraud Network Intelligence Platform: Master Documentation

**ET AI Hackathon 2026 | Problem Statement 6 — AI for Digital Public Safety**

---

## 1. Executive Summary & Core Objective

The **Fraud Network Intelligence Platform** is an end-to-end cybercrime investigation and threat prioritization system. It addresses the 'siloed complaint' problem by extracting and normalizing fraud infrastructure, linking complaints through a complaint–entity graph, and reconstructing coordinated fraud networks. The platform shifts traditional cybercrime investigation from a reactive, one-case-at-a-time review toward proactive, network-linked threat disruption.

It ingests unstructured cybercrime complaint narratives and audio recordings, automatically extracting suspicious infrastructure indicators. Threats are prioritized using a dynamic **0–100 Risk Score**, supported by a **Dual-Engine AI** architecture for investigator-ready case briefs, and visualized on a **Glassmorphic Investigator Dashboard** utilizing D3.js and Leaflet.js.

---

## 2. The Challenge: Why Siloed Complaint Analysis Fails

Traditional cybercrime workflows commonly examine complaints individually. A Digital Arrest scam, vishing incident, or UPI fraud complaint may be registered as a separate case file even when the same criminal syndicate is targeting many victims. When organized fraud operations reuse infrastructure (phone numbers, mule accounts, phishing URLs), these indicators remain buried in free-text narratives.

**Core Investigative Insight:**
What appears to be several independent complaints becomes one coordinated fraud operation when shared infrastructure is revealed:

```text
Complaint A ── Phone X ──┐
                         │
Complaint B ── Phone X ──┼──► SAME FRAUD NETWORK
               UPI Y     │
                         │
Complaint C ── UPI Y ────┘
```

---

## 3. End-to-End Processing & Architecture Flow

```mermaid
graph TD
    A[Unstructured Narrative / Audio / CSV Upload] --> B[Regex & NLP Entity Extractor]
    A --> C[Gemini AI / Rule-Based Semantic Classifier]
    A --> D[Speech AI Audio Forensic Module]
    
    B --> E[Normalize & Sanitize Identifiers]
    C --> F[Resolve Scam Type, Impersonation & Location]
    D --> G[Generate Voice Print Entity & Spoof Score]
    
    E --> H[SQLite Database Insertion]
    F --> H
    G --> H
    
    H --> I[NetworkX Graph Reconstruction Engine]
    I --> J[Disjoint Connected Components Partitioning]
    J --> K[Logarithmic Threat Priority Risk Scoring]
    K --> L[Cache AI Executive Briefing Summaries]
    
    L --> M[FastAPI REST API Layer]
    M --> N[Glassmorphic Dashboard / D3.js / Leaflet.js]
```

---

## 4. SQLite Database Schema (`fraud_intelligence.db`)

The database acts as the central nervous system of the platform, seamlessly integrating unstructured inputs with structured network metrics. By maintaining a clear separation between raw complaints and extracted suspect entities—bridged by a many-to-many junction table (`complaint_entities`)—the schema inherently supports complex bipartite graph queries and real-time re-clustering without data duplication.

The operational database powers the FastAPI web application, graph engine, and investigator dashboard.

| Table Name | Role | Primary Key | Key Data Points |
| --- | --- | --- | --- |
| **`complaints`** | Stores individual victim reports | `complaint_id` | Raw narrative, category, financial loss, geocoded coordinates, risk score, AI case brief |
| **`entities`** | Stores unique suspect indicators | `entity_id` | Composite ID (`type::value`), category (`phone`, `upi`, `bank_account`, `url`, `voice_print`) |
| **`complaint_entities`** | Junction table for graph mapping | `(complaint_id, entity_id)` | Foreign keys mapping complaints to extracted infrastructure |
| **`networks`** | Stores aggregated fraud clusters | `network_id` | Complaint count, total cumulative loss, highest degree entity, cluster threat score |

---

## 5. Core Backend Pipeline & Extraction Modules

### A. Entity Extraction & Normalization

Extracts identifiers from free-text narratives while neutralizing superficial representation differences.

* **Phone Numbers**: Matches 10-digit formats, stripping `+91` or `0` prefixes.
* **UPI IDs**: Extracts `[username]@[bank_psp]` formats, dropping trailing punctuation.
* **Bank Accounts**: Utilizes strict regex lookaheads for triggers like `account number` to prevent capturing phone numbers.
* **URLs**: Normalizes prefixes to `https://` and strips trailing slashes.

### B. Dual-Engine AI Intelligence

* **Primary (Gemini 3.5 Flash)**: Generates clinical markdown investigator briefs detailing operational patterns, key infrastructure to freeze, and actionable police steps.
* **Offline Fallback**: Switches seamlessly to local, rule-based keyword trees and hardcoded coordinate mapping if the API is unreachable.

### C. Speech AI & Multimodal Forensics

Accepts suspect audio recordings (`.wav`, `.mp3`) for deep forensic analysis. It generates full speech transcriptions, evaluates a synthetic voice/deepfake **Spoofing Score (0-100%)**, and extracts a **Voice Print Identifier** (e.g., `vp_a82bc`) as a first-class graph entity.

### D. Graph Resolution Engine

Constructs a bipartite graph using NetworkX. Complaints sharing infrastructure become connected through common entity nodes, allowing coordinated components to emerge from the data. Disjoint subgraph partitioning dynamically re-clusters the database into isolated criminal syndicates.

---

## 6. Threat Prioritization Risk Scoring

Detects connected components and ranks investigative priority using a multi-factor risk scoring model. Single-victim components are prevented from being treated as high-risk coordinated networks solely because of a large individual loss.

$$S = 100 \times \left( 0.35 \cdot S_{reach} + 0.30 \cdot S_{loss} + 0.25 \cdot S_{connectivity} + 0.10 \cdot S_{diversity} \right)$$

**Risk Tiers:**

| Score Range | Tier | Directive |
| --- | --- | --- |
| **75.01–100** | `CRITICAL` | Immediate high-priority coordinated-network investigation |
| **50.01–75** | `HIGH` | Priority infrastructure and financial investigation |
| **25.01–50** | `MEDIUM` | Active monitoring and cross-referencing |
| **0–25** | `LOW` | Lower-priority individual case review |

---

## 7. Note on Synthetic Benchmark Dataset Generation

> **Why the Semi-Synthetic Benchmark Was Created:**
> In real-world cybercrime datasets, ground-truth labels linking multiple independent complaints to a single, coordinated fraud syndicate are virtually non-existent because investigators typically lack the tools to see the connections.
> To rigorously evaluate the platform's ability to discover these hidden networks, a **1,000-complaint realistic semi-synthetic benchmark** was explicitly engineered. Source complaint narratives formed the textual base, but structured fraud identifiers and known network relationships were artificially overlaid for controlled evaluation. Ground truth was stored separately and not exposed to the graph detection engine during inference. This allowed the calculation of exact mathematical Precision, Recall, and F1 scores for network link detection.

---

## 8. Machine Learning Sequence Classifier

The system includes a local transformer model pipeline for offline categorization.

* **Preprocessing**: Cleans text, scopes categories down to financial/identity fraud, and soft-balances minority classes to prevent model bias.
* **Model**: Fine-tunes a PyTorch/HuggingFace `distilbert-base-uncased` model for sequence classification to reliably categorize unstructured narratives.

---

## 9. Front-End Investigator Dashboard

The frontend translates backend graph-analytics outputs into investigator-facing workflows using HTML/CSS/JS, D3.js, Leaflet.js, and Chart.js.

| Dashboard Region | Capabilities |
| --- | --- |
| **Top KPI Counters** | Total complaints, active networks, cumulative loss and summary statistics |
| **Network Explorer** | D3.js force-directed complaint/entity graph with zoom, filtering and detail drawers |
| **Geospatial Map** | Leaflet.js spatial clusters overlaid on CartoDB dark tiles (`dark_all`) |
| **Investigation Queue** | Risk-ranked networks from CRITICAL to MEDIUM |
| **Action Suite** | AI case briefs, operational summaries and draft investigative recommendations |

---

## 10. Evaluation & Benchmarking Results

The platform's performance on the 1,000-complaint benchmark demonstrated high reliability across extraction and resolution.

| Metric | Result | Interpretation |
| --- | --- | --- |
| **Entity Precision** | **100.00%** | Flawless extraction for Phones, UPIs, Bank Accounts, and Loss Amounts. |
| **Graph Link Precision** | **100.00%** | No false-positive pairwise links generated in the benchmark. |
| **Graph Link Recall** | **91.17%** | 4,401 of 4,827 expected multi-victim links successfully recovered. |
| **Graph Link F1** | **95.38%** | Strong benchmark reconstruction performance. |

---

## 11. Integration Verification & Test Suite

The system's end-to-end extraction, graph resolution, and AI summarization capabilities are validated via an integration suite ([`verify.py`](file:///d:/coding/hacka/verify.py)). The database successfully seeds 1,000 benchmark complaints before executing targeted operational test cases.

### Test Case 1: Digital Arrest Scam (CBI Officer Impersonation)

* **Narrative Input:** *"I received a WhatsApp call yesterday from +91-9876543210. The person claimed to be a CBI officer and said a parcel in my name was caught with illegal passports. They said I was under 'digital arrest' and forced me to transfer Rs 1,50,000 to a safe RBI account with the UPI ID rbi.safe@ybl in Delhi."*
* **System Extraction:**
  * **Category:** Digital Arrest
  * **Location:** Delhi (Geocoded: 28.6139, 77.2090)
  * **Impersonated Authority:** CBI
  * **Indicators:** Phone (`9876543210`), UPI (`rbi.safe@ybl`)
  * **Threat Priority:** **100.0** (`CRITICAL`)
* **Graph Resolution:** Instantly linked to **`NET_001`** (69 total victims; ₹4,433,000 cumulative loss).
* **AI Generated Case Brief:** The victim received a WhatsApp call from an individual impersonating a CBI officer who falsely claimed a parcel containing illegal passports was registered in their name. Under threat of "digital arrest," the victim was coerced into transferring Rs. 150,000 to a supposedly safe RBI account.

### Test Case 2: Courier Customs Scam (FedEx Narcotics Spoof)

* **Narrative Input:** *"I got a call from +91-9870000000 claiming to be FedEx Customs in Mumbai. They told me my parcel to Taiwan contained illegal MDMA drugs and demanded Rs. 85,000 to avoid arrest, transferred to beneficiary account 501801393407."*
* **System Extraction:**
  * **Category:** Courier Scam
  * **Location:** Mumbai (Geocoded: 19.0760, 72.8777)
  * **Impersonated Authority:** FedEx
  * **Indicators:** Phone (`9870000000`), Bank Account (`501801393407`)
  * **Threat Priority:** **100.0** (`CRITICAL`)
* **Graph Resolution:** Merged into **`NET_001`** via shared infrastructure, updating cluster totals to 70 victims and ₹4,518,000 cumulative loss.
* **AI Generated Case Brief:** The victim received a call from an individual impersonating a FedEx Customs official claiming a parcel sent to Taiwan contained illegal drugs (MDMA). Under threat of arrest, the victim transferred Rs. 85,000 to a specified bank account. This complaint connects to the network via key shared nodes including phone `9870000000` and bank account `501801393407`.

### Test Case 3: Investment Task & Phishing Scam (Telegram Crypto / Trading)

* **Narrative Input:** *"I was contacted on Telegram for high-yield investment tasks. I registered on phishing site https://secure-help11.example/pay and transferred Rs. 2,50,000 to UPI ID support11.desk@okaxis from Bengaluru after being promised double returns."*
* **System Extraction:**
  * **Category:** Investment Scam
  * **Location:** Bengaluru (Geocoded: 12.9716, 77.5946)
  * **Impersonated Authority:** None Specified
  * **Indicators:** UPI (`support11.desk@okaxis`), URL (`https://secure-help11.example/pay`)
  * **Threat Priority:** **100.0** (`CRITICAL`)
* **Graph Resolution:** Expanded **`NET_001`** to 71 total victim cases, raising the network's total cumulative loss to ₹4,768,000.
* **AI Generated Case Brief:** The victim was solicited on Telegram with promises of high-yield returns for completing online tasks. They were directed to a phishing website and subsequently persuaded to transfer Rs. 250,000 via UPI. The primary suspect entity in this network is the shared UPI ID `support11.desk@okaxis`.

---

## 12. ET AI Hackathon Alignment & Technology Coverage

This platform directly fulfills the core mandates of the ET AI Hackathon **Problem Statement 6: AI for Digital Public Safety** by providing a comprehensive, multi-modal intelligence fusion system. Here is a breakdown of how the platform maps to the specific technological pillars required:

* **Graph AI & Network Analysis (fraud ring mapping):** **Full Coverage.** This is the foundational engine of the platform. By utilizing NetworkX for bipartite graph construction and connected component partitioning, the system successfully exposes hidden criminal syndicates and calculates dynamic, multi-factor risk scores based on degree centrality and infrastructure diversity.
* **NLP / LLMs (scam script and voice pattern classification):** **Full Coverage.** Implements a Dual-Engine architecture using Google Gemini 3.5 Flash (LLM) for semantic extraction, authority impersonation detection, and case briefing. It is supplemented by a local PyTorch/DistilBERT sequence classifier for offline text categorization.
* **Speech AI (voice spoofing and AI-voice detection):** **Full Coverage.** The platform ingests suspect audio recordings to execute full speech transcriptions. It evaluates synthetic voice generation to assign a deepfake Spoofing Score (0-100%) and isolates unique "Voice Prints" to link criminals across multiple disjointed calls within the graph engine.
* **Geospatial Intelligence (crime mapping, patrol optimisation):** **Strong Coverage.** Extracted city data is geocoded and rendered on a custom Leaflet.js geospatial map overlaid on CartoDB dark tiles. This allows law enforcement to visualize jurisdictional hotspots and map the physical spread of localized threat rings.
* **Agentic AI for multi-source intelligence fusion:** **Strong Coverage.** The platform acts as an autonomous analytical agent. It continuously fuses unstructured text narratives, regex-based structured indicators, audio forensics, and graph centralities into a unified, actionable case brief for investigators without requiring manual intervention.
* **Computer Vision (counterfeit detection, deepfake identification):** **Domain-Specific Coverage.** While deepfake identification is a core capability of the platform, it is specifically targeted at *audio* deepfakes and voice spoofing (via the Speech AI module) to combat the rising threat of AI-generated vishing and digital arrest scams, rather than visual computer vision tasks.
