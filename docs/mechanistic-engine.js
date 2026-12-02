(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.Mech=api})(typeof globalThis==="object"?globalThis:this,function(){
"use strict";
const pos=(x,n)=>{if(typeof x!=="number"||!Number.isFinite(x)||x<=0)throw Error(n+" deve ser finito e >0");return x};
const non=(x,n)=>{if(typeof x!=="number"||!Number.isFinite(x)||x<0)throw Error(n+" deve ser finito e ≥0");return x};
const frac=(x,n)=>{non(x,n);if(x>1)throw Error(n+" deve ser ≤1");return x};
const finite=(x,n)=>{if(!Number.isFinite(x))throw Error(n+" não finito");return x};
function validate(c){
 if(!Array.isArray(c.entities)||c.entities.length!==4)throw Error("São necessários A, B, MA, MB.");
 pos(c.horizon,"Horizonte");if(c.horizon>336)throw Error("Horizonte máximo 336 h.");
 for(let i=0;i<4;i++){const e=c.entities[i];if(typeof e.name!=="string"||!e.name.trim())throw Error("Nome obrigatório.");
 for(const k of ["vc","vp","ke0"])pos(e[k],e.name+" "+k);for(const k of ["q","cl","kpuu"])non(e[k],e.name+" "+k);frac(e.fu,"fu");
 if(e.kd!==null)pos(e.kd,"Kd");if(e.epsilon!==null&&(typeof e.epsilon!=="number"||!Number.isFinite(e.epsilon)||Math.abs(e.epsilon)>1))throw Error("Eficácia relativa deve estar entre -1 e 1.");
 if(i<2){for(const k of ["ka","tau","km"])pos(e[k],e.name+" "+k);for(const k of ["dose","vmax","start"])non(e[k],e.name+" "+k);frac(e.f,"F");frac(e.yield,"Rendimento molar");if(e.route!=="oral"&&e.route!=="iv")throw Error("Via inválida.");if(!Number.isInteger(e.n)||e.n<1||e.n>60)throw Error("1–60 administrações.");}}
 if(!["shared","independent"].includes(c.enzyme))throw Error("Modo enzimático inválido.");
 return c;
}
function competitive(c,kd,eps){if(c.length!==kd.length||c.length!==eps.length)throw Error("Dimensões incompatíveis");const r=c.map((x,i)=>kd[i]===null?null:finite(non(x,"Ce")/pos(kd[i],"Kd"),"Ce/Kd"));if(r.some(x=>x===null))return {free:null,occupancy:null,response:null};const scale=Math.max(1,...r),den=1/scale+r.reduce((s,x)=>s+x/scale,0);const occ=r.map(x=>(x/scale)/den);return {free:(1/scale)/den,occupancy:occ,response:eps.some(x=>x===null)?null:occ.reduce((s,x,i)=>s+x*eps[i],0)};}
function enzyme(c,entities,mode){const x=c.map((v,i)=>non(v,"Cu")/pos(entities[i].km,"Km"));return x.map((r,i)=>entities[i].vmax*r/(1+r+(mode==="shared"?x[1-i]:0)))}
function simulate(config,opt={}){
 const c=validate(config),e=c.entities,H=c.horizon;
 const rates=e.map((v,i)=>(v.q+v.cl)/v.vc+(i<2?v.vmax*v.fu/(v.km*v.vc):0));const maxRate=Math.max(1,...rates,...e.map(v=>v.q/v.vp),...e.map(v=>v.ke0),e[0].ka,e[1].ka);
 const step=Math.min(opt.maxStep??.05,.1/maxRate);pos(step,"passo");if(H/step>150000)throw Error("Cenário rígido demais para o integrador; reduza horizonte ou revise parâmetros.");
 let a=e.map(()=>({g:0,c:0,p:0,ce:0})),input=0,loss=0,t=0,events=[];
 for(let i=0;i<2;i++)for(let j=0;j<e[i].n;j++){let at=e[i].start+j*e[i].tau;if(at<=H)events.push({at,i});}events.sort((a,b)=>a.at-b.at);let event=0;
 const apply=()=>{while(event<events.length&&Math.abs(events[event].at-t)<1e-8){const i=events[event++].i,v=e[i];input+=v.dose;if(v.route==="oral")a[i].g+=v.dose;else a[i].c+=v.dose;}};
 const points=[],count=Math.min(400,Math.max(10,opt.samples??200));
 const snap=()=>{const cu=a.map((x,i)=>x.c/e[i].vc*e[i].fu),ct=a.map((x,i)=>x.c/e[i].vc),tissue=a.map((x,i)=>x.p/e[i].vp),ce=a.map(x=>x.ce),o=competitive(ce,e.map(x=>x.kd),e.map(x=>x.epsilon));const amount=a.reduce((s,x)=>s+x.g+x.c+x.p,0);return {t,ct,cu,tissue,ce,...o,molarBalance:input-loss-amount,input,loss,amount}};
 let iter=0;apply();points.push(snap());
 for(let k=1;k<=count;k++){const target=H*k/count;while(t<target-1e-9){let next=Math.min(target,t+step,events[event]?.at??Infinity);if(next<t+1e-10){t=next;apply();continue;}const dt=next-t;if(++iter>200000)throw Error("Limite numérico excedido.");
 const cu=a.slice(0,2).map((x,i)=>x.c/e[i].vc*e[i].fu),met=enzyme(cu,e,c.enzyme),flux=a.map((x,i)=>{const v=e[i];return {abs:i<2?x.g*(-Math.expm1(-v.ka*dt)):0,out:v.q*x.c/v.vc*dt,back:v.q*x.p/v.vp*dt,elim:v.cl*x.c/v.vc*dt,met:i<2?met[i]*dt:0}});
 for(let i=0;i<4;i++){const x=a[i],v=e[i],f=flux[i];let total=f.out+f.elim+f.met;if(total>x.c+1e-9||f.back>x.p+1e-9)throw Error("Fluxo excedeu quantidade disponível; passo inadequado.");x.g-=f.abs;x.c+=f.back-f.out-f.elim-f.met+(i<2?v.f*f.abs:0);x.p+=f.out-f.back;loss+=f.elim+(i<2?(1-v.f)*f.abs+(1-v.yield)*f.met:0);if(i<2)a[i+2].c+=v.yield*f.met;const ceTarget=v.kpuu*v.fu*x.c/v.vc;x.ce+=(ceTarget-x.ce)*(-Math.expm1(-v.ke0*dt));for(const key of ["g","c","p","ce"]){finite(x[key],"Estado");if(x[key]<-1e-8)throw Error("Estado negativo");if(x[key]<0)x[key]=0;}}
 t=next;apply();}t=target;apply();points.push(snap());}
 const maxError=Math.max(...points.map(p=>Math.abs(p.molarBalance)));if(maxError>1e-7*Math.max(1,input))throw Error("Falha de balanço molar.");
 return {points,maxError,input,steps:iter};
}
function rng(seed){let x=seed>>>0;return()=>{x=(1664525*x+1013904223)>>>0;return x/4294967296}}
function quantile(a,q){const s=a.slice().sort((x,y)=>x-y);const i=(s.length-1)*q,j=Math.floor(i);return s[j]+(s[Math.min(j+1,s.length-1)]-s[j])*(i-j)}
function ensemble(c,n,spread,seed){validate(c);if(!Number.isInteger(n)||n<2||n>60)throw Error("2–60 amostras.");if(typeof spread!=="number"||spread<0||spread>.5||!Number.isFinite(spread))throw Error("Variação 0–50%.");if(!Number.isInteger(seed)||seed<0||seed>4294967295)throw Error("Semente inválida.");
 const rand=rng(seed),runs=[];for(let j=0;j<n;j++){const v=JSON.parse(JSON.stringify(c));for(let i=0;i<4;i++)for(const k of (i<2?["vc","vp","q","cl","ka","km","vmax","ke0","kpuu","kd"]:["vc","vp","q","cl","ke0","kpuu","kd"]))if(v.entities[i][k]!==null)v.entities[i][k]*=1+spread*(2*rand()-1);runs.push(simulate(v,{samples:100}));}
 return {n,spread,seed,points:runs[0].points.map((p,i)=>({t:p.t,cu:p.cu.map((_,j)=>[.05,.5,.95].map(q=>quantile(runs.map(r=>r.points[i].cu[j]),q))),occupancy:p.occupancy&&p.occupancy.map((_,j)=>[.05,.5,.95].map(q=>quantile(runs.map(r=>r.points[i].occupancy[j]),q)))}))};
}
function example(){const common={vc:10,vp:20,q:2,cl:1,fu:.2,kpuu:1,ke0:.5,kd:10,epsilon:null};return {horizon:48,enzyme:"shared",entities:[{...common,name:"Ligante A (fictício)",route:"oral",dose:1000,f:.8,ka:1,tau:12,n:3,start:0,km:20,vmax:30,yield:.6,epsilon:1},{...common,name:"Ligante B (fictício)",route:"oral",dose:700,f:.7,ka:.7,tau:12,n:3,start:2,km:15,vmax:20,yield:.5,epsilon:0},{...common,name:"Metabólito MA (fictício)",cl:2,kd:40,epsilon:.4},{...common,name:"Metabólito MB (fictício)",cl:3,kd:80,epsilon:0}]}}
return {validate,competitive,enzyme,simulate,ensemble,example};
});