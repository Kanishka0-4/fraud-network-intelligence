import sqlite3
from src.database import init_db, seed_db_if_empty, DB_PATH
from src.pipeline import process_complaint, generate_complaint_summary

def run_verification():
    print("=" * 60)
    print("RUNNING PIPELINE INTEGRATION VERIFICATION")
    print("=" * 60)
    
    # 1. DB Init and Seed check
    init_db()
    seed_db_if_empty()
    
    if not DB_PATH.exists():
        print("FAIL: SQLite Database file was not created!")
        return
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM complaints")
    comp_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM entities")
    ent_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM networks")
    net_count = cursor.fetchone()[0]
    
    print(f"Database status:")
    print(f"  Complaints: {comp_count}")
    print(f"  Entities:   {ent_count}")
    print(f"  Networks:   {net_count}")
    
    if comp_count < 1000:
        print("FAIL: Seed data not fully populated!")
        conn.close()
        return
    else:
        print("SUCCESS: Database successfully seeded with 1,000 complaints.")
        
    print("\n" + "-" * 50)
    print("TESTING INGESTION PIPELINE FLOW ('CBI Fake Scam')")
    print("-" * 50)
    
    # Test narrative
    test_narrative = (
        "I received a WhatsApp call yesterday from +91-9876543210. The person claimed to be a CBI officer "
        "and said a parcel in my name was caught with illegal passports. They said I was under 'digital arrest' "
        "and forced me to transfer ₹1,50,000 to a safe RBI account with the UPI ID rbi.safe@ybl."
    )
    
    print("Ingesting test complaint narrative...")
    cid = process_complaint(test_narrative)
    print(f"Created Complaint ID: {cid}")
    
    # Check if complaint is in DB
    cursor.execute("""
        SELECT complaint_id, category, amount, location, impersonated_authority, risk_score, risk_level, network_id 
        FROM complaints WHERE complaint_id = ?
    """, (cid,))
    comp_data = cursor.fetchone()
    
    if not comp_data:
        print(f"FAIL: Complaint {cid} was not inserted into complaints table!")
        conn.close()
        return
        
    print("\nProcessed Complaint Record in DB:")
    print(f"  Complaint ID:           {comp_data[0]}")
    print(f"  Category:               {comp_data[1]}")
    print(f"  Reported Amount:        Rs. {comp_data[2]:,.2f}")
    print(f"  Location Extracted:     {comp_data[3]}")
    print(f"  Authority Impersonated: {comp_data[4]}")
    print(f"  Risk Score:             {comp_data[5]}")
    print(f"  Risk Level:             {comp_data[6]}")
    print(f"  Network ID Assigned:    {comp_data[7]}")
    
    # Verify entities were extracted and saved
    cursor.execute("""
        SELECT e.entity_type, e.entity_value 
        FROM entities e
        JOIN complaint_entities ce ON e.entity_id = ce.entity_id
        WHERE ce.complaint_id = ?
    """, (cid,))
    linked_entities = cursor.fetchall()
    
    print("\nExtracted Entities Linked in DB:")
    for etype, evalue in linked_entities:
        print(f"  - {etype.upper()}: {evalue}")
        
    # Check if network has other connected complaints (demonstrating linking)
    net_id = comp_data[7]
    if net_id:
        cursor.execute("SELECT COUNT(*) FROM complaints WHERE network_id = ?", (net_id,))
        net_member_count = cursor.fetchone()[0]
        cursor.execute("SELECT risk_score, risk_level, risk_explanation FROM networks WHERE network_id = ?", (net_id,))
        net_row = cursor.fetchone()
        print(f"\nConnected Network {net_id} Status:")
        print(f"  Total Linked Complaints: {net_member_count}")
        print(f"  Network Risk Score:      {net_row[0]}")
        print(f"  Network Risk Level:      {net_row[1]}")
        print(f"  Network Explanation:     {net_row[2]}")
    else:
        print("\nNo network link established (Single complaint cluster).")
        
    # Test complaint summary generation
    print("\nTesting Complaint AI Summary Generation...")
    summary = generate_complaint_summary(cid)
    try:
        print(f"Generated Complaint Summary:\n{summary}")
    except UnicodeEncodeError:
        print(f"Generated Complaint Summary:\n{summary.encode('ascii', errors='replace').decode('ascii')}")
        
    conn.close()
    print("=" * 60)
    print("VERIFICATION COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    run_verification()
