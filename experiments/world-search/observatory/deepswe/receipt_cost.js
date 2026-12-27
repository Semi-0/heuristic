// The cursor is inclusive. A delivery is a reference in the receiving
// context. Posting a note or granting a slot is insufficient.
function receiptCosts(rows,cursor){
  const event=rows[cursor]
  if(!event||!['context','retired'].includes(event.k))return null
  let index=cursor
  if(event.k==='retired'){
    if(!Number.isSafeInteger(event.request))return null
    while(--index>=0){
      const p=rows[index]
      if(p.k==='context'&&p.r===event.r&&p.request===event.request)break
    }
  }
  const context=rows[index]
  if(!Array.isArray(context?.evidence)||!Number.isSafeInteger(context.t))return null
  const included=new Set(context.evidence), first=new Map(), outputs=new Map(), decisions=[]
  for(let n=0;n<index;n++){
    const row=rows[n]
    if(row.k==='context'&&row.r===context.r){
      for(const id of row.evidence||[])if(included.has(id)&&!first.has(id))first.set(id,n)
    }
    if(row.k==='output'&&included.has(row.link))outputs.set(row.link,n)
    if(row.k==='order')decisions.push(n)
  }
  // An order may overlap other work. Split only whole, disjoint recorded
  // decisions inside this interval. A missing phase is never a measured zero.
  function split(source){
    let last=rows[source].t,allocation=0,policy=0,measured=true,count=0
    for(const n of decisions){
      if(n<=source)continue
      const {t,cost,offerMs}=rows[n]
      if(!Number.isSafeInteger(t)||!Number.isSafeInteger(cost)||cost<0||
         t-cost<last||t>context.t)return null
      allocation+=cost
      count++
      if(Number.isSafeInteger(offerMs)&&offerMs>=0&&offerMs<=cost)policy+=offerMs
      else measured=false
      last=t
    }
    return {count,allocation,policy:measured&&count?policy:null}
  }
  const deliveries=[]
  for(const id of included){
    const ref=rows[id]
    if(!Number.isSafeInteger(id)||id<0||id>=index||ref?.k!=='evidence'||
       !ref.readers?.includes(context.r))continue
    let source,kind
    if(ref.dispatchResult!=null){source=ref.dispatchResult;kind='Exit status'}
    else if(ref.refutedBy!=null){source=ref.refutedBy;kind='Backjump'}
    else if(ref.peerNote&&ref.r!==context.r){source=id;kind='Note'}
    else if(outputs.has(id)){source=outputs.get(id);kind='Tool result'}
    else continue
    if(!Number.isSafeInteger(source)||source<0||source>=index)continue
    const origin=rows[source]
    if(!Number.isSafeInteger(origin.t)||origin.t>context.t||
       (kind==='Backjump'&&origin.k!=='backjump')||
       (kind==='Exit status'&&origin.k!=='output'))continue
    deliveries.push({source,kind,id,earlier:first.get(id)??null,
      elapsed:context.t-origin.t,split:split(source)})
  }
  if(!deliveries.length&&event.k!=='retired')return null
  return {index,deliveries,retired:event.k==='retired'?event.t-context.t:null}
}

function showReceiptCosts(rows,cursor,panel){
  const report=receiptCosts(rows,cursor)
  if(!report)return
  const section=element('section','','receipt-cost')
  const go=(index,label)=>{
    const button=element('button',label)
    button.onclick=()=>jump(index)
    return button
  }
  if(report.retired!=null){
    section.append(element('strong','Reply retired'),
      element('div',time(report.retired)+' after context. No action from this reply.'),
      go(report.index,'Receiving context'))
  }
  if(report.deliveries.length){
    section.append(element('div','Feedback in this context','cap'))
    const repeated=element('details','')
    const old=report.deliveries.filter(d=>d.earlier!=null).length
    repeated.append(element('summary',old+' already in earlier requests'))
    const items=report.deliveries.slice().sort((a,b)=>a.elapsed-b.elapsed)
    for(const {source,kind,earlier,elapsed,split} of items){
      const card=element('div','','receipt-row')
      card.append(go(source,actor(rows[source].r)+' · '+kind),
        element('strong',(earlier==null?'First delivery · ':'Age · ')+time(elapsed)))
      if(earlier!=null)card.append(go(earlier,'First seen at '+time(rows[earlier].t)))
      if(split&&split.count){
        const {count,allocation,policy}=split
        const strings=[time(allocation)+' in '+count+' decision'+(count===1?'':'s')]
        if(policy!=null)strings.push(time(policy)+' of that in the offer policy')
        strings.push(time(elapsed-allocation)+' outside decisions')
        const bar=element('div','','receipt-bar')
        bar.setAttribute('aria-hidden','true')
        for(const ms of [policy??0,allocation-(policy??0)]){
          const segment=element('i','')
          segment.style.width=(elapsed?100*ms/elapsed:0)+'%'
          bar.append(segment)
        }
        card.append(bar,element('div',strings.join(' · '),'dim'))
      }
      const group=earlier==null?section:repeated
      group.append(card)
    }
    if(old)section.append(repeated)
    section.append(element('div','Intervals can overlap. A receipt shows what was available to the model.','dim'))
  }
  panel.append(section)
}
