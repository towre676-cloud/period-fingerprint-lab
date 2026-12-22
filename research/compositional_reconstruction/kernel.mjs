const makeKernel = function makeKernel(){
 "use strict";
 const assert=(v,m)=>{if(!v)throw Error(m)};
 function canonical(x){
    if(x===null||typeof x==="string"||typeof x==="boolean"||Number.isSafeInteger(x))return JSON.stringify(x);
    if(Array.isArray(x))return "["+x.map(canonical).join(",")+"]";
    if(typeof x==="object"&&x!==null&&Object.getPrototypeOf(x)===Object.prototype)
      return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";
    throw Error("non-exact JSON value");
  }
 const mod=(x,m)=>((x%m)+m)%m;
 function inverse(a,m){for(let i=1;i<m;i++)if(mod(a*i,m)===1)return i;throw Error("nonunit denominator")}
 function eq(a,b){return canonical(a)===canonical(b)}
 function validInt(x){return Number.isSafeInteger(x)}
 function gcd(a,b){while(b)[a,b]=[b,a%b];return Math.abs(a)}
 function mul(a,b){const c=Array(a.length+b.length-1).fill(0n);a.forEach((x,i)=>b.forEach((y,j)=>c[i+j]+=x*y));return c}
 function trim(a){a=a.slice();while(a.length>1&&a[a.length-1]===0n)a.pop();return a}
 function rem(a,b){a=trim(a);assert(b.length>=2&&b.at(-1)===1n,"monic divisor required");while(a.length>=b.length){const k=a.length-b.length,c=a.at(-1);for(let j=0;j<b.length;j++)a[j+k]-=c*b[j];a=trim(a)}return a}
 function samePoly(a,b){a=trim(a);b=trim(b);return a.length===b.length&&a.every((x,i)=>x===b[i])}
 function spectral(w,m){
  assert(validInt(m)&&m>=2&&m<=72,"invalid modulus");
  const arrays=[w.P,w.f,w.g,w.a];assert(arrays.every(x=>Array.isArray(x)&&x.length>=1&&x.length<=12&&x.every(validInt))&&validInt(w.d)&&w.d>0,"bad polynomial witness");
  const [P,f,g,a]=arrays.map(x=>x.map(BigInt)),d=BigInt(w.d);
  assert(P.at(-1)===1n&&f.at(-1)===1n&&g.at(-1)===1n&&samePoly(mul(f,g),P),"factorization");
  assert(samePoly(rem(a,f),[d])&&samePoly(rem(a,g),[0n]),"CRT ownership");
  assert(samePoly(rem(mul(a,a).map((x,i)=>x-d*(a[i]??0n)),P),[0n]),"idempotence");
  const n=P.length-1,inv=inverse(mod(w.d,m),m),M=Array.from({length:n},()=>Array(n).fill(0));
  for(let j=0;j<n;j++){const v=rem([...Array(j).fill(0n),...a],P);for(let i=0;i<n;i++)M[i][j]=mod(Number((v[i]??0n)%BigInt(m))*inv,m)}
  for(let i=0;i<n;i++)for(let j=0;j<n;j++)assert(mod(M[i].reduce((z,c,k)=>z+c*M[k][j],0)-M[i][j],m)===0,"reduction fails idempotence");
  return M;
 }
 function observe(x,rows){return rows.map(p=>mod(p.weights.reduce((t,w,i)=>t+w*x[i],0),p.modulus))}
 function fibre(moduli,rows,received){
  assert(Array.isArray(moduli)&&moduli.length>0&&moduli.length<=8&&moduli.every(x=>validInt(x)&&x>=2&&x<=1000)&&moduli.reduce((a,b)=>a*b,1)<=25000,"domain cap");
  assert(rows.length===received.length,"readings mismatch");
  rows.forEach((p,j)=>{assert(validInt(p.modulus)&&p.modulus>=2&&p.modulus<=1e6&&p.weights.length===moduli.length&&p.weights.every((w,i)=>validInt(w)&&Math.abs(w)<=1e6&&mod(w*moduli[i],p.modulus)===0),"character fails integral descent");assert(validInt(received[j])&&received[j]>=0&&received[j]<p.modulus,"noncanonical reading")});
  const states=[];
  function scan(x){if(x.length===moduli.length){if(eq(observe(x,rows),received))states.push(x);return}for(let i=0;i<moduli[x.length];i++)scan([...x,i])}
  scan([]);assert(states.length>0&&states.length<=30,"inconsistent or oversized finite fibre");return states;
 }
 function extensionMiddle(a,b,x){ // one upper cyclic summand; minors of diagonal-plus-column presentation
  assert(a.length===x.length&&a.length<=5&&a.every(v=>v>=2)&&validInt(b),"extension dimensions");
  const n=a.length+1,M=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?(i===n-1?b:a[i]):j===n-1?-x[i]:0));
  function det(A){if(A.length===1)return A[0][0];return A[0].reduce((z,c,j)=>z+(j%2?-1:1)*c*det(A.slice(1).map(r=>r.filter((_,i)=>i!==j))),0)}
  function comb(k,n,start=0){if(!k)return [[]];const r=[];for(let i=start;i<=n-k;i++)for(const t of comb(k-1,n,i+1))r.push([i,...t]);return r}
  let previous=1;const d=[];for(let k=1;k<=n;k++){let delta=0;const ids=comb(k,n);for(const I of ids)for(const J of ids)delta=gcd(delta,det(I.map(i=>J.map(j=>M[i][j]))));assert(delta>0&&delta%previous===0,"Smith divisors");if(delta/previous>1)d.push(delta/previous);previous=delta}return d;
 }
 function contract(source){
  let states,targets,probes,bridge;
  const P=(name,cost,readings)=>({name,cost,readings:readings.map(canonical)});
  if(source.kind==="spectral_integral"){
   const M=spectral(source.witness,source.modulus),m=source.modulus,n=M.length;
   states=fibre(Array(n).fill(m),source.trusted,source.received);
   targets=states.map(x=>M.map(r=>mod(r.reduce((a,v,j)=>a+v*x[j],0),m)));
   // Approximating the spectral image by arbitrary rows is not trusted:
   // every candidate evaluation is computed from the exact target.
   assert(source.basis.length>=1&&source.basis.every(i=>validInt(i)&&i>=0&&i<n),"coordinate choice");
   probes=source.probes.map(p=>{assert(p.weights.length===source.basis.length&&p.weights.every(w=>validInt(w)&&Math.abs(w)<=1e6),"spectral coefficients");return P(p.name,p.cost,targets.map(t=>mod(source.basis.reduce((a,j,i)=>a+p.weights[i]*t[j],0),m)))});
   bridge={moduli:Array(n).fill(m),reducedProjector:M,ambient:m**n,fibre:states.length,witness:source.witness};
  }else if(source.kind==="integral_middle"){
   assert(source.lower.length<=3&&source.lower.every(x=>validInt(x)&&x>=2&&x<=100)&&validInt(source.upper)&&source.upper>=2&&source.upper<=100,"extension bounds");
   const g=source.lower.map(d=>gcd(d,source.upper));assert(g.every(x=>x>=2),"trivial summands not supported");
   states=fibre(g,source.trusted,source.received);
   targets=states.map(x=>extensionMiddle(source.lower,source.upper,x));
   probes=source.probes.map(p=>{
    const row={modulus:p.modulus,weights:p.weights};
    assert(validInt(row.modulus)&&row.modulus>=2&&row.modulus<=1e6&&row.weights.length===g.length&&row.weights.every((w,i)=>validInt(w)&&Math.abs(w)<=1e6&&mod(w*g[i],row.modulus)===0),"repair does not descend");
    return P(p.name,p.cost,states.map(x=>observe(x,[row])[0]))
   });bridge={moduli:g,ambient:g.reduce((a,b)=>a*b,1),fibre:states.length,target:"Smith invariant factors"};
  }else if(source.kind==="annular_integral"){
   states=fibre(source.moduli,source.trusted,source.received);targets=states;
   probes=source.channels.map(p=>{assert(p.rows.every(r=>validInt(r.modulus)&&r.modulus>=2&&r.modulus<=1e6&&r.weights.length===source.moduli.length&&r.weights.every((w,i)=>validInt(w)&&Math.abs(w)<=1e6&&mod(w*source.moduli[i],r.modulus)===0)),"invalid channel character");return P(p.name,p.cost,states.map(x=>observe(x,p.rows)))});
   bridge={moduli:source.moduli,ambient:source.moduli.reduce((a,b)=>a*b,1),fibre:states.length,schedule:"identity/composite"};
  }else if(source.kind==="finite"){
   states=source.states;targets=source.targets;probes=source.probes.map(p=>P(p.name,p.cost,p.readings));bridge={scope:source.scope};
  }else throw Error("unknown source");
  return {states,targets,probes,bridge};
 }
 const bitcount=m=>{let n=0;while(m){m&=m-1;n++}return n};
 function game(data,e,h){
  const n=data.states.length,k=data.probes.length;
  assert(n>=1&&n<=30&&data.targets.length===n&&new Set(data.states.map(canonical)).size===n,"bad state space");
  assert(validInt(e)&&validInt(h)&&e>=0&&h>=0&&e+h<=2&&k<=12,"fault limits");
  const targets=data.targets.map(canonical),ps=data.probes,all=(1<<n)-1;
  assert(new Set(ps.map(p=>p.name)).size===k&&ps.every(p=>typeof p.name==="string"&&p.name&&validInt(p.cost)&&p.cost>0&&p.cost<=1e6&&p.readings.length===n&&p.readings.every(v=>typeof v==="string")),"bad probe");
  const groups=ps.map(p=>{const t=new Map();p.readings.forEach((v,i)=>t.set(v,(t.get(v)||0)|(1<<i)));return [...t]});
  const root=[(1<<k)-1,h,[all,...Array(e).fill(0)]];
  const key=q=>[q[0],q[1],...q[2]].join(":");
  const alive=L=>L.reduce((a,b)=>a|b,0);
  const leaf=L=>new Set(targets.filter((_,i)=>alive(L)&(1<<i))).size<=1;
  function choices(q){const [mask,h,L]=q,a=alive(L);return groups.map((_,i)=>i).filter(i=>(mask&(1<<i))&&!(h===0&&L.slice(0,-1).every(x=>x===0)&&groups[i].some(([v,b])=>(b&a)===a)))}
  function branch(q,i){const [mask,h,L]=q,r=mask^(1<<i),out=[];for(const [v,b] of [...groups[i],[null,0]]){const next=L.map((layer,j)=>(layer&b)|(j?L[j-1]&~b:0));if(alive(next))out.push([v===null?"other":"value:"+v,[r,h,next]])}if(h)out.push(["erasure",[r,h-1,L]]);return out}
  function staticDesign(){const pairs=[];for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)if(targets[i]!==targets[j]){let m=0;for(let t=0;t<k;t++)if(ps[t].readings[i]!==ps[t].readings[j])m|=1<<t;if(bitcount(m)<=2*e+h)return {cost:null,chosen:[],collision:{states:[i,j],differing:ps.filter((_,t)=>m&(1<<t)).map(p=>p.name)}};pairs.push(m)}
   let best=null;for(let m=0;m<(1<<k);m++)if(pairs.every(x=>bitcount(x&m)>2*e+h)){const ids=ps.map((_,i)=>i).filter(i=>m&(1<<i)),cost=ids.reduce((a,i)=>a+ps[i].cost,0);if(best===null||cost<best.cost||cost===best.cost&&(ids.length<best.ids.length||ids.length===best.ids.length&&m<best.m))best={cost,ids,m}}return {cost:best.cost,chosen:best.ids.map(i=>ps[i].name),collision:null}
  }
  function solve(){const table=Object.create(null);let nodes=0;function visit(q){const id=key(q);if(Object.hasOwn(table,id))return table[id][0];assert(++nodes<=120000,"Bellman cap");let best=[null,null];if(leaf(q[2]))best=[0,null];else for(const i of choices(q)){const vals=branch(q,i).map(([_,t])=>visit(t));if(vals.every(v=>v!==null)){const c=ps[i].cost+Math.max(...vals);if(best[0]===null||c<best[0])best=[c,i]}}table[id]=best;return best[0]}const cost=visit(root);return {cost,table}}
  // Independent candidate-by-candidate transition checker. It verifies each
  // reachable child, every admissible action, and the minimizing decision.
  function verifyTable(table){assert(table&&Object.keys(table).length<=120000,"certificate size");const seen=new Set();
   function check(q){const id=key(q);assert(Object.hasOwn(table,id),"missing Bellman row");if(seen.has(id))return table[id][0];const [mask,h,L]=q,A=[];for(let j=0;j<L.length;j++)for(let i=0;i<n;i++)if(L[j]&(1<<i))A.push([i,j]);let opt=[null,null];
    if(new Set(A.map(([i])=>targets[i])).size<=1)opt=[0,null];else for(let k=0;k<ps.length;k++)if(mask&(1<<k)){const p=ps[k];if(h===0&&A.every(([,j])=>j===e)&&new Set(A.map(([i])=>p.readings[i])).size<=1)continue;
     const children=[];for(const v of [...new Set(p.readings),null]){const next=Array(e+1).fill(0);for(const [i,j] of A){const t=j+Number(v!==p.readings[i]);if(t<=e)next[t]|=1<<i}if(next.some(Boolean))children.push([mask^(1<<k),h,next])}if(h)children.push([mask^(1<<k),h-1,L]);const costs=children.map(check);if(costs.every(v=>v!==null)){const c=p.cost+Math.max(...costs);if(opt[0]===null||c<opt[0])opt=[c,k]}}
    assert(eq(opt,table[id]),"Bellman inequality or action invalid");seen.add(id);return opt[0];
   }const result=check(root);assert(seen.size===Object.keys(table).length,"unreachable certificate rows");return result;
  }
  return {root,key,alive,branch,staticDesign,solve,verifyTable,ps,targets};
 }
 function build(request){const c=contract(request.source),g=game(c,request.errors,request.erasures),s=g.staticDesign();if(s.collision)return {status:"obstructed",contract:c,static:s,minimax:null,bellman:{}};const {cost,table}=g.solve();assert(cost!==null&&cost<=s.cost,"full static strategy must succeed");return {status:"optimal",contract:c,static:s,minimax:cost,bellman:table}}
 function verify(request,r){const c=contract(request.source);assert(eq(c,r.contract),"bridge contract altered");const g=game(c,request.errors,request.erasures),s=g.staticDesign();assert(eq(s,r.static),"static certificate altered");if(s.collision){assert(r.status==="obstructed"&&r.minimax===null&&Object.keys(r.bellman).length===0,"obstruction altered");return true}const cost=g.verifyTable(r.bellman);assert(r.status==="optimal"&&cost===r.minimax&&cost!==null&&cost<=s.cost,"bad optimum");return true}
 function execute(request,r,transcript){verify(request,r);assert(r.status==="optimal","obstructed policy");const g=game(r.contract,request.errors,request.erasures);let q=g.root,spent=0;for(const t of transcript){const [_,i]=r.bellman[g.key(q)];assert(i!==null&&g.ps[i].name===t.probe,"wrong experiment");const v=canonical(t.reading),label=t.erased?"erasure":g.ps[i].readings.includes(v)?"value:"+v:"other";const child=g.branch(q,i).find(([a])=>a===label);assert(child,"reading is inconsistent with the fault budget");q=child[1];spent+=g.ps[i].cost}const [cost,i]=r.bellman[g.key(q)],remaining=r.contract.states.map((_,j)=>j).filter(j=>g.alive(q[2])&(1<<j));return {complete:i===null,target:i===null?r.contract.targets[remaining[0]]:null,nextProbe:i===null?null:g.ps[i].name,spent,remainingWorstCost:cost,remaining}}
 // Exhaustive replay of every permitted adversary, using a fixed true state
 // and the optimal policy. Any incorrect output or overrun is a test failure.
 function exhaustive(request,r){verify(request,r);if(r.status!=="optimal")return null;const g=game(r.contract,request.errors,request.erasures);let leaves=0,max=0;for(let t=0;t<r.contract.states.length;t++){
  function walk(q,spent,errors,erasures){const [_,i]=r.bellman[g.key(q)];if(i===null){leaves++;max=Math.max(max,spent);const remaining=r.contract.states.map((_,j)=>j).filter(j=>g.alive(q[2])&(1<<j));assert(remaining.includes(t)&&remaining.every(j=>g.targets[j]===g.targets[t])&&spent<=r.minimax,"policy failed on concrete adversary");return}
   const v=g.ps[i].readings[t];for(const [label,next] of g.branch(q,i)){const de=Number(label!=="erasure"&&label!=="value:"+v),dh=Number(label==="erasure");if(errors+de<=request.errors&&erasures+dh<=request.erasures)walk(next,spent+g.ps[i].cost,errors+de,erasures+dh)}
  }walk(g.root,0,0,0)
 }assert(max===r.minimax,"minimax not attained");return {leaves,max}}
 return {spectral,fibre,extensionMiddle,contract,build,verify,execute,exhaustive};
};
export default makeKernel();
