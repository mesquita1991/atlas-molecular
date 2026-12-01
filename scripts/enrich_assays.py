"""Enrich assay context in bounded batches. Failure is explicit, not a guessed classification."""
import json,pathlib,hashlib,datetime,urllib.parse,urllib.request,time
P=pathlib.Path(__file__).resolve().parents[1]/"docs"/"data"
net=json.loads((P/"pharmacology-network.json").read_text())
ids=sorted({e["assay_id"] for e in net["edges"] if e.get("assay_id") and e.get("weight") is not None})
out={"schema_version":"1.0","snapshot_at":net.get("snapshot_at"),"assays":{},"missing":[],"errors":[]}
keys=["assay_chembl_id","description","assay_type","assay_organism","assay_cell_type","assay_tissue","assay_subcellular_fraction","assay_strain","confidence_score","target_chembl_id","bao_format","bao_label","document_chembl_id"]
for i in range(0,len(ids),20):
    group=ids[i:i+20]
    url="https://www.ebi.ac.uk/chembl/api/data/assay.json?"+urllib.parse.urlencode({"assay_chembl_id__in":",".join(group),"limit":100})
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"AtlasMolecular/4.0"}),timeout=15) as r:raw=r.read(8_000_001)
        if len(raw)>8_000_000:raise ValueError("response too large")
        data=json.loads(raw)
        stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
        for a in data.get("assays",[]):
            k=a.get("assay_chembl_id")
            if k in group:out["assays"][k]={"value":{n:a.get(n) for n in keys},"url":url,"retrieved_at":stamp,"sha256":hashlib.sha256(raw).hexdigest()}
    except Exception as e:out["errors"].append(type(e).__name__)
    time.sleep(.4)
out["missing"]=sorted(set(ids)-set(out["assays"]))
(P/"assay-context.json").write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
print("Assay context:",len(out["assays"]),"/",len(ids),"; missing",len(out["missing"]))
if out["missing"]:print("::warning::Assay metadata unavailable for some records; no clinical stage inferred")
