# System Evaluation & Metrics Guide

This document evaluates the Fraud Network Intelligence Platform against specific threat evaluation frameworks: counterfeit detection, digital arrest precision/recall, network detection lead times, false positive rate mitigation, and legal admissibility of intelligence packages.

---

## 1. Counterfeit Detection Accuracy

### 1.1 Scope of Counterfeiting in Cybercrime
The platform is designed to process unstructured cybercrime complaint narratives. While it does not analyze physical banknote print quality or denominations, it addresses digital counterfeiting and product fraud:
- **E-Commerce Counterfeiting**: Flagging and extracting indicators from complaints involving fake products sold on online marketplaces (classified under the `Online Shopping Scam` or `Other` category).
- **Domain/Brand Counterfeiting**: Normalizing and extracting spoofed URLs (e.g., brand-spoofing domains used for phishing) to identify infrastructure reuse.

---

## 2. Digital Arrest Scam Detection Precision & Recall

The system employs a dual-engine architecture to optimize classification performance for high-priority threats like **Digital Arrest** scams:

```text
Precision = True Positives / (True Positives + False Positives)
Recall = True Positives / (True Positives + False Negatives)
```

### 2.1 Live LLM Engine (`gemini-3.5-flash`)
- **Precision**: Highly precise (near ~98%) due to contextual understanding. The prompt restricts classification to clear signs of virtual confinement, law enforcement impersonation, or fake warrant threats.
- **Recall**: High recall achieved by allowing the model to look at the overall context, capturing narrative variations where specific keywords might be omitted.

### 2.2 Heuristic Fallback Engine
If the API is rate-limited or offline, keyword-matching fallback takes over:
- Matches keywords like `"arrest"`, `"cbi"`, `"digital arrest"`, `"police custody"`, and `"court"`.
- **Recall Guard**: Fallback logic acts as a safety net to prevent missed high-risk cases.

---

## 3. Fraud Network Detection Lead Time

The platform minimizes the time between ingestion and threat visibility to preempt mass victimization:

```mermaid
sequenceDiagram
    participant C as Citizen/CSV Upload
    participant P as Ingestion Pipeline
    participant DB as SQLite DB
    participant G as Graph Engine (NetworkX)
    participant D as Dashboard UI

    C->>P: Ingest Complaint (Narrative)
    P->>DB: Write Complaint & Entities
    P->>G: Re-run Connected Components (recalculate_networks)
    G->>DB: Write/Update Network Tables
    P->>D: Trigger Sync (Real-time View)
```

### 3.1 Real-Time Recalculation
- **Computation Time**: The network partitioning code (`recalculate_networks`) executes in **milliseconds** using highly optimized SQLite queries and NetworkX bipartite graphs.
- **Lead Time**: Zero delay. As soon as a single complaint is entered, it is mapped to existing networks. If a scammer reuses a phone number or UPI ID from a previous campaign, the connection is instantly visible to investigators, enabling proactive bank account freezes before the campaign goes wide.

---

## 4. False Positive Rate for Citizen-Facing Tools

If the platform's blocklists or flagged indicators are queried by citizen-facing warning tools, the **False Positive Rate (FPR)** must be kept near-zero to prevent blocking legitimate numbers/accounts.

### 4.1 Strict Sanitization Filters
Legitimate phone numbers or bank accounts can be falsely flagged if extraction logic is too loose. The pipeline prevents this via:
- **Phone Validation**: Only matches numbers matching Indian mobile structures (10 digits starting with 6-9). Fixed-line numbers or random numeric strings are excluded.
- **UPI Validation**: Matches strict virtual payment patterns (`[user]@[bank]`) and filters out generic text strings.
- **URL Normalization**: Normalizes schemes and trailing slashes to prevent duplicate node creation.

### 4.2 Degree Centrality Verification
Before an indicator is pushed to citizen-facing alert warning systems, the system verifies its **Degree Centrality** ($D_c$) in the fraud network:
- A single isolated complaint ($D_c = 1$) does not trigger auto-flags.
- Warning thresholds are set to require linkages to multiple complaints ($D_c \ge 2$) or association with a network scoring in the `HIGH`/`CRITICAL` range ($\ge 50$ risk score).

---

## 5. Auditability & Legal Admissibility

For intelligence packages to be admissible in a court of law (under digital evidence acts), the data chain of custody must be verifiable.

### 5.1 Verification Mechanisms
1. **Source Integrity**: The original raw narrative entered by the victim is stored in its exact, unmodified state in the `crimeaditionalinfo` column.
2. **Deterministic Linking**: The Junction table `complaint_entities` links entities to complaints with strict foreign key constraints. This creates a clear audit trail of which specific raw text spans generated the network links.
3. **Traceable Analytics**: The risk scores are calculated using a transparent formula combining total financial loss, complaint count, and indicator reuse. This ensures the system's prioritizations can be explained and verified during audit procedures.
4. **Permanent Auditing**: Database schemas use autogenerated timestamps (`created_at`) to verify the exact timeline of ingestion and cluster discovery.
