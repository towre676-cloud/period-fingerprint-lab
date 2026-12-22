import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import K from './kernel.mjs';
const cases=JSON.parse(readFileSync(new URL('./cases.json',import.meta.url)));
const expected=JSON.parse(readFileSync(new URL('./results.json',import.meta.url)));
for(const [name,q] of Object.entries(cases)){
 const r=K.build(q);assert.equal(K.verify(q,r),true);
 const actual={status:r.status,states:r.contract.states.length,targets:new Set(r.contract.targets.map(JSON.stringify)).size,static:r.static.cost,minimax:r.minimax,rows:Object.keys(r.bellman).length,stress:K.exhaustive(q,r),collision:r.static.collision};
 assert.deepEqual(actual,expected[name],name);
 console.log(name,JSON.stringify(actual));
}
const q=cases.spectral_mixed,r=K.build(q);
for(const mutate of [z=>z.contract.targets[0][0]=99,z=>z.bellman[Object.keys(z.bellman)[0]][0]=999,z=>delete z.bellman[Object.keys(z.bellman)[0]],z=>z.static.cost=0,z=>z.bellman.bogus=[0,null]]){
 const z=structuredClone(r);mutate(z);assert.throws(()=>K.verify(q,z));
}
for(const mutate of [z=>z.source.witness.a[0]=3,z=>z.source.modulus=4,z=>z.source.trusted[0].modulus=4,z=>z.source.probes[0].weights[0]=Number.MAX_SAFE_INTEGER]){
 const z=structuredClone(q);mutate(z);assert.throws(()=>K.build(z));
}
// Read a policy incrementally. No hidden state is passed to the execution API.
const v=cases.vero_erasure,c=K.build(v),transcript=[];
let step=K.execute(v,c,transcript);const hidden=2;
while(!step.complete){
 const p=c.contract.probes.find(p=>p.name===step.nextProbe);
 transcript.push({probe:p.name,reading:JSON.parse(p.readings[hidden])});
 step=K.execute(v,c,transcript);
}
assert.equal(step.target,c.contract.targets[hidden]);
assert.ok(step.spent<=c.minimax);
console.log('8 cases; all adversarial leaves; 9 tamper rejections; transcript replay passed.');
