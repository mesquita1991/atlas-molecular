(function(root,factory){const x=factory();if(typeof module==="object"&&module.exports)module.exports=x;else root.PKPD=x})(typeof globalThis==="object"?globalThis:this,function(){
"use strict";
function finite(x,label){if(typeof x!=="number"||!Number.isFinite(x))throw Error(label+": valor obrigatório e finito");return x}
function nonnegative(x,label){finite(x,label);if(x<0)throw Error(label+": deve ser ≥ 0");return x}
function positive(x,label){finite(x,label);if(x<=0)throw Error(label+": deve ser > 0");return x}
function fraction(x){nonnegative(x,"fu");if(x>1)throw Error("fu deve estar entre 0 e 1");return x}
function toNM(x,unit,mw){nonnegative(x,"Concentração");if(unit==="nM")return x;if(unit==="µM")return finite(x*1000,"nM");if(unit==="ng/mL")return finite(x*1000/positive(mw,"Massa molar"),"nM");throw Error("Unidade inválida")}
function terminal(c0,t,half){nonnegative(c0,"C0");nonnegative(t,"Tempo");positive(half,"Meia-vida");return c0*Math.pow(2,-t/half)}
function free(c,fu){return nonnegative(c,"C total")*fraction(fu)}
function parsePoints(text){let a=String(text).trim().split(/\r?\n/).filter(x=>x.trim()).map(line=>{let p=line.trim().split(/[;\s]+/);if(p.length!==2||p.some(x=>x===""))throw Error("Cada linha deve conter tempo;concentração");return p.map(x=>nonnegative(Number(x.replace(",",".")),"Amostra"))});if(a.length<2||a.length>2000)throw Error("Informe 2–2000 amostras");for(let i=1;i<a.length;i++)if(a[i][0]<=a[i-1][0])throw Error("Tempos devem ser estritamente crescentes");return a}
function interpolate(a,t){nonnegative(t,"Tempo");if(t<a[0][0]||t>a[a.length-1][0])return null;let i=a.findIndex(p=>p[0]>=t);if(a[i][0]===t)return a[i][1];let [t0,y0]=a[i-1],[t1,y1]=a[i];return y0+(y1-y0)*(t-t0)/(t1-t0)}
function ratio(c,x){return nonnegative(c,"C livre")/positive(x,"X")}
function occupancy(c,kd){let r=ratio(c,kd);return r===Infinity?1:r/(1+r)}
function hill(c,ec50,emax,n){positive(ec50,"EC50");finite(emax,"Emax");positive(n,"Hill");nonnegative(c,"C livre");if(c===0)return 0;let z=n*(Math.log(ec50)-Math.log(c));return emax/(1+Math.exp(z))}
function envelope(c0,t,fl,fh,hl,hh){fraction(fl);fraction(fh);positive(hl,"t½ mínima");positive(hh,"t½ máxima");if(fl>fh||hl>hh)throw Error("Limites invertidos");return [free(terminal(c0,t,hl),fl),free(terminal(c0,t,hh),fh)]}
return {toNM,terminal,free,parsePoints,interpolate,ratio,occupancy,hill,envelope,fraction};
});