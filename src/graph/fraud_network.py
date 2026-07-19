from pathlib import Path
from itertools import combinations
import re, pandas as pd, networkx as nx

ROOT=Path(__file__).resolve().parents[2]; D=ROOT/"data"/"processed"
INP=D/"extracted_entities.csv"; GT=D/"fraud_network_realistic_ground_truth_1000.csv"
LINKS=D/"fraud_network_realistic_ground_truth_links_1000.csv"
NODES=D/"network_nodes.csv"; EDGES=D/"network_edges.csv"; DET=D/"detected_networks.csv"; SUM=D/"network_summary.csv"
COLS={"phone_numbers":"phone","upi_ids":"upi","bank_accounts":"bank_account","urls":"url"}

def vals(v):
    if pd.isna(v) or str(v).strip() in {"","nan"}: return []
    return list(dict.fromkeys(x.strip() for x in str(v).split("|") if x.strip()))
def amount(v):
    if pd.isna(v): return 0.
    xs=re.findall(r"\d+(?:\.\d+)?",str(v).replace(",",""))
    return float(xs[-1]) if xs else 0.

print("="*70); print("REALISTIC FRAUD NETWORK GRAPH + EVALUATION"); print("="*70)
df=pd.read_csv(INP,dtype=str); G=nx.Graph()
for _,r in df.iterrows():
    cid=r.complaint_id; G.add_node(cid,node_type="complaint",amount_lost=amount(r.amounts))
    for c,t in COLS.items():
        for v in vals(r[c]):
            nid=f"{t}::{v}"; G.add_node(nid,node_type="entity",entity_type=t,entity_value=v,amount_lost=0.)
            G.add_edge(cid,nid,entity_type=t)

components=sorted(nx.connected_components(G),key=len,reverse=True); dr=[]; sr=[]
for i,comp in enumerate(components,1):
    nid=f"NET_{i:03d}"; cs=[n for n in comp if G.nodes[n]["node_type"]=="complaint"]; es=[n for n in comp if G.nodes[n]["node_type"]=="entity"]
    loss=sum(G.nodes[c].get("amount_lost",0) for c in cs)
    for n in comp:G.nodes[n]["network_id"]=nid
    for c in cs: dr.append({"complaint_id":c,"detected_network_id":nid,"network_complaints":len(cs),"network_entities":len(es),"network_total_loss":loss})
    counts={t:sum(G.nodes[e].get("entity_type")==t for e in es) for t in ["phone","upi","bank_account","url"]}
    top=max(es,key=lambda e:G.degree(e)) if es else None
    sr.append({"network_id":nid,"complaint_count":len(cs),"entity_count":len(es),**{f"{t}_count":counts[t] for t in counts},
               "total_loss":loss,"top_entity":G.nodes[top].get("entity_value","") if top else "",
               "top_entity_type":G.nodes[top].get("entity_type","") if top else "","top_entity_degree":G.degree(top) if top else 0})
det=pd.DataFrame(dr); summ=pd.DataFrame(sr)
det.to_csv(DET,index=False); summ.to_csv(SUM,index=False)
pd.DataFrame([{"node_id":n,**d,"degree":G.degree(n)} for n,d in G.nodes(data=True)]).to_csv(NODES,index=False)
pd.DataFrame([{"source":a,"target":b,**d} for a,b,d in G.edges(data=True)]).to_csv(EDGES,index=False)

detlinks=set()
for e,d in G.nodes(data=True):
    if d["node_type"]!="entity":continue
    cs=sorted(n for n in G.neighbors(e) if G.nodes[n]["node_type"]=="complaint")
    detlinks.update(tuple(sorted(x)) for x in combinations(cs,2))
truth=pd.read_csv(LINKS,dtype=str)
truelinks={tuple(sorted((r.source_complaint,r.target_complaint))) for _,r in truth.iterrows()}
tp=len(detlinks&truelinks); fp=len(detlinks-truelinks); fn=len(truelinks-detlinks)
p=tp/(tp+fp) if tp+fp else 0;r=tp/(tp+fn) if tp+fn else 0;f=2*p*r/(p+r) if p+r else 0
print("Complaints:",len(df),"Components:",len(summ),"Multi-complaint networks:",int((summ.complaint_count>1).sum()))
print("Detected links:",len(detlinks),"True links:",len(truelinks))
print(f"Precision={p:.4f} Recall={r:.4f} F1={f:.4f} TP={tp} FP={fp} FN={fn}")
print("\nDetected coordinated networks:")
print(summ[summ.complaint_count>1].sort_values("complaint_count",ascending=False).to_string(index=False))
