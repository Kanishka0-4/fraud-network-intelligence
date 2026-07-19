from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path(__file__).resolve().parents[2]; D=ROOT/"data"/"processed"
INP=D/"network_summary.csv"; OUT=D/"network_risk_scores.csv"
df=pd.read_csv(INP)
for c in ["complaint_count","entity_count","phone_count","upi_count","bank_account_count","url_count","total_loss","top_entity_degree"]:
    df[c]=pd.to_numeric(df[c],errors="coerce").fillna(0)
def scale(s):
    x=np.log1p(s.astype(float)); lo,hi=x.min(),x.max()
    return (x-lo)/(hi-lo) if hi>lo else pd.Series(0.,index=s.index)
df["infrastructure_diversity"]=(df[["phone_count","upi_count","bank_account_count","url_count"]]>0).sum(axis=1)
reach=scale(df.complaint_count); loss=scale(df.total_loss); conn=scale(df.top_entity_degree); div=df.infrastructure_diversity/4
df["risk_score"]=100*(.35*reach+.30*loss+.25*conn+.10*div)
single=df.complaint_count<=1
df.loc[single,"risk_score"]=np.minimum(df.loc[single,"risk_score"],49.99)
df["risk_score"]=df.risk_score.round(2)
df["risk_level"]=pd.cut(df.risk_score,[-.01,25,50,75,100],labels=["LOW","MEDIUM","HIGH","CRITICAL"],include_lowest=True).astype(str)
df=df.sort_values(["risk_score","complaint_count","total_loss"],ascending=False).reset_index(drop=True); df.insert(0,"risk_rank",range(1,len(df)+1))
def why(r):
    if r.complaint_count>1:return f"{int(r.complaint_count)} linked complaints; Rs {r.total_loss:,.0f} cumulative loss; {int(r.entity_count)} entities; {int(r.infrastructure_diversity)} infrastructure types; strongest reused entity degree {int(r.top_entity_degree)}"
    return f"single-complaint component; Rs {r.total_loss:,.0f} reported loss; no multi-complaint coordination established"
df["risk_explanation"]=df.apply(why,axis=1); df.to_csv(OUT,index=False)
print("="*70); print("REALISTIC FRAUD NETWORK RISK SCORING"); print("="*70)
print("Components:",len(df),"Coordinated:",int((df.complaint_count>1).sum()),"Singles:",int((df.complaint_count==1).sum()))
print("\nRisk distribution:\n",df.risk_level.value_counts().to_string())
print("\nTop coordinated networks:")
print(df[df.complaint_count>1][["risk_rank","network_id","risk_score","risk_level","complaint_count","total_loss","top_entity","top_entity_type","top_entity_degree"]].head(15).to_string(index=False))
print("\nSaved:",OUT)
