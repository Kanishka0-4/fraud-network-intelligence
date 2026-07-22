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
        
    test_cases = [
        {
            "name": "Test Case 1: Digital Arrest Scam (CBI / Passport)",
            "narrative": (
                "I received a WhatsApp call yesterday from +91-9876543210. The person claimed to be a CBI officer "
                "and said a parcel in my name was caught with illegal passports. They said I was under 'digital arrest' "
                "and forced me to transfer Rs 1,50,000 to a safe RBI account with the UPI ID rbi.safe@ybl in Delhi."
            )
        },
        {
            "name": "Test Case 2: Courier Customs Scam (FedEx / Narcotics)",
            "narrative": (
                "I got a call from +91-9870000000 claiming to be FedEx Customs in Mumbai. They told me my parcel "
                "to Taiwan contained illegal MDMA drugs and demanded Rs. 85,000 to avoid arrest, transferred to "
                "beneficiary account 501801393407."
            )
        },
        {
            "name": "Test Case 3: Investment Task & Phishing Scam (Telegram / Trading)",
            "narrative": (
                "I was contacted on Telegram for high-yield investment tasks. I registered on phishing site "
                "https://secure-help11.example/pay and transferred Rs. 2,50,000 to UPI ID support11.desk@okaxis "
                "from Bengaluru after being promised double returns."
            )
        }
    ]

    for idx, tc in enumerate(test_cases, 1):
        print("\n" + "=" * 60)
        print(f"RUNNING TEST CASE {idx}: {tc['name']}")
        print("=" * 60)
        print(f"Narrative Input:\n\"{tc['narrative']}\"\n")
        
        cid = process_complaint(tc['narrative'])
        print(f"--> Ingested successfully. Assigned Complaint ID: {cid}")
        
        # Query database for processed complaint metadata
        cursor.execute("""
            SELECT complaint_id, category, amount, location, impersonated_authority, risk_score, risk_level, network_id 
            FROM complaints WHERE complaint_id = ?
        """, (cid,))
        comp_data = cursor.fetchone()
        
        if comp_data:
            print("\nExtracted & Resolved Complaint Attributes:")
            print(f"  Category:               {comp_data[1]}")
            print(f"  Reported Amount:        Rs. {comp_data[2]:,.2f}")
            print(f"  Location Extracted:     {comp_data[3] or 'Not Specified'}")
            print(f"  Authority Impersonated: {comp_data[4] or 'None Specified'}")
            print(f"  Complaint Risk Score:   {comp_data[5]} ({comp_data[6]})")
            print(f"  Assigned Network ID:    {comp_data[7] or 'None (Single Case)'}")
            
        # Query extracted entities
        cursor.execute("""
            SELECT e.entity_type, e.entity_value 
            FROM entities e
            JOIN complaint_entities ce ON e.entity_id = ce.entity_id
            WHERE ce.complaint_id = ?
        """, (cid,))
        linked_entities = cursor.fetchall()
        
        print("\nExtracted Infrastructure Indicators:")
        for etype, evalue in linked_entities:
            print(f"  - [{etype.upper()}]: {evalue}")
            
        # Check network linkage details
        net_id = comp_data[7] if comp_data else None
        if net_id:
            cursor.execute("SELECT COUNT(*) FROM complaints WHERE network_id = ?", (net_id,))
            net_member_count = cursor.fetchone()[0]
            cursor.execute("SELECT risk_score, risk_level, risk_explanation FROM networks WHERE network_id = ?", (net_id,))
            net_row = cursor.fetchone()
            print(f"\nNetwork Cluster Linkage Status ({net_id}):")
            print(f"  Total Linked Victims:   {net_member_count} complaints")
            print(f"  Cluster Risk Score:     {net_row[0]} ({net_row[1]})")
            print(f"  Cluster Justification:  {net_row[2]}")
        else:
            print("\nNetwork Cluster Status: Standalone incident (no shared entities with other cases).")
            
        # Generate complaint AI summary
        print("\nGenerating AI Case Brief...")
        summary = generate_complaint_summary(cid)
        try:
            print(f"Generated AI Brief:\n{summary}")
        except UnicodeEncodeError:
            print(f"Generated AI Brief:\n{summary.encode('ascii', errors='replace').decode('ascii')}")
            
    conn.close()
    print("\n" + "=" * 60)
    print("ALL TEST CASES EXECUTED SUCCESSFULLY")
    print("=" * 60)

if __name__ == "__main__":
    run_verification()

