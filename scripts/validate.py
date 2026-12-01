import json,pathlib,re
p=pathlib.Path("docs/data")
s=json.loads((p/"seed.json").read_text())
x=json.loads((p/"snapshot.json").read_text())
keys=[d["inchikey"] for d in s]
assert len(keys)==len(set(keys)) and len(keys)>=10
assert all(re.fullmatch(r"[A-Z]{14}-[A-Z]{10}-[A-Z]",k) for k in keys)
assert set(keys)=={d["inchikey"] for d in x["records"]}
assert len(x["records"])==len(keys)
for d in x["records"]:
 assert set(d["sources"])=={"PubChem","ChEBI","ChEMBL","IUPHAR"}
 for a in d["sources"].values():
  assert a["status"] in {"pending","ok","error","needs_key","not_found","mismatch"}
  for q in list(a.get("properties",{}).values())+a.get("records",[]):
   assert {"value","url","retrieved_at","sha256"}<=q.keys() and q["url"].startswith("https://")
assert pathlib.Path("docs/index.html").stat().st_size>170000
print("OK:",len(keys),"identities, four sources, property provenance, original atlas preserved")
