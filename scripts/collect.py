"""Collect source-specific evidence with exact identity and last-known-good retention."""
import datetime as dt, hashlib, json, os, pathlib, re, time
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError
P=pathlib.Path(__file__).resolve().parents[1]/"docs"/"data"
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def get(base, params=None, key=None):
    u=base+("?" + urlencode(params) if params else "")
    h={"Accept":"application/json","User-Agent":"AtlasMolecular/2.0 scientific catalogue"}
    if key: h["GTP-API-Key"]=key
    for i in range(2):
        try:
            with urlopen(Request(u,headers=h),timeout=18) as r:
                raw=r.read(12_000_001)
                if len(raw)>12_000_000: raise ValueError("response too large")
                return (json.loads(raw) if raw else None,u,now(),hashlib.sha256(raw).hexdigest())
        except HTTPError as e:
            if e.code==404:return (None,u,now(),None)
            if e.code not in (429,500,502,503,504) or i: raise
        except (TimeoutError,OSError):
            if i: raise
        time.sleep(2)
def prop(value,r):
    return {"value":value,"url":r[1],"retrieved_at":r[2],"sha256":r[3]}
def result(status,reason=None,properties=None,records=None):
    x={"status":status,"checked_at":now()}
    if reason:x["reason"]=reason
    if properties:x["properties"]=properties
    if records is not None:x["records"]=records
    return x
def pub(d):
    fields="MolecularFormula,MolecularWeight,InChIKey,InChI,CanonicalSMILES,IsomericSMILES,IUPACName,XLogP,TPSA,HBondDonorCount,HBondAcceptorCount,RotatableBondCount"
    r=get("https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/inchikey/"+d["inchikey"]+"/property/"+fields+"/JSON")
    rows=(r[0] or {}).get("PropertyTable",{}).get("Properties",[])
    exact=[x for x in rows if x.get("InChIKey")==d["inchikey"]]
    if not exact:return result("not_found" if not rows else "mismatch","Nenhum InChIKey completo correspondente.")
    vals=exact[0]; reason=None if vals.get("CID")==d["cid"] else "CID externo difere do CID indicado na v1.0; a identidade foi confirmada pelo InChIKey."
    return result("ok",reason,{k:prop(v,r) for k,v in vals.items() if v is not None})
def contains_exact(obj,key):
    if isinstance(obj,dict):return any(contains_exact(v,key) for v in obj.values())
    if isinstance(obj,list):return any(contains_exact(v,key) for v in obj)
    return isinstance(obj,str) and obj.strip().removeprefix("InChIKey=")==key
def chebi(d):
    # Candidate discovery is separate from identity confirmation.
    base="https://www.ebi.ac.uk/chebi/backend/api/public"
    ols="https://www.ebi.ac.uk/ols4/api"
    aliases={"TRZ":"trazodone","BUP":"bupropion","MIR":"mirtazapine","CLO":"clonidine","CAF":"caffeine","THC":"dronabinol","CBD":"cannabidiol","CAP":"capsaicin","PEA":"palmitoylethanolamide","NAC":"N-acetyl-L-cysteine"}
    name=aliases.get(d["ab"],d["name"])
    ids=[]; failures=[]
    def add(obj):
        if isinstance(obj,dict):
            for k,v in obj.items():
                if k.lower().replace("_","") in {"id","chebiid","obo id","oboid","shortform"} and isinstance(v,(str,int)):
                    m=re.fullmatch(r"(?:CHEBI[:_])?(\d+)",str(v),re.I)
                    if m and m[1] not in ids:ids.append(m[1])
                elif isinstance(v,(dict,list)):add(v)
        elif isinstance(obj,list):
            for v in obj:add(v)
        elif isinstance(obj,str):
            for m in re.finditer(r"\bCHEBI[:_](\d+)\b",obj,re.I):
                if m[1] not in ids:ids.append(m[1])
    def query(url,params=None):
        try:return get(url,params)
        except (HTTPError,OSError,ValueError) as e:
            failures.append(type(e).__name__);return None
    # PubChem cross-references and official ChEBI search; names are only candidates.
    x=query("https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/inchikey/"+d["inchikey"]+"/synonyms/JSON")
    if x:
        for row in (x[0] or {}).get("InformationList",{}).get("Information",[]):
            for synonym in row.get("Synonym",[]):
                if re.fullmatch(r"CHEBI[:_]\d+",synonym,re.I):add(synonym)
    x=query(base+"/es_search/",{"term":d["inchikey"],"page":1,"size":10})
    if x:add(x[0])
    if not ids:
        x=query(base+"/es_search/",{"term":name,"page":1,"size":10})
        if x:add(x[0])
    if not ids:
        x=query(ols+"/search",{"q":name,"ontology":"chebi","rows":10})
        if x:add((x[0] or {}).get("response",{}).get("docs",[]))
    # Require the full InChIKey in a named structural field, not a synonym or a cross-reference.
    def exact_structure(obj):
        if isinstance(obj,dict):
            for k,v in obj.items():
                if k.lower().replace("_","").replace("-","") in {"inchikey","standardinchikey"} and contains_exact(v,d["inchikey"]):return True
                if k.lower() not in {"synonyms","database_links","cross_references","xrefs","relationships"} and isinstance(v,(dict,list)) and exact_structure(v):return True
        elif isinstance(obj,list):return any(exact_structure(v) for v in obj)
        return False
    for ident in ids[:12]:
        t=query(base+"/compound/"+ident+"/")
        if not t or not isinstance(t[0],dict) or not exact_structure(t[0]):continue
        p={"chebi_id":prop("CHEBI:"+ident,t),"compound":prop(t[0],t),"matched_inchikey":prop(d["inchikey"],t)}
        parents=query(base+"/ontology/parents/"+ident+"/")
        if parents and parents[0] is not None:p["direct_parents"]=prop(parents[0],parents)
        return result("ok","Identidade estrutural confirmada pela API ChEBI 2.0.",p)
    return result("error" if failures else "not_found","ChEBI 2.0: "+str(len(ids))+" candidatos; nenhum InChIKey integral confirmado."+(" Falhas parciais: "+", ".join(sorted(set(failures))) if failures else ""))
def chembl(d):
    base="https://www.ebi.ac.uk/chembl/api/data"
    r=get(base+"/molecule.json",{"molecule_structures__standard_inchi_key":d["inchikey"],"limit":100})
    exact=[m for m in (r[0] or {}).get("molecules",[]) if (m.get("molecule_structures") or {}).get("standard_inchi_key")==d["inchikey"]]
    if not exact:return result("not_found","Sem correspondência exata.")
    m=exact[0]; cid=m["molecule_chembl_id"]
    p={k:prop(m[k],r) for k in ["molecule_chembl_id","pref_name","max_phase","molecule_properties","molecule_structures"] if m.get(k) is not None}
    a=get(base+"/activity.json",{"molecule_chembl_id":cid,"limit":25,"order_by":"activity_id"})
    rows=(a[0] or {}).get("activities",[])
    fields=["activity_id","assay_chembl_id","target_chembl_id","target_pref_name","target_organism","standard_type","standard_relation","standard_value","standard_units","pchembl_value","document_chembl_id","data_validity_comment","assay_type"]
    p["activity_total"]=prop((a[0] or {}).get("page_meta",{}).get("total_count"),a)
    return result("ok","Amostra de até 25 atividades, sem agregação de afinidade.",p,[prop({k:x.get(k) for k in fields},a) for x in rows])
def iuphar(d):
    key=os.getenv("GTP_API_KEY")
    if not key:return result("needs_key","API IUPHAR exige cadastro e chave GTP_API_KEY; nenhum dado inventado.")
    base="https://www.guidetopharmacology.org/services"
    r=get(base+"/ligands",{"inchikey":d["inchikey"]},key)
    rows=r[0] if isinstance(r[0],list) else []
    if not rows:return result("not_found","Busca por InChIKey completo sem resultados.")
    # Endpoint is explicitly an exact full-key query. Require additional structure confirmation.
    for lig in rows:
        lid=lig.get("ligandId")
        if not isinstance(lid,int) and not (isinstance(lid,str) and lid.isdigit()):continue
        s=get(base+"/ligands/"+str(lid)+"/structure",key=key)
        if not contains_exact(s[0],d["inchikey"]):continue
        a=get(base+"/ligands/"+str(lid)+"/interactions",{"species":"Human"},key)
        evidence=a[0] if isinstance(a[0],list) else []
        return result("ok",properties={"ligand_id":prop(lid,r),"ligand":prop(lig,r),"structure":prop(s[0],s)},records=[prop(x,a) for x in evidence])
    return result("mismatch","Candidatos encontrados, mas estrutura não confirmada pelo InChIKey.")
def run():
    seed=json.loads((P/"seed.json").read_text()); assert len({d["inchikey"] for d in seed})==len(seed)
    assert all(re.fullmatch(r"[A-Z]{14}-[A-Z]{10}-[A-Z]",d["inchikey"]) for d in seed)
    prev=json.loads((P/"snapshot.json").read_text()); old={d["inchikey"]:d for d in prev["records"]}
    out=[]
    for d in seed:
        sources={}
        for n,f in [("PubChem",pub),("ChEBI",chebi),("ChEMBL",chembl),("IUPHAR",iuphar)]:
            try: cur=f(d)
            except Exception as e:cur=result("error",type(e).__name__ + (": HTTP "+str(e.code) if isinstance(e,HTTPError) else " — consulta não concluída."))
            before=old.get(d["inchikey"],{}).get("sources",{}).get(n,{})
            if cur["status"]!="ok" and before.get("status")=="ok":
                cur={**before,"last_attempt_status":cur["status"],"last_attempt_at":cur["checked_at"],"last_attempt_reason":cur.get("reason")}
            sources[n]=cur;print(d["ab"],n,cur["status"],flush=True);time.sleep(.4)
        out.append({"inchikey":d["inchikey"],"name":d["name"],"sources":sources})
    obj={"schema_version":"2.0","collected_at":now(),"records":out}
    totals={n:sum(r["sources"][n]["status"]=="ok" for r in out) for n in ("PubChem","ChEBI","ChEMBL","IUPHAR")}
    print("Confirmed source links:",totals,flush=True)
    for n,count in totals.items():
        if count<len(out):print(f"::warning title=Scientific coverage {n}::{count}/{len(out)} identities confirmed",flush=True)
    tmp=P/"snapshot.tmp";tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n");tmp.replace(P/"snapshot.json")
if __name__=="__main__":run()
