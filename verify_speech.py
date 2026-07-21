import sqlite3
import requests
from src.database import DB_PATH

def test_speech_ingestion():
    print("=" * 60)
    print("TESTING SPEECH AI AUDIO INGESTION PIPELINE")
    print("=" * 60)

    # 1. Create a dummy audio file bytes (representing a mock WAV file)
    mock_audio_content = b"RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x22\x56\x00\x00\x44\xac\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00\x00\x00\x00\x00"
    files = {"file": ("suspect_scam_call.wav", mock_audio_content, "audio/wav")}

    # 2. Call the FastAPI local endpoint
    print("Sending mock call audio to ingestion endpoint...")
    url = "http://127.0.0.1:8000/api/complaints/ingest-audio"
    
    try:
        response = requests.post(url, files=files)
        if response.status_code != 200:
            print(f"FAIL: Ingestion route failed with status {response.status_code}")
            print(response.text)
            return False
            
        data = response.json()
        print("Ingestion Successful! Response Data:")
        print(f"  Status:         {data['status']}")
        print(f"  Complaint ID:   {data['complaint_id']}")
        print(f"  Voice Print ID: {data['voice_print_id']}")
        print(f"  Spoof Score:    {data['spoof_score']}%")
        print(f"  Verdict:        {data['verdict']}")
        print(f"  Transcript:     {data['transcript'][:60]}...")
        
        cid = data["complaint_id"]
        vpid = data["voice_print_id"]
        
        # 3. Query local SQLite database directly to verify database records
        print("\nVerifying DB integration...")
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check complaint row
        cursor.execute("SELECT category, sub_category, risk_explanation, network_id FROM complaints WHERE complaint_id = ?", (cid,))
        comp_row = cursor.fetchone()
        if not comp_row:
            print("FAIL: Complaint record not inserted into DB!")
            conn.close()
            return False
        
        print("Database Verification:")
        print(f"  Category:         {comp_row[0]}")
        print(f"  Scam Sub-Type:    {comp_row[1]}")
        print(f"  Risk Explanation: {comp_row[2]}")
        print(f"  Network ID:       {comp_row[3]}")
        
        # Verify voice print entity is registered
        eid = f"voice_print::{vpid}"
        cursor.execute("SELECT entity_type, entity_value FROM entities WHERE entity_id = ?", (eid,))
        ent_row = cursor.fetchone()
        if not ent_row:
            print("FAIL: Voice print entity not registered in entities table!")
            conn.close()
            return False
            
        print(f"SUCCESS: Voice print '{ent_row[1]}' registered as type '{ent_row[0]}'.")
        
        # Verify link in complaint_entities
        cursor.execute("SELECT COUNT(*) FROM complaint_entities WHERE complaint_id = ? AND entity_id = ?", (cid, eid))
        link_exists = cursor.fetchone()[0] > 0
        if not link_exists:
            print("FAIL: Link between complaint and voice print entity is missing in Junction table!")
            conn.close()
            return False
            
        print("SUCCESS: Many-to-many relationship links established correctly.")
        
        conn.close()
        print("=" * 60)
        print("VERIFICATION COMPLETED: Speech AI Ingestion functions correctly!")
        print("=" * 60)
        return True
        
    except requests.exceptions.ConnectionError:
        print("FAIL: Cannot connect to FastAPI server. Please ensure python -m src.main is running on http://127.0.0.1:8000/.")
        return False
    except Exception as e:
        print(f"FAIL: Unexpected error during verify: {str(e)}")
        return False

if __name__ == "__main__":
    test_speech_ingestion()
