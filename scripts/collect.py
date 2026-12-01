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
    base="https://www.ebi.ac.uk/ols4/api"
    r=get(base+"/search",{"q":d["inchikey"],"ontology":"chebi","rows":20})
    hits=(r[0] or {}).get("response",{}).get("docs",[])
    for hit in hits:
        iri=hit.get("iri")
        if not iri:continue
        t=get(base+"/ontologies/chebi/terms",{"iri":iri})
        for term in (t[0] or {}).get("_embedded",{}).get("terms",[]):
            if not contains_exact(term.get("annotation",{}),d["inchikey"]):continue
            p={k:prop(term[k],t) for k in ["obo_id","label","description","synonyms","annotation"] if term.get(k)}
            parents=get(base+"/ontologies/chebi/terms/"+quote(quote(iri,safe=""),safe="")+"/parents",{"size":100})
            pp=[{"id":a.get("obo_id"),"label":a.get("label")} for a in (parents[0] or {}).get("_embedded",{}).get("terms",[])]
            if pp:p["direct_parents"]=prop(pp,parents)
            return result("ok",properties=p)
    return result("not_found","Busca OLS4 por InChIKey sem anotação exata confirmada; não implica ausência na ontologia.")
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
    tmp=P/"snapshot.tmp";tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n");tmp.replace(P/"snapshot.json")
if __name__=="__main__":run()
