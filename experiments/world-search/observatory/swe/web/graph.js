let contextReturn=null,graphPos=null,selectedGoal=null,graphTab='events',graphTimer=null
const escapeHTML=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const goalName=id=>id==='architect'?'Architect':id==='grade'?'SWE grader':id.split('/').pop().replaceAll('-',' ')
const providersOf=edge=>!edge?[]:Array.isArray(edge.from)?edge.from:[edge.from]
const sharedInput=inputs=>inputs?.length===2&&inputs[0].origin===inputs[1].origin
const citations=d=>Array.isArray(d.learnedFrom)?d.learnedFrom:[d.learnedFrom]
const previousPlan=(details,d)=>details.findLast(p=>p.visibleAfter<d.visibleAfter&&p.owner===d.owner&&p.sandboxUse)
const phaseLabels={startup:'Wait for worker',world:'Prepare world',bindings:'Bind observations and history',
  source:'Load plan',result:'Evaluate result',queue:'Wait for poll',handling:'Handle result',other:'Other dispatch and transfer'}
const openingLabels={prepare:'Proof declarations',sample:'Start new world',configure:'Configure policy',other:'Other opening work'}
function resetGraph(){
  clearInterval(graphTimer)
  contextReturn=null;graphTimer=null;graphPos=null;selectedGoal=null;graphTab='events'
}
function validGraph(g){
  if(g==null)return true
  const validId=s=>typeof s==='string'&&/^[a-z][a-z-]{0,40}(\/[a-z][a-z-]{0,40}){0,2}$/.test(s)
  const validGuide=g=>g!==null&&typeof g==='object'&&!Array.isArray(g)&&
    Object.keys(g).length>0&&Object.keys(g).length<=32&&Object.entries(g).every(([name,n])=>
      /^[a-z][a-z-]{0,40}$/.test(name)&&Number.isSafeInteger(n)&&n>=2&&n<=8193)
  const ids=new Set()
  const patch=x=>typeof x==='string'&&/^Patch [1-9]\d*$/.test(x)
  const sequence=xs=>Array.isArray(xs)&&xs.length>0&&xs.every(x=>Number.isSafeInteger(x)&&x>0)&&new Set(xs).size===xs.length
  const permutation=xs=>sequence(xs)&&xs.every(x=>x<=xs.length)
  const timing=t=>t===undefined||(t&&Object.keys(t).length===4&&
    ['before','after','slots','planning'].every(k=>Number.isSafeInteger(t[k])&&t[k]>=0)&&t.slots>0&&t.planning>0)
  const comparison=c=>permutation(c.incumbent)&&permutation(c.challenger)&&c.incumbent.length===c.challenger.length&&
    Number.isSafeInteger(c.before)&&c.before>=0&&Number.isSafeInteger(c.after)&&c.after>=0&&
    timing(c.timing)&&['improved','incumbent','insufficient','stale','cost'].includes(c.reason)&&Array.isArray(c.cases)&&c.cases.every(patch)
  const shared=new Map((Array.isArray(g.details)?g.details:[]).filter(d=>d?.fact).map(d=>[d.visibleAfter,d]))
  const validHandoffs=()=>{
    const offers=new Map()
    for(const d of g.details||[]){
      if(d.publishing!==undefined){
        const e=g.events[d.visibleAfter-1]
        if(!e||e[2]!=='decision'||e[3]!=='react'||e[1]!==d.owner||e[0]!==d.at||
          !['probe','guard','command','try','use'].includes(d.publishing))return false
        offers.set(d.visibleAfter,d)
      }
      if(d.handoff!==undefined){
        const offer=offers.get(d.origin)
        if(!offer||offer.owner!==d.owner||d.fact!=='finding'||d.handoff!==offer.publishing||
          d.origin>=d.visibleAfter||d.at<offer.at||d.value!==undefined||d.experiment!==undefined)return false
        offers.delete(d.origin)
      }
    }
    return true
  }
  const validOrderHistory=()=>{
    const first=new Map()
    let failed
    for(const d of Array.isArray(g.details)?g.details:[]){
      if(!d)return false
      if(d.evidence==='check'&&d.value===false&&d.slot!=null){
        const event=g.events[d.visibleAfter-1]
        if(!event||event[2]!=='check-failed'||event[1]!==d.owner||event[0]!==d.at)return false
        failed=d
      }
      if(d.comparison?.priorSlot!==undefined&&d.comparison.priorSlot!==(failed?.slot??0))return false
      if(d.preview==='admit'&&!first.has(d.candidate))first.set(d.candidate,failed)
      if(d.verification!=null&&!Array.isArray(d.verification))return false
      for(const group of d.verification||[]){
        if(!first.has(group.candidate))first.set(group.candidate,failed)
        const prior=first.get(group.candidate)
        if(group.priorSlot!==undefined||group.origin!==undefined){
          if(group.priorSlot!==(prior?.slot??0)||group.origin!==prior?.visibleAfter||
             prior&&prior.visibleAfter>=d.visibleAfter)return false
        }
      }
    }
    return true
  }
  const validRelease=()=>{
    const sent=new Set(),failed=new Set(),pruned=new Map(),cuts=new Map()
    const held=new Set(),admitted=new Map()
    let seen=0,closed=0,join,pass
    for(const d of g.details||[]){
      const key=d.candidate+'/'+d.slot
      for(const group of d.verification||[]){
        if(!sequence(group?.slots))return false
        for(const n of group.slots)sent.add(group.candidate+'/'+n)
      }
      if(d.preview==='held')held.add(d.origin)
      if(d.preview==='admit'){
        sent.add(key)
        admitted.set(key,d)
      }
      if(d.evidence==='check'){
        if(cuts.has(key))return false
        sent.delete(key)
        if(d.value===false)failed.add(d.candidate)
        pass=d.value===true?d:null
      }
      if(d.evidence==='join'){
        join=d
        if(d.conclusion!==undefined&&(!pass||d.conclusion!==pass.visibleAfter||
          pass.candidate!==d.candidate||d.conclusion>=d.visibleAfter||
          g.events[d.conclusion-1]?.[2]!=='check-passed'))return false
      }
      if(d.evidence==='superseded'){
        const event=g.events[d.visibleAfter-1],source=admitted.get(key)
        if(!join||!event||event[2]!=='check-superseded'||event[1]!==d.owner||event[0]!==d.at||
          !patch(d.candidate)||!patch(d.winner)||d.winner!==join.candidate||d.candidate===d.winner||
          !Number.isSafeInteger(d.slot)||!sent.delete(key)||d.origin>=d.visibleAfter||
          g.events[d.origin-1]?.[2]!=='joined'||g.events[d.origin-1][0]!==join.at||
          d.held!==held.has(source?.origin)||source&&source.owner!==d.owner||
          d.value!==undefined||d.ms!==undefined)return false
        cuts.set(key,d)
        closed++
      }
      if(d.evidence==='pruned'&&failed.has(d.candidate))pruned.set(d.candidate,d)
      if(d.release===undefined)continue
      const start=d.release==='stopping',event=g.events[d.visibleAfter-1]
      const basis=start?pruned.get(d.candidate):cuts.get(key)
      if(!basis||!patch(d.candidate)||!Number.isSafeInteger(d.slot)||!event||
        event[2]!== (start?'check-interrupt':'check-released')||event[0]!==d.at||
        event[1]!==d.owner||basis.owner!==d.owner||d.origin!==basis.visibleAfter||
        d.origin>=d.visibleAfter||d.at<basis.at||d.value!==undefined||d.ms!==undefined)return false
      if(start){
        if(!sent.delete(key)||cuts.has(key)||g.events[d.origin-1]?.[2]!=='pruned')return false
      }else if(d.release!=='released'||basis.release!=='stopping')return false
      cuts.set(key,d)
      seen++
    }
    return seen===g.events.filter(e=>e[2]==='check-interrupt'||e[2]==='check-released').length&&
      closed===g.events.filter(e=>e[2]==='check-superseded').length
  }
  const validRecall=()=>{
    const observations=new Map(),offers=new Map(),shown=new Set(),briefed=new Map(),planning=new Map()
    const armed=new Map(),activations=new Map(),learned=new Map()
    for(const d of Array.isArray(g.details)?g.details:[]){
      if(!d)return false
      const e=g.events[d.visibleAfter-1]
      if(d.budget&&!d.resume)activations.delete(d.owner)
      if(d.marginMs!==undefined&&(!d.armed||!d.resumed||!Number.isSafeInteger(d.marginMs)||
          d.marginMs<0||d.marginMs>7200000))return false
      if(d.armed!==undefined){
        if(d.armed!==true||!d.sandboxUse||e?.[2]!=='planned'||e[1]!==d.owner||
            activations.has(d.owner)!==(d.resumed!==undefined))return false
        armed.set(d.owner,d.visibleAfter)
      }
      if(d.scheduling==='selected'&&d.wake&&armed.has(d.owner)){
        const plan=g.details.find(p=>p.visibleAfter===armed.get(d.owner)&&p.armed)
        if((plan?.marginMs!==undefined)!==(d.choice!==undefined))return false
      }
      if(d.choice!==undefined){
        const {origin,reply,replyMs,splitMs,marginMs,invoke,room}=d.choice||{}
        const plan=g.details.find(p=>p.visibleAfter===origin&&p.armed&&p.owner===d.owner)
        const start=g.events[plan?.resumed?.origin-1]
        const answer=g.details.find(p=>p.visibleAfter===reply&&p.delivery&&p.owner===d.owner)
        const request=g.events[answer?.delivery?.origin-1]
        const next=g.events.slice(d.visibleAfter).find(r=>r[1]===d.owner&&['planning','requested'].includes(r[2]))
        if(d.scheduling!=='selected'||!d.wake||d.wake.initial||!plan||!answer||!start||!request||
           ![origin,reply,replyMs,splitMs,marginMs].every(Number.isSafeInteger)||
           replyMs<0||splitMs<1||marginMs!==plan.marginMs||origin!==armed.get(d.owner)||
           !(reply<plan.resumed.origin&&origin<d.visibleAfter)||typeof room!=='boolean'||
           Math.abs((answer.at-request[0])*1000-answer.delivery.handlingMs-replyMs)>1.51||
           Math.abs((plan.at-start[0])*1000-splitMs)>1.51||
           typeof invoke!=='boolean'||invoke&&!room||next&&invoke!==(next[2]==='planning'))return false
        if(!invoke)armed.delete(d.owner)
      }
      if(d.resume!==undefined){
        const {origin,wake,sources}=d.resume||{}
        const signal=g.details.find(r=>r.visibleAfter===wake&&r.owner===d.owner&&r.scheduling==='selected')
        if(!d.budget||e?.[2]!=='planning'||e[1]!==d.owner||!origin||armed.get(d.owner)!==origin||
           !(origin<wake&&wake<d.visibleAfter)||!signal?.wake||signal.wake.initial||
           !Array.isArray(sources)||sources.length>8||!sources.every((id,i)=>shared.has(id)&&
             id<wake&&(i===0||sources[i-1]<id))||signal.wake.origin&&!sources.includes(signal.wake.origin)||
           g.events.slice(origin,d.visibleAfter).some(r=>r[1]===d.owner&&r[2]==='requested'))return false
        armed.delete(d.owner)
        activations.set(d.owner,d.visibleAfter)
      }
      if(d.hypotheses!==undefined){
        const ids=planning.get(d.owner)?.sources
        if(!d.resumed||!Array.isArray(ids)||!Array.isArray(d.hypotheses)||
           !d.hypotheses.length||d.hypotheses.length>8)return false
        const available=new Set(ids)
        let width
        for(const row of d.hypotheses){
          if(!row||Object.keys(row).length!==2||!shared.has(row.origin)||!available.delete(row.origin)||
             !Array.isArray(row.results)||!row.results.length||row.results.length>12||
             width!==undefined&&row.results.length!==width||!row.results.every(x=>[-1,0,1].includes(x)))return false
          width=row.results.filter(x=>x!==-1).length
        }
      }
      if(d.resumed!==undefined){
        const {origin,reused,returned,carried}=d.resumed||{}
        if(returned!==undefined&&(returned!==true||d.armed||
            g.nodes.some(n=>n.parent===d.owner&&n.visibleAfter===d.visibleAfter)))return false
        if(!origin||activations.get(d.owner)!==origin||origin>=d.visibleAfter||typeof reused!=='boolean'||
           !d.sandboxUse||reused&&d.sandboxUse<2||e?.[2]!=='planned'||e[1]!==d.owner)return false
        if(carried!==undefined){
          const call=g.details.find(p=>p.visibleAfter===origin&&p.owner===d.owner&&p.resume)
          const signal=g.details.find(p=>p.visibleAfter===call?.resume.wake&&p.owner===d.owner&&p.wake)
          if(!d.armed||signal?.wake.state!=='evidence'||!Array.isArray(signal.wake.roles)||!Array.isArray(carried)||!carried.length||
             carried.length>8||new Set(carried).size!==carried.length||
             !carried.every(id=>signal.wake.roles.includes(id)))return false
        }
        activations.delete(d.owner)
      }
      if(d.budget)planning.set(d.owner,{sources:d.resume?.sources||briefed.get(d.owner),at:d.at})
      if(d.preparationMs!==undefined&&(!d.reserved||!d.plannerMs||!Number.isFinite(d.preparationMs)||
          d.preparationMs<=0||d.preparationMs>d.at*1000+1))return false
      if(d.precompiled!==undefined&&(d.precompiled!==true||d.sandboxUse!==1||!d.plannerMs))return false
      if(d.plannerMs!==undefined){
        const parts=d.plannerMs,clock=planning.get(d.owner)
        if(!clock||!d.sandboxUse||!e||d.at!==e[0]||!parts||typeof parts!=='object'||
            Object.keys(parts).length!==Object.keys(phaseLabels).length||
            !Object.keys(phaseLabels).every(k=>Number.isFinite(parts[k])&&parts[k]>=0)||
            (d.sandboxUse>1&&parts.startup!==0)||
            Math.abs(Object.values(parts).reduce((a,b)=>a+b,0)-(d.at-clock.at)*1000)>1.05)return false
      }
      if(d.retainedOps!==undefined&&(!e||e[1]!==d.owner||e[2]!=='planned'||e[0]!==d.at||
          !d.sandboxUse||!Array.isArray(d.retainedOps)||!d.retainedOps.length||d.retainedOps.length>16||
          d.retainedOps.some(op=>!['load','define','rewrite'].includes(op))))return false
      if(d.inheritedFrom!==undefined&&(!d.sandboxUse||d.resumed||e?.[2]!=='planned'||e[1]!==d.owner||
          !Number.isSafeInteger(d.inheritedFrom)||d.inheritedFrom>=d.visibleAfter||
          learned.get(d.owner)!==d.inheritedFrom))return false
      if(d.learnedFrom!==undefined){
        const signal=g.details.find(r=>r.visibleAfter===d.resumed?.origin&&r.owner===d.owner)
        const ids=citations(d)
        if(!d.resumed||!d.retainedOps||ids.length<(Array.isArray(d.learnedFrom)?2:1)||ids.length>8||
            new Set(ids).size!==ids.length||
            !ids.every(id=>shared.has(id)&&signal?.resume?.sources.includes(id)))return false
        learned.set(d.owner,d.visibleAfter)
      }else if(d.retainedOps){
        if(d.resumed?.returned)return false
        learned.delete(d.owner)
      }
      if(learned.has(d.owner)&&e?.[2]==='planned'){
        for(const n of g.nodes)if(n.parent===d.owner&&n.visibleAfter===d.visibleAfter)
          learned.set(n.id,learned.get(d.owner))
      }
      if(d.trialPlanMs!==undefined&&d.trialInputs===undefined)return false
      if(d.trialInputs!==undefined){
        const inputs=d.trialInputs
        const {sources,at}=planning.get(d.owner)||{}
        if(!Array.isArray(sources)||!sources.length||!e||e[1]!==d.owner||e[2]!=='planned'||d.at!==e[0]||
           !Array.isArray(inputs)||![0,2].includes(inputs.length))return false
        // Older projections contain only the two separately rounded clocks.
        if(d.trialPlanMs!==undefined&&(!Number.isSafeInteger(d.trialPlanMs)||d.trialPlanMs<1||
            d.at<at||Math.abs(Math.round((d.at-at)*1000)-d.trialPlanMs)>1))return false
        for(const ref of inputs){
          const sample=shared.get(ref?.origin)
          if(!sample||!sources.includes(ref.origin)||ref.origin>=d.visibleAfter||
              !Number.isSafeInteger(ref.ms)||ref.ms<0||![0,1].includes(Math.round(sample.at*1000)-ref.ms))return false
        }
        if(sharedInput(inputs)&&inputs[0].ms!==inputs[1].ms)return false
      }
      if(d.trialInputs!==undefined||d.sandboxUse)planning.delete(d.owner)
      if(d.evidence==='private'){
        if(!e||e[1]!==d.owner||e[2]!=='worked'||e[3]!=='command'||e[0]!==d.at||
          d.value!==undefined||observations.has(d.visibleAfter))return false
        observations.set(d.visibleAfter,d.owner)
      }
      if(d.context){
        const refs=d.context.recall
        if(!e||e[1]!==d.owner||e[0]!==d.at||refs!==undefined&&(!sequence(refs)||
           refs.some(i=>i>=d.visibleAfter||observations.get(i)!==d.owner||shown.has(i))))return false
        for(const i of refs||[])shown.add(i)
        offers.set(d.owner,refs||[])
        briefed.set(d.owner,d.context.sources)
      }
      if(d.evidence==='reuse'){
        if(!e||e[1]!==d.owner||e[2]!=='submitted'||e[0]!==d.at||d.value!==undefined||
           d.origin>=d.visibleAfter||!offers.get(d.owner)?.includes(d.origin))return false
        offers.delete(d.owner)
      }
    }
    return true
  }
  const validDelivery=()=>{
    const pending=new Map(),origins=new Map(),seen=new Set()
    const setup=g.details?.find(d=>d?.resources!==undefined)
    const limits=setup?.resources
    if(setup){
      const e=g.events[setup.visibleAfter-1]
      if(!limits||!setup.goals||e?.[2]!=='opened'||e[0]!==setup.at||e[1]!==setup.owner||
        g.details.some(d=>d!==setup&&d?.resources!==undefined)||
        !['actors','authors','tools'].every(k=>Number.isSafeInteger(limits[k])&&limits[k]>0)||
        limits.authors>limits.actors||!Number.isSafeInteger(limits.delayMs)||limits.delayMs<0||
        typeof limits.preload!=='boolean'||limits.preload&&!limits.delayMs)return false
    }
    let attempt,trigger,planning=false
    for(let i=0;i<g.events.length;i++){
      const [at,id,kind]=g.events[i]
      if(kind==='requested')pending.set(id,i+1)
      if(kind==='planning')planning=true
      if(limits&&(kind==='sandbox-reserved'||kind==='sandbox-unavailable')){
        trigger=pending.get(id)
        if(attempt||planning||!trigger||!limits.delayMs||trigger<=setup.visibleAfter||
          (at-g.events[trigger-1][0])*1000+1.01<limits.delayMs)return false
        attempt=i+1
      }
      if(kind==='retired')pending.delete(id)
      if(['answered','unsupported-tools','truncated'].includes(kind)){
        origins.set(i+1,pending.get(id))
        pending.delete(id)
      }
    }
    for(const d of g.details||[]){
      if(d.reservationOrigin!==undefined){
        const event=g.events[d.visibleAfter-1]
        if(!trigger||d.reservationOrigin!==trigger||d.visibleAfter!==attempt||
           d.at!==event[0]||d.owner!==event[1])return false
        trigger=null
      }
      if(d.delivery==null)continue
      const {origin,queueMs,handlingMs}=d.delivery
      const answer=g.events[d.visibleAfter-1]
      if(!Number.isSafeInteger(origin)||origins.get(d.visibleAfter)!==origin||seen.has(origin)||
         d.owner!==answer[1]||d.at!==answer[0]||
         !Number.isFinite(handlingMs)||handlingMs<0||
         queueMs!==undefined&&(!Number.isFinite(queueMs)||queueMs<0)||
         (queueMs||0)+handlingMs>(d.at-g.events[origin-1][0])*1000+1.02)return false
      seen.add(origin)
    }
    return !trigger
  }
  const validReading=()=>{
    let origin
    const owners=new Set()
    for(const d of g.details||[]){
      if(d.reading){
        const r=d.reading,e=g.events[d.visibleAfter-1]
        if(origin||owners.size||d.owner!=='architect'||!e||e[0]!==d.at||
          e[1]!==d.owner||e[2]!=='source-read'||!Number.isFinite(r.elapsedMs)||
          r.elapsedMs<0||r.elapsedMs>d.at*1000+1||
          ![r.files,r.bytes,r.matches].every(n=>Number.isSafeInteger(n)&&n>=0)||
          typeof r.limited!=='boolean'||typeof r.unavailable!=='boolean'||
          r.unavailable&&(r.matches||r.files||r.bytes))return false
        origin=d
      }
      if(!d.context)continue
      const {reading,excerpts}=d.context
      if(excerpts!==undefined||reading!==undefined){
        if(!origin||owners.has(d.owner)||reading!==origin.visibleAfter||
          reading>=d.visibleAfter||!sequence(excerpts)||excerpts.some(i=>i>origin.reading.matches))return false
      }
      owners.add(d.owner)
    }
    return g.events.filter(e=>e[2]==='source-read').length===Number(Boolean(origin))
  }
  const validConditional=()=>{
    const rows=(Array.isArray(g.details)?g.details:[]).filter(d=>d?.preview!=null)
    const accepted=[...shared.values()].filter(f=>f.fact==='accepted')
    if(rows.length!==g.events.filter(e=>e[2]==='conditional').length)return false
    const active=new Map()
    for(const d of rows){
      const e=g.events[d.visibleAfter-1]
      if(!e||e[2]!=='conditional'||e[3]!==d.preview||d.owner!==e[1]||d.at!==e[0]||
         !patch(d.candidate)||!Number.isSafeInteger(d.origin)||d.value!==undefined||
         (d.preview==='admit')!==(d.slot!==undefined))return false
      if(d.preview==='start'){
        if(active.has(d.candidate)||d.origin!==d.visibleAfter)return false
        active.set(d.candidate,{start:d,held:false})
      }else{
        const state=active.get(d.candidate)
        if(!state||state.start.origin!==d.origin||d.visibleAfter<=d.origin||
           state.start.owner!==d.owner)return false
        if(d.preview==='held'&&!state.held)state.held=true
        else if(d.preview==='admit'||d.preview==='discard'){
          const support=accepted[d.slot-1]
          if(d.preview==='admit'&&(!support||support.visibleAfter<=d.origin||support.visibleAfter>=d.visibleAfter))return false
          active.delete(d.candidate)
        }else return false
      }
    }
    return !active.size||!g.events.some(e=>e[2]==='joined')
  }
  const validRepair=d=>{
    const {origin,rival,slots,limitMs}=d.repair
    const e=g.events[d.visibleAfter-1],source=shared.get(origin)
    if(!e||e[0]!==d.at||e[1]!==d.owner||e[2]!=='deferred'||e[3]!=='rival'||d.scheduling!=='deferred'||
       !patch(rival)||!patch(d.candidate)||rival===d.candidate||!sequence(slots)||
       !Number.isSafeInteger(limitMs)||limitMs<1||!Number.isSafeInteger(origin)||origin>=d.visibleAfter||
       source?.fact!=='refutation'||source.candidate!==d.candidate)return false
    const pending=new Set()
    for(const entry of g.details){
      if(entry.visibleAfter>=d.visibleAfter)continue
      for(const check of entry.verification||[])if(check.candidate===rival){
        if(!sequence(check.slots))return false
        for(const slot of check.slots)pending.add(slot)
      }
      if(entry.candidate!==rival)continue
      if(entry.preview==='admit')pending.add(entry.slot)
      if(entry.evidence==='check'){
        if(entry.value!==true)return false
        pending.delete(entry.slot)
      }
    }
    return slots.length===pending.size&&slots.every(slot=>pending.has(slot))
  }
  const validDelay=d=>{
    const {provider,state,limitMs}=d.delay
    const actor=g.nodes.find(n=>n.id===provider)
    const event=g.events[d.visibleAfter-1]
    return actor&&provider!==d.owner&&actor.visibleAfter<d.visibleAfter&&patch(d.candidate)&&
      Number.isSafeInteger(limitMs)&&limitMs>0&&event[1]===d.owner&&event[2]===d.scheduling&&event[3]==='provider'&&
      (state==='waiting'&&d.scheduling==='deferred'||state==='expired'&&d.scheduling==='selected')
  }
  const vocabulary=on=>Array.isArray(on)&&new Set(on).size===on.length&&
    on.every(k=>typeof k==='string'&&Object.hasOwn(factName,k))
  const statusCode=x=>Number.isSafeInteger(x)&&Math.abs(x)<=255
  const outcome=w=>w.exit===undefined||w.on.length===1&&w.on[0]==='trial'&&statusCode(w.exit)
  const validUpon=n=>{
    const edge=n.upon
    const sources=providersOf(edge)
    if(n.execution==='tool'){
      if(!Number.isSafeInteger(edge?.graceMs)||edge.graceMs<0||edge.graceMs>7200000||
         edge.sample!==undefined&&!vocabulary([edge.sample]))return false
    }else if(edge?.graceMs!==undefined||edge?.sample!==undefined)return false
    if(!edge||sources.length!==(Array.isArray(edge.from)?2:1)||new Set(sources).size!==sources.length||
       !sources.every(id=>g.nodes.some(p=>p.id===id&&p.parent===n.parent&&p.visibleAfter===n.visibleAfter)
         &&n.needs.includes(id))||!vocabulary(edge.on)||!edge.on.length||!outcome(edge)||
       !Number.isSafeInteger(edge.since)||edge.since<0)return false
    return edge.since===[...shared.keys()].filter(i=>i<n.visibleAfter).length
  }
  const validGate=d=>{
    const n=g.nodes.find(v=>v.id===d.owner),rule=n?.upon
    const e=g.events[d.visibleAfter-1]
    if(d.gate===undefined)return e[3]!=='gate'||!['selected','deferred'].includes(e[2])
    if(!d.gate||n?.execution!=='tool'||!rule||d.wake||e[3]!=='gate'||e[2]!==d.scheduling||
      !['selected','deferred'].includes(d.scheduling)||e[1]!==n.id||e[0]!==d.at)return false
    const {roles,sources,state,graceMs,sample}=d.gate
    const past=g.events.slice(0,d.visibleAfter)
    const active=providersOf(rule).filter(id=>!past.some(r=>r[1]===id&&r[2]==='retired'))
    if(!active.length||JSON.stringify(roles)!==JSON.stringify(active)||
       !['matched','expired','settled','waiting'].includes(state)||past.some(r=>r[1]===n.id&&r[2]==='launched'))return false
    const facts=[...shared.values()].filter(f=>f.visibleAfter>n.visibleAfter&&f.visibleAfter<d.visibleAfter&&roles.includes(f.owner))
    const matched=new Map()
    for(const f of facts)if(rule.on.includes(f.fact)&&(rule.exit===undefined||rule.exit===f.exit)&&!matched.has(f.owner))
      matched.set(f.owner,f)
    const hits=[...matched.values()],first=hits[0]
    const prior=first&&facts.find(f=>f.owner===first.owner&&f.fact===rule.sample&&f.visibleAfter<first.visibleAfter)
    const cap=prior?Math.min(rule.graceMs,Math.round((first.at-prior.at)*1000)):rule.graceMs
    return JSON.stringify(sources)===JSON.stringify(hits.map(f=>f.visibleAfter))&&sample===prior?.visibleAfter&&
      Number.isSafeInteger(graceMs)&&graceMs>=0&&graceMs<=rule.graceMs&&Math.abs(graceMs-cap)<=(prior?1:0)&&
      (state==='matched')===(roles.length===hits.length)&&(state!=='waiting'||d.scheduling==='deferred')&&
      (state!=='settled'||roles.every(id=>past.some(r=>r[1]===id&&r[2]==='yielded')))&&
      (state!=='expired'||Boolean(first&&(d.at-first.at)*1000+1.01>=graceMs))
  }
  const validWake=d=>{
    const {roles,on,state,origin,limitMs,target,initial,exit,carried}=d.wake
    const bounded=limitMs!==undefined||target!==undefined
    const event=g.events[d.visibleAfter-1]
    const node=id=>g.nodes.find(n=>n.id===id)
    if(!Array.isArray(roles)||!roles.length||new Set(roles).size!==roles.length||!vocabulary(on)||!outcome(d.wake)||
       bounded&&(!Number.isSafeInteger(limitMs)||limitMs<1||limitMs>7200000||!roles.includes(target))||
       !['deferred','selected','deadline'].includes(d.scheduling)||event[2]!==d.scheduling||
       event[1]!==d.owner)return false
    if(initial!==undefined){
      const owner=node(d.owner),edge=owner?.upon
      const past=g.events.slice(0,d.visibleAfter)
      const active=providersOf(edge).filter(id=>!past.some(e=>e[1]===id&&e[2]==='retired'))
      if(initial!==true||bounded||carried!==undefined||!edge||JSON.stringify(roles)!==JSON.stringify(active)||
         JSON.stringify(on)!==JSON.stringify(edge.on)||exit!==edge.exit||owner.visibleAfter>=d.visibleAfter||
         origin<=owner.visibleAfter||past.some(e=>e[1]===d.owner&&e[2]==='delegated'))return false
      if(state==='settled'&&!roles.every(id=>past.some(e=>e[1]===id&&e[2]==='yielded')))return false
      const latest=[...shared.values()].findLast(f=>f.visibleAfter>owner.visibleAfter&&
        f.visibleAfter<d.visibleAfter&&on.includes(f.fact)&&(exit===undefined||f.exit===exit)&&
        (roles.includes(f.owner)||roles.includes(node(f.owner)?.parent)))
      if(latest?.visibleAfter!==origin)return false
      if(d.scheduling==='selected'&&state==='evidence'){
        const request=g.details.find(r=>r.visibleAfter>d.visibleAfter&&r.owner===d.owner&&r.context)
        if(request&&request.context.sources?.[0]!==origin)return false
      }
    }else{
      if(!roles.every(r=>node(r)?.parent===d.owner&&node(r).visibleAfter<d.visibleAfter))return false
      const plan=previousPlan(g.details,d)
      if(JSON.stringify(carried)!==JSON.stringify(plan?.resumed?.carried))return false
      if(carried!==undefined){
        const fresh=g.nodes.filter(n=>n.parent===d.owner&&n.visibleAfter===plan.visibleAfter).map(n=>n.id)
        if(!Array.isArray(carried)||!on.length||JSON.stringify(roles)!==JSON.stringify(fresh.concat(carried)))return false
      }
      if(exit!==undefined||carried){
        const since=carried?plan.resumed.origin:node(roles[0]).visibleAfter
        const latest=[...shared.values()].findLast(f=>f.visibleAfter>since&&f.visibleAfter<d.visibleAfter&&
          on.includes(f.fact)&&(exit===undefined||f.exit===exit)&&(roles.includes(f.owner)||roles.includes(node(f.owner)?.parent)))
        if(latest?.visibleAfter!==origin)return false
      }
    }
    if(d.scheduling==='deadline'&&(state!=='expired'||target!==event[3]))return false
    if(state!=='evidence')return origin===undefined&&(state==='settled'||state==='expired'&&bounded||
      state==='waiting'&&d.scheduling==='deferred')
    const fact=shared.get(origin)
    return !!fact&&origin<d.visibleAfter&&on.includes(fact.fact)&&(exit===undefined||fact.exit===exit)&&
      (roles.includes(fact.owner)||roles.includes(node(fact.owner)?.parent))
  }
  const at=x=>Number.isSafeInteger(x)&&x>0&&x<=g.events.length
  const toolJob=n=>{
    const log=g.events.filter(e=>e[1]===n.id)
    if(n.execution===undefined)return !log.some(e=>e[2]==='launched'&&e[3]==='tool')
    const launch=log.filter(e=>e[2]==='launched')
    const plan=g.events[n.visibleAfter-1]
    return n.execution==='tool'&&plan?.[1]===n.parent&&plan[2]==='planned'&&
      (!n.upon||!launch.length||g.details.some(d=>d.gate&&d.scheduling==='selected'&&d.owner===n.id&&
        d.visibleAfter<=g.events.indexOf(launch[0])))&&
      /^(patch|draft|evidence(-[a-z-]+)?)$/.test(n.port)&&
      !log.some(e=>['requested','answered','delegated'].includes(e[2]))&&launch.length<=1&&
      (!launch.length||launch[0][3]==='tool'&&g.events.indexOf(launch[0])>=n.visibleAfter)
  }
  const lineage=xs=>xs==null||Array.isArray(xs)&&xs.every(a=>typeof a.source==='string'&&['define','load','rewrite'].includes(a.op))
  if(!Array.isArray(g.events)||!Array.isArray(g.flows)||!Array.isArray(g.nodes)||
     g.nodes[0]?.id!=='architect'||g.nodes.some(n=>!n))return false
  if(!validConditional()||!validRecall()||!validOrderHistory()||!validRelease()||!validReading()||!validDelivery()||!validHandoffs())return false
  const reserved=g.events.findIndex(e=>e[2]==='sandbox-reserved')
  const claimed=g.events.findIndex(e=>e[2]==='sandbox-claimed')
  const ready=g.events.findIndex(e=>e[2]==='runtime-ready')
  const openings=(g.details||[]).filter(d=>d?.openingMs!==undefined)
  if(openings.length){
    const [d]=openings,parts=d.openingMs,at=d.visibleAfter-1,event=g.events[at]
    const acquired=ready<0?0:g.details.find(r=>r.runtimeMs!=null)?.runtimeMs
    const keys=Object.keys(openingLabels)
    if(openings.length!==1||!event||event[0]!==d.at||event[1]!=='architect'||d.owner!==event[1]||
       event[2]!=='decision'||event[3]!=='seek'||at<=ready||!parts||typeof parts.reused!=='boolean'||
       (ready>=0&&parts.reused&&g.events[ready][3]==='fresh')||
       Object.keys(parts).length!==keys.length+1||!keys.every(k=>Number.isFinite(parts[k])&&parts[k]>=0)||
       !Number.isFinite(d.ms)||!Number.isFinite(acquired)||
       Math.abs(keys.reduce((n,k)=>n+parts[k],acquired)-d.ms)>.04)return false
  }
  if(ready>=0&&(
    g.events[ready][1]!=='architect'||!['fresh','reused'].includes(g.events[ready][3])||
    g.events.findLastIndex(e=>e[2]==='runtime-ready')!==ready||
    !Array.isArray(g.details)||g.details.filter(d=>d?.runtimeMs!=null).length!==1))return false
  if(claimed>=0&&(reserved<0||claimed<=reserved||
      !g.events.slice(reserved+1,claimed).some(e=>e[1]===g.events[claimed][1]&&e[2]==='planning')))return false
  return g.nodes.length<=80&&g.nodes.every(n=>{
    if((n.visibleAfter!=null&&!at(n.visibleAfter))||!validId(n.id)||ids.has(n.id)||!(typeof n.port==='string'&&/^[a-z][a-z-]*$/.test(n.port))||!Number.isFinite(n.at)||
      !Array.isArray(n.needs)||!n.needs.every(x=>ids.has(x))||n.upon!==undefined&&!validUpon(n)||!toolJob(n))return false
    ids.add(n.id)
    return true
  })&&ids.has('architect')&&g.events.every(([t,id,a,v])=>Number.isFinite(t)&&(ids.has(id)||id==='grade')&&validId(a)&&
    (a!=='deadline'||ids.has(v)&&g.nodes.some(n=>n.id===v&&n.parent===id))&&
    (a!=='planning'||v==null||['try','command','use','probe','guard'].includes(v))&&
    (a!=='check-pair'||typeof v==='string'&&/^(probe|guard) \+ (command|use|try|split)$/.test(v))&&
    (!['working','worked'].includes(a)||['command','use','probe','guard'].includes(v)))&&
    g.flows.every(f=>ids.has(f.owner)&&Number.isFinite(f.at)&&typeof f.controller==='string'&&
      (f.visibleAfter==null||at(f.visibleAfter))&&(f.authored==null||typeof f.authored==='string')&&
      (f.scheduler==null||typeof f.scheduler==='string')&&lineage(f.prior)&&lineage(f.lineage))&&
    (g.details==null||Array.isArray(g.details)&&g.details.every(d=>
      at(d.visibleAfter)&&Number.isFinite(d.at)&&(ids.has(d.owner)||d.owner==='grade')&&
      (d.runtimeMs==null||Number.isFinite(d.runtimeMs)&&d.runtimeMs>=0&&d.runtimeMs<=d.at*1000+1&&
        d.owner==='architect'&&d.visibleAfter===ready+1&&g.events[ready][0]===d.at)&&
      (d.goals==null||Array.isArray(d.goals)&&Number.isSafeInteger(d.slots)&&
        d.goals.every(g=>validId(g.id)&&validId(g.actor)&&typeof g.checkpoint==='string'))&&
      (d.fact==null||Object.hasOwn(factName,d.fact)&&g.events[d.visibleAfter-1][2]==='shared'&&g.events[d.visibleAfter-1][1]===d.owner)&&
      (d.exit===undefined||d.fact==='trial'&&statusCode(d.exit))&&
      validGate(d)&&(d.wake==null?d.scheduling!=='deadline':validWake(d))&&
      (d.delay==null||validDelay(d))&&
      (d.repair==null?g.events[d.visibleAfter-1][3]!=='rival'||d.scheduling!=='deferred':validRepair(d))&&
      (d.comparison==null||comparison(d.comparison))&&
      (d.reserved==null||d.reserved===true&&d.sandboxUse===1&&claimed>=0&&claimed+1<d.visibleAfter&&
        g.events[claimed][1]===d.owner)&&
      (d.sandboxUse==null||Number.isSafeInteger(d.sandboxUse)&&d.sandboxUse>=1&&d.sandboxUse<=8&&
        ['planned','rejected'].includes(g.events[d.visibleAfter-1][2])&&d.owner===g.events[d.visibleAfter-1][1])&&
      (d.slot==null||Number.isSafeInteger(d.slot)&&d.slot>0)&&
      (d.verification==null||Array.isArray(d.verification)&&d.verification.every(v=>patch(v.candidate)&&sequence(v.slots)))&&
      (d.context==null||Number.isSafeInteger(d.context.checks)&&d.context.checks>=0&&
        (d.context.guide===undefined||validGuide(d.context.guide))&&
        Array.isArray(d.context.open)&&d.context.open.every(validId)&&
        Array.isArray(d.context.sources)&&d.context.sources.every(i=>i<d.visibleAfter&&shared.has(i))&&
        g.events[d.visibleAfter-1][2]==='requested')&&
      (d.tokens==null||Number.isSafeInteger(d.tokens))&&(d.ms==null||Number.isFinite(d.ms)&&d.ms>=0)))
}
const labels={
  'source-read':'Initial source lookup',
  conditional:'Conditional patch check',
  'check-superseded':'Check superseded',
  'runtime-ready':'Interpreter ready',
  deadline:'Withdrawal requested for',
  'sandbox-reserved':'Sandbox started early','sandbox-claimed':'Reserved sandbox used',
  'sandbox-unavailable':'Sandbox reservation unavailable',
  'check-pair':'Paired actions',
  'check-interrupt':'Check cancellation requested','check-released':'Check worker released',
  working:'Action started',worked:'Action returned','plan-cancelled':'Planner cancelled',
  'unsupported-tools':'Unsupported tool response',truncated:'Response hit token limit',started:'Agent started',requested:'Model requested',answered:'Model responded',command:'Command started',
  result:'Command exit',submitted:'Work submitted',rejected:'Plan rejected',delegated:'Job delegated',
  planning:'Strategy experiment started',planned:'Graph compiled',verified:'Check accepted',backjump:'DDB retry',joined:'Joined premises',
  grading:'Patch frozen',graded:'Official grade',stopped:'Stopped',opened:'Goal opened',flow:'Lain',
  'check-passed':'Check passed','check-failed':'Check failed',compacted:'Context compacted',
  'check-inconclusive':'Check inconclusive',candidate:'Patch discovered',pruned:'Refuted alternative',
  shared:'Evidence shared',launched:'Trial launched',observed:'Trial returned',retired:'Work cancelled',yielded:'Agent yielded',
  promoted:'New check order adopted',kept:'Existing check order retained',
  winner:'Selected for grading',strategy:'Strategy measurements',retained:'Retained source actions',decision:'Lain decision',selected:'Scheduled',deferred:'Awaiting check'
}
function graphState(v,events){
  const graph=v.graph
  const nodes=[graph.nodes[0]]
  for(const node of graph.nodes.slice(1)){
    if(node.visibleAfter!=null?events.length>=node.visibleAfter:
       events.some(e=>e[1]===node.parent&&e[2]==='planned'&&e[0]>=node.at))nodes.push(node)
  }
  const fix=nodes.find(n=>n.port==='patch')
  const selected=events.find(e=>e[2]==='winner')?.[1]
  if(!v.control&&(fix||events.some(e=>e[1]==='grade')))nodes.push({id:'grade',port:'official',
    needs:[nodes.find(n=>n.id===selected)?.id||fix?.id||'architect']})
  return nodes.map(n=>{
    const log=events.filter(e=>e[1]===n.id)
    const count=k=>log.filter(e=>e[2]===k).length
    const last=log.filter(e=>!e[2].startsWith('sandbox-')&&!['flow','decision','deadline','strategy','retained','plan-cancelled'].includes(e[2])).at(-1)
    const latest=last?.[2]
    const planOnly=n.id==='architect'&&graph.nodes[0].port!=='search'&&count('planned')
    let status=log.length?'running':'pending'
    if(['joined','verified','graded'].includes(latest)||planOnly)status='done'
    if(latest==='stopped')status='stopped'
    if(latest==='deferred')status='waiting'
    if(n.execution==='tool'&&latest==='selected')status='selected'
    if(latest==='backjump')status='repair'
    if(latest==='planned'&&n.id!=='architect')status='waiting'
    if(latest==='joined'&&n.id!=='architect')status='running'
    if(['observed','yielded','winner'].includes(latest))status='done'
    // A one-shot tool has returned. Later verification messages about
    // its frozen edit do not start a new process on this leaf.
    if(n.execution==='tool'&&count('yielded')&&
       ['check-passed','check-failed','check-inconclusive','shared','backjump'].includes(latest))
      status=count('check-failed')?'refuted':'done'
    if(latest==='retired'){
      const started=count('requested')+count('launched')+count('working')
      status=count('verified')?'contributed':started?'cancelled':'skipped'
    }
    if(latest==='pruned')status='pruned'
    if(latest==='check-superseded')status='cancelled'
    if(latest==='conditional'){
      status=last[3]==='held'?'held':last[3]==='discard'?'waiting':'checking'
      if(selected&&n.id!==selected)status='cancelled'
    }
    if(graph.nodes[0].port==='search'&&latest==='planned'&&n.id!=='architect')status='running'
    if(graphPos===null&&v.status==='stopped'){
      if(planOnly)status='done'
      else if(status==='pending')status='skipped'
      else if(['running','repair','waiting','held','checking','selected'].includes(status))status='stopped'
    }
    const work=n.execution==='tool'?count('launched'):v.control?count('working')+count('launched'):count('result')
    const sources=providersOf(n.upon)
    const start=n.upon&&(graph.details||[]).find(d=>d.owner===n.id&&d.scheduling==='selected'&&
      d.wake?.initial&&d.visibleAfter<=events.length)
    const gate=n.upon&&(graph.details||[]).findLast(d=>d.owner===n.id&&d.gate&&d.visibleAfter<=events.length)
    const origin=gate?events[gate.gate.sources[0]-1]?.[1]:start&&events[start.wake.origin-1]?.[1]
    const supplied=origin&&sources.find(id=>origin===id||origin.startsWith(id+'/'))
    const signals=gate?.gate.sources.map(i=>events[i-1][1])
    const available=start?start.wake.roles:sources.filter(id=>!events.some(e=>e[1]===id&&e[2]==='retired'))
    // The parent link of an independent child is implicit. If its policy
    // cites earlier siblings, show that evidence without adding hard needs.
    const choice=n.needs.length===1&&n.needs[0]===n.parent&&(graph.details||[]).find(d=>
      d.visibleAfter===n.visibleAfter&&d.owner===n.parent&&d.hypotheses)
    const compared=choice?choice.hypotheses.filter(row=>row.results.includes(-1)).map(row=>row.origin):[]
    const sourcesUsed=(choice?.learnedFrom?citations(choice):compared).map(i=>events[i-1][1])
    const informedBy=nodes.filter(p=>p.parent===n.parent&&p.visibleAfter<n.visibleAfter&&
      sourcesUsed.includes(p.id)).map(p=>p.id)
    return {...n,status,log,supplied,signals,available,informedBy,gate:gate?.gate,calls:count('requested'),tools:count('result'),repairs:count('backjump'),
      activity:work+(v.control?' action':' tool')+(work===1?'':'s')}
  })
}
function watchLabel(w){
  return w.exit===undefined?w.on.join(' or '):'trial exit '+w.exit
}
function goalRequirements(n){
  if(n.informedBy?.length)return 'Policy used evidence from '+n.informedBy.map(goalName).join(' and ')
  const providers=providersOf(n.upon)
  if(n.upon?.graceMs!==undefined){
    const hard=n.needs.filter(k=>!providers.includes(k)).map(goalName)
    const group=n.available.map(goalName).join(' and ')||'withdrawn providers'
    const grace=n.gate?.graceMs??n.upon.graceMs
    return [...hard,watchLabel(n.upon)+' from '+group+' · '+grace+' ms from first match or settlement'].join(' · ')
  }
  if(providers.length<2)return n.needs.map(k=>goalName(k)+(providers.includes(k)?
    ' ('+watchLabel(n.upon)+' or completion)':'')).join(', ')||'the issue statement'
  const hard=n.needs.filter(k=>!providers.includes(k)).map(goalName)
  const condition=n.supplied?'Evidence from '+goalName(n.supplied):
    n.available.length?watchLabel(n.upon)+' from '+n.available.map(goalName).join(' or ')+' or all remaining reports':
    'All providers withdrawn'
  return [...hard,condition].join(' · ')
}
function drawGraph(nodes,selected){
  const linksFor=n=>n.informedBy?.length?n.informedBy:n.needs
  const levels=[],points=new Map()
  for(const n of nodes){
    const incoming=linksFor(n)
    const rank=incoming.length?1+Math.max(...incoming.map(k=>points.get(k).rank)):0
    ;(levels[rank]??=[]).push(n)
    points.set(n.id,{rank})
  }
  const columns=Math.max(1,...levels.map(a=>a.length))
  const width=columns*198
  const height=levels.length*117-27
  levels.forEach((list,k)=>list.forEach((n,j)=>{
    Object.assign(points.get(n.id),{x:(j+.5)*width/list.length,y:k*117})
  }))
  const links=nodes.map(n=>linksFor(n).map(from=>{
    const a=points.get(from),b=points.get(n.id)
    const mid=(a.y+88+b.y)/2
    const hot=selected===from||selected===n.id
    const child=n.parent===from&&from!=='architect'
    const upon=providersOf(n.upon).includes(from)
    const cited=n.informedBy?.includes(from)
    const supplied=cited||(n.signals?n.signals.includes(from):n.supplied===from)
    const muted=upon&&(!n.available.includes(from)||n.supplied&&!supplied&&n.gate?.state!=='waiting')
    const title=supplied?'Evidence supplied by '+goalName(from):muted?'Unused alternative '+goalName(from):
      upon&&n.upon.graceMs!==undefined?goalRequirements(n):
      upon?'Start on '+n.upon.on.join(' or ')+' or completion':''
    const color=supplied?'#14765c':muted?'#b8bfcc':upon?'#7055ae':hot?'#258a7b':'#9badc1'
    return `<path d="M${a.x} ${a.y+86} C${a.x} ${mid},${b.x} ${mid},${b.x} ${b.y-4}" stroke="${color}" fill="none" stroke-dasharray="${child||muted||cited?'5 4':'none'}" stroke-width="${supplied?3.5:hot||upon?2.3:1.5}" marker-end="url(#arrow)">${upon||cited?'<title>'+escapeHTML(title)+'</title>':''}</path>`
  }).join('')).join('')
  const cards=nodes.map(n=>{
    const {x,y}=points.get(n.id)
    return `<button data-goal="${escapeHTML(n.id)}" class="node ${n.status}" aria-pressed="${n.id===selected}" style="top:${y}px;left:${100*x/width}%">
      <small>${n.execution==='tool'?'Tool':escapeHTML(n.port)} · ${n.status}</small><b>${n.port==='search'?'Goal search':escapeHTML(goalName(n.id))}</b>
      <small>${n.id==='grade'?'Held-out tests':n.calls+(n.calls===1?' call · ':' calls · ')+n.activity+' · '+n.repairs+(n.repairs===1?' retry':' retries')}</small></button>`
  }).join('')
  return `<div class="canvas" style="--columns:${columns};width:${width}px;height:${height}px">
   <svg width="100%" height="${height}" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true"><defs><marker id="arrow" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path d="M0 0L5 2.5L0 5Z" fill="#8095af"/></marker></defs>${links}</svg>${cards}</div>`
}
const factName={
  proposal:'New edit',trial:'Trial result',refutation:'Refutation',finding:'Finding',
  passed:'Check passed',accepted:'Accepted check',rejected:'Rejected check',inconclusive:'Inconclusive check'
}
// A patch and a check together identify an experiment. Count each
// check's attempts separately, using only the visible history.
function checkAttempts(visible){
  const counts=new Map(),attempts=new Map()
  for(const d of visible){
    if(!d.experiment)continue
    if(d.evidence==='check'&&d.slot){
      const number=(counts.get(d.slot)||0)+1
      counts.set(d.slot,number)
      attempts.set(d.experiment,{check:d,label:'Check '+d.slot+' · Attempt '+number})
    }
    if(d.evidence==='receipt'&&d.value===false&&d.restored){
      const attempt=attempts.get(d.experiment)
      if(attempt?.check.value===false)attempt.receipt=d
    }
  }
  return attempts
}
function factLabel(d,attempts){
  const attempt=attempts.get(d.experiment)
  const test=attempt&&attempt.check.visibleAfter<d.visibleAfter?attempt.label:d.experiment
  return [factName[d.fact],d.exit!==undefined&&'exit '+d.exit,d.handoff&&'paired with '+d.handoff,d.candidate,test].filter(Boolean).join(' · ')
}
function readingLabel(r){
  if(r.unavailable)return 'Source unavailable · continued without excerpts'
  return r.files+' files · '+r.matches+' matching locations'+(r.limited?' · scan limited':'')
}
function contextPanel(details,visible){
  const attempts=checkAttempts(visible)
  const facts=new Map(visible.filter(d=>d.fact).map(d=>[d.visibleAfter,d]))
  const commands=new Map(visible.filter(d=>d.evidence==='private').map(d=>[d.visibleAfter,d]))
  const requests=details.filter(d=>d.context).reverse()
  if(!requests.length)return '<p>No agent context recorded at this point.</p>'
  const items=requests.map(d=>{
    const {open,checks,sources,recall=[],reading,excerpts=[],guide}=d.context
    const sections=guide?Object.entries(guide):[]
    const instructions=guide?`<details class="guide"><summary>Lain instructions · ${sections.length} sections · ${sections.reduce((n,[,size])=>n+size,0)} characters</summary>
      <div>${sections.map(([name,size])=>`<span>${escapeHTML(name)} <b>${size}</b></span>`).join('')}</div>
      <small>Characters per section, including separators. Excludes the shared system message.</small></details>`:''
    const selected=reading?`<button data-reading data-origin="${reading}" data-request="${d.visibleAfter}">
      <b>Clean source · ${excerpts.length} excerpt${excerpts.length===1?'':'s'}</b>
      <span>In prompt order · ${excerpts.map(i=>'#'+i).join(' → ')} ↗</span></button>`:''
    const privateLinks=recall.map(i=>`<button data-origin="${i}" data-request="${d.visibleAfter}"><b>Private command · exit 1</b>
      <span>Available for a clean check · ${time(commands.get(i).at)} ↗</span></button>`).join('')
    const origins=sources.map(i=>{
      const fact=facts.get(i)
      if(!fact)return ''
      return `<button data-origin="${i}" data-request="${d.visibleAfter}"><b>${escapeHTML(factLabel(fact,attempts))}</b>
        <span>${escapeHTML(fact.owner)} · ${time(fact.at)} ↗</span></button>`
    }).join('')
    return `<li><div><b>${escapeHTML(d.owner)}</b> · ${time(d.at)}</div>
       <div class="goals">Open · ${escapeHTML(open.join(', ')||'none')} · ${checks} accepted check${checks===1?'':'s'}</div>
       ${instructions}${selected}${privateLinks}${origins||'<span>No shared evidence yet</span>'}</li>`
  }).join('')
  return `<p>Evidence in each request, in priority order. Select an item to see where it came from.</p>
     <ol class="eventlog contexts">${items}</ol>`
}
const orderOutcome={improved:'Proposal adopted',incumbent:'Current order kept',insufficient:'No complete cases',stale:'Check set changed',cost:'Savings did not cover planning'}
const previewLabel={start:'Waiting for the original code',held:'Result held for the original code',
  admit:'Regression confirmed · check admitted',discard:'Discarded · regression unconfirmed'}
function orderPanel(visible,control){
  const comparisons=visible.filter(d=>d.comparison)
  const work=new Map()
  const winner=visible.find(d=>d.evidence==='join')?.candidate
  const admitted=new Map(visible.filter(d=>d.preview==='admit').map(d=>[d.origin,d.slot]))
  for(const d of visible){
    const groups=d.preview==='start'&&admitted.has(d.origin)?
      [{candidate:d.candidate,slots:[admitted.get(d.origin)]}]:d.verification||[]
    for(const group of groups){
      if(!work.has(group.candidate))work.set(group.candidate,{sent:[],verdict:new Map(),release:new Map()})
      const current=work.get(group.candidate)
      if(group.origin&&!current.basis)current.basis={...group,decision:d.visibleAfter}
      current.sent.push(...group.slots)
    }
    if(d.evidence==='check'&&d.slot)work.get(d.candidate)?.verdict.set(d.slot,d.value)
    if(d.release)work.get(d.candidate)?.release.set(d.slot,d.release)
    if(d.evidence==='superseded')work.get(d.candidate)?.release.set(d.slot,'superseded')
  }
  const order=xs=>xs.map(i=>escapeHTML(i)).join(' → ')
  const cost=n=>n+' check'+(n===1?'':'s')
  const seconds=ms=>ms<1000?Number(ms.toFixed(1))+' ms':(ms/1000).toFixed(2)+'s'
  function estimate(c){
    if(!c.timing)return ''
    const t=c.timing,n=c.cases.length
    const forecast=n?`Estimated time per verdict · ${t.slots} worker${t.slots===1?'':'s'} · <b>${seconds(t.before/n)} → ${seconds(t.after/n)}</b>`:''
    return `<div class="estimate">${forecast}<span>Planning took ${seconds(t.planning)}</span></div>`
  }
  const tests=[...work].map(([key,{sent,verdict,basis,release}])=>{
    const checks=sent.map(n=>{
      const state=release.get(n)||(!verdict.has(n)?(winner?'unreported':'pending'):verdict.get(n)==null?'unknown':verdict.get(n)?'passed':'failed')
      return `<span class="${state}" title="Check ${n} · ${state}" aria-label="Check ${n} ${state}">${n}</span>`
    }).join('')
    const status=key===winner?'Verified':sent.some(n=>verdict.get(n)===false)?'Failed':
      sent.some(n=>release.get(n)==='superseded')?'Superseded':
      sent.every(n=>verdict.get(n)===true)?'Passed so far':'Checking'
    const link=basis?`<button class="prior-check" data-origin="${basis.origin}" data-request="${basis.decision}" data-order>Previous failure · check ${basis.priorSlot} ↗</button>`:''
    return `<div class="orderrow"><b>${escapeHTML(key)}</b><div>${checks}</div><small>${sent.length} sent · ${status}</small></div>${link}`
  }).join('')
  const choices=comparisons.map(d=>{
    const c=d.comparison
    const input=c.priorSlot===undefined?'':`<p>Adaptive order · ${c.priorSlot?'after failure of check '+c.priorSlot:'no earlier failure'}. Orders shown for the next candidate. Each replay uses its own earlier evidence.</p>`
    return `<article><div><b>${orderOutcome[c.reason]}</b> · ${time(d.at)}${d.ms==null?'':' · '+Math.round(d.ms)+' ms to compare'}</div>
      ${estimate(c)}${input}
      <p>${escapeHTML(c.cases.join(', ')||'No comparable patches')} · Checks to a verdict in serial replay</p>
      <div class="orderrow"><span>Current</span><strong>${order(c.incumbent)}</strong><b>${cost(c.before)}</b></div>
      <div class="orderrow"><span>Proposal</span><strong>${order(c.challenger)}</strong><b>${cost(c.after)}</b></div>
    </article>`
  }).reverse().join('')
  const label=control&&comparisons.some(d=>d.comparison.timing)?' · Scripted check durations':''
  const unfinished=winner&&[...work.values()].some(w=>w.sent.some(n=>!w.verdict.has(n)&&!w.release.has(n)))
  const stopping=visible.some(d=>d.release)
  return `<div class="orders"><b>Checks dispatched</b><p>In launch order · green passed, red failed${label}</p>
    ${unfinished?'<p>Striped checks had no recorded verdict at the join.</p>':''}
    ${visible.some(d=>d.evidence==='superseded')?'<p>Superseded checks supplied no verdict. Another patch was already verified.</p>':''}
    ${stopping?'<p>Amber checks are stopping. Crossed out checks released their slots without a verdict.</p>':''}
    ${tests}${choices}</div>`
}
function wakeWork(events,visible,resume,at){
  const slots=visible.find(d=>d.goals)?.slots
  if(!slots||!events)return ''
  const active=new Set()
  for(const [,actor,kind] of events.slice(0,resume.wake)){
    if(kind==='requested')active.add(actor)
    if(['answered','unsupported-tools','truncated','retired','stopped'].includes(kind))active.delete(actor)
  }
  const trigger=visible.find(d=>d.visibleAfter===resume.wake&&d.scheduling==='selected')?.wake?.origin
  const lag=trigger?' · '+(at-events[trigger-1][0]).toFixed(2)+' s since evidence':''
  return lag+' · '+active.size+' of '+slots+' model slot'+(slots===1?'':'s')+' in use'+
    (active.size?' ('+[...active].map(goalName).join(', ')+')':'')
}
function hypothesisPanel(rows,facts,back){
  if(!rows)return ''
  const initial=rows[0].results.length
  let live=Array.from({length:initial},(_,i)=>i+1)
  const observations=rows.map(({origin,results})=>{
    const sample=facts.get(origin)
    const input=goalName(sample.owner)+' · '+sample.fact+(sample.exit===undefined?'':' exit '+sample.exit)
    const matches=results.map((code,i)=>{
      const state=code===1?'fits':code===-1?'conflicts':'unknown'
      return '<span class="'+state+'">H'+live[i]+' '+state+'</span>'
    }).join('')
    live=live.filter((_,i)=>results[i]!==-1)
    return '<span class="prediction">'+back(origin,escapeHTML(input))+matches+'</span>'
  }).join('')
  return '<span class="hypotheses"><b>Hypotheses · '+initial+' → '+live.length+
    '</b>'+observations+'<small>Agent predictions. Verification is separate.</small></span>'
}
function evidencePanel(details,visible,events){
  const attempts=checkAttempts(visible)
  const facts=new Map(visible.filter(d=>d.fact).map(d=>[d.visibleAfter,d]))
  const arrivalLabel=inputs=>{
    if(!inputs.length)return 'Strategy inputs · no matched pair'
    const [a,b]=inputs
    if(sharedInput(inputs))return 'Shared observation · '+factLabel(facts.get(a.origin),attempts)
    if(a.ms===b.ms)return 'Strategy inputs · same arrival time'
    const earlier=a.ms<b.ms?a:b
    return 'Strategy inputs · '+goalName(facts.get(earlier.origin).owner)+' arrived '+Math.abs(a.ms-b.ms)+' ms earlier'
  }
  const accepted=[...facts.values()].filter(f=>f.fact==='accepted')
  const total=k=>details.reduce((s,d)=>s+(d[k]||0),0)
  const summary=[]
  if(total('tokens')>0)summary.push(total('tokens').toLocaleString('en-US')+' tokens')
  if(details.some(d=>d.ms!=null))summary.push(total('ms').toFixed(1)+' ms in policy calls')
  const rows=details.filter(d=>d.evidence||d.comparison||d.trialInputs||d.retainedOps||d.inheritedFrom||d.fact||d.transition||d.budget||d.scheduling||d.preview||d.release||d.reading||d.armed||d.resumed).reverse().map(d=>{
    const verdict=d.value==null?'inconclusive':d.value?'passed':'failed'
    const attempt=attempts.get(d.experiment)
    const test=attempt?.label||d.experiment||'Check',patch=d.candidate||'candidate'
    const messages={
      private:'Private command exited 1 · no proof earned',
      reuse:'Requested a clean check of the private command',
      candidate:patch+' recorded',check:test+' '+verdict+' on '+patch,
      superseded:patch+' · check '+d.slot+' superseded by '+d.winner+(d.held?' · held result unused':' · outstanding at verification'),
      receipt:d.value?'Accepted '+(d.port||'premise')+' '+(d.checkpoint||''):
        (attempt?.label||d.experiment||d.port||'Hypothesis')+' refuted'+(d.restored?' · Returned to '+d.checkpoint+' for repair':' · DDB retry'),
      pruned:(d.experiment||patch)+' pruned',join:'Joined verified premises'+(d.candidate?' for '+patch:'')
    }
    const b=d.budget
    const signal=d.wake,trigger=facts.get(signal?.origin)
    const registration=signal?.carried&&previousPlan(visible,d)
    const carried=d.resumed?.carried||signal?.carried
    const listening=carried?' · Continued watch on '+carried.map(goalName).join(', '):''
    const arrival=registration&&trigger?
      (trigger.visibleAfter<registration.visibleAfter?' · Arrived during planning':' · Arrived after planning'):''
    const eventName=trigger?.exit!==undefined?'trial exit '+trigger.exit:trigger?.fact
    const fallback=signal?.exit!==undefined?' · no matching exit '+signal.exit:''
    const windowLabel=signal?.limitMs?((signal.limitMs<1000?signal.limitMs+' ms':(signal.limitMs/1000).toFixed(2)+'s')+
      ' limit for '+goalName(signal.target)):''
    const bound=windowLabel?' · '+windowLabel:''
    const delay=d.delay,limit=delay&&(delay.limitMs/1000).toFixed(2)+'s'
    const rival=d.repair
    const gate=d.gate
    const reason={matched:'All providers matched',waiting:'Waiting for evidence',settled:'Providers finished',expired:'Wait elapsed'}
    const route=gate?reason[gate.state]+' · '+(d.scheduling==='selected'?'Tool selected':'Tool deferred')+
      (gate.sources.length?' · '+gate.graceMs+' ms '+(gate.sample?'measured limit':'limit'):''):
      rival?`Repair of ${patch} deferred · ${rival.rival} awaiting ${rival.slots.length>1?'checks':'check'} ${rival.slots.join(', ')} · ${rival.limitMs} ms from refutation`:
      delay?.state==='waiting'?`Waiting for ${goalName(delay.provider)} · up to ${limit} from ${patch}`:
      delay?.state==='expired'?`Probe deadline reached · ${limit} after ${patch} · author can supply the check`:
      d.scheduling==='deadline'?'Helper deadline reached · withdraw '+goalName(signal.target)+' and dependents'+bound:
      signal?.state==='expired'?(d.scheduling==='selected'?'Resumed after helper deadline':'Deadline reached · awaiting a slot')+bound:
      signal?.state==='waiting'?'Waiting for '+signal.roles.map(goalName).join(signal.initial?' or ':', ')+
        (signal.on.length?' · '+watchLabel(signal):' to finish')+bound:
      signal?.initial?(trigger?'Started on '+eventName+' from '+goalName(trigger.owner):
        'Started after '+signal.roles.map(goalName).join(' and ')+' finished'+fallback):
      signal&&d.scheduling==='selected'?(trigger?'Resumed on '+eventName+' from '+goalName(trigger.owner):'Resumed after helpers finished'+fallback)+bound:
      d.scheduling==='deferred'?'Follow-up deferred for '+(d.candidate||'check'):
      d.scheduling==='selected'?'Scheduled · '+d.phase+' · priority '+d.rank:''
    const inputs=d.trialInputs
    const c=d.choice
    const label=c?route+' · '+(c.invoke?'Use saved network':c.room?'Ask agent':'Ask agent · no split available')+
        ' · Last callback '+c.splitMs+' ms + '+c.marginMs+' ms margin · Last reply '+c.replyMs+' ms':
      d.armed&&!d.resumed?'Saved on-wake network in the isolated world'+(inputs?' · '+arrivalLabel(inputs):''):
      d.resume?'Running on-wake · '+d.resume.sources.length+' observations · no model request'+
        wakeWork(events,visible,d.resume,d.at):
      d.resumed?(d.resumed.reused?'Reused the isolated network':'Rebuilt the isolated network')+
        (d.resumed.returned?' · Returned to author without starting jobs':'')+
        (d.armed?' · Saved next network'+(d.marginMs!==undefined?' with '+d.marginMs+' ms margin':''):'')+
        (inputs?' · '+arrivalLabel(inputs)+' · '+d.trialPlanMs+' ms':''):
      inputs?arrivalLabel(inputs)+(d.trialPlanMs?' · Planning took '+d.trialPlanMs+' ms':''):
      d.comparison?`${orderOutcome[d.comparison.reason]} · ${d.comparison.before} vs ${d.comparison.after} checks in replay`:
      b?`Experiment · ${b.refutations} refuted · ${b.inflight} in flight · ${b['actors-left']} actors and ${b['trials-left']} trials left`:
      d.preview?patch+' · '+previewLabel[d.preview]:
      d.reading?'Initial lookup · '+readingLabel(d.reading)+' · context only':
      d.release?patch+' · check '+d.slot+(d.release==='stopping'?' stopping after refutation':' released without a verdict'):
      d.fact?'Shared · '+factLabel(d,attempts):route||d.transition||messages[d.evidence]||'Observation'
    const base=accepted[d.slot-1]
    const back=(index,name)=>`<button data-origin="${index}" data-request="${d.visibleAfter}" data-resume data-check>${name} ↗</button>`
    let link=trigger?`<button data-origin="${signal.origin}" data-request="${d.visibleAfter}" data-resume>View evidence ↗</button>`:''
    if(d.resume)link+=back(d.resume.origin,visible.some(r=>r.visibleAfter===d.resume.origin&&r.resumed)?
      'Previous plan':'Original plan')+back(d.resume.wake,'Wake signal')
    if(d.hypotheses)link+=hypothesisPanel(d.hypotheses,facts,back)
    if(d.resumed)link+=back(d.resumed.origin,'View invocation')
    if(registration)link+=back(registration.visibleAfter,'Watch plan')
    if(gate?.sample)link+=back(gate.sample,'Timing sample')
    for(const id of gate?.sources||[])link+=back(id,'Signal · '+escapeHTML(goalName(facts.get(id).owner)))
    const sources=d.learnedFrom?citations(d):[]
    for(const id of sources){
      const by=sources.length>1?' · '+escapeHTML(goalName(facts.get(id).owner)):''
      link+=back(id,'Cited observation'+by)
    }
    if(d.inheritedFrom)link+=back(d.inheritedFrom,'Source of revision')
    if(d.fact==='refutation'&&attempt?.receipt?.visibleAfter<d.visibleAfter&&attempt.check.candidate===d.candidate)
      link+=back(attempt.receipt.visibleAfter,'Backjump receipt')
    if(d===attempt?.receipt&&attempt.check.visibleAfter<d.visibleAfter)
      link+=back(attempt.check.visibleAfter,'Failed check')
    if(c)link+=back(c.origin,'Previous callback')+
      `<button data-origin="${c.reply}" data-request="${d.visibleAfter}" data-resume data-clock>Reply timing ↗</button>`
    for(const {origin,ms} of sharedInput(inputs)?inputs.slice(0,1):inputs||[]){
      const sample=facts.get(origin)
      link+=`<button data-origin="${origin}" data-request="${d.visibleAfter}" data-resume>${escapeHTML(goalName(sample.owner))} · ${ms} ms ↗</button>`
    }
    if(d.evidence==='reuse')link+=back(d.origin,'View private result')
    if(rival){
      link+=`<button data-origin="${rival.origin}" data-request="${d.visibleAfter}" data-resume>View refutation ↗</button>`
      const launches=visible.filter(v=>v.visibleAfter<d.visibleAfter&&(
        v.verification?.some(g=>g.candidate===rival.rival&&g.slots.some(n=>rival.slots.includes(n)))||
        v.preview==='admit'&&v.candidate===rival.rival&&rival.slots.includes(v.slot)))
      for(const entry of launches){
        const label=launches.length===1?'View competing check':'Check at '+time(entry.at)
        link+=`<button data-origin="${entry.visibleAfter}" data-request="${d.visibleAfter}" data-resume data-launch>${label} ↗</button>`
      }
    }
    if(d.handoff)link+=back(d.origin,'View paired decision')
    if(d.evidence==='superseded')link+=back(d.origin,'View verified join')
    if(d.conclusion)link+=back(d.conclusion,'View decisive check')
    if(d.release)link+=back(d.origin,d.release==='stopping'?'View pruning':'View stop request')
    if(d.preview&&d.origin<d.visibleAfter)link+=back(d.origin,'View check start')
    if(base&&base.visibleAfter<d.visibleAfter)link+=back(base.visibleAfter,'View base evidence')
    const learned=sources.length?sources.map(id=>{
      const basis=facts.get(id)
      return ' · Learned from '+goalName(basis.owner)+' · '+factLabel(basis,attempts)
    }).join(''):d.inheritedFrom?' · Inherited revision':''
    const retained=learned+(d.retainedOps?' · Retained source · '+d.retainedOps.join(' → '):'')
    return `<li${signal?' class="delegation"':''}><time>${time(d.at)}</time><span><b>${escapeHTML(goalName(d.owner))}</b> · ${escapeHTML(label+listening+arrival+retained)}${link}</span></li>`
  }).join('')
  return `<p>${summary.join(' · ')}</p><ol class="eventlog">${rows||'<li>No proof or transition recorded yet.</li>'}</ol>`
}
function sourcePanel(source,control){
  const code=(text,main)=>`<pre class="${main?'eventlog':'auxcode'}">${escapeHTML(text)}</pre>`
  const controller=source?.controller||'Waiting for a validated plan.'
  const author=escapeHTML(source?.owner||'architect')
  if(control&&source?.example){
    const offers=source.questions?.map(q=>
      `<span class="${q.chosen?'fits':''}">${escapeHTML(q.name)} · ${escapeHTML(q.cost)}${q.chosen?' · selected':''}</span>`).join('')
    const comparison=offers?`<div class="hypotheses"><b>Most hypotheses that could remain</b>
      <div class="prediction">${offers}</div><small>Fewer means a more informative check.</small></div>`:''
    return `<p>Scripted plan · ${escapeHTML(source.fixture)}</p>${comparison}${code(source.example,true)}
      <details><summary>Executed controller</summary>${code(controller,false)}</details>`
  }
  if(source?.scheduler)return `<p>Proof program · ${author}</p>${code(controller,true)}
    <details><summary>Scheduling and feedback</summary>${code(source.scheduler,false)}</details>`
  if(source?.authored==null)return `<p>Executed controller · ${author}</p>${code(controller,true)}`
  const fold=(title,text)=>`<details><summary>${title}</summary>${code(text,false)}</details>`
  const history=(title,actions)=>actions?.length?fold(title,actions.map((a,i)=>
    [i+1,a.op,a.name||'',a.source].join(' ')).join('\n\n')):''
  const measured=source.measurements?.length?' · Trials '+escapeHTML(JSON.stringify(source.measurements)):''
  return `<p>Agent-authored · ${author}${measured}</p>${code(source.authored,true)}
    ${history('Inherited strategy',source.prior)}${history('Retained strategy',source.lineage)}
    ${fold('Executed controller',controller)}`
}
// Wall time in one or more isolated planning calls. A supported join cuts
// the interval even if cancellation has not yet reached another worker.
function searchClock(events,now,intervals=[],finished=new Map(),pairs=[]){
  const planners=new Map()
  let previous=0,planning=0,verified=null,frozen=null
  for(const [index,[t,id,op,what]] of events.entries()){
    if(planners.size&&t>previous){planning+=t-previous;intervals.push([previous,t])}
    previous=t
    if(verified===null){
      if(op==='planning'){
        const plan={id,start:t,work:what,status:'In progress'}
        planners.set(id,plan)
        if(what)pairs.push(plan)
      }
      const current=planners.get(id)
      if(current&&what!=='trials'&&['planned','rejected','retired','stopped','plan-cancelled'].includes(op)){
        current.status=op==='planned'?'Evaluated':op==='rejected'?'Rejected':'Cancelled'
        finished.set(index+1,t-current.start)
        planners.delete(id)
      }
      if(op==='joined'&&id==='architect'){
        verified=t
        for(const p of planners.values())p.status='Stopped at verification'
        planners.clear()
      }
    }
    if(op==='grading')frozen=t
  }
  if(planners.size&&now>previous){planning+=now-previous;intervals.push([previous,now])}
  return {planning,verified,cleanup:verified!==null&&frozen!==null?frozen-verified:null}
}
// Closed intervals are observed from dispatch to consumption. Open work is
// clipped at the visible clock or supported join, whichever comes first.
function activityClock(events,details,now){
  const spans={Planning:[],Policy:[],Models:[],Checks:[]}
  const finished=new Map(),plans=[],pairs=[],actions=new Map(),bases=new Map(),checkPairs=[]
  let firstPatch=null,firstCheck=null,firstProbe=null,requests=0,beforeCheck=null
  const {verified}=searchClock(events,now,spans.Planning,finished,pairs)
  const end=Math.max(0,verified??now),models=new Map(),checks=new Map(),calls=new Map()
  const conditional=new Map()
  const startCheck=(key,d)=>{
    checks.set(key,d.at)
    if(firstCheck===null||d.at<firstCheck){
      firstCheck=d.at
      beforeCheck=events.slice(0,d.visibleAfter).filter(e=>e[2]==='requested').length
    }
  }
  const close=(pending,key,lane,t)=>{
    if(pending.has(key))spans[lane].push([pending.get(key),t])
    pending.delete(key)
  }
  for(const [t,id,op,what] of events){
    if(t>end)break
    if(op==='check-pair')checkPairs.push({id,what})
    if(op==='candidate'&&firstPatch===null)firstPatch={at:t,requests}
    if(op==='requested')requests++
    const base=what==='probe'||what==='guard'
    if(op==='working'&&base){
      spans.Base??=[]
      bases.set(id,t)
    }else if(op==='working'||op==='launched'){
      spans.Actions??=[]
      actions.set(id,t)
    }
    if(op==='worked'&&base)close(bases,id,'Base',t)
    else if(['worked','observed','retired','stopped'].includes(op))close(actions,id,'Actions',t)
    if(op==='requested')models.set(id,t)
    if(['answered','unsupported-tools','truncated','retired','stopped'].includes(op))close(models,id,'Models',t)
  }
  for(const d of details){
    if(d.visibleAfter>events.length||d.at>end)continue
    if(firstProbe===null&&d.evidence==='receipt'&&d.port==='reproduce'&&d.value===true)firstProbe=d.at
    if(d.reading)spans.Source=[[d.at-d.reading.elapsedMs/1000,d.at]]
    if(d.sandboxUse&&finished.has(d.visibleAfter)){
      plans.push({use:d.sandboxUse,reserved:d.reserved,seconds:finished.get(d.visibleAfter),owner:d.owner,
        phases:d.plannerMs,precompiled:d.precompiled,prepared:d.preparationMs,resumed:d.resumed,at:d.visibleAfter})
    }
    if(d.ms!=null){
      spans.Policy.push([d.at-d.ms/1000,d.at])
      const event=events[d.visibleAfter-1]
      const name=d.comparison?'compare':event[2]==='decision'?event[3]:'other'
      const c=calls.get(name)||{name,count:0,ms:0}
      c.count++
      c.ms+=d.ms
      calls.set(name,c)
    }
    for(const g of d.verification||[])for(const slot of g.slots)startCheck(g.candidate+'/'+slot,d)
    if(d.preview){
      const id=d.origin
      if(d.preview==='start'){
        startCheck(id,d)
        conditional.set(id,{candidate:d.candidate,owner:d.owner,at:d.at})
      }
      const attempt=conditional.get(id)
      if(!attempt)continue
      attempt.phase=d.preview
      if(d.preview==='held')attempt.held=d.at
      if(d.preview==='admit'||d.preview==='discard')attempt.release=d.at
      if(d.preview==='admit'&&checks.has(id)){
        checks.set(d.candidate+'/'+d.slot,checks.get(id))
        checks.delete(id)
      }else if(d.preview!=='start')close(checks,id,'Checks',d.at)
    }
    if((d.evidence==='check'||d.release==='released')&&d.slot)close(checks,d.candidate+'/'+d.slot,'Checks',d.at)
  }
  for(const id of models.keys())close(models,id,'Models',end)
  for(const id of actions.keys())close(actions,id,'Actions',end)
  for(const id of bases.keys())close(bases,id,'Base',end)
  for(const id of checks.keys())close(checks,id,'Checks',end)
  const merge=xs=>{
    const result=[]
    for(const [start,finish] of xs.sort((a,b)=>a[0]-b[0])){
      const a=Math.max(0,start),b=Math.min(finish,end),prev=result.at(-1)
      if(a>=b)continue
      if(prev&&prev[1]>=a)prev[1]=Math.max(prev[1],b)
      else result.push([a,b])
    }
    return result
  }
  const total=xs=>xs.reduce((s,[a,b])=>s+b-a,0)
  const lanes=Object.entries(spans).map(([name,xs])=>{
    const intervals=merge(xs)
    return {name,intervals,seconds:total(intervals)}
  })
  const activity=lanes.filter(l=>l.name==='Base'||l.name==='Actions')
  const union=ls=>total(merge(ls.flatMap(l=>l.intervals)))
  const baseOverlap=Math.max(0,activity.reduce((s,l)=>s+l.seconds,0)-union(activity))
  const overlap=Math.max(0,union(activity)+lanes[0].seconds-union([lanes[0],...activity]))
  const covered=union(lanes)
  let reservation=null
  const start=events.find(e=>e[2]==='sandbox-reserved')?.[0]
  if(start!=null&&start<=end){
    const plan=events.find(e=>e[2]==='planning')?.[0]
    const until=Math.min(plan??end,end)
    const intervals=merge([[start,until]])
    const models=lanes.find(l=>l.name==='Models').intervals
    const during=total(merge(models.map(([a,b])=>[Math.max(a,start),Math.min(b,until)])))
    const state=events.some(e=>e[2]==='sandbox-claimed')?'Used':
      plan!=null?'Plan requested':verified!=null?'Unused at verification':'Waiting for a plan'
    reservation={state,during}
    lanes.push({name:'Reserved',intervals,seconds:total(intervals)})
  }
  const readyAt=firstProbe!==null&&firstPatch?Math.max(firstProbe,firstPatch.at):null
  const dispatchGap=readyAt!==null&&firstCheck!==null?firstCheck-readyAt:null
  const extraCalls=firstPatch&&beforeCheck!==null?beforeCheck-firstPatch.requests:null
  return {end,verified,lanes,plans,pairs,overlap,covered,reservation,firstPatch,firstProbe,firstCheck,
    dispatchGap,extraCalls,checkPairs,baseOverlap,conditional:[...conditional.values()],
    calls:[...calls.values()].sort((a,b)=>b.ms-a.ms)}
}
// Count feedback only after the receiving turn has been selected. Keep
// the decision to withdraw separate from the time until a slot is assigned.
// Measure actual briefing delivery separately from scheduler selection.
// One finding can reach several peers. Count its first use per peer.
function handoffClock(events,details){
  const published=new Map(),rows=[]
  for(const d of details){
    if(d.visibleAfter>events.length)continue
    if(d.handoff)published.set(d.visibleAfter,{source:d,seen:new Set()})
    for(const index of d.context?.sources||[]){
      const notice=published.get(index)
      if(!notice||notice.source.owner===d.owner||notice.seen.has(d.owner))continue
      notice.seen.add(d.owner)
      const source=notice.source
      rows.push({owner:d.owner,source:source.owner,operation:source.handoff,elapsed:d.at-source.at})
    }
  }
  return rows
}
// Match a tool to the exact plan which created it. A later author turn
// counts only when that same author actually inherited a cited revision.
function revisionClock(events,details,nodes){
  const tools=new Map(nodes.filter(n=>n.execution==='tool').map(n=>[n.id,n]))
  const pending=new Set(),byIndex=new Map(),rows=[]
  let cursor=0
  for(const [index,[at,owner,op]] of events.entries()){
    while(cursor<details.length&&details[cursor].visibleAfter<=index){
      const d=details[cursor++]
      byIndex.set(d.visibleAfter,d)
      for(const check of d.verification||[])
        for(const slot of check.slots)pending.add(check.candidate+'/'+slot)
      if(d.preview==='admit')pending.add(d.candidate+'/'+d.slot)
      if(d.evidence==='check'||d.evidence==='superseded'||d.release==='released')
        pending.delete(d.candidate+'/'+d.slot)
    }
    if(op!=='launched'||!tools.has(owner))continue
    const node=tools.get(owner),plan=byIndex.get(node.visibleAfter)
    const revision=plan?.inheritedFrom?byIndex.get(plan.inheritedFrom):plan
    if(!revision?.learnedFrom||revision.owner!==node.parent||plan.owner!==node.parent)continue
    const start=byIndex.get(revision.resumed.origin)
    const sources=citations(revision).map(id=>byIndex.get(id))
    for(const fact of sources){
      rows.push({owner,source:fact.owner,kind:fact.fact,origin:fact.visibleAfter,launch:index+1,
        elapsed:at-fact.at,callback:revision.at-start.at,pending:pending.size,
        inherited:revision!==plan})
    }
  }
  return rows
}
// Compare the wait for an already declared tool with the time to launch
// a new job on a callback. Only observations already visible are eligible.
function reactionClock(events,details,nodes){
  const rows=[]
  const visible=details.filter(d=>d.visibleAfter<=events.length)
  for(const n of nodes){
    if(n.execution!=='tool'||n.visibleAfter>events.length)continue
    const index=events.findIndex(e=>e[1]===n.id&&e[2]==='launched')
    if(index<0)continue
    const selected=visible.find(d=>d.owner===n.id&&d.scheduling==='selected'&&d.gate)
    const plan=visible.find(d=>d.visibleAfter===n.visibleAfter&&d.resumed)
    const invocation=plan&&visible.find(d=>d.visibleAfter===plan.resumed.origin&&d.resume)
    const signal=invocation&&visible.find(d=>d.visibleAfter===invocation.resume.wake&&d.wake)
    const sources=selected?selected.gate.sources:signal?.wake.origin?[signal.wake.origin]:[]
    if(!sources.length)continue
    const first=events[sources[0]-1],last=events[sources.at(-1)-1],start=events[index][0]
    rows.push({owner:n.id,launch:index+1,source:first[1],elapsed:start-first[0],
      latest:sources.length>1?start-last[0]:null,callback:selected?null:plan.at-invocation.at})
  }
  return rows.sort((a,b)=>a.launch-b.launch)
}
function feedbackClock(events,details,nodes){
  const starts=new Map(nodes.map(n=>[n.id,n.visibleAfter]))
  const cuts=new Map(),rows=[]
  for(const d of details){
    const w=d.wake
    if(!w||d.visibleAfter>events.length)continue
    const registration=w.carried&&previousPlan(details,d)
    if(w.state==='evidence'&&d.scheduling==='selected'){
      const event=events[w.origin-1]
      const fact=details.find(f=>f.visibleAfter===w.origin&&f.fact)
      if(event&&fact&&w.origin<d.visibleAfter&&event[0]<=d.at){
        rows.push({owner:d.owner,kind:fact.fact,source:fact.owner,elapsed:d.at-event[0],
                   ...(registration?{overlap:Math.max(0,registration.at-event[0])}:{}),
                   ...(fact.exit===undefined?{}:{exit:fact.exit})})
      }
    }else if(w.state==='expired'&&['deadline','selected'].includes(d.scheduling)){
      const start=registration?.visibleAfter||starts.get(w.target)
      const accepted=events[start-1]
      if(!accepted||start>=d.visibleAfter||accepted[1]!==d.owner||accepted[2]!=='planned'||accepted[0]>d.at)continue
      const elapsed=d.at-accepted[0]
      const cut=cuts.get(w.target)
      if(d.scheduling==='deadline')cuts.set(w.target,d.at)
      rows.push({owner:d.owner,kind:d.scheduling,source:w.target,elapsed,limit:w.limitMs/1000,
                 afterCut:cut===undefined||cut>d.at?null:d.at-cut})
    }
  }
  return rows
}
// A submitted reference is a request to check, never a successful verdict.
function recallClock(events,details){
  const rows=new Map()
  for(const d of details){
    if(d.visibleAfter>events.length)continue
    for(const i of d.context?.recall||[]){
      rows.set(i,{owner:d.owner,offered:d.at-events[i-1][0]})
    }
    if(d.evidence==='reuse'&&rows.has(d.origin)){
      rows.get(d.origin).submitted=d.at-events[d.origin-1][0]
    }
  }
  return [...rows.values()]
}
// The request event marks handoff to inference. Later decisions must never
// change the startup breakdown, even if they land in the same millisecond.
function firstRequestClock(events,details){
  const index=events.findIndex(e=>e[2]==='requested')
  if(index<0)return null
  const [at,owner]=events[index]
  let opening=0,dispatch=0,seen=false
  for(const d of details){
    if(d.visibleAfter>index||d.ms==null)continue
    const [,,op,name]=events[d.visibleAfter-1]
    if(op!=='decision')continue
    if(name==='seek'){opening+=d.ms;seen=true}
    if(name==='dispatch')dispatch+=d.ms
  }
  // Event timestamps are rounded to milliseconds. The two policy
  // intervals use their own finer clocks and are already in wall time.
  const other=at*1000-opening-dispatch
  if(!seen||other< -1)return null
  return {at,owner,visibleAfter:index+1,opening,dispatch,other:Math.max(0,other)}
}
function timingPanel(events,details,now,nodes){
  const {end,verified,lanes,plans,pairs,overlap,covered,calls,reservation,firstPatch,firstProbe,firstCheck,
    dispatchGap,extraCalls,checkPairs,baseOverlap,conditional}=activityClock(events,details,now)
  const duration=s=>s>0&&s<.1?(s*1000).toFixed(1)+' ms':s.toFixed(2)+'s'
  const winner=events.findIndex(e=>e[2]==='winner')
  const join=details.find(d=>d.evidence==='join'&&d.candidate)
  const lastPass=join&&details.findLast(d=>d.evidence==='check'&&d.value===true&&
    d.candidate===join.candidate&&d.visibleAfter<join.visibleAfter)
  const finished=winner<0?null:events.find((e,i)=>i>winner&&e[2]==='observed'&&e[1]===events[winner][1])
  const runtime=details.find(d=>d.runtimeMs!=null&&d.visibleAfter<=events.length)
  const opening=details.find(d=>d.openingMs&&d.visibleAfter<=events.length)
  const reading=details.find(d=>d.reading&&d.visibleAfter<=events.length)?.reading
  const deliveries=details.filter(d=>d.delivery&&d.visibleAfter<=events.length)
  const withClock=deliveries.filter(d=>d.delivery.queueMs!==undefined)
  const slowest=xs=>xs.reduce((a,b)=>a.delay>b.delay?a:b)
  const delays=(xs,field)=>slowest(xs.map(d=>({owner:d.owner,delay:d.delivery[field]/1000})))
  const longest=(xs,field)=>{
    const {owner,delay}=delays(xs,field)
    return duration(delay)+' · '+escapeHTML(owner)
  }
  const seek=calls.find(c=>c.name==='seek')
  const startup=runtime&&(events[runtime.visibleAfter-1][3]==='fresh'?'New interpreter ready in ':'Reused interpreter · idle check in ')+
    (runtime.runtimeMs<1?'under 1 ms':duration(runtime.runtimeMs/1000))
  const gap=firstProbe!==null&&firstPatch?firstProbe-firstPatch.at:null
  const order=gap===null?'':gap===0?' · Same millisecond as first patch':
    ' · '+duration(Math.abs(gap))+(gap<0?' before':' after')+' first patch'
  const tracks=lanes.map(l=>{
    const intervals=l.intervals.map(([a,b])=>
      `<i style="left:${100*a/end}%;width:${100*(b-a)/end}%" title="${duration(a)} – ${duration(b)}"></i>`).join('')
    return `<div class="lane"><span>${l.name}</span><div>${intervals}</div><b>${duration(l.seconds)}</b></div>`
  }).join('')
  const rows=calls.map(c=>`<tr><td>${escapeHTML(c.name)}</td><td>${c.count}</td><td>${duration(c.ms/1000)}</td></tr>`).join('')
  const workers=plans.map(p=>`<tr><td>${escapeHTML(p.owner)}</td><td>${p.reserved?'Reserved':p.use===1?'New':'Reused · '+p.use}</td><td>${duration(p.seconds)}</td></tr>`).join('')
  const breakdown=(labels,parts,total)=>Object.entries(labels).map(([k,label])=>{
    const ms=parts[k],share=total?100*ms/total:0
    return `<div><span>${label}</span><span class="meter"><i style="width:${share}%"></i></span><b>${ms.toFixed(1)} ms</b></div>`
  }).join('')
  const initial=opening?`<details class="opening-time" data-plan-event="${opening.visibleAfter}" ${events.length===opening.visibleAfter?'open':''}>
    <summary>${opening.openingMs.reused?'Reused proof declarations':'Prepared proof declarations'} · ${duration(opening.ms/1000)} opening</summary>
    ${runtime?breakdown({runtimeMs:'Acquire interpreter'},runtime,opening.ms):''}
    ${breakdown(openingLabels,opening.openingMs,opening.ms)}
    <p>Each search starts with new tickets and no evidence. These intervals are included in policy time.</p></details>`:''
  const first=firstRequestClock(events,details)
  const capacity=details.find(d=>d.resources&&d.visibleAfter<=events.length)?.resources
  const reservedBy=details.find(d=>d.reservationOrigin&&d.visibleAfter<=events.length)
  const resources=capacity?(`<section class="paired resources">
    <b>Limits · ${capacity.authors} author${capacity.authors===1?'':'s'} · ${capacity.actors} graph actors · ${capacity.tools} tool slots</b>
    <p>${capacity.delayMs?(capacity.preload?'Prepare the planner library':'Start a planner')+
      ' after '+duration(capacity.delayMs/1000)+' waiting for a model reply.':'Start the planner on demand.'}</p>
    ${reservedBy?`<button data-reservation data-origin="${reservedBy.reservationOrigin}" data-request="${reservedBy.visibleAfter}">
      ${events[reservedBy.visibleAfter-1][2]==='sandbox-reserved'?'Reserved':'Unavailable'} · ${escapeHTML(goalName(reservedBy.owner))}
      waited ${duration(reservedBy.at-events[reservedBy.reservationOrigin-1][0])} · View request ↗</button>`:''}</section>`):''
  const handoff=first?`<details class="first-request" data-plan-event="${first.visibleAfter}" ${events.length===first.visibleAfter?'open':''}>
    <summary>First request · ${duration(first.at)} · ${escapeHTML(goalName(first.owner))}</summary>
    ${breakdown({opening:'Opening search',dispatch:'Dispatch decisions',other:'Other elapsed time'},first,first.at*1000)}
    <p>Wall time through the first model request. The wait for a reply starts here.</p></details>`:''
  const phases=plans.filter(p=>p.phases).reverse().map((p,i)=>{
    const times=breakdown(phaseLabels,p.phases,Object.values(p.phases).reduce((a,b)=>a+b,0))
    return `<details class="plan-time" data-plan-event="${p.at}" ${i?'':'open'}><summary>${escapeHTML(p.owner)} · ${p.resumed?'On wake':'Plan'} · ${duration(p.seconds)}</summary>
      ${times}
      ${p.precompiled?'<p class="compiler">This worker started with read-only compiler classes. The interpreter built them at startup. Each worker opens its own world.</p>':''}
      ${p.prepared?`<p>Library preparation took ${duration(p.prepared/1000)} in the reserved worker. It may overlap the wait above.</p>`:''}</details>`
  }).join('')
  const freed=new Map(details.filter(d=>d.release==='released'&&d.visibleAfter<=events.length).map(d=>[d.origin,d]))
  const stops=details.filter(d=>d.release==='stopping'&&d.visibleAfter<=events.length).map(d=>{
    const release=freed.get(d.visibleAfter)
    const status=release?'Slot released after '+duration(release.at-d.at):'Stopping · slot occupied'
    return `<li>${escapeHTML(d.candidate)} · check ${d.slot} · ${status}</li>`
  }).join('')
  const paired=pairs.map(p=>`<li>${escapeHTML(p.id)} · Plan + ${escapeHTML(p.work)} · ${p.status}</li>`).join('')
  const parallel=checkPairs.filter(p=>!p.what.endsWith(' + split'))
    .map(p=>`<li>${escapeHTML(p.id)} · ${escapeHTML(p.what)}</li>`).join('')
  const withPlan=checkPairs.filter(p=>p.what.endsWith(' + split'))
    .map(p=>`<li>${escapeHTML(p.id)} · ${escapeHTML(p.what)}</li>`).join('')
  const attempts=conditional.map(p=>{
    const waited=p.held===undefined?'':' · Held for '+duration((p.release??end)-p.held)
    return `<li>${escapeHTML(p.candidate)} · ${escapeHTML(p.owner)} at ${duration(p.at)} · ${previewLabel[p.phase]}${waited}</li>`
  }).join('')
  const references=recallClock(events,details).map(r=>{
    const used=r.submitted===undefined?'':` · Submitted after ${duration(r.submitted)}`
    return `<li>${escapeHTML(r.owner)} · Offered after ${duration(r.offered)}${used}</li>`
  }).join('')
  const handoffs=handoffClock(events,details).map(r=>
    `<li>${escapeHTML(goalName(r.source))} → ${escapeHTML(goalName(r.owner))} · Paired with ${escapeHTML(r.operation)} · Reached request in ${duration(r.elapsed)}</li>`
  ).join('')
  const reactions=reactionClock(events,details,nodes).map(r=>{
    const text=goalName(r.source)+' → '+goalName(r.owner)+' · '+duration(r.elapsed)+' from trigger to launch'+
      (r.latest===null?'':' · '+duration(r.latest)+' from final match')+
      (r.callback===null?' · Queued in advance':' · '+duration(r.callback)+' in callback')
    return `<li>${escapeHTML(text)}</li>`
  }).join('')
  const revisions=revisionClock(events,details,nodes).map(r=>{
    const text=goalName(r.source)+' → '+goalName(r.owner)+' · '+duration(r.elapsed)+' to start'+
      ' · '+duration(r.callback)+' in callback'+(r.inherited?' · via author':'')+
      (r.pending?' · '+r.pending+' check'+(r.pending===1?'':'s')+' pending':'')
    return `<li>${escapeHTML(text)}</li>`
  }).join('')
  const feedback=feedbackClock(events,details,nodes).map(r=>{
    const parent=goalName(r.owner),helper=goalName(r.source)
    const text=r.kind==='deadline'?`${helper} · ${duration(r.limit)} limit · withdrawal decision ${duration(r.elapsed)} after plan`:
      r.kind==='selected'?`${parent} selected ${duration(r.elapsed)} after plan`+
        (r.afterCut===null?'':` · ${duration(r.afterCut)} after withdrawal decision`):
      `${r.kind}${r.exit===undefined?'':' exit '+r.exit} from ${helper} → ${parent} selected in ${duration(r.elapsed)}`+
        (r.overlap===undefined?'':` · Continued watch · ${duration(r.overlap)} while planning`)
    return `<li>${escapeHTML(text)}</li>`
  }).join('')
  return `<div class="timing"><b>All agents · ${duration(end)} ${verified===null?'elapsed':'to verified join'}</b>
    ${lastPass?`<p class="join-delay">Last passing check on ${escapeHTML(join.candidate)} at ${duration(lastPass.at)} · ${duration(join.at-lastPass.at)} to supported join${join.conclusion?' · Selected by the verifier':''}</p>`:''}
    ${finished&&verified!==null?`<p class="worker-stop">Worker shutdown completed at ${duration(finished[0])} · ${duration(finished[0]-verified)} after verification</p>`:''}
    ${runtime?`<p class="runtime">${startup}${seek?' · Included in opening search ('+duration(seek.ms/1000)+')':''}</p>`:''}
    ${initial}
    ${handoff}
    ${resources}
    ${reading?`<p class="source-read">Source lookup · ${duration(reading.elapsedMs/1000)} · ${readingLabel(reading)}. Selection is included in dispatch.</p>`:''}
    ${firstPatch?`<p class="milestones">First patch at <b>${duration(firstPatch.at)}</b> after ${firstPatch.requests} model request${firstPatch.requests===1?'':'s'}${firstCheck===null?'':` · First patch check at <b>${duration(firstCheck)}</b>`}</p>`:''}
    ${firstProbe===null?'':`<p class="probe-time">Regression accepted at <b>${duration(firstProbe)}</b>${order}</p>`}
    ${dispatchGap===null?'':`<p class="check-delay">First check dispatched <b>${duration(Math.abs(dispatchGap))}</b> ${dispatchGap<0?'before regression acceptance':'after both were available'} · ${extraCalls} model request${extraCalls===1?'':'s'} between first patch and first check</p>`}
    ${tracks}
    ${phases}
    ${deliveries.length?`<section class="paired deliveries"><b>Reply delivery · ${deliveries.length} received</b>
      <ul>${withClock.length?`<li>Longest wait for a poll · ${longest(withClock,'queueMs')} (${withClock.length} timed)</li>`:''}
      <li>Longest wait after polling · ${longest(deliveries,'handlingMs')}</li></ul>
      <p>These waits are included in Models. A ready reply can wait while another result is processed.</p></section>`:''}
    ${stops?`<section class="paired releases"><b>Checks stopped after refutation</b><ul>${stops}</ul>
      <p>Time from the stop request to observed release. Late results supply no evidence.</p></section>`:''}
    ${references?`<section class="paired recall"><b>Private command references</b><ul>${references}</ul>
      <p>Both times start at the private failure. Verification requires independent checks.</p></section>`:''}
    ${attempts?`<section class="paired conditional"><b>Parallel regression checks</b><ul>${attempts}</ul>
      <p>Only checks that reproduce the bug on the original code can support a verdict. Discarded work may finish after release.</p></section>`:''}
    ${handoffs?`<section class="paired handoffs"><b>Findings delivered to peers</b><ul>${handoffs}</ul>
      <p>From publication to the first recorded request containing the finding for each peer. Findings can start work and carry no proof.</p></section>`:''}
    ${reactions?`<section class="paired reactions"><b>From trigger to tool launch</b><ul>${reactions}</ul>
      <p>Includes scheduling and any callback. Timing starts at the first matching gate signal or the observation that woke a callback.</p></section>`:''}
    ${revisions?`<section class="paired revisions"><b>From evidence to a new trial</b><ul>${revisions}</ul>
      <p>Each row starts at a cited observation. Rows for the same launch overlap. Pending checks are counted at launch.</p></section>`:''}
    ${feedback?`<section class="paired feedback"><b>${details.some(d=>d.wake?.initial)?'Agent feedback':'Parent feedback'}</b><ul>${feedback}</ul>
      <p>Measured from plan acceptance or shared evidence to selection. Planning overlap is included in that time.</p></section>`:''}
    ${reservation?`<section class="paired reservation"><b>${reservation.state} · ${duration(reservation.during)} reserved during model calls</b>
      <p>Reserved spans early startup to the first plan or verification. It includes idle time and is excluded from active time below.</p></section>`:''}
    ${parallel?`<section class="paired"><b>Clean base and actions overlapped for ${duration(baseOverlap)}</b><ul>${parallel}</ul></section>`:''}
    ${withPlan?`<section class="paired check-plan"><b>Clean checks and planning</b><ul>${withPlan}</ul>
      <p>The check runs independently. The split owns the next turn.</p></section>`:''}
    ${paired?`<section class="paired"><b>Planning and actions overlapped for ${duration(overlap)}</b><ul>${paired}</ul></section>`:''}
    <p>One or more active for ${duration(covered)}. Rows can overlap. Base covers clean checkouts. Checks test patches. Actions cover edits and trials. Durations include waiting for results to be read.</p>
    ${workers?`<table class="planners"><thead><tr><th>Planner</th><th>Process</th><th>Time</th></tr></thead><tbody>${workers}</tbody></table>
    <p>Time runs from submission to acceptance or rejection. An on-wake network can reuse its original world.</p>`:''}
    ${rows?`<table><thead><tr><th>Lain policy</th><th>Calls</th><th>Time</th></tr></thead><tbody>${rows}</tbody></table>`:''}</div>`
}
function obligations(details,nodes){
  const setup=details.find(d=>d.goals)
  if(!setup)return ''
  const chips=setup.goals.map(g=>{
    const latest=details.findLast(d=>d.evidence==='receipt'&&d.port===g.id)
    const actor=latest?.owner||g.actor
    const state=latest?(latest.value?'verified':'repair'):'open'
    const world=latest?.checkpoint||g.checkpoint
    const present=nodes.some(n=>n.id===actor)
    return `<button data-proof="${escapeHTML(actor)}" class="${state}" ${present?'':'disabled'}>
      <b>${escapeHTML(goalName(g.id))}</b> · ${state} · ${escapeHTML(world)} · ${escapeHTML(actor)}</button>`
  }).join('')
  return `<div class="obligations"><strong>Proof goals</strong>${chips}
      <span>${setup.slots} model slot${setup.slots===1?'':'s'}</span></div>`
}
function showGraph(issue){
  const el=$('#goal'),v=issue.lain,g=v.graph
  el.hidden=false
  const title=`<div class="caption">Goal graph</div><h2>${escapeHTML(titles[chosen])}</h2>`
  if(!g){
    el.innerHTML=`<div class="graphhead">${title}<p>${v.status==='not-started'?'Waiting for the architect to start.':'This snapshot has no recorded goal graph.'}</p></div>`
    return
  }
  const all=g.events,limit=graphPos===null?all.length:Math.min(graphPos,all.length)
  const events=all.slice(0,limit),nodes=graphState(v,events)
  const focus=nodes.find(n=>n.id===selectedGoal)||nodes.find(n=>n.log.some(e=>e[2]==='winner'))||
    nodes.find(n=>n.id!=='architect'&&['running','repair'].includes(n.status))||nodes.at(-1)
  const log=selectedGoal?focus.log:events
  const owner=focus.id==='grade'?'architect':focus.parent||'architect'
  const flows=g.flows.filter(f=>f.visibleAfter!=null?events.length>=f.visibleAfter:
    events.some(e=>e[2]==='planned'&&e[1]===f.owner&&e[0]>=f.at)).reverse()
  const source=flows.find(f=>f.owner===focus.id)||
    flows.find(f=>f.owner===owner&&(focus.visibleAfter==null||f.visibleAfter===focus.visibleAfter))||
    flows.find(f=>f.owner===owner&&f.at===focus.at)
  const visible=(g.details||[]).filter(d=>d.visibleAfter<=limit)
  const orders=visible.some(d=>d.comparison||d.verification||d.preview==='admit')
  if(!orders&&graphTab==='order')graphTab='evidence'
  const returnTo=contextReturn?.graph===g&&contextReturn.origin===limit&&graphTab===contextReturn.panel
  const details=visible.filter(d=>!selectedGoal||d.owner===focus.id)
  const eventLabel=(op,value)=>{
    if(op==='launched'&&value==='tool')return 'Tool started in a private checkout'
    if(op==='yielded'&&focus.execution==='tool'&&selectedGoal)return 'Tool report available'
    if(value==='rival'&&op==='deferred')return 'Waiting for competing verification'
    if(value==='provider'&&op==='deferred')return 'Waiting for probe'
    if(value==='provider'&&op==='selected')return 'Probe deadline reached'
    return (op==='deferred'&&value==='helpers'?'Awaiting':labels[op]||op)+' '+(value??'')
  }
  const list=log.slice(-45).reverse().map(([t,id,op,value])=>
    `<li><time>${time(t)}</time><span><b>${escapeHTML(goalName(id))}</b> · ${escapeHTML(eventLabel(op,value))}</span></li>`).join('')
  const last=events.at(-1)
  const elapsed=graphPos===null&&v.status==='running'&&last?Math.max(0,Math.floor(v.seconds-last[0])):null
  const planning=events.find(e=>e[1]==='architect'&&e[2]==='planned')
  const now=graphPos===null&&v.status==='running'?Math.max(v.seconds,last?.[0]||0):last?.[0]||0
  const clock=searchClock(events,now)
  const search=g.nodes[0].port==='search'
  const setup=search?' · '+clock.planning.toFixed(2)+'s in isolated planning':
    planning?' · '+time(planning[0])+' planning':''
  const join=search&&clock.verified!==null?' · '+time(clock.verified)+' to verified join':''
  const cleanup=search&&clock.cleanup!==null?' · '+clock.cleanup.toFixed(2)+'s to freeze':''
  const activity=setup+join+cleanup+(elapsed===null?'':' · '+time(elapsed)+' since last event')
  const before=el.querySelector('.grapharea')?.scrollLeft||0
  const scroll=el.querySelector('.eventlog,.orders')?.scrollTop||0
  const disclosureKey=item=>[item.dataset.planEvent||'',item.querySelector('summary').textContent].join('/')
  const disclosures=new Map([...el.querySelectorAll('details')].map(item=>[disclosureKey(item),item.open]))
  const subgoals=nodes.filter(n=>n.id!=='grade'&&n.id!=='architect').length
  const retries=nodes.reduce((s,n)=>s+n.repairs,0)
  el.innerHTML=`<div class="between graphhead"><div>${title}</div><div class="graphnumbers">${subgoals} subgoal${subgoals===1?'':'s'} · ${retries} ${retries===1?'retry':'retries'} · ${limit} event${limit===1?'':'s'}${activity}</div></div>
    ${obligations(visible,nodes)}
    <div class="mapbody"><div class="grapharea">${drawGraph(nodes,focus.id)}</div>
     <div class="inspect"><div class="between"><b>${escapeHTML(selectedGoal?goalName(focus.id):'All agents')}</b><button id="allnodes" ${selectedGoal?'':'hidden'}>All agents</button></div>
     <p class="goal-needs">${selectedGoal?(focus.execution==='tool'?'Tool · '+escapeHTML(focus.port)+' · ':'')+(focus.parent&&focus.parent!=='architect'?'Child of '+escapeHTML(goalName(focus.parent))+' · ':'')+(focus.informedBy?.length||providersOf(focus.upon).length>1?'':'Requires ')+escapeHTML(goalRequirements(focus)):'Select a goal to inspect its history.'}</p>
     <div class="switch">${Object.entries({events:'Events',evidence:'Evidence',
        ...(search?{context:'Context',timing:'Timing'}:{}),...(orders?{order:'Order'}:{}),source:'Lain source'})
        .map(([id,name])=>`<button data-panel="${id}" aria-pressed="${graphTab===id}">${name}</button>`).join('')}</div>
     ${returnTo?`<button id="back-request">← Back to ${contextReturn.reservation?'reservation':contextReturn.order?'order':contextReturn.check?'check':contextReturn.resume?'decision':'request'}</button>`:''}
     ${graphTab==='events'?`<ol class="eventlog">${list||'<li>Waiting for dispatch</li>'}</ol>`:
        graphTab==='timing'?timingPanel(events,visible,now,nodes):graphTab==='order'?orderPanel(visible,v.control):graphTab==='context'?contextPanel(details,visible):graphTab==='evidence'?evidencePanel(details,visible,events):sourcePanel(source,v.control)}</div></div>
    <div class="transport"><button id="traceplay">${graphTimer?'Pause':'Replay'}</button>
      <input id="tracepos" aria-label="Graph event" type="range" min="0" max="${all.length}" value="${limit}">
      <span>${limit} / ${all.length} · ${time(events.at(-1)?.[0]||0)}</span>
      <button id="latest" aria-pressed="${graphPos===null}">Latest</button></div>`
  el.querySelector('.grapharea').scrollLeft=before
  const pane=el.querySelector('.eventlog,.orders')
  if(pane)pane.scrollTop=scroll
  for(const item of el.querySelectorAll('details')){
    const key=disclosureKey(item)
    if(disclosures.has(key))item.open=disclosures.get(key)
  }
  const pauseGraph=()=>{clearInterval(graphTimer);graphTimer=null}
  for(const btn of el.querySelectorAll('[data-origin]'))btn.onclick=()=>{
    pauseGraph()
    const origin=+btn.dataset.origin
    contextReturn={graph:g,origin,request:+btn.dataset.request,resume:btn.hasAttribute('data-resume'),order:btn.hasAttribute('data-order'),
      reservation:btn.hasAttribute('data-reservation'),check:btn.hasAttribute('data-check'),
      panel:btn.hasAttribute('data-reservation')?'context':btn.hasAttribute('data-clock')?'timing':btn.hasAttribute('data-launch')?'order':'evidence'}
    graphPos=origin;selectedGoal=g.events[origin-1][1];graphTab=contextReturn.panel
    if(pane)pane.scrollTop=0
    showGraph(issue)
  }
  if(returnTo)el.querySelector('#back-request').onclick=()=>{
    pauseGraph()
    graphPos=contextReturn.request;selectedGoal=g.events[graphPos-1][1]
    graphTab=contextReturn.reservation?'timing':contextReturn.order?'order':contextReturn.resume?'evidence':'context'
    contextReturn=null
    if(pane)pane.scrollTop=0
    showGraph(issue)
  }
  for(const btn of el.querySelectorAll('[data-goal]'))btn.onclick=()=>{selectedGoal=btn.dataset.goal;showGraph(issue)}
  for(const btn of el.querySelectorAll('[data-proof]'))btn.onclick=()=>{
    selectedGoal=btn.dataset.proof;graphTab='evidence';showGraph(issue)
  }
  for(const btn of el.querySelectorAll('[data-panel]'))btn.onclick=()=>{graphTab=btn.dataset.panel;showGraph(issue)}
  $('#allnodes').onclick=()=>{selectedGoal=null;showGraph(issue)}
  $('#latest').onclick=()=>{pauseGraph();graphPos=null;showGraph(issue);refresh()}
  $('#tracepos').onchange=e=>{pauseGraph();graphPos=+e.target.value;showGraph(issue)}
  $('#traceplay').onclick=()=>{
    if(graphTimer){pauseGraph();showGraph(issue);return}
    if(graphPos===null||graphPos>=all.length)graphPos=0
    graphTimer=setInterval(()=>{
      if(++graphPos>=all.length){pauseGraph();graphPos=null}
      showGraph(issue)
    },300)
    showGraph(issue)
  }
}
