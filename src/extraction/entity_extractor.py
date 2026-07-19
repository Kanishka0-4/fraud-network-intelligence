from pathlib import Path
import re, ast, pandas as pd

ROOT=Path(__file__).resolve().parents[2]
D=ROOT/"data"/"processed"
INPUT=D/"fraud_network_realistic_1000.csv"
GT=D/"fraud_network_realistic_ground_truth_1000.csv"
OUT=D/"extracted_entities.csv"
MIS=D/"entity_extraction_mismatches.csv"

def missing(v):
    return v is None or (isinstance(v,float) and pd.isna(v)) or str(v).strip().lower() in {"","nan","none","null"}

def norm_phone(v):
    d=re.sub(r"\D","",str(v))
    if len(d)==12 and d.startswith("91"): d=d[2:]
    return d if len(d)==10 else ""

def norm_upi(v): return str(v).strip().strip(".,;:()[]{}<>").lower()
def norm_bank(v): return re.sub(r"\D","",str(v))
def norm_url(v):
    s=str(v).strip().strip(".,;:()[]{}<>").lower()
    if s.startswith("www."): s="https://"+s
    return s.rstrip("/")

def extract(text):
    t=str(text)
    phones=[]
    for m in re.findall(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)",t):
        x=norm_phone(m)
        if x: phones.append(x)
    upis=[norm_upi(x) for x in re.findall(r"\b[A-Za-z0-9._-]{2,}@[A-Za-z][A-Za-z0-9.-]{1,}\b",t)]
    urls=[norm_url(x) for x in re.findall(r"(?i)\b(?:https?://|www\.)[^\s,;]+",t)]
    # Context-aware bank accounts only, avoids phone/ref/OTP numbers.
    banks=[]
    for pat in [
        r"(?i)(?:beneficiary\s+account|bank\s+account|account\s+(?:number\s+)?provided|transferred\s+to\s+account)\D{0,20}(\d{10,18})"
    ]:
        banks += [norm_bank(x) for x in re.findall(pat,t)]
    amounts=[]
    for x in re.findall(r"(?i)(?:rs\.?|inr|₹|lost|loss\s+was|debited\s+was)\s*[:\-]?\s*₹?\s*([\d,]+(?:\.\d+)?)",t):
        try: amounts.append(str(int(float(x.replace(",","")))))
        except: pass
    # Last explicit loss sentence is preferred.
    if not amounts:
        for x in re.findall(r"(?i)(?:lost|loss|amount\s+debited)[^\d]{0,20}([\d,]+)",t):
            amounts.append(x.replace(",",""))
    ded=lambda xs:list(dict.fromkeys(x for x in xs if x))
    return ded(phones),ded(upis),ded(banks),ded(urls),ded(amounts)

print("="*60); print("REALISTIC FRAUD ENTITY EXTRACTION + EVALUATION"); print("="*60)
df=pd.read_csv(INPUT,dtype=str)
rows=[]
for _,r in df.iterrows():
    p,u,b,url,a=extract(r["crimeaditionalinfo"])
    rows.append({"complaint_id":r["complaint_id"],"phone_numbers":"|".join(p),"upi_ids":"|".join(u),
                 "bank_accounts":"|".join(b),"urls":"|".join(url),"amounts":"|".join(a)})
out=pd.DataFrame(rows); out.to_csv(OUT,index=False)
print("Complaints processed:",len(out)); print("Saved:",OUT)

gt=pd.read_csv(GT,dtype=str).fillna("")
merged=out.merge(gt,on="complaint_id")
mapping={"phone_numbers":("true_phone_number",norm_phone),"upi_ids":("true_upi_id",norm_upi),
         "bank_accounts":("true_bank_account",norm_bank),"urls":("true_url",norm_url),
         "amounts":("true_amount_lost",lambda x:str(int(float(str(x).replace(",","")))) if str(x).strip() else "")}
mism=[]; print("\n"+"-"*82); print(f"{'ENTITY':18}{'PRECISION':>12}{'RECALL':>12}{'F1':>12}{'TP':>8}{'FP':>8}{'FN':>8}"); print("-"*82)
for pred,(true,norm) in mapping.items():
    tp=fp=fn=0
    for _,r in merged.iterrows():
        ps={norm(x) for x in str(r[pred]).split("|") if str(x).strip() and str(x)!="nan"}
        tv=norm(r[true]) if str(r[true]).strip() else ""; ts={tv} if tv else set()
        tp+=len(ps&ts); fp+=len(ps-ts); fn+=len(ts-ps)
        if ps!=ts: mism.append({"complaint_id":r["complaint_id"],"entity_type":pred,"predicted":"|".join(sorted(ps)),"ground_truth":"|".join(sorted(ts))})
    pr=tp/(tp+fp) if tp+fp else 0; rc=tp/(tp+fn) if tp+fn else 0; f=2*pr*rc/(pr+rc) if pr+rc else 0
    print(f"{pred:18}{pr:12.4f}{rc:12.4f}{f:12.4f}{tp:8}{fp:8}{fn:8}")
pd.DataFrame(mism).to_csv(MIS,index=False)
print("-"*82); print("Mismatch report:",MIS)
