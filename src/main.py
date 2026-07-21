import io
import csv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from pathlib import Path
from src.database import get_db_connection, init_db, seed_db_if_empty
from src.pipeline import process_complaint, recalculate_networks, generate_network_summary, generate_complaint_summary

ROOT = Path(__file__).resolve().parents[1]

app = FastAPI(title="Fraud Network Intelligence Server", version="1.0")

# Enable CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize and Seed Database on startup
@app.on_event("startup")
def startup_db():
    init_db()
    seed_db_if_empty()

# DTO for manual complaint ingestion
class IngestRequest(BaseModel):
    text: str

@app.post("/api/complaints/ingest")
def ingest_complaint(req: IngestRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Complaint text cannot be empty.")
    try:
        cid = process_complaint(req.text)
        return {"status": "success", "complaint_id": cid}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/complaints/ingest-audio")
async def ingest_audio(file: UploadFile = File(...)):
    if not file.filename.lower().endswith((".mp3", ".wav", ".m4a", ".ogg")):
        raise HTTPException(status_code=400, detail="Unsupported audio file format.")
    
    try:
        content = await file.read()
        from src.pipeline import transcribe_and_analyze_audio
        
        # 1. Transcribe & run voice analytics
        analysis = transcribe_and_analyze_audio(content, file.filename)
        transcript = analysis["transcript"]
        voice_print = analysis["voice_print_id"]
        spoof_score = analysis["spoof_score"]
        verdict = analysis["verdict"]
        
        # 2. Ingest complaint using the transcript and link the voice print entity!
        cid = process_complaint(transcript, voice_print=voice_print)
        
        # 3. Add synthetic score/verdict data to the database row for case briefing reference
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE complaints 
            SET sub_category = ?, risk_explanation = ? 
            WHERE complaint_id = ?
        """, (verdict, f"Speech AI Audit: Spoof Score {spoof_score}% ({verdict})", cid))
        conn.commit()
        conn.close()
        
        return {
            "status": "success",
            "complaint_id": cid,
            "transcript": transcript,
            "voice_print_id": voice_print,
            "spoof_score": spoof_score,
            "verdict": verdict
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Audio ingestion failed: {str(e)}")

@app.post("/api/complaints/upload")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed.")
    
    try:
        content = await file.read()
        decoded = content.decode("utf-8")
        csv_reader = csv.reader(io.StringIO(decoded))
        
        # Check header
        header = next(csv_reader)
        # We look for a column representing complaint narrative
        # e.g., 'crimeaditionalinfo', 'complaint_text', 'text', or first column
        text_idx = -1
        for idx, col in enumerate(header):
            if col.strip().lower() in ["crimeaditionalinfo", "complaint_text", "text", "description"]:
                text_idx = idx
                break
        if text_idx == -1:
            # Fallback to second column or first column
            text_idx = 1 if len(header) > 1 else 0
            
        complaints_processed = 0
        
        # Import all rows without recalculating networks on each row (performance optimization)
        # We temporarily patch or call custom insertion, or just run process_complaint with custom bypass.
        # Let's inspect process_complaint. To make it simple, we can run process_complaint but we bypass
        # recalculate_networks() inside this loop, and then call recalculate_networks() once at the end!
        # We can implement a quick custom insertion loop here:
        from src.pipeline import extract_regex_entities, extract_semantic_gemini, LOCATION_COORDS
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Fetch current max ID
        cursor.execute("SELECT MAX(CAST(SUBSTR(complaint_id, 2) AS INTEGER)) FROM complaints WHERE complaint_id LIKE 'R%'")
        row = cursor.fetchone()
        next_id = (row[0] if row and row[0] is not None else 1000) + 1
        
        for row_data in csv_reader:
            if not row_data or len(row_data) <= text_idx:
                continue
            narrative = row_data[text_idx].strip()
            if not narrative:
                continue
                
            complaint_id = f"R{next_id:04d}"
            next_id += 1
            
            # Extract
            phones, upis, banks, urls, amounts = extract_regex_entities(narrative)
            amount = float(amounts[0]) if amounts else 0.0
            category, authority, location = extract_semantic_gemini(narrative)
            
            # Geolocate
            lat, lon = None, None
            if location:
                loc_lower = location.lower()
                if loc_lower in LOCATION_COORDS:
                    lat, lon = LOCATION_COORDS[loc_lower]
                    
            cursor.execute("""
            INSERT OR REPLACE INTO complaints (
                complaint_id, crimeaditionalinfo, category, sub_category, amount, 
                location, latitude, longitude, impersonated_authority
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                complaint_id, narrative, category, "Uploaded CSV", 
                amount, location, lat, lon, authority
            ))
            
            entity_types = {"phone": phones, "upi": upis, "bank_account": banks, "url": urls}
            for etype, evalues in entity_types.items():
                for ev in evalues:
                    eid = f"{etype}::{ev}"
                    cursor.execute("INSERT OR IGNORE INTO entities (entity_id, entity_type, entity_value) VALUES (?, ?, ?)", (eid, etype, ev))
                    cursor.execute("INSERT OR IGNORE INTO complaint_entities (complaint_id, entity_id) VALUES (?, ?)", (complaint_id, eid))
            
            complaints_processed += 1
            
        conn.commit()
        conn.close()
        
        # Recalculate graph and risk scores once for the entire batch
        recalculate_networks()
        
        return {"status": "success", "processed_count": complaints_processed}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CSV upload failed: {str(e)}")

@app.get("/api/dashboard/stats")
def get_dashboard_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Total Complaints
        cursor.execute("SELECT COUNT(*) FROM complaints")
        total_complaints = cursor.fetchone()[0]
        
        # Total Loss
        cursor.execute("SELECT SUM(amount) FROM complaints")
        total_loss = cursor.fetchone()[0] or 0.0
        
        # Active Coordinated Networks (complaint_count > 1)
        cursor.execute("SELECT COUNT(*) FROM networks")
        active_networks = cursor.fetchone()[0]
        
        # Total Unique Entities
        cursor.execute("SELECT COUNT(*) FROM entities")
        total_entities = cursor.fetchone()[0]
        
        # Risk distribution (networks)
        cursor.execute("SELECT risk_level, COUNT(*) FROM networks GROUP BY risk_level")
        risk_dist_rows = cursor.fetchall()
        risk_distribution = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for row in risk_dist_rows:
            level = row[0].upper()
            if level in risk_distribution:
                risk_distribution[level] = row[1]
                
        # Category distribution (complaints)
        cursor.execute("SELECT category, COUNT(*) FROM complaints GROUP BY category ORDER BY COUNT(*) DESC")
        cat_dist_rows = cursor.fetchall()
        category_distribution = {row[0]: row[1] for row in cat_dist_rows if row[0]}
        
        # Recent complaints (top 15)
        cursor.execute("""
        SELECT complaint_id, category, amount, location, risk_level, risk_score, network_id, created_at 
        FROM complaints 
        ORDER BY created_at DESC, complaint_id DESC LIMIT 15
        """)
        recent_rows = cursor.fetchall()
        recent_complaints = [dict(r) for r in recent_rows]
        
        # Entity Type distribution
        cursor.execute("SELECT entity_type, COUNT(*) FROM entities GROUP BY entity_type")
        ent_rows = cursor.fetchall()
        entity_distribution = {row[0]: row[1] for row in ent_rows}
        
        conn.close()
        
        return {
            "total_complaints": total_complaints,
            "total_loss": total_loss,
            "active_networks": active_networks,
            "total_entities": total_entities,
            "risk_distribution": risk_distribution,
            "category_distribution": category_distribution,
            "entity_distribution": entity_distribution,
            "recent_complaints": recent_complaints
        }
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/networks")
def get_networks():
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM networks ORDER BY risk_score DESC")
        rows = cursor.fetchall()
        networks = [dict(r) for r in rows]
        conn.close()
        return networks
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/networks/{network_id}")
def get_network_details(network_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Get network row info
        cursor.execute("SELECT * FROM networks WHERE network_id = ?", (network_id,))
        net_row = cursor.fetchone()
        if not net_row:
            conn.close()
            raise HTTPException(status_code=404, detail="Network not found.")
            
        net_info = dict(net_row)
        
        # Trigger summary generation on-demand if missing
        if not net_info.get("ai_summary"):
            # Generates it using Gemini (saves to DB)
            ai_summary = generate_network_summary(network_id)
            net_info["ai_summary"] = ai_summary
            
        # Get linked complaints
        cursor.execute("""
        SELECT complaint_id, crimeaditionalinfo, category, sub_category, amount, 
               location, impersonated_authority, risk_score, risk_level, risk_explanation, created_at 
        FROM complaints WHERE network_id = ? ORDER BY amount DESC
        """, (network_id,))
        comp_rows = cursor.fetchall()
        complaints = [dict(r) for r in comp_rows]
        
        # Get linked entities
        cursor.execute("""
        SELECT DISTINCT e.entity_id, e.entity_type, e.entity_value 
        FROM entities e
        JOIN complaint_entities ce ON e.entity_id = ce.entity_id
        JOIN complaints c ON ce.complaint_id = c.complaint_id
        WHERE c.network_id = ?
        """, (network_id,))
        ent_rows = cursor.fetchall()
        entities = [dict(e) for e in ent_rows]
        
        conn.close()
        return {
            "network": net_info,
            "complaints": complaints,
            "entities": entities
        }
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/complaints/{complaint_id}")
def get_complaint_details(complaint_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM complaints WHERE complaint_id = ?", (complaint_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Complaint not found.")
        
        comp_data = dict(row)
        
        # Generate AI summary if empty
        if not comp_data.get("ai_summary"):
            ai_sum = generate_complaint_summary(complaint_id)
            comp_data["ai_summary"] = ai_sum

        # Fetch extracted entities
        cursor.execute("""
            SELECT DISTINCT e.entity_type, e.entity_value 
            FROM entities e
            JOIN complaint_entities ce ON e.entity_id = ce.entity_id
            WHERE ce.complaint_id = ?
        """, (complaint_id,))
        ent_rows = cursor.fetchall()
        entities = {}
        for r in ent_rows:
            etype = r["entity_type"]
            eval = r["entity_value"]
            if etype not in entities:
                entities[etype] = []
            entities[etype].append(eval)
        comp_data["entities"] = entities
            
        conn.close()
        return comp_data
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/complaints/{complaint_id}")
def delete_complaint(complaint_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Check if complaint exists
        cursor.execute("SELECT network_id FROM complaints WHERE complaint_id = ?", (complaint_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Complaint not found.")
        
        # Delete from complaints
        cursor.execute("DELETE FROM complaints WHERE complaint_id = ?", (complaint_id,))
        # Delete from complaint_entities
        cursor.execute("DELETE FROM complaint_entities WHERE complaint_id = ?", (complaint_id,))
        conn.commit()
        conn.close()
        
        # Recalculate networks to adjust graph and scores
        recalculate_networks()
        
        return {"status": "success", "message": f"Complaint {complaint_id} deleted successfully."}
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/complaints/{complaint_id}/regenerate-summary")
def regenerate_complaint_summary(complaint_id: str):
    try:
        summary = generate_complaint_summary(complaint_id)
        return {"status": "success", "ai_summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/graph/overview")
def get_graph_overview(limit: int = 15):
    """
    Returns graph representation of the top N high-risk networks
    to prevent browser lag while showing the most critical connections.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Get top networks
        cursor.execute("SELECT network_id FROM networks ORDER BY risk_score DESC LIMIT ?", (limit,))
        net_rows = cursor.fetchall()
        top_nets = [r[0] for r in net_rows]
        
        if not top_nets:
            conn.close()
            return {"nodes": [], "links": []}
            
        # Fetch complaints in these networks
        placeholders = ",".join("?" for _ in top_nets)
        cursor.execute(f"""
        SELECT complaint_id, category, amount, risk_level, risk_score, network_id 
        FROM complaints WHERE network_id IN ({placeholders})
        """, top_nets)
        comp_rows = cursor.fetchall()
        complaints = [dict(r) for r in comp_rows]
        comp_ids = [c["complaint_id"] for c in complaints]
        
        # Fetch links for these complaints
        comp_placeholders = ",".join("?" for _ in comp_ids)
        cursor.execute(f"""
        SELECT complaint_id, entity_id FROM complaint_entities WHERE complaint_id IN ({comp_placeholders})
        """, comp_ids)
        link_rows = cursor.fetchall()
        
        # Fetch unique entities linked to these complaints
        ent_ids = list(set(r[1] for r in link_rows))
        entities = []
        if ent_ids:
            ent_placeholders = ",".join("?" for _ in ent_ids)
            cursor.execute(f"""
            SELECT entity_id, entity_type, entity_value FROM entities WHERE entity_id IN ({ent_placeholders})
            """, ent_ids)
            ent_rows = cursor.fetchall()
            entities = [dict(e) for e in ent_rows]
            
        conn.close()
        
        # Format Nodes & Links for D3
        nodes = []
        # Complaint nodes
        for c in complaints:
            nodes.append({
                "id": c["complaint_id"],
                "label": c["complaint_id"],
                "node_type": "complaint",
                "risk_level": c["risk_level"],
                "risk_score": c["risk_score"],
                "amount": c["amount"],
                "category": c["category"],
                "network_id": c["network_id"]
            })
        # Entity nodes
        for e in entities:
            nodes.append({
                "id": e["entity_id"],
                "label": e["entity_value"],
                "node_type": "entity",
                "entity_type": e["entity_type"],
                "network_id": ""  # Shared entity node doesn't have a single network ID
            })
            
        links = []
        for l in link_rows:
            links.append({
                "source": l[0],
                "target": l[1]
            })
            
        return {"nodes": nodes, "links": links}
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/graph/network/{network_id}")
def get_network_graph(network_id: str):
    """Returns nodes and links for a specific network cluster."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Get complaints in this network
        cursor.execute("""
        SELECT complaint_id, category, amount, risk_level, risk_score, network_id 
        FROM complaints WHERE network_id = ?
        """, (network_id,))
        comp_rows = cursor.fetchall()
        complaints = [dict(r) for r in comp_rows]
        comp_ids = [c["complaint_id"] for c in complaints]
        
        if not comp_ids:
            conn.close()
            return {"nodes": [], "links": []}
            
        # Get links
        placeholders = ",".join("?" for _ in comp_ids)
        cursor.execute(f"""
        SELECT complaint_id, entity_id FROM complaint_entities WHERE complaint_id IN ({placeholders})
        """, comp_ids)
        link_rows = cursor.fetchall()
        
        # Get entities
        ent_ids = list(set(r[1] for r in link_rows))
        entities = []
        if ent_ids:
            ent_placeholders = ",".join("?" for _ in ent_ids)
            cursor.execute(f"""
            SELECT entity_id, entity_type, entity_value FROM entities WHERE entity_id IN ({ent_placeholders})
            """, ent_ids)
            ent_rows = cursor.fetchall()
            entities = [dict(e) for e in ent_rows]
            
        conn.close()
        
        # Format Nodes & Links
        nodes = []
        for c in complaints:
            nodes.append({
                "id": c["complaint_id"],
                "label": c["complaint_id"],
                "node_type": "complaint",
                "risk_level": c["risk_level"],
                "risk_score": c["risk_score"],
                "amount": c["amount"],
                "category": c["category"],
                "network_id": c["network_id"]
            })
        for e in entities:
            nodes.append({
                "id": e["entity_id"],
                "label": e["entity_value"],
                "node_type": "entity",
                "entity_type": e["entity_type"],
                "network_id": network_id
            })
            
        links = [{"source": l[0], "target": l[1]} for l in link_rows]
        
        return {"nodes": nodes, "links": links}
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/geospatial/locations")
def get_geospatial_locations():
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        SELECT complaint_id, category, amount, location, latitude, longitude, risk_score, risk_level, network_id 
        FROM complaints WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        """)
        rows = cursor.fetchall()
        locations = [dict(r) for r in rows]
        conn.close()
        return locations
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

# Root endpoint serves index.html
@app.get("/")
def read_root():
    static_file = ROOT / "static" / "index.html"
    if static_file.exists():
        return FileResponse(static_file)
    return {"message": "Welcome to Fraud Network Intelligence. Static frontend not found yet. Access APIs at /docs"}

# Mount static folder
static_dir = ROOT / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="127.0.0.1", port=8000, reload=True)
