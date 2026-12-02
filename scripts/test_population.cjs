"use strict";const A=require("node:assert/strict"),P=require("../docs/population-engine.js");
const d=P.synthetic(),v=P.validate(d);A.equal(v.groups.length,5);A.equal(v.subjects,25);A.equal(v.n,350);
A.ok(P.predict(1,1000,d.truth).every(x=>x>0));A.deepEqual(P.predict(0,1000,d.truth),[0,0]);
const fit=P.fit(v.groups);A.ok(Number.isFinite(fit.nll));A.ok(fit.params.kp>0&&fit.params.km>0);
const result=P.loso(d,["sequential","firstpass"]);for(const model of Object.values(result.models)){A.equal(model.folds.length,5);for(const f of model.folds){A.ok(!f.trainedOn.includes(f.heldOut));A.equal(f.trainedOn.length,4);A.ok(f.residuals.every(r=>r.publication===f.heldOut));A.ok(Number.isFinite(f.metrics.P.logRMSE)&&Number.isFinite(f.metrics.M.logRMSE));}A.equal(model.pooled.P.n+model.pooled.M.n,350);}
A.ok(result.models.sequential.pooled.P.logRMSE<1);A.ok(result.models.sequential.pooled.M.logRMSE<1);
const bad=JSON.parse(JSON.stringify(d));bad.rows[0].level="aggregate";A.throws(()=>P.validate(bad));const dup=JSON.parse(JSON.stringify(d));dup.rows.push(dup.rows[0]);A.throws(()=>P.validate(dup));A.equal(P.canonical("https://doi.org/10.1000/ABC"),"10.1000/abc");
console.log("Population: nested likelihood, 5-fold publication exclusion, joint prediction, comparator and data guards passed");
require("node:fs").writeFileSync("docs/data/population-benchmark.json",JSON.stringify(result,null,2)+"\n");