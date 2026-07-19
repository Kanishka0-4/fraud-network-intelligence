# Fraud Network Intelligence

An intelligent fraud investigation system for identifying coordinated fraud networks from cybercrime complaint data.

The project transforms unstructured complaint narratives into structured fraud intelligence by extracting fraud-related entities, connecting complaints through shared infrastructure, detecting coordinated fraud networks, and assigning explainable investigative risk scores.

## Overview

Traditional fraud analysis often examines complaints individually. However, multiple complaints may actually belong to the same coordinated fraud operation through shared infrastructure such as:

- Phone numbers
- UPI IDs
- Bank accounts
- URLs

This project uses entity extraction and graph-based analysis to identify these hidden relationships.

### Pipeline

Complaint Narratives
        ↓
Entity Extraction
        ↓
Complaint–Entity Graph Construction
        ↓
Fraud Network Detection
        ↓
Network Risk Scoring
        ↓
Prioritized Investigation

## 1. Entity Extraction

The entity extraction pipeline converts unstructured complaint narratives into structured fraud indicators.

Extracted entities include:

- Phone numbers
- UPI IDs
- Bank account numbers
- URLs
- Reported monetary loss

Normalization is applied where appropriate to handle variations in identifier representation.

The structured output is stored in:

`data/processed/extracted_entities.csv`

## 2. Fraud Network Detection

A graph-based approach is used to identify relationships between complaints.

The graph contains two primary node types:

- **Complaint nodes**
- **Entity nodes**

An edge connects a complaint to an entity when that entity appears in the complaint.

For example:

Complaint A → UPI X  
Complaint B → UPI X  
Complaint C → Bank Account Y

Complaints connected through shared fraud infrastructure can form connected components representing potential coordinated fraud networks.

The graph pipeline generates:

- `network_nodes.csv`
- `network_edges.csv`
- `detected_networks.csv`
- `network_summary.csv`

## 3. Risk Scoring

Detected graph components are assigned explainable investigative-priority scores.

Risk scoring considers:

- Number of linked complaints
- Cumulative reported financial loss
- Shared-entity connectivity
- Infrastructure diversity

Risk levels are categorized as:

- LOW
- MEDIUM
- HIGH
- CRITICAL

Single-complaint components are treated separately from coordinated multi-complaint networks so that high individual financial loss is not automatically interpreted as evidence of network-level coordination.

Risk scores represent **investigative priority**, not the probability that an individual or entity is criminal.

Output:

`data/processed/network_risk_scores.csv`

## Dataset and Evaluation

The source cybercrime dataset contains real complaint narratives and fraud-category information but does not provide verified ground-truth relationships identifying which complaints belong to the same coordinated fraud network.

To enable quantitative network evaluation, a **realistic semi-synthetic benchmark of 1,000 complaint narratives** was constructed using real complaint text as the base.

Known fraud-network relationships and structured fraud identifiers were overlaid while allowing variation in:

- Identifier availability
- Identifier representation
- Partial evidence across complaints
- Network sizes
- Fraud-infrastructure reuse

Ground-truth information is retained separately for evaluation and is not used by the network-detection algorithm during inference.

The benchmark contains 12 known coordinated networks of varying sizes together with independent/noise cases.

### Why Semi-Synthetic Evaluation?

Real-world fraud-network ground truth is difficult to obtain because public complaint datasets generally do not identify which complaints have been verified as belonging to the same criminal operation.

The semi-synthetic benchmark provides a known answer key, allowing precision, recall, and F1-score to be calculated objectively.

Results should therefore be interpreted as **benchmark performance**, not as claims of universal real-world accuracy.

## Evaluation Results

### Entity Extraction

| Entity Type | Precision | Recall | F1 |
|---|---:|---:|---:|
| Phone Numbers | 1.0000 | 1.0000 | 1.0000 |
| UPI IDs | 1.0000 | 1.0000 | 1.0000 |
| Bank Accounts | 1.0000 | 1.0000 | 1.0000 |
| URLs | 0.8107 | 0.8107 | 0.8107 |
| Amounts | 1.0000 | 1.0000 | 1.0000 |

These results are specific to the benchmark. Structured identifiers such as phone numbers, UPI IDs, and bank accounts were successfully handled by the implemented extraction and normalization rules, while heterogeneous URL representations presented a greater challenge.

### Fraud Network Link Detection

| Metric | Result |
|---|---:|
| Precision | **1.0000** |
| Recall | **0.9117** |
| F1 Score | **0.9538** |
| True Positives | **4,401** |
| False Positives | **0** |
| False Negatives | **426** |

The pipeline identified **12 coordinated multi-complaint networks**.

The smallest network was partially reconstructed because not all expected relationships survived entity extraction and normalization, demonstrating the effect of incomplete or heterogeneous evidence on graph connectivity.

### Risk Analysis

The 12 detected coordinated networks were prioritized as:

| Risk Level | Networks |
|---|---:|
| CRITICAL | 6 |
| HIGH | 5 |
| MEDIUM | 1 |

The remaining graph components primarily represented individual complaints and were scored separately from coordinated network risk.

## Project Structure

```text
fraud-network-intelligence/
│
├── data/
│   └── processed/
│       ├── fraud_network_realistic_1000.csv
│       ├── fraud_network_realistic_ground_truth_1000.csv
│       ├── fraud_network_realistic_ground_truth_links_1000.csv
│       ├── extracted_entities.csv
│       ├── network_nodes.csv
│       ├── network_edges.csv
│       ├── detected_networks.csv
│       ├── network_summary.csv
│       └── network_risk_scores.csv
│
├── src/
│   ├── extraction/
│   │   └── entity_extractor.py
│   │
│   ├── graph/
│   │   └── fraud_network.py
│   │
│   └── risk/
│       └── risk_scoring.py
│
├── requirements.txt
└── README.md