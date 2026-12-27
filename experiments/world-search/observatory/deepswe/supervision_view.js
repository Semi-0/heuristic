// Reuse the Observatory scrubber, lanes, event history and evidence links.
function supervisionSummary(){
 const s=a.supervised
 text('kicker','Lain · Supervision')
 text('name',a.label)
 metrics([['DDB to planner',time(s.planner),'Worker context '+time(s.worker)],
   ['Standby grant',s.grant==null?'None':time(s.grant),s.trigger],
   ['Verified',a.proof==null?'No proof':time(a.proof),s.grants+' grants · '+a.calls+' Flash calls'],
   ['Full wall',time(a.wall),'Orders '+time(a.cost)+' · overlap included']])
 header()
}
function supervisionHeader(){
 text('state',a.fixture?'Scripted control':'Flash · Scripted start')
 text('clock',(a.proof==null?'No verified repair':'Release '+time(a.wall-a.proof)+' after proof')+
   ' · '+num(a.used)+' billed tokens · Local check')
}
function supervisionGraph(seen,node,level){
 const last=new Map(),refs=new Map()
 let policy='',decision='',passed=''
 for(const [j,e] of seen.entries()){
   const key='sup-'+j, who=actor(e.r), t=time(e.t)
   const parents=(...items)=>[...new Set(items.filter(Boolean))].join(' ')
   const show=(label,sub,state,links)=>{
     level(node(key,label,sub,state,j,links))
     last.set(e.r,key)
   }
   const prior=last.get(e.r)||policy
   if(e.k==='order'&&e.status==='scheduled'){
     if(e.source){
       show(policy?'Supervision plan':'Opening policy','View Lain source','active',policy)
       policy=decision=key
     }
     const b=e.supervision
     if(b?.reviewExpired){
       const id=key+'-deadline'
       level(node(id,'Review expired',time(b.until)+' deadline','issue',j,
                  parents(last.get('architect'),decision)))
       decision=id
     }
     for(const ref of [...e.stops||[],...e.drops||[]]){
       const r=seen[ref].r, id=key+'-retire-'+ref
       const title=e.drops?.includes(ref)?'Queued reply discarded':'Withdrawn'
       level(node(id,actor(r)+' · '+title,t,'issue',j,parents(last.get(r),decision)))
       last.set(r,id)
       decision=id
     }
     const members=e.granted.map((r,n)=>{
       const id=key+'-grant-'+n
       const task=b?.tasks.find(task=>task.role===r)
       const kind=r==='architect'?(b?'Review':'Opening'):task?.was==='idle'?'Standby grant':'Grant'
       const button=node(id,actor(r)+' · '+kind,t,'active',j,parents(last.get(r)||policy,decision))
       last.set(r,id)
       return button
     })
     if(members.length)level(...members)
     continue
   }
   if(e.k==='direct')show('Opening assignment',t,'active',prior)
   if(e.k==='context'){
     const from=e.evidence.map(k=>refs.get(seen[k].refutedBy)).filter(Boolean)
     if(from.length)show(who+' · Rejection received',t,'reported',parents(prior,...from))
   }
   if(e.k==='timer'){
     show('Timer fired',t,'reported',parents(decision,policy))
     decision=key
   }
   if(e.k==='intent'&&e.r==='architect'){
     show('Planner · '+description(e),t,'reported',prior)
     decision=key
   }
   if(e.k==='launched')show(who+' · Command started',t,'active',prior)
   if(e.k==='checked'){
     show(who+(e.ok?' · Patch passed':' · Patch rejected'),t,e.ok?'ok':'issue',prior)
     if(e.ok)passed=key
   }
   if(e.k==='backjump'){
     show(who+' · Backjump',t,'issue',prior)
     refs.set(j,key)
     decision=key
   }
   if(e.k==='verified'){
     level(node('proof','Verified repair',t,'ok',j,passed))
     passed='proof'
   }
   if(e.k==='unverified')show('No verified repair',t,'issue',decision)
   if(e.k==='retired'||e.k==='ignored'){
     show(who+' · Reply retired',t,'reported',parents(prior,passed==='proof'?passed:null))
   }
 }
 text('graph-note','Select a grant or a deadline to see the sampled board. Active means eligible. Only grants dispatch a turn. A withdrawn request can still occupy a slot.')
}
function supervisionDetails(index){
 const e=events[index]
 if(!e)return
 const panel=$('detail')
 const order=events.slice(0,index+1).findLast(x=>x.k==='order'&&x.status==='scheduled')
 const b=order?.supervision
 if(e.provider){
   panel.append(element('p','Flash reserved at '+time(e.provider.start)+' and settled at '+time(e.provider.end)+
      ' · '+num(e.provider.tokens)+' tokens.'))
 }
 if(e.droppedBy!=null)panel.append(element('p','The order at '+time(events[e.droppedBy].t)+' discarded this queued reply.'))
 if(!b)return
 const box=element('div','','supervision-board')
 box.append(element('div','Sample at '+time(b.sample),'cap'))
 const roles=rs=>rs.map(actor).join(', ')||'none'
 box.append(element('p','In flight at sample · '+roles(b.running)+' · Queued · '+roles(b.queued)))
 if(b.reviewExpired)box.append(element('p','Review expired at '+time(b.until)+'. Order accepted at '+time(order.t)+'.'))
 for(const row of b.tasks){
   const state=(row.was?row.was+' → ':'')+row.state
   box.append(element('div',actor(row.role)+' · '+state+(row.deadline?' · due '+time(row.deadline):'')))
 }
 box.append(element('p','Grants · '+roles(order.granted)))
 panel.append(box)
}
