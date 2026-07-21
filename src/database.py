import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "fraud_intelligence.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create tables
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS complaints (
        complaint_id TEXT PRIMARY KEY,
        crimeaditionalinfo TEXT,
        category TEXT,
        sub_category TEXT,
        amount REAL DEFAULT 0,
        location TEXT,
        latitude REAL,
        longitude REAL,
        impersonated_authority TEXT,
        risk_score REAL DEFAULT 0,
        risk_level TEXT DEFAULT 'LOW',
        risk_explanation TEXT,
        network_id TEXT,
        ai_summary TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Migration for existing databases
    try:
        cursor.execute("ALTER TABLE complaints ADD COLUMN ai_summary TEXT")
    except sqlite3.OperationalError:
        pass

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS entities (
        entity_id TEXT PRIMARY KEY, -- Format: type::value (e.g., phone::9876543210)
        entity_type TEXT,
        entity_value TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS complaint_entities (
        complaint_id TEXT,
        entity_id TEXT,
        PRIMARY KEY (complaint_id, entity_id),
        FOREIGN KEY (complaint_id) REFERENCES complaints (complaint_id) ON DELETE CASCADE,
        FOREIGN KEY (entity_id) REFERENCES entities (entity_id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS networks (
        network_id TEXT PRIMARY KEY,
        complaint_count INTEGER DEFAULT 0,
        entity_count INTEGER DEFAULT 0,
        total_loss REAL DEFAULT 0.0,
        top_entity TEXT,
        top_entity_type TEXT,
        top_entity_degree INTEGER DEFAULT 0,
        risk_score REAL DEFAULT 0.0,
        risk_level TEXT DEFAULT 'LOW',
        risk_explanation TEXT,
        ai_summary TEXT
    )
    """)

    conn.commit()
    conn.close()

def seed_db_if_empty():
    """Seeds the SQLite database using precomputed CSV files if the complaints table is empty."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Check if complaints are already populated
    cursor.execute("SELECT COUNT(*) FROM complaints")
    count = cursor.fetchone()[0]
    if count > 0:
        conn.close()
        return

    print("Seeding database with benchmark data...")

    # Load file paths
    raw_csv = ROOT / "data" / "processed" / "fraud_network_realistic_1000.csv"
    entities_csv = ROOT / "data" / "processed" / "extracted_entities.csv"
    networks_csv = ROOT / "data" / "processed" / "detected_networks.csv"
    risk_scores_csv = ROOT / "data" / "processed" / "network_risk_scores.csv"

    # Verify all seed files exist
    if not (raw_csv.exists() and entities_csv.exists() and networks_csv.exists() and risk_scores_csv.exists()):
        print("Warning: Pre-computed CSV files not found. Cannot seed database automatically.")
        conn.close()
        return

    # 1. Read datasets
    df_raw = pd.read_csv(raw_csv, dtype=str).fillna("")
    df_ent = pd.read_csv(entities_csv, dtype=str).fillna("")
    df_net = pd.read_csv(networks_csv, dtype=str).fillna("")
    df_risk = pd.read_csv(risk_scores_csv, dtype=str).fillna("")

    # Map networks stats
    risk_map = {}
    for _, r in df_risk.iterrows():
        risk_map[r["network_id"]] = {
            "complaint_count": int(r["complaint_count"]),
            "entity_count": int(r["entity_count"]),
            "total_loss": float(r["total_loss"]),
            "top_entity": r["top_entity"],
            "top_entity_type": r["top_entity_type"],
            "top_entity_degree": int(r["top_entity_degree"]),
            "risk_score": float(r["risk_score"]),
            "risk_level": r["risk_level"],
            "risk_explanation": r["risk_explanation"]
        }

    # Map complaint to network_id
    net_map = {}
    for _, r in df_net.iterrows():
        net_map[r["complaint_id"]] = r["detected_network_id"]

    # 2. Insert networks
    for net_id, data in risk_map.items():
        cursor.execute("""
        INSERT OR REPLACE INTO networks (
            network_id, complaint_count, entity_count, total_loss, 
            top_entity, top_entity_type, top_entity_degree, risk_score, 
            risk_level, risk_explanation
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            net_id, data["complaint_count"], data["entity_count"], data["total_loss"],
            data["top_entity"], data["top_entity_type"], data["top_entity_degree"],
            data["risk_score"], data["risk_level"], data["risk_explanation"]
        ))

    # Static offline location resolver for Indian cities mentioned in text
    location_coords = {
        "delhi": (28.6139, 77.2090),
        "mumbai": (19.0760, 72.8777),
        "bengaluru": (12.9716, 77.5946),
        "bangalore": (12.9716, 77.5946),
        "hyderabad": (17.3850, 78.4867),
        "chennai": (13.0827, 80.2707),
        "kolkata": (22.5726, 88.3639),
        "pune": (18.5204, 73.8567),
        "ahmedabad": (23.0225, 72.5714),
        "jaipur": (26.9124, 75.7873),
        "lucknow": (26.8467, 80.9462),
        "rudrapur": (28.9818, 79.3970),
        "chandigarh": (30.7333, 76.7794),
        "gurugram": (28.4595, 77.0266),
        "noida": (28.5355, 77.3910),
        "patna": (25.5941, 85.1376),
        "bhopal": (23.2599, 77.4126),
        "indore": (22.7196, 75.8577),
        "coimbatore": (11.0168, 76.9558),
        "kochi": (9.9312, 76.2673),
        "nagpur": (21.1458, 79.0882),
        "surat": (21.1702, 72.8311),
        "visakhapatnam": (17.6868, 83.2185),
    }

    # 3. Process and insert complaints & entities
    for _, r in df_raw.iterrows():
        cid = r["complaint_id"]
        text = r["crimeaditionalinfo"]
        cat = r["category"]
        sub = r["sub_category"]
        net_id = net_map.get(cid, "")

        # Extract amount from pre-extracted entities (first amount, default 0)
        ent_row = df_ent[df_ent["complaint_id"] == cid]
        amt = 0.0
        extracted_phones = []
        extracted_upis = []
        extracted_banks = []
        extracted_urls = []

        if not ent_row.empty:
            er = ent_row.iloc[0]
            # phone_numbers
            if er["phone_numbers"]:
                extracted_phones = [x.strip() for x in er["phone_numbers"].split("|") if x.strip()]
            # upis
            if er["upi_ids"]:
                extracted_upis = [x.strip() for x in er["upi_ids"].split("|") if x.strip()]
            # bank_accounts
            if er["bank_accounts"]:
                extracted_banks = [x.strip() for x in er["bank_accounts"].split("|") if x.strip()]
            # urls
            if er["urls"]:
                extracted_urls = [x.strip() for x in er["urls"].split("|") if x.strip()]
            # amounts
            if er["amounts"]:
                try:
                    amt = float(er["amounts"].split("|")[0])
                except:
                    amt = 0.0

        # Scan text for location
        found_loc = ""
        lat, lon = None, None
        text_lower = text.lower()
        for city, coords in location_coords.items():
            if city in text_lower:
                found_loc = city.capitalize()
                lat, lon = coords
                break

        # Scan text for authority impersonated (heuristics for seed data)
        authority = ""
        for auth in ["CBI", "ED", "FedEx", "DHL", "Police", "Customs", "TRAI", "RBI", "Bank Manager"]:
            if auth.lower() in text_lower:
                authority = auth
                break

        # Calculate a mock/base complaint risk score (if not in a network, it's low; if in network, match network risk)
        comp_risk_score = 0.0
        comp_risk_level = "LOW"
        comp_risk_explanation = "single-complaint component; Rs 0 reported loss; no multi-complaint coordination established"

        if net_id and net_id in risk_map:
            comp_risk_score = risk_map[net_id]["risk_score"]
            comp_risk_level = risk_map[net_id]["risk_level"]
            comp_risk_explanation = risk_map[net_id]["risk_explanation"]
        else:
            # Single complaint scoring
            comp_risk_score = min(49.99, float(min(amt, 100000) / 100000 * 40))
            if amt > 50000:
                comp_risk_level = "MEDIUM"
                comp_risk_explanation = f"single-complaint component; Rs {amt:,.0f} reported loss; no multi-complaint coordination established"

        cursor.execute("""
        INSERT OR REPLACE INTO complaints (
            complaint_id, crimeaditionalinfo, category, sub_category, amount, 
            location, latitude, longitude, impersonated_authority, risk_score, 
            risk_level, risk_explanation, network_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            cid, text, cat, sub, amt,
            found_loc, lat, lon, authority, comp_risk_score,
            comp_risk_level, comp_risk_explanation, net_id
        ))

        # Insert entities and build relationships
        entity_types = {
            "phone": extracted_phones,
            "upi": extracted_upis,
            "bank_account": extracted_banks,
            "url": extracted_urls
        }

        for etype, evalues in entity_types.items():
            for ev in evalues:
                eid = f"{etype}::{ev}"
                cursor.execute("""
                INSERT OR IGNORE INTO entities (entity_id, entity_type, entity_value) 
                VALUES (?, ?, ?)
                """, (eid, etype, ev))

                cursor.execute("""
                INSERT OR IGNORE INTO complaint_entities (complaint_id, entity_id) 
                VALUES (?, ?)
                """, (cid, eid))

    conn.commit()
    conn.close()
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    init_db()
    seed_db_if_empty()
