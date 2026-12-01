"""Build directional evidence network deterministically from curated assertions and ChEMBL snapshot."""
import json,math,pathlib,re
P=pathlib.Path(__file__).resolve().parents[1]/"docs"/"data"
def read(n):return json.loads((P/n).read_text())
def build(seed,snap,cur):
    mols={d["inchikey"]:{"inchikey":d["inchikey"],"ab":d["ab"],"name":d["name"]} for d in seed}
    edges=[]; seen=set()
    for e in cur["curated"]:
        assert e["inchikey"] in mols and e["ab"]==mols[e["inchikey"]]["ab"]
        assert e["id"] not in seen and e["direction"] in {"estimulação","inibição","indeterminada"}
        assert e["provenance"]["url"].startswith("https://")
        seen.add(e["id"]); edges.append({**e,"layer":"mechanism","weight":None,"profile":cur["profiles"].get(e["ab"],{})})
    excluded=0
    for r in snap["records"]:
        s=r["sources"].get("ChEMBL",{})
        if r["inchikey"] not in mols or s.get("status")!="ok":continue
        m=mols[r["inchikey"]]
        for q in s.get("records",[]):
            v=q["value"]; typ=v.get("standard_type")
            if typ not in {"Ki","Kd","IC50","EC50"}:
                excluded+=1;continue
            ident=v.get("target_chembl_id"); name=v.get("target_pref_name")
            if not ident or not name or not v.get("activity_id"):excluded+=1;continue
            # Target may be an organism, tissue, complex, or cell line. Do not infer protein or species of experiment.
            units=v.get("standard_units"); rel=v.get("standard_relation")
            factor={"nM":1,"uM":1000,"µM":1000,"μM":1000,"pM":.001,"mM":1e6,"M":1e9}.get(units)
            try: val=float(v.get("standard_value")); nm=val*factor if factor else None
            except (TypeError,ValueError):nm=None
            if nm is not None and (not math.isfinite(nm) or nm<=0):nm=None
            usable=nm is not None and rel=="=" and not v.get("data_validity_comment")
            px=round(9-math.log10(nm),4) if usable else None
            eid="chembl-"+str(v["activity_id"])
            if eid in seen:continue
            seen.add(eid)
            e={"id":eid,**m,"target":name,"target_id":ident,"target_organism":v.get("target_organism"),"direction":"indeterminada","mechanism":"não inferido a partir da medida","intrinsic_efficacy":None,"evidence_level":"ensaio catalogado — contexto não classificado","assay_type":v.get("assay_type"),"assay_id":v.get("assay_chembl_id"),"document_id":v.get("document_chembl_id"),"layer":"measurement","consequence":{"classification":"indeterminada","description":"Nenhuma consequência clínica inferida."},"potency":{"type":typ,"value":v.get("standard_value"),"unit":units,"relation":rel,"nM":nm,"pX":px,"data_validity_comment":v.get("data_validity_comment"),"reported_pchembl":v.get("pchembl_value")},"weight":px,"exposure":None,"temporality":None,"metabolites":None,"profile":cur["profiles"].get(m["ab"],{}),"provenance":{"url":q["url"],"retrieved_at":q["retrieved_at"],"sha256":q["sha256"],"activity_id":v["activity_id"],"assay_url":"https://www.ebi.ac.uk/chembl/explore/assay/"+str(v.get("assay_chembl_id")),"document_url":"https://www.ebi.ac.uk/chembl/explore/document/"+str(v.get("document_chembl_id")),"last_attempt_status":s.get("last_attempt_status")}}
            edges.append(e)
    assert len(seen)==len(edges)
    for e in edges:
        assert e["inchikey"] in mols and e["provenance"]["url"].startswith("https://")
        if e["layer"]=="measurement":
            assert e["direction"]=="indeterminada" and e["intrinsic_efficacy"] is None
            assert e["weight"] is None or (math.isfinite(e["weight"]) and e["potency"]["relation"]=="=")
    return {"schema_version":"3.0","snapshot_at":snap.get("collected_at"),"molecules":list(mols.values()),"edges":edges,"excluded_other_activity_records":excluded,"weight_definition":"pX=-log10(X mol/L), exact uncensored valid measurements only; compare only within same metric, target and compatible assay. Not a clinical score.","evidence_note":"Target organism is not assay organism; evidence stage not inferred from ChEMBL assay code."}
if __name__=="__main__":
    net=build(read("seed.json"),read("snapshot.json"),read("pharmacology-curated.json"))
    out=P/"pharmacology-network.json";out.write_text(json.dumps(net,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("Network:",len(net["edges"]),"edges;",sum(e["layer"]=="mechanism" for e in net["edges"]),"curated;",sum(e["weight"] is not None for e in net["edges"]),"valid pX weights")
