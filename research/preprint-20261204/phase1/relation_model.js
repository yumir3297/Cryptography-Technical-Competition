function explore(){
  // Finite abstract authentication model: issued objects are authentic by
  // construction; no crypto implementation or unbounded prover is modeled.
  const keys=["TASK","POLICY","EVIDENCE"], contexts=["T0/A0","T0/A1","T1/A0","T1/A1"];
  const versions=Array.from({length:8},(_,i)=>keys.map((_,k)=>1+((i>>k)&1)));
  const names=["signature_only","full","no_context","no_exact_ref","no_coverage","no_currentness","prepare_only"];
  const stats=Object.fromEntries(names.map(n=>[n,{accepted:0,unsafe_accepts:0,legal_rejects:0,first_counterexample:null}]));
  let cases=0,legal=0;
  const required=(ctx,v)=>ctx.endsWith("A1")||v[1]===2?[0,1,2]:[0,1];
  const ref=(ctx,id)=>`Approval:${ctx}:${id}`;
  const sameSet=(a,b)=>a.length===b.length&&a.every(x=>b.includes(x));
  for(const issued of versions)for(const current of versions){
    if(current.some((v,k)=>v<issued[k]))continue; // monotonic revision
    for(const unavailable of [false,true])
    for(const candidate of contexts)for(const signedContext of contexts)
    for(const approvalContext of contexts)for(const approvalId of [0,1])
    for(let mask=0;mask<8;mask++){
      const declared=keys.map((_,k)=>k).filter(k=>mask&(1<<k));
      const permit={context:signedContext,approvalRef:ref(signedContext,0),deps:declared.map(k=>({key:keys[k],revision:issued[k]}))};
      const approval={context:approvalContext,ref:ref(approvalContext,approvalId)};
      // Independent specification: reconstruct the required set from the
      // current state, then match exact signed dependencies and grant edges.
      const expected=required(candidate,current).map(k=>({key:keys[k],revision:current[k]}));
      const reasons=[];
      if(approval.context!==candidate||permit.context!==candidate)reasons.push("context");
      if(permit.approvalRef!==approval.ref)reasons.push("approval_reference");
      if(JSON.stringify(permit.deps)!==JSON.stringify(expected))reasons.push("dependency_set_or_version");
      if(unavailable&&expected.some(d=>d.key==="EVIDENCE"))reasons.push("required_state_unknown");
      const good=reasons.length===0;cases++;if(good)legal++;
      // Implementation abstraction; deliberately separate set/freshness checks.
      const decide=(mode)=>{
        if(mode==="signature_only")return true;
        if(mode!=="no_context"&&(approval.context!==candidate||permit.context!==candidate))return false;
        if(mode!=="no_exact_ref"&&permit.approvalRef!==approval.ref)return false;
        const at=mode==="prepare_only"?issued:current;
        const needed=required(candidate,at);
        if(mode!=="no_coverage"&&!sameSet(declared,needed))return false;
        if(mode==="no_coverage"&&declared.some(k=>!needed.includes(k)))return false;
        if(mode!=="no_currentness"&&declared.some(k=>issued[k]!==at[k]))return false;
        if(mode!=="prepare_only"&&unavailable&&needed.includes(2))return false;
        return true;
      };
      for(const n of names){
        const accept=decide(n),s=stats[n];if(accept)s.accepted++;
        if(accept&&!good){s.unsafe_accepts++;if(!s.first_counterexample)s.first_counterexample={candidate,permit,approval,issued,current,unavailable,expected,reasons};}
        if(!accept&&good)s.legal_rejects++;
      }
    }
  }
  return {model:"finite-relational-projection-v1",cases,legal,illegal:cases-legal,stats};
}
const result=explore();
console.log(JSON.stringify(result,null,2));
if(result.legal===0 || result.stats.full.unsafe_accepts || result.stats.full.legal_rejects)process.exitCode=1;
