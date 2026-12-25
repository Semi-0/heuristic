const {firefox}=require(process.env.PLAYWRIGHT_PATH||'../../../../../lain-editor/node_modules/playwright')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const file=process.argv[2]||process.env.HOME+'/reports/lain-swe-observatory/index.html'

async function privateCommand(page,change,jump,index){
  await change(index)
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  await jump('Private command')
  assert.equal(await page.locator('[data-proof].verified').count(),0)
  const prompt=await page.inputValue('#tracepos')
  await page.click('[data-panel="timing"]')
  assert.match(await page.locator('.recall li').last().innerText(),/Offered after/)
  assert.doesNotMatch(await page.locator('.recall li').last().innerText(),/Submitted after/)
  await page.click('[data-panel="context"]')
  const origin=page.locator('.contexts [data-origin]').filter({hasText:'Private command'}).first()
  assert.match(await origin.innerText(),/Available for a clean check/)
  await origin.click()
  assert.ok(+await page.inputValue('#tracepos')<+prompt)
  assert.match(await page.innerText('.eventlog li:first-child'),/Private command exited 1 · no proof earned/)
  assert.match(await page.innerText('#back-request'),/Back to request/)
  await page.click('#back-request')
  assert.equal(await page.inputValue('#tracepos'),prompt)
  await jump('Reuse probe')
  assert.match(await page.innerText('.eventlog li:first-child'),/Requested a clean check/)
  await page.click('[data-panel="timing"]')
  assert.match(await page.locator('.recall li').last().innerText(),/Submitted after/)
  await page.click('[data-panel="evidence"]')
  if(index===3&&process.env.RECALL_SCREENSHOT)
    await page.screenshot({path:process.env.RECALL_SCREENSHOT,fullPage:true})
  await page.getByText('View private result',{exact:false}).first().click()
  assert.match(await page.innerText('.eventlog li:first-child'),/no proof earned/)
  await page.click('#back-request')
  assert.ok(+await page.inputValue('#tracepos')>+prompt)
  assert.ok(await page.evaluate(i=>{
    const graph=structuredClone(cases[i].graph)
    const reuse=graph.details.findLast(d=>d.evidence==='reuse')
    const ctx=graph.details.findLast(d=>d.context?.recall)
    const source=graph.details.find(d=>d.visibleAfter===reuse.origin&&d.evidence==='private')
    ctx.context.recall=[reuse.visibleAfter]
    if(validGraph(graph))return false
    ctx.context.recall=[source.visibleAfter]
    reuse.origin=ctx.visibleAfter
    if(validGraph(graph))return false
    reuse.origin=source.visibleAfter
    graph.events[source.visibleAfter-1][1]=source.owner='architect'
    return !validGraph(graph)
  },index))
}

async function checkFailureOrder(page,change,jump,fixed,adaptive){
  const rows=page.locator('.orders > .orderrow')
  const slots=i=>rows.nth(i).locator('span').allTextContents()
  await change(fixed)
  assert.deepEqual(await slots(2),['4','3','2','1'])
  assert.equal(await page.locator('[data-order]').count(),0)
  await change(adaptive)
  assert.deepEqual(await slots(2),['1','4','3'])
  assert.deepEqual(await slots(3),['1','4','3','2'])
  assert.match(await rows.nth(3).innerText(),/4 sent · Verified/)
  assert.match(await page.innerText('.orders article'),/after failure of check 4/)
  assert.equal(await page.locator('[data-order]').count(),3)
  assert.equal(await rows.nth(2).locator('.released').count(),2)
  assert.equal(await rows.nth(2).locator('.unreported').count(),0)
  await page.click('[data-panel="timing"]')
  assert.equal(await page.locator('.releases li').count(),2)
  assert.match(await page.innerText('.worker-stop'),/after verification/)
  await page.click('[data-panel="order"]')
  if(process.env.ADAPTIVE_SCREENSHOT)
    await page.screenshot({path:process.env.ADAPTIVE_SCREENSHOT,fullPage:true})
  await jump('New order')
  assert.equal(await rows.count(),1)
  assert.equal(await page.locator('[data-order]').count(),0)
  await jump('Failure moved')
  const decision=await page.inputValue('#tracepos')
  assert.equal(await rows.count(),3)
  assert.equal(await rows.nth(2).locator('.pending').count(),3)
  assert.equal(await rows.nth(2).locator('.unreported').count(),0)
  await page.click('[data-panel="timing"]')
  assert.equal(await page.locator('.worker-stop').count(),0)
  await page.click('[data-panel="order"]')
  const link=page.locator('[data-order]').last()
  assert.match(await link.innerText(),/Previous failure · check 1/)
  await link.click()
  assert.ok(+await page.inputValue('#tracepos')<+decision)
  assert.match(await page.innerText('.eventlog li:first-child'),/failed on Patch 2/)
  assert.match(await page.innerText('#back-request'),/Back to order/)
  await page.click('#back-request')
  assert.equal(await page.inputValue('#tracepos'),decision)
  assert.equal(await rows.count(),3)
  await jump('retry-order.lain')
  assert.match(await page.textContent('pre.eventlog'),/order:retry/)
  assert.ok(await page.evaluate(i=>{
    const graph=structuredClone(cases[i].graph)
    const row=graph.details.find(d=>d.verification?.some(g=>g.priorSlot===1))
    const group=row.verification.find(g=>g.priorSlot===1)
    group.priorSlot=4
    if(validGraph(graph))return false
    group.priorSlot=1
    group.origin=row.visibleAfter
    return !validGraph(graph)
  },adaptive))
}

async function checkRelease(page,change,jump,index){
  await change(index)
  const rows=page.locator('.orders > .orderrow')
  assert.equal(await rows.nth(0).locator('.released').count(),1)
  assert.equal(await rows.nth(0).locator('.failed').count(),1)
  assert.equal(await rows.nth(1).locator('.passed').count(),2)
  await jump('Stop check')
  assert.match(await page.innerText('.releases'),/Stopping · slot occupied/)
  assert.doesNotMatch(await page.innerText('.releases'),/Slot released after/)
  await page.click('[data-panel="order"]')
  assert.equal(await rows.nth(0).locator('.stopping').count(),1)
  assert.equal(await rows.count(),1)
  await jump('Slot released')
  assert.match(await page.innerText('.eventlog li:first-child'),/check 2 released without a verdict/)
  await page.getByText('View stop request').click()
  assert.match(await page.innerText('.eventlog li:first-child'),/stopping after refutation/)
  await page.getByText('View pruning').click()
  assert.match(await page.innerText('.eventlog li:first-child'),/Patch 1 pruned/)
  await page.click('#latest')
  await page.click('[data-panel="timing"]')
  assert.match(await page.innerText('.releases'),/Slot released after/)
  if(process.env.RELEASE_SCREENSHOT)
    await page.screenshot({path:process.env.RELEASE_SCREENSHOT,fullPage:true})
  assert.ok(await page.evaluate(i=>{
    for(const [field,value] of [['slot',1],['candidate','Patch 2'],['origin',1],['value',false]]){
      const graph=structuredClone(cases[i].graph)
      graph.details.find(d=>d.release==='released')[field]=value
      if(validGraph(graph))return false
    }
    return true
  },index))
}

async function checkDependency(page,change,jump,index,kind,provider,recipient,support=kind==='proposal'?0:1){
  await change(index)
  await jump('upon-'+kind+'.lain')
  assert.match(await page.textContent('pre.eventlog'),/schedule:upon/)
  await jump('Waiting job')
  const peer='[data-goal="implement/'+recipient+'"]'
  assert.equal(await page.locator(peer+'.waiting').count(),1)
  assert.match(await page.innerText('.inspect'),new RegExp('Waiting for '+provider))
  assert.equal(await page.locator('.canvas path title').count(),1)
  assert.ok(await page.locator('.grapharea').evaluate(el=>el.scrollWidth<=el.clientWidth))
  await page.click('[data-panel="timing"]')
  assert.equal(await page.locator('.feedback').count(),0)
  await jump('Start on '+kind)
  const selected=await page.inputValue('#tracepos')
  assert.match(await page.innerText('.inspect'),new RegExp('Started on '+kind+' from '+provider))
  assert.equal(await page.locator(peer+'[aria-pressed=true]').count(),1)
  assert.equal(await page.locator('[data-proof].verified').count(),support)
  if(kind==='finding'&&process.env.DEPENDENCY_SCREENSHOT)
    await page.screenshot({path:process.env.DEPENDENCY_SCREENSHOT.replace('.png',page.viewportSize().width<500?'-mobile.png':'.png'),fullPage:true})
  await page.locator('[data-resume]').first().click()
  assert.ok(+await page.inputValue('#tracepos') < +selected)
  assert.equal(await page.locator('[data-goal="implement/'+provider+'"][aria-pressed=true]').count(),1)
  await page.click('#back-request')
  assert.equal(await page.inputValue('#tracepos'),selected)
  await page.click('[data-panel="timing"]')
  assert.match(await page.innerText('.feedback'),new RegExp(kind+' from '+provider+' → '+recipient+' selected in'))
  await page.click('#latest')
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  await page.click('[data-panel="context"]')
  assert.match(await page.locator('.contexts [data-origin]').first().innerText(),new RegExp('implement/'+provider))
  assert.ok(await page.evaluate(i=>{
    for(const change of ['provider','event','source','start','origin','cutoff','settled']){
      const graph=structuredClone(cases[i].graph)
      const edge=graph.nodes.find(n=>n.upon).upon
      const wake=graph.details.find(d=>d.wake?.initial&&d.scheduling==='selected').wake
      if(change==='provider')edge.from='reproduce'
      if(change==='event')edge.on=['forged']
      if(change==='source')wake.roles=['reproduce']
      if(change==='start')delete wake.initial
      if(change==='origin')wake.origin=graph.events.length
      if(change==='cutoff')edge.since++
      if(change==='settled'){wake.state='settled';delete wake.origin}
      if(validGraph(graph))return false
    }
    return true
  },index))
}

async function alternativeProviders(page,change,jump){
  const editor=page.locator('[data-goal="implement/editor"]')
  const links=page.locator('.canvas path title')
  const conditions=page.locator('.goal-needs')
  for(const index of [0,1,2,3,4]){
    await change(index)
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    await jump('Waiting job')
    assert.equal(await links.count(),index===0?1:2)
    assert.equal(await editor.getAttribute('aria-pressed'),'true')
    assert.match(await page.innerText('.inspect'),index===0?/Waiting for mapper ·/:/Waiting for mapper or counter/)
    assert.ok((await links.allTextContents()).every(t=>t.startsWith('Start on ')))
  }
  await jump('Both reports received')
  assert.match(await page.innerText('.inspect'),/Started after mapper and counter finished/)
  await change(3)
  await jump('One path left')
  assert.match(await conditions.innerText(),/from mapper or all remaining reports/)
  await jump('Last path closed')
  assert.match(await conditions.innerText(),/All providers withdrawn/)
  assert.match(await editor.innerText(),/skipped/i)
  await change(2)
  await jump('One path left')
  assert.match(await conditions.innerText(),/from counter or all remaining reports/)
  assert.ok((await links.allTextContents()).includes('Unused alternative mapper'))
  await jump('Start on finding')
  assert.match(await conditions.innerText(),/Evidence from counter/)
  for(const index of [0,1]){
    await change(index)
    await jump(index?'upon-any.lain':'One supplier')
    assert.match(await page.textContent('pre.eventlog'),index?/schedule:upon-any edit providers/:/schedule:upon edit "mapper"/)
    await jump('Start on finding')
    const source=index?'counter':'mapper'
    assert.ok((await links.allTextContents()).includes('Evidence supplied by '+source))
    assert.match(await page.innerText('.inspect'),new RegExp('Started on finding from '+source))
    assert.equal(await page.locator('[data-proof].verified').count(),0)
    if(index){
      assert.match(await page.locator('[data-goal="implement/mapper"]').innerText(),/running/i)
      if(process.env.PROVIDER_SCREENSHOT)
        await page.screenshot({path:process.env.PROVIDER_SCREENSHOT,fullPage:true})
    }
    await page.locator('[data-resume]').first().click()
    assert.equal(await page.locator('[data-goal="implement/'+source+'"][aria-pressed=true]').count(),1)
    await page.click('#back-request')
    await jump('Peer received')
    assert.match(await page.locator('.contexts [data-origin]').first().innerText(),new RegExp('implement/'+source))
    await page.click('[data-panel="timing"]')
    assert.match(await page.innerText('.feedback'),new RegExp('finding from '+source+' → editor selected in'))
    assert.match(await page.innerText('.handoffs'),/counter → editor/)
  }
  assert.ok(await page.evaluate(()=>{
    for(const mode of ['duplicate','alien','lost','added','premature','origin','unrelated','wrongContext']){
      const graph=structuredClone(cases[mode==='added'?2:1].graph)
      const edge=graph.nodes.find(n=>n.upon).upon
      const wake=graph.details.find(d=>d.wake?.initial&&d.scheduling==='selected').wake
      if(mode==='duplicate')edge.from[1]=edge.from[0]
      if(mode==='alien')edge.from[0]='reproduce'
      if(mode==='lost')wake.roles.shift()
      if(mode==='added')wake.roles.unshift('implement/mapper')
      if(mode==='premature'){wake.state='settled';delete wake.origin}
      if(mode==='origin')wake.origin=graph.events.length
      if(mode==='unrelated')wake.origin=graph.details.find(d=>d.fact==='accepted').visibleAfter
      if(mode==='wrongContext')graph.details.find(d=>d.owner==='implement/editor'&&d.context).context.sources=[]
      if(validGraph(graph))return false
    }
    return true
  }))
  await page.setViewportSize({width:360,height:800})
  await jump('Start on finding')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed two provider choices, withdrawal, settlement, source links, evidence, replay timing and narrow layout')
}

async function sharedFinding(page,change,jump){
  for(const index of [1,0]){
    await checkDependency(page,change,jump,index,'finding','mapper','editor',0)
    await page.click('[data-panel="timing"]')
    assert.equal(await page.locator('.handoffs').count(),1-index)
    assert.equal(await page.evaluate(i=>cases[i].graph.events.filter(e=>e[2]==='requested').length,index),4+index)
  }
  await jump('Shared finding')
  assert.match(await page.innerText('.eventlog'),/Finding · paired with probe/)
  await page.getByText('View paired decision',{exact:false}).click()
  assert.match(await page.innerText('.eventlog'),/base → wait/)
  await page.click('[data-panel="timing"]')
  assert.equal(await page.locator('.handoffs').count(),0)
  await jump('Peer received')
  assert.equal(await page.locator('[data-proof].verified').count(),0)
  assert.match(await page.innerText('.contexts'),/Finding · paired with probe/)
  assert.match(await page.innerText('.contexts'),/implement\/mapper/)
  if(process.env.HANDOFF_SCREENSHOT)
    await page.screenshot({path:process.env.HANDOFF_SCREENSHOT,fullPage:true})
  const at=await page.inputValue('#tracepos')
  await page.locator('.contexts [data-origin]').first().click()
  assert.ok(+await page.inputValue('#tracepos') < +at)
  await page.click('#back-request')
  assert.equal(await page.inputValue('#tracepos'),at)
  await page.click('[data-panel="timing"]')
  assert.match(await page.innerText('.handoffs'),/mapper → editor · Paired with probe · Reached request in/)
  assert.ok(await page.evaluate(()=>{
    for(const [field,value] of [['origin',1],['handoff','guard'],['fact','passed'],['value',true]]){
      const graph=structuredClone(cases[0].graph)
      graph.details.find(d=>d.handoff)[field]=value
      if(validGraph(graph))return false
    }
    return true
  }))
  await page.setViewportSize({width:360,height:800})
  await jump('Peer received')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed paired and separate findings, policy links, peer context, timing, proof and mobile layout')
}

async function competingPatches(page,jump){
  const checks=page.locator('.conditional li')
  assert.equal(await checks.count(),2)
  assert.match(await page.innerText('.join-delay'),/to supported join · Selected by the verifier/)
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  await jump('Both results held')
  assert.equal(await page.locator('.join-delay').count(),0)
  assert.equal(await page.locator('[data-proof].verified').count(),0)
  assert.equal(await page.locator('.canvas .node.held').count(),2)
  assert.equal(await page.locator('[data-panel="order"]').count(),0)
  for(const role of ['solver/inclusive','solver/endpoints']){
    const text=await checks.filter({hasText:role}).innerText()
    assert.match(text,/Result held/)
    assert.doesNotMatch(text,/admitted|passed|failed/)
  }
  if(process.env.GIT_PREVIEW_SCREENSHOT)
    await page.screenshot({path:process.env.GIT_PREVIEW_SCREENSHOT,fullPage:true})
  await jump('Regression accepted')
  assert.equal(await page.locator('[data-proof].verified').count(),1)
  await jump('Use check')
  assert.equal(await checks.filter({hasText:'check admitted'}).count(),1)
  await jump('Verified edit')
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  await jump('Superseded check')
  assert.match(await page.innerText('.eventlog'),/held result unused/)
  await page.getByText('View verified join',{exact:false}).click()
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  await page.click('#latest')
  await page.click('[data-panel="order"]')
  assert.match(await page.innerText('.orders'),/Patch 1/)
  assert.match(await page.innerText('.orders'),/Patch 2/)
  assert.equal(await page.locator('.orders .superseded').count(),1)
  assert.equal(await page.locator('.orders .passed').count(),1)
  assert.equal(await page.locator('.orders .failed').count(),0)
  assert.ok(await page.evaluate(()=>{
    const graph=cases[0].graph
    return ['value','winner','held','origin'].every(k=>{
      const g=structuredClone(graph)
      const d=g.details.find(t=>t.evidence==='superseded')
      d[k]={value:false,winner:d.candidate,held:false,origin:1}[k]
      return !validGraph(g)
    })
  }))
  assert.ok(await page.evaluate(()=>{
    const g=structuredClone(cases[0].graph)
    const [a,b]=g.details.filter(d=>d.preview==='held')
    if(!validGraph(g))return false
    a.origin=b.origin
    return !validGraph(g)
  }))
  const count=await page.evaluate(()=>{
    const slider=document.querySelector('#tracepos')
    for(let i=0;i<=Number(slider.max);i++){
      const current=document.querySelector('#tracepos')
      current.value=i
      current.dispatchEvent(new Event('change'))
      if(Number(document.querySelector('#tracepos').value)!==i)throw Error('Replay position changed')
    }
    return Number(slider.max)
  })
  await page.setViewportSize({width:360,height:800})
  await jump('Both results held')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed',count,'events, independent held results, replay and mobile view')
}

async function openingClocks(page,change,jump){
  const count=await page.locator('#controls [data-case]').count()
  for(let i=0;i<count;i++){
    await change(i)
    if(!await page.locator('#jump').getByText('Opening time',{exact:true}).count())continue
    await jump('Opening time')
    const table=page.locator('.opening-time')
    const part=await page.evaluate(i=>cases[i].graph.details.find(d=>d.openingMs).openingMs,i)
    assert.match(await table.innerText(),part.reused?/Reused proof declarations/:/Prepared proof declarations/)
    assert.match(await table.innerText(),/Start new world/)
    assert.match(await table.innerText(),/Configure policy/)
    assert.equal(await page.locator('.first-request').count(),0)
    assert.equal(await page.locator('[data-proof].verified').count(),0)
    assert.equal(await page.locator('.source-read').count(),0)
    await page.locator('#tracepos').evaluate(node=>{
      node.value=Number(node.value)-1
      node.dispatchEvent(new Event('change'))
    })
    assert.equal(await table.count(),0)
    await jump('First request')
    const request=page.locator('.first-request')
    assert.match(await request.innerText(),/Dispatch decisions/)
    if(await page.getByText('Compiled once',{exact:true}).count()){
      assert.equal(await page.locator('.compiler').count(),0)
      await jump('Plan timing')
      assert.equal(await page.locator('.compiler').count(),i%2)
      await jump('Last plan')
      assert.equal(await page.locator('.plan-time').first().locator('.compiler').count(),0)
      assert.ok(await page.evaluate(i=>{
        const graph=structuredClone(cases[i].graph)
        const [first,again]=graph.details.filter(d=>d.plannerMs)
        again.precompiled=true
        if(validGraph(graph))return false
        delete again.precompiled
        first.precompiled=1
        return !validGraph(graph)
      },i))
    }
    assert.ok(await page.evaluate(i=>{
      const {events,details}=cases[i].graph
      const first=firstRequestClock(events,details)
      const row=events[first.visibleAfter-1]
      return row[2]==='requested'&&first.at===row[0]&&first.owner===row[1]&&
        first.opening===details.find(d=>d.openingMs).ms&&first.dispatch>0&&
        Math.abs(first.opening+first.dispatch+first.other-first.at*1000)<=1&&
        firstRequestClock(events.slice(0,first.visibleAfter-1),details)===null
    },i))
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    assert.ok(await page.evaluate(i=>{
      for(const field of ['negative','overrun','type','index','extra']){
        const graph=structuredClone(cases[i].graph)
        const d=graph.details.find(d=>d.openingMs)
        if(field==='negative')d.openingMs.prepare=-1
        if(field==='overrun')d.openingMs.configure+=1000
        if(field==='type')d.openingMs.reused=0
        if(field==='index')d.visibleAfter++
        if(field==='extra')d.openingMs.source='private'
        if(validGraph(graph))return false
      }
      return true
    },i))
  }
  await change(0)
  await page.setViewportSize({width:390,height:844})
  await jump('Opening time')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await page.setViewportSize({width:1366,height:900})
  console.log('Firefox passed opening phases, rewind, malformed timings, verification and mobile layout')
}

async function gitControls(page,change,jump){
  const step=i=>page.locator('#tracepos').evaluate((node,n)=>{
    node.value=n
    node.dispatchEvent(new Event('change'))
  },i)
  assert.match(await page.innerText('.heading'),/temporary Git repository/)
  for(const [i,mode] of [[0,/New interpreter ready/],[1,/Reused interpreter/]]){
    await change(i)
    assert.match(await page.innerText('.runtime'),mode)
    assert.match(await page.innerText('.runtime'),/Included in opening search/)
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    assert.equal(await page.locator('[data-goal="implement/next"].skipped').count(),1)
    assert.match(await page.innerText('.check-delay'),/0 model requests between first patch and first check/)
    assert.match(await page.innerText('.conditional'),/Regression confirmed · check admitted/)
    await jump('Check in parallel')
    assert.equal(await page.locator('[data-proof].verified').count(),0)
    assert.match(await page.innerText('.conditional'),/Waiting for the original code/)
    assert.doesNotMatch(await page.innerText('.conditional'),/check admitted/)
    if(i===1&&process.env.GIT_PREVIEW_SCREENSHOT)
      await page.screenshot({path:process.env.GIT_PREVIEW_SCREENSHOT,fullPage:true})
    await step(0)
    assert.equal(await page.locator('.runtime').count(),0)
    await step(1)
    assert.match(await page.innerText('.runtime'),mode)
    assert.doesNotMatch(await page.innerText('.runtime'),/Included in opening search/)
    await step(2)
    assert.match(await page.innerText('.runtime'),/Included in opening search/)
    await jump('First patch')
    assert.doesNotMatch(await page.innerText('.milestones'),/First patch check/)
    await jump('Wait for probe')
    assert.match(await page.innerText('.inspect'),/Waiting for reproduce/)
    assert.equal(await page.locator('[data-proof].verified').count(),0)
    await jump('Verified edit')
    assert.match(await page.innerText('.inspect'),/passed on Patch 1/)
    const check=page.locator('.eventlog li').filter({hasText:'check admitted'}).first()
    await check.getByText('View base evidence',{exact:false}).click()
    assert.equal(await page.locator('[data-goal="reproduce"][aria-pressed=true]').count(),1)
    assert.match(await page.innerText('.eventlog li:first-child'),/Accepted check/)
    assert.match(await page.innerText('#back-request'),/Back to check/)
    await page.click('#back-request')
    assert.equal(await page.locator('[data-goal="implement/mapper"][aria-pressed=true]').count(),1)
    await check.getByText('View check start',{exact:false}).click()
    assert.equal(await page.locator('[data-proof].verified').count(),0)
    assert.equal(await page.locator('[data-check]').count(),0)
    await jump('Mapper plan')
    assert.match(await page.textContent('pre.eventlog'),/Check an alternative cause/)
  }
  assert.ok(await page.evaluate(()=>{
    const graph=structuredClone(cases[0].graph)
    const row=graph.details.find(d=>d.runtimeMs!=null)
    row.runtimeMs=1e9
    if(validGraph(graph))return false
    row.runtimeMs=1
    graph.events[row.visibleAfter-1][3]='untrusted'
    return !validGraph(graph)
  }))
  await page.setViewportSize({width:360,height:800})
  await change(1)
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  if(await page.locator('[data-case]').count()>=3){
    await change(2)
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    assert.match(await page.innerText('.milestones'),/after 1 model request ·/)
    assert.match(await page.innerText('.conditional'),/Regression confirmed · check admitted/)
    assert.equal(await page.locator('.planners').count(),0)
    await jump('Check and fix')
    assert.equal(await page.locator('[data-proof].verified').count(),0)
    assert.equal(await page.locator('.milestones').count(),0)
    await jump('Check in parallel')
    assert.match(await page.innerText('.conditional'),/Waiting for the original code/)
    await page.click('#latest')
    await page.setViewportSize({width:1366,height:900})
    if(process.env.SOLO_SCREENSHOT)await page.screenshot({path:process.env.SOLO_SCREENSHOT,fullPage:true})
  }
  if(await page.locator('[data-case]').count()>=4){
    await privateCommand(page,change,jump,3)
    await page.setViewportSize({width:360,height:800})
    await jump('Private command')
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  }
  if(await page.locator('[data-case]').count()>=7){
    await change(4)
    assert.match(await page.innerText('.deliveries'),/Reply delivery · 2 received/)
    assert.match(await page.innerText('.deliveries'),/Longest wait for a poll/)
    assert.ok(await page.evaluate(()=>{
      for(const [field,value] of [['origin',1],['handlingMs',-1],['queueMs',1e9]]){
        const graph=structuredClone(cases[4].graph)
        graph.details.find(d=>d.delivery).delivery[field]=value
        if(validGraph(graph))return false
      }
      return true
    }))
    await jump('Source lookup')
    assert.equal(await page.locator('.deliveries').count(),0)
    assert.match(await page.innerText('.source-read'),/2 files · 3 matching locations/)
    await page.click('[data-panel="context"]')
    assert.match(await page.innerText('.inspect'),/No agent context recorded/)
    await jump('Opening context')
    const links=page.locator('[data-reading]')
    // Either agent can request context first. Check prompt order per owner.
    const readingFor=owner=>page.locator('.contexts li').filter({
      has:page.locator('div:first-child > b',{hasText:owner})
    }).locator('[data-reading]')
    const reproduce=readingFor(/^reproduce$/)
    assert.equal(await links.count(),2)
    assert.match(await reproduce.innerText(),/#3 → #2/)
    assert.match(await readingFor(/^implement$/).innerText(),/#2 → #3/)
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await reproduce.click()
    assert.match(await page.innerText('.eventlog li:first-child'),/Initial lookup · 2 files · 3 matching locations · context only/)
    await page.click('#back-request')
    assert.match(await reproduce.innerText(),/#3 → #2/)
    assert.ok(await page.evaluate(()=>{
      for(const [field,value] of [['reading',1],['excerpts',[999]],['excerpts',[2,2]]]){
        const graph=structuredClone(cases[4].graph)
        graph.details.find(d=>d.context).context[field]=value
        if(validGraph(graph))return false
      }
      return true
    }))
    await page.setViewportSize({width:1366,height:900})
    await jump('Opening context')
    assert.ok(await page.locator('.contexts').evaluate(el=>el.scrollHeight<=el.clientHeight))
    if(process.env.SOURCE_SCREENSHOT)
      await page.screenshot({path:process.env.SOURCE_SCREENSHOT,fullPage:true})
    await change(5)
    assert.match(await page.innerText('.milestones'),/after 1 model request ·/)
    assert.match(await page.innerText('.source-read'),/2 files/)
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    await change(6)
    assert.match(await page.innerText('.source-read'),/Source unavailable/)
    assert.match(await page.innerText('.milestones'),/after 2 model requests ·/)
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    await page.click('[data-panel="context"]')
    assert.equal(await links.count(),0)
  }
  if(await page.locator('[data-case]').count()===8){
    await checkDependency(page,change,jump,7,'proposal','author','reviewer')
    await page.setViewportSize({width:360,height:800})
    await jump('Start on proposal')
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  }
}

async function observedRoutes(page,change,jump){
  for(const [index,first] of ['east','west'].entries()){
    await change(index)
    await jump('learn-route.lain')
    assert.match(await page.textContent('pre.eventlog'),/strategy:race-on/)
    await jump('Compare arrivals')
    const position=await page.inputValue('#tracepos')
    const row=page.locator('.eventlog li').filter({hasText:'Strategy inputs'})
    const durations=await page.evaluate(i=>cases[i].graph.details.filter(d=>d.trialInputs).map(d=>d.trialPlanMs),index)
    assert.ok(durations.length===2&&durations.every(n=>Number.isSafeInteger(n)&&n>0))
    assert.ok((await row.innerText()).includes('Planning took '+durations[0]+' ms'))
    assert.match(await row.innerText(),new RegExp(first+' arrived \\d+ ms earlier'))
    assert.match(await row.innerText(),/west · \d+ ms.*east · \d+ ms/s)
    if(index===0&&process.env.ROUTE_SCREENSHOT)await page.screenshot({path:process.env.ROUTE_SCREENSHOT,fullPage:true})
    for(const name of ['west','east']){
      await row.getByRole('button',{name:new RegExp(name)}).click()
      assert.equal(await page.locator('[data-goal="implement/'+name+'"][aria-pressed=true]').count(),1)
      assert.ok(+await page.inputValue('#tracepos') < +position)
      await page.click('#back-request')
      assert.equal(await page.inputValue('#tracepos'),position)
    }
    await jump('Start on finding')
    assert.match(await page.innerText('.inspect'),new RegExp('Started on finding from confirm '+first))
    await jump('Recheck rule')
    assert.match(await page.innerText('.inspect'),/no matched pair/)
    assert.ok((await page.innerText('.inspect')).includes('Planning took '+durations[1]+' ms'))
    await jump('Verified edit')
    assert.equal(await page.locator('[data-goal="implement/repair/apply-'+first+'"][aria-pressed=true]').count(),1)
    assert.ok(await page.evaluate(i=>{
      for(const field of ['ms','origin','count','trialPlanMs']){
        const graph=structuredClone(cases[i].graph)
        const d=graph.details.find(d=>d.trialInputs?.length)
        if(field==='count')d.trialInputs.pop()
        else if(field==='trialPlanMs')d.trialPlanMs+=10
        else d.trialInputs[0][field]=field==='ms'?0:d.visibleAfter
        if(validGraph(graph))return false
      }
      return true
    },index))
  }
  await page.setViewportSize({width:390,height:844})
  await jump('Compare arrivals')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed observed route decisions, source, both inputs, replay navigation and mobile layout')
}

async function guides(page,change,jump){
  for(const index of [0,1,2,3]){
    await change(index)
    if(index===1){
      assert.equal(await page.locator('.guide').count(),0)
      assert.equal(await page.getByText('Instructions',{exact:true}).count(),0)
      await jump('diagnose.lain')
      assert.match(await page.textContent('pre.eventlog'),/strategy:continue/)
    }else{
      await jump('Instructions')
      const guide=page.locator('.guide[open]')
      assert.match(await guide.innerText(),/Lain instructions · \d+ sections · \d+ characters/)
      assert.match(await guide.innerText(),/routing/)
      assert.doesNotMatch(await guide.innerText(),/history|revision/)
      assert.equal(await page.locator('.guide').count(),1)
      await jump('route-trials.lain')
      assert.match(await page.textContent('pre.eventlog'),/route:resume \(route:using/)
      await jump('Latest instructions')
      assert.equal((await guide.innerText()).includes('history'),index===3)
    }
    await jump('Run continuation')
    assert.match(await page.innerText('.inspect'),/Running on-wake .*no model request/)
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
  }
  assert.ok(await page.evaluate(()=>{
    for(const invalid of [null,{},[],{verification:true},{verification:0},{tools:8194},{'Unexpected text':12}]){
      const graph=structuredClone(cases[0].graph)
      graph.details.find(d=>d.context).context.guide=invalid
      if(validGraph(graph))return false
    }
    return true
  }))
  await page.setViewportSize({width:390,height:844})
  await jump('Latest instructions')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed instructions, history, original and composed source, callback, proofs and mobile layout')
}

async function outcomes(page,change,jump){
  for(const [index,decision] of [
    /Resumed on trial exit 0/,/Resumed on trial exit 1/,/Resumed on trial exit 1/,
    /no matching exit 1/,/Started on trial exit 1/].entries()){
    await change(index)
    await jump('First exit')
    assert.match(await page.innerText('.eventlog li:first-child'),index===2?/Trial result · exit 1/:/Trial result · exit 0/)
    if(index!==2)assert.doesNotMatch(await page.innerText('.eventlog'),/Trial result · exit 1/)
    const position=+await page.inputValue('#tracepos')
    await jump('Trial decision')
    assert.match(await page.innerText('.eventlog li:first-child'),decision)
    const selected=+await page.inputValue('#tracepos')
    assert.ok(selected>position)
    if(index!==3){
      await page.locator('.eventlog li:first-child [data-origin]').first().click()
      assert.match(await page.innerText('.eventlog li:first-child'),index===0?/Trial result · exit 0/:/Trial result · exit 1/)
      await page.click('#back-request')
      assert.equal(+await page.inputValue('#tracepos'),selected)
    }
    if(index===1&&process.env.OUTCOME_SCREENSHOT)
      await page.screenshot({path:process.env.OUTCOME_SCREENSHOT,fullPage:true})
    if(index!==4){
      await jump('Run continuation')
      assert.match(await page.innerText('.inspect'),/Running on-wake .*no model request/)
    }
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    if(index!==3){
      await page.click('[data-panel="timing"]')
      assert.match(await page.innerText('.feedback'),index===0?/trial exit 0 from/:/trial exit 1 from/)
    }
  }
  assert.ok(await page.evaluate(()=>{
    for(const index of [1,4])for(const field of ['fact','origin','filter','code']){
      const graph=structuredClone(cases[index].graph)
      const w=graph.details.find(d=>d.wake?.origin).wake
      const fact=graph.details.find(d=>d.visibleAfter===w.origin)
      if(field==='fact')fact.exit=0
      if(field==='code')fact.exit=true
      if(field==='origin')w.origin=graph.details.find(d=>d.exit===0).visibleAfter
      if(field==='filter')w.exit=-1
      if(validGraph(graph))return false
    }
    return true
  }))
  await page.setViewportSize({width:390,height:844})
  await jump('Trial decision')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed first exit, filtered parent and sibling, settlement, navigation, validation and mobile layout')
}

async function preparation(page,change,jump){
  const phases=page.locator('.plan-time')
  for(const index of [0,1,2]){
    await change(index)
    await jump('Plan timing')
    assert.ok(await phases.locator('div').first().isVisible())
    if(index!==2){
      await jump('Reserve sandbox')
      assert.equal(await phases.count(),0)
      await jump('Use sandbox')
      assert.equal(await phases.count(),0)
    }
    await jump('Plan timing')
    assert.equal(await phases.count(),1)
    const text=await phases.innerText()
    assert.match(text,/Wait for worker.*Prepare world.*Bind observations and history.*Load plan.*Evaluate result.*Wait for poll.*Handle result/s)
    assert.equal(text.includes('Library preparation took'),index===1)
    assert.equal(await phases.locator('.meter').count(),8)
    assert.ok(await phases.locator('.meter').evaluateAll(bars=>bars.every(bar=>{
      const box=bar.getBoundingClientRect(),fill=bar.firstElementChild.getBoundingClientRect()
      return box.width>0&&fill.height>0&&fill.top>=box.top&&fill.bottom<=box.bottom&&fill.right<=box.right+.01
    })))
    const clock=await page.evaluate(i=>cases[i].graph.details.find(d=>d.plannerMs).plannerMs,index)
    assert.ok(clock.startup>0&&clock.world>0&&clock.source>0)
    if(index===1&&process.env.PREPARE_SCREENSHOT)await page.screenshot({path:process.env.PREPARE_SCREENSHOT,fullPage:true})
    await jump('Run continuation')
    await page.click('[data-panel="timing"]')
    assert.equal(await phases.count(),1)
    await jump('Last plan')
    assert.equal(await phases.count(),2)
    assert.match(await phases.first().innerText(),/On wake.*Wait for worker.*0\.0 ms/s)
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
  }
  assert.ok(await page.evaluate(()=>{
    for(const alter of [d=>d.plannerMs.source=-1,d=>d.plannerMs.startup+=20,
      d=>delete d.plannerMs.result,d=>d.plannerMs.world='2',d=>d.preparationMs=1e9]){
      const graph=structuredClone(cases[1].graph)
      alter(graph.details.find(d=>d.plannerMs))
      if(validGraph(graph))return false
    }
    return true
  }))
  await change(3)
  assert.match(await page.innerText('.reservation'),/Unused at verification/)
  assert.equal(await phases.count(),0)
  await change(1)
  await page.setViewportSize({width:390,height:844})
  await jump('Last plan')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed reservation, phase boundaries, reuse, cancellation, invalid durations and mobile layout')
}

async function busyTeam(page,change,jump){
  for(const i of [0,1]){
    await change(i)
    await jump('Run continuation')
    const when=await page.inputValue('#tracepos')
    const activity=async()=>await page.innerText('.eventlog li:first-child')
    const label=i?/2 of 2 model slots in use/:/1 of 2 model slots in use/
    assert.match(await activity(),label)
    assert.match(await activity(),/s since evidence/)
    await page.getByRole('button',{name:/Wake signal/}).click()
    assert.ok(+await page.inputValue('#tracepos')<+when)
    await page.click('#back-request')
    assert.equal(await page.inputValue('#tracepos'),when)
    await jump('Continuation 2')
    assert.match(await activity(),label)
    assert.match(await page.innerText('[data-goal="implement/reviewer"]'),i?/running/:/done/)
    assert.match(await page.innerText('[data-goal="implement/analyst"]'),/running/)
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    assert.match(await page.innerText('[data-goal="implement/inclusive"]'),/0 calls/)
    await page.setViewportSize({width:390,height:844})
    await jump('Run continuation')
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  }
  console.log('Firefox passed full model capacity, callback timing, navigation, verification and mobile layout')
}

async function adaptiveWake(page,change,jump){
  for(const index of [0,1]){
    await change(index)
    await jump('Compare costs')
    const where=await page.inputValue('#tracepos')
    assert.match(await page.innerText('.inspect'),index?/Use saved network/:/Ask agent/)
    assert.match(await page.innerText('[data-goal="implement/both"]'),/refuted/)
    assert.match(await page.innerText('.inspect'),/Last callback \d+ ms \+ 250 ms margin · Last reply \d+ ms/)
    assert.match(await page.innerText('[data-goal="implement/analyst"]'),/running/)
    assert.equal(await page.locator('[data-goal="implement/inclusive"]').count(),0)
    await page.getByRole('button',{name:/Previous callback/}).click()
    assert.match(await page.innerText('.inspect'),/Saved next network with 250 ms margin/)
    assert.ok(+await page.inputValue('#tracepos')<+where)
    await page.click('#back-request')
    assert.equal(await page.inputValue('#tracepos'),where)
    await page.getByRole('button',{name:/Reply timing/}).click()
    assert.match(await page.innerText('.inspect'),/Reply delivery/)
    assert.ok(+await page.inputValue('#tracepos')<+where)
    await page.click('#back-request')
    assert.equal(await page.inputValue('#tracepos'),where)
    await jump('adaptive.lain')
    assert.match(await page.innerText('.inspect'),/strategy:then-if-faster/)
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    assert.match(await page.innerText('[data-goal="implement/both"]'),/pruned/)
    assert.equal(await page.locator('[data-goal="implement/inclusive"]').count(),index)
    assert.ok(await page.evaluate(i=>{
      for(const field of ['reply','origin','splitMs','replyMs','marginMs','invoke','missing']){
        const g=structuredClone(cases[i].graph)
        const d=g.details.find(row=>row.choice)
        if(field==='missing')delete d.choice
        else if(field==='invoke')d.choice.invoke=!d.choice.invoke
        else d.choice[field]+=30
        if(validGraph(g))return false
      }
      return true
    },index))
    await page.setViewportSize({width:390,height:844})
    await jump('Compare costs')
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  }
  console.log('Firefox passed timing choices, clock links, rewind, verification and mobile layout')
}

async function followUps(page,change,jump){
  await change(0)
  assert.equal(await page.getByText('Continuation 2',{exact:true}).count(),0)
  await change(1)
  await jump('Run continuation')
  assert.equal(await page.getByRole('button',{name:/Previous plan/}).count(),0)
  await jump('Continuation 2')
  const place=await page.inputValue('#tracepos')
  assert.match(await page.innerText('.inspect'),/Running on-wake .*no model request/)
  assert.match(await page.innerText('[data-goal="implement/analyst"]'),/running/)
  assert.equal(await page.locator('[data-goal="implement/inclusive"]').count(),0)
  await page.getByRole('button',{name:/Previous plan/}).click()
  assert.match(await page.innerText('.inspect'),/Saved next network/)
  assert.ok(+await page.inputValue('#tracepos') < +place)
  await page.click('#back-request')
  assert.equal(await page.inputValue('#tracepos'),place)
  await jump('chain.lain')
  assert.match(await page.innerText('.inspect'),/strategy:then/)
  await jump('Verified edit')
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  assert.match(await page.innerText('[data-goal="implement/inclusive"]'),/0 calls/)
  assert.ok(await page.evaluate(()=>{
    for(const action of ['skip','missing','reuse','detached']){
      const graph=structuredClone(cases[1].graph)
      const [first,second]=graph.details.filter(d=>d.resume)
      const middle=graph.details.find(d=>d.armed&&d.resumed)
      if(action==='skip')second.resume.origin=first.resume.origin
      if(action==='missing')delete middle.armed
      if(action==='reuse')middle.resumed.origin=second.visibleAfter
      if(action==='detached')delete middle.resumed
      if(validGraph(graph))return false
    }
    return true
  }))
  await change(2)
  await jump('Verified edit')
  assert.equal(await page.locator('[data-goal="implement/inclusive"]').count(),0)
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  await page.setViewportSize({width:390,height:844})
  await change(1)
  await jump('Continuation 2')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed chained wake links, rewind, invalid history, spent grant, verified edit and mobile layout')
}

async function continuations(page,change,jump){
  await change(0)
  await jump('Run continuation')
  const activation=await page.inputValue('#tracepos')
  assert.match(await page.innerText('.inspect'),/Running on-wake .*no model request/)
  assert.match(await page.innerText('[data-goal="implement/analyst"]'),/running/)
  assert.equal(await page.locator('[data-goal="implement/correct"]').count(),0)
  if(process.env.RESUME_SCREENSHOT)await page.screenshot({path:process.env.RESUME_SCREENSHOT,fullPage:true})
  for(const name of [/Original plan/,/Wake signal/]){
    await page.getByRole('button',{name}).click()
    assert.ok(+await page.inputValue('#tracepos') < +activation)
    if(name.test('Original plan'))assert.match(await page.innerText('.inspect'),/Saved on-wake/)
    await page.click('#back-request')
    assert.equal(await page.inputValue('#tracepos'),activation)
  }
  await jump('Verified edit')
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  assert.ok(await page.evaluate(()=>{
    for(const override of [{origin:0},{wake:1},{sources:[]},{sources:[999]}]){
      const graph=structuredClone(cases[0].graph)
      Object.assign(graph.details.find(d=>d.resume).resume,override)
      if(validGraph(graph))return false
    }
    return true
  }))
  for(const [index,first] of [[1,'sample'],[2,'analyst'],[3,'sample']]){
    await change(index)
    await jump('Compare arrivals')
    assert.match(await page.innerText('.inspect'),new RegExp(first+' arrived \\d+ ms earlier'))
    if(index===3){
      assert.equal(await page.getByText('Run continuation',{exact:true}).count(),0)
    }else{
      assert.match(await page.innerText('.inspect'),/Reused the isolated network/)
      await jump('continue-work.lain')
      assert.match(await page.innerText('.inspect'),/event:race-by/)
    }
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    assert.match(await page.innerText('[data-goal="implement/correct"]'),index===2?/1 call/:/0 calls/)
  }
  await change(0)
  await page.setViewportSize({width:390,height:844})
  await jump('Run continuation')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed early activation, origin links, arrival orders, source, replay, invalid references and mobile layout')
}

async function directJobs(page,change,jump){
  await change(0)
  await jump('Model plan')
  assert.match(await page.innerText('.inspect'),/network \[task label\] task/)
  assert.equal(await page.getByText('Tool jobs',{exact:true}).count(),0)
  await change(1)
  await jump('Tool plan')
  assert.match(await page.innerText('.inspect'),/race schedule:using/)
  await jump('Tool jobs')
  const tools=page.locator('.node').filter({hasText:'Tool ·'})
  assert.equal(await tools.count(),2)
  assert.equal(await tools.filter({hasText:'0 calls'}).count(),2)
  assert.equal(await tools.filter({hasText:'running'}).count(),2)
  await jump('Result received')
  assert.equal(await page.locator('[data-goal="implement/fix"][aria-pressed=true]').count(),1)
  assert.equal(await tools.filter({hasText:'running'}).count(),1)
  const received=await page.inputValue('#tracepos')
  const origin=page.locator('.contexts [data-origin]').first()
  assert.match(await origin.innerText(),/Trial result.*implement\/upper/s)
  if(process.env.TOOL_SCREENSHOT)await page.screenshot({path:process.env.TOOL_SCREENSHOT,fullPage:true})
  await origin.click()
  assert.ok(+await page.inputValue('#tracepos') < +received)
  assert.equal(await page.locator('[data-goal="implement/upper"][aria-pressed=true]').count(),1)
  await page.click('#back-request')
  assert.equal(await page.inputValue('#tracepos'),received)
  await jump('Verified edit')
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  assert.ok(await page.evaluate(()=>{
    const graph=structuredClone(cases[1].graph)
    const job=graph.nodes.find(n=>n.execution==='tool')
    delete job.execution
    if(validGraph(graph))return false
    job.execution='tool'
    graph.events.find(e=>e[1]===job.id&&e[2]==='launched')[2]='requested'
    return !validGraph(graph)
  }))
  for(const [index,first,direct] of [[2,'sample',true],[3,'analyst',false]]){
    await change(index)
    await jump('Compare arrivals')
    assert.match(await page.innerText('.inspect'),new RegExp(first+' arrived \\d+ ms earlier'))
    assert.equal(await tools.count(),direct?2:1)
    if(direct&&process.env.LEARN_SCREENSHOT)await page.screenshot({path:process.env.LEARN_SCREENSHOT,fullPage:true})
    await jump('choose-work.lain')
    assert.match(await page.innerText('.inspect'),/strategy:race-on/)
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    assert.match(await page.innerText('[data-goal="implement/correct"]'),direct?/0 calls/:/1 call/)
  }
  await change(1)
  await page.setViewportSize({width:390,height:844})
  await jump('Result received')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed direct jobs, source, parallel start, evidence, replay, invalid calls and mobile layout')
}

async function repairDecisions(page,change,jump){
  await change(0)
  assert.equal(await page.getByText('Defer repair',{exact:true}).count(),0)
  for(const index of [1,2,3]){
    await change(index)
    await jump('Defer repair')
    assert.match(await page.innerText('.inspect'),/Repair of Patch 1 deferred · Patch 2 awaiting check 1 · 1500 ms from refutation/)
    const position=await page.inputValue('#tracepos')
    if(index===1&&process.env.REPAIR_SCREENSHOT)await page.screenshot({path:process.env.REPAIR_SCREENSHOT,fullPage:true})
    await page.getByRole('button',{name:/View refutation/}).click()
    assert.ok(+await page.inputValue('#tracepos') < +position)
    await page.click('#back-request')
    assert.equal(await page.inputValue('#tracepos'),position)
    await page.getByRole('button',{name:/View competing check/}).click()
    assert.ok(+await page.inputValue('#tracepos') < +position)
    assert.match(await page.innerText('.orders'),/Patch 2/)
    await page.click('#back-request')
    assert.equal(await page.inputValue('#tracepos'),position)
    if(index===1)assert.equal(await page.getByText('Resume repair',{exact:true}).count(),0)
    else {
      await jump('Resume repair')
      assert.ok(+await page.inputValue('#tracepos') > +position)
    }
    await jump('Verified edit')
    assert.ok(await page.evaluate(i=>{
      for(const field of ['origin','rival','slots','limitMs']){
        const graph=structuredClone(cases[i].graph)
        const d=graph.details.find(d=>d.repair)
        d.repair[field]=({origin:d.visibleAfter,rival:d.candidate,slots:[99],limitMs:0})[field]
        if(validGraph(graph))return false
      }
      return true
    },index))
  }
  await page.setViewportSize({width:390,height:844})
  await jump('Defer repair')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed repair deferral, evidence navigation, recovery, rival validation and mobile layout')
}

async function soloStartup(page,change,jump){
  await change(0)
  await jump('Plan timing')
  assert.match(await page.innerText('.resources'),/1 author · 8 graph actors · 3 tool slots/)
  assert.match(await page.innerText('.resources'),/on demand/)
  assert.match(await page.innerText('.planners'),/New/)
  await change(1)
  await jump('Reserve sandbox')
  assert.match(await page.innerText('.reservation'),/Waiting for a plan/)
  assert.match(await page.innerText('.resources'),/after 1.00s/)
  const at=await page.inputValue('#tracepos')
  await page.click('[data-reservation]')
  assert.ok(+await page.inputValue('#tracepos')<+at)
  assert.equal(await page.locator('[data-panel="context"][aria-pressed=true]').count(),1)
  assert.equal(await page.locator('[data-reservation]').count(),0)
  assert.match(await page.innerText('#back-request'),/Back to reservation/)
  await page.click('#back-request')
  assert.equal(await page.inputValue('#tracepos'),at)
  assert.equal(await page.locator('.planners').count(),0)
  await jump('Plan timing')
  assert.match(await page.innerText('.reservation'),/Used · /)
  assert.match(await page.innerText('.plan-time'),/Library preparation took/)
  assert.equal(await page.locator('[data-goal="solver/rival"]').count(),1)
  assert.ok(await page.evaluate(()=>{
    const graph=structuredClone(cases[1].graph)
    const trigger=graph.details.find(d=>d.reservationOrigin)
    const setup=graph.details.find(d=>d.resources)
    trigger.reservationOrigin--
    if(validGraph(graph))return false
    trigger.reservationOrigin++
    setup.resources.delayMs=100000
    if(validGraph(graph))return false
    setup.resources.delayMs=1000
    setup.resources.authors=9
    if(validGraph(graph))return false
    setup.resources.authors=1
    return validGraph(graph)
  }))
  await change(2)
  assert.equal(await page.locator('.reservation').count(),0)
  assert.match(await page.innerText('.resources'),/Prepare the planner library/)
  await change(3)
  assert.match(await page.innerText('.reservation'),/Unused at verification/)
  assert.equal(await page.locator('.planners').count(),0)
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  await page.setViewportSize({width:390,height:844})
  await jump('Reserve sandbox')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed solo reservation, request navigation, planner startup, unused worker, forged evidence and mobile layout')
}

async function soloTools(page,change,jump){
  await change(0)
  await jump('Check and plan')
  assert.match(await page.innerText('.timing .check-plan'),/probe \+ split/)
  await jump('solo.lain')
  assert.match(await page.innerText('.inspect'),/strategy:revise/)
  await jump('Run continuation')
  assert.match(await page.innerText('.inspect'),/0 of 1 model slot in use/)
  assert.match(await page.innerText('[data-goal="solver/rival"]'),/running/)
  assert.equal(await page.evaluate(()=>cases[0].graph.events.filter(e=>e[2]==='requested').length),1)
  await jump('Verified edit')
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  await change(1)
  await jump('Repair context')
  assert.match(await page.locator('[data-origin]').filter({hasText:'Refutation'}).first().innerText(),/solver\/both/)
  await change(2)
  await page.setViewportSize({width:390,height:844})
  await jump('Return to author')
  assert.match(await page.innerText('.inspect'),/Returned to author/)
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  const returned=+await page.inputValue('#tracepos')
  await page.getByText('View invocation',{exact:false}).first().click()
  assert.ok(+await page.inputValue('#tracepos')<returned)
  assert.ok(await page.evaluate(()=>{
    const graph=structuredClone(cases[0].graph)
    graph.details.find(d=>d.resumed).resumed.returned=true
    return !validGraph(graph)
  }))
  console.log('Firefox passed paired planning, solo wake, repair evidence, return, replay links and mobile layout')
}

async function questionTests(page,change,jump){
  for(const [index,name] of ['add','flip','reverse','halve'].entries()){
    await change(index)
    await jump('Question 1')
    const offers=page.locator('.inspect .prediction span')
    assert.deepEqual(await offers.allTextContents(),['wide · 3','negative · 3','singleton · 2 · selected'])
    assert.match(await page.innerText('.inspect'),/probe:binary/)
    assert.equal(await page.locator('[data-goal="implement/'+name+'"]').count(),0)
    await jump('Predictions 1')
    assert.equal(await page.locator('.hypotheses b').first().innerText(),'Hypotheses · 4 → 2')
    await jump('Question 2')
    assert.equal(await page.locator('.canvas path[stroke="#14765c"][stroke-dasharray="5 4"]').count(),1)
    assert.deepEqual(await offers.allTextContents(),index<2?
      ['wide · 2','negative · 1 · selected']:['wide · 1 · selected','negative · 2'])
    await page.setViewportSize({width:390,height:844})
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await jump('Predictions 2')
    const latest=page.locator('.hypotheses').first()
    assert.equal(await latest.locator('b').innerText(),'Hypotheses · 4 → 1')
    assert.equal(await latest.locator('.prediction').last().locator('.fits').innerText(),'H'+(index+1)+' fits')
    await page.locator('[data-goal="implement/'+name+'"].node').click()
    assert.match(await page.innerText('.goal-needs'),/Policy used evidence from singleton and (negative|wide)/)
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    await page.setViewportSize({width:1366,height:900})
  }
  console.log('Firefox passed adaptive question costs, choices, hypotheses, evidence, proof and mobile checks')
}

async function hypothesisTests(page,change,jump){
  const row=page.locator('.eventlog li:first-child')
  const counts=[[2,1],[1],[2,1],[2,1],[1],[0],[1]]
  const winners=[1,1,2,2,3,0,1]
  for(const [index,steps] of counts.entries()){
    await change(index)
    await jump('diagnostics.lain')
    assert.match(await page.innerText('.inspect'),/strategy:screen/)
    await jump('Run continuation')
    assert.equal(await page.locator('.hypotheses').count(),0)
    for(const [i,n] of steps.entries()){
      await jump('Predictions '+(i+1))
      const results=row.locator('.hypotheses')
      assert.equal(await results.locator('b').innerText(),'Hypotheses · 3 → '+n)
      const round=results.locator('.prediction').last()
      const evidence=n===1&&![3,5].includes(index)?i+1:0
      assert.equal(await page.locator('.canvas path[stroke="#14765c"][stroke-dasharray="5 4"]').count(),evidence)
      assert.equal(await round.locator('.fits').count(),n)
      assert.equal(await round.locator('.conflicts').count(),(i===0?3:steps[i-1])-n)
      if(n===1)assert.equal(await round.locator('.fits').innerText(),'H'+winners[index]+' fits')
      if(n===2)assert.match(await row.innerText(),/Continued watch/)
      if(n===0||index===3&&i===1)assert.match(await row.innerText(),/Returned to author/)
      const before=await page.inputValue('#tracepos')
      await round.getByRole('button').click()
      assert.ok(+await page.inputValue('#tracepos')<+before)
      assert.match(await row.innerText(),/Trial result · exit/)
      await page.click('#back-request')
      assert.equal(await page.inputValue('#tracepos'),before)
    }
    await page.setViewportSize({width:390,height:844})
    await jump('Predictions '+steps.length)
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    if(index===2){
      await page.click('[data-goal="implement/rethink"].node')
      assert.match(await page.innerText('.goal-needs'),/Policy used evidence from offset and direction/)
    }
    if(index===6){
      await jump('Learn 2')
      assert.match(await row.innerText(),/Learned from adjust · Refutation/)
      await row.getByRole('button',{name:'Cited observation'}).click()
      await row.getByRole('button',{name:'Backjump receipt'}).click()
      await row.getByRole('button',{name:'Failed check'}).click()
    }
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    await page.setViewportSize({width:1366,height:900})
  }
  assert.ok(await page.evaluate(()=>{
    for(const k of ['empty','duplicate','wrong','type','width','text','late','oversize','status']){
      const graph=structuredClone(cases[0].graph)
      const d=graph.details.find(d=>d.hypotheses?.length===2)
      const [a,b]=d.hypotheses
      if(k==='empty')d.hypotheses=[]
      if(k==='duplicate')b.origin=a.origin
      if(k==='wrong')a.origin=d.visibleAfter
      if(k==='type')a.results[0]=true
      if(k==='width')b.results.pop()
      if(k==='text')a.title="untrusted"
      if(k==='late')graph.details.find(v=>v.resume).hypotheses=d.hypotheses
      if(k==='oversize')a.results.push(...Array(11).fill(-1))
      if(k==='status')b.results[0]=2
      if(validGraph(graph))return false
    }
    return true
  }))
  console.log('Firefox passed prediction order and identity, narrowing, navigation, refutation, proofs, rejection and mobile layout')
}

async function conditionalTools(page,change,jump){
  const row=page.locator('.eventlog li:first-child')
  const absent=async label=>assert.equal(await page.locator('#jump button').filter({hasText:label}).count(),0)
  for(const [index,name] of ['immediate','callback','hedge','hedge','hedge'].entries()){
    await change(index)
    await jump(name+'.lain')
    assert.match(await page.innerText('.inspect'),index===1?/define on-wake/:/schedule:hedge/)
    if(index===1){
      await absent('Release tool')
      await absent('First match')
    }else{
      await jump('First match')
      if(index===0)assert.match(await row.innerText(),/Wait elapsed · Tool selected · 0 ms measured limit/)
      else{
        assert.match(await row.innerText(),/Waiting for evidence · Tool deferred · \d+ ms measured limit/)
        assert.match(await page.innerText('.goal-needs'),/ms from first match/)
        assert.equal(await page.locator('.canvas path[stroke="#14765c"]').count(),1)
        assert.equal(await page.locator('.canvas path[stroke="#7055ae"]').count(),1)
      }
      if(index===4)await absent('Release tool')
      else{
        await jump('Release tool')
        assert.match(await page.innerText('[data-goal="solver/combine"].node'),/Tool · selected/i)
        const before=await page.inputValue('#tracepos')
        assert.match(await row.innerText(),index===2?/All providers matched · Tool selected/:/Wait elapsed · Tool selected/)
        assert.equal(await page.locator('.canvas path[stroke="#14765c"]').count(),index===2?2:1)
        for(const label of ['Timing sample','Signal · endpoint',...(index===2?['Signal · order']:[])]){
          await row.getByRole('button',{name:label}).click()
          assert.ok(+await page.inputValue('#tracepos')<+before)
          assert.match(await row.innerText(),label==='Timing sample'?/Trial result/:/Refutation/)
          await page.click('#back-request')
          assert.equal(await page.inputValue('#tracepos'),before)
        }
      }
    }
    await page.setViewportSize({width:390,height:844})
    if(index===4)await absent('Launch delay')
    else{
      await jump('Launch delay')
      const detail=await page.innerText('.reactions')
      assert.match(detail,/endpoint → combine · .* from trigger to launch/)
      assert.match(detail,index===1?/in callback/:/Queued in advance/)
      assert.equal(detail.includes('from final match'),index===2)
    }
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    await page.setViewportSize({width:1366,height:900})
  }
  assert.ok(await page.evaluate(()=>{
    for(const key of ['missing','duplicate','wrong-source','cap','sample','order','waiting','early','provider']){
      const graph=structuredClone(cases[2].graph)
      const release=graph.details.find(d=>d.gate?.state==='matched')
      const gate=release.gate
      const wait=graph.details.find(d=>d.gate?.sources.length===1)
      if(key==='missing')delete release.gate
      if(key==='duplicate')gate.sources[1]=gate.sources[0]
      if(key==='wrong-source')gate.sources[0]=gate.sample
      if(key==='cap')gate.graceMs+=5
      if(key==='sample')delete gate.sample
      if(key==='order')gate.sources.reverse()
      if(key==='waiting')gate.state='waiting'
      if(key==='early')wait.gate.state='expired'
      if(key==='provider')gate.roles.pop()
      if(validGraph(graph))return false
    }
    return true
  }))
  console.log('Firefox passed queued and callback repairs, signals, both dependencies, timing, validation, mobile and proofs')
}

async function continuedWatches(page,change,jump){
  await change(0)
  await jump('await.lain')
  assert.match(await page.innerText('.inspect'),/define wait-for-peer true/)
  assert.match(await page.innerText('.inspect'),/strategy:await/)
  const row=page.locator('.eventlog li:first-child')
  for(const [index,name] of ['order','endpoint','order'].entries()){
    await change(index)
    await jump('Run continuation')
    assert.doesNotMatch(await page.innerText('.inspect'),/Continued watch/)
    await jump('Continue watch')
    const plan=await page.inputValue('#tracepos')
    assert.ok((await row.innerText()).includes('Continued watch on '+name))
    assert.doesNotMatch(await row.innerText(),/Returned to author/)
    await jump('Watch result')
    const selected=await page.inputValue('#tracepos')
    if(index===2){
      assert.match(await row.innerText(),/Follow-up deferred for Patch/)
      assert.equal(await page.locator('#jump button').filter({hasText:'Continuation 2'}).count(),0)
    }else{
      assert.match(await row.innerText(),index===0?/Arrived during planning/:/Arrived after planning/)
      await row.getByRole('button',{name:'View evidence'}).click()
      assert.equal(+await page.inputValue('#tracepos')<+plan,index===0)
      assert.match(await row.innerText(),/Refutation/)
      await page.click('#back-request')
      assert.equal(await page.inputValue('#tracepos'),selected)
      await jump('Feedback time')
      assert.match(await page.innerText('.feedback'),/Continued watch · .* while planning/)
      assert.match(await page.innerText('.revisions'),new RegExp(name+' → combine'))
      await jump('Learn 2')
      assert.ok((await row.innerText()).includes('Learned from '+name))
      await jump('Watch result')
    }
    await row.getByRole('button',{name:'Watch plan'}).click()
    assert.equal(await page.inputValue('#tracepos'),plan)
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
    await page.setViewportSize({width:390,height:844})
    await jump('Watch result')
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  }
  assert.ok(await page.evaluate(()=>{
    for(const key of ['duplicate','foreign','missing','expanded','previous','unarmed','false-settlement']){
      const graph=structuredClone(cases[0].graph)
      const plan=graph.details.find(d=>d.resumed?.carried)
      const wake=graph.details.find(d=>d.wake?.carried).wake
      if(key==='duplicate')plan.resumed.carried.push(...plan.resumed.carried)
      if(key==='foreign')plan.resumed.carried=['solver/combine']
      if(key==='missing')delete wake.carried
      if(key==='expanded')wake.roles.push('solver/endpoint')
      if(key==='previous')wake.origin=plan.learnedFrom
      if(key==='unarmed')delete plan.armed
      if(key==='false-settlement'){delete wake.origin;wake.state='settled'}
      if(validGraph(graph))return false
    }
    return true
  }))
  console.log('Firefox passed continued watches, arrival order, evidence, replay links, timing, rejection, mobile and proofs')
}

async function parallelLearning(page,change,jump){
  await change(0)
  await jump('combine.lain')
  assert.match(await page.innerText('.inspect'),/strategy:learn-each/)
  await jump('Learn 1')
  const row=page.locator('.eventlog li:first-child')
  const revision=+await page.inputValue('#tracepos')
  for(const name of ['endpoint','order']){
    assert.ok((await row.innerText()).includes('Learned from '+name+' · Refutation'))
    await row.getByRole('button',{name:'Cited observation · '+name}).click()
    assert.ok(+await page.inputValue('#tracepos')<revision)
    assert.match(await row.innerText(),/Refutation · Patch/)
    await row.getByRole('button',{name:'Backjump receipt'}).click()
    assert.match(await row.innerText(),/refuted · Returned to World/)
    await row.getByRole('button',{name:'Failed check'}).click()
    assert.match(await row.innerText(),/failed on Patch/)
    await jump('Learn 1')
  }
  assert.ok(await page.evaluate(()=>{
    for(const ids of [[],[1],[1,1],[true,5],[1,999]]){
      const graph=structuredClone(cases[0].graph)
      const d=graph.details.find(d=>d.learnedFrom)
      const actual=d.learnedFrom[0]
      d.learnedFrom=ids.map(x=>x===1?actual:x)
      if(validGraph(graph))return false
    }
    return true
  }))
  await page.setViewportSize({width:390,height:844})
  for(const [index,count] of [2,1,1,1,0].entries()){
    await change(index)
    assert.equal(await page.locator('#jump button').filter({hasText:'Feedback time'}).count(),Number(count>0))
    if(count){
      await jump('Feedback time')
      assert.equal(await page.locator('.revisions li').count(),count)
      const feedback=await page.innerText('.revisions')
      assert.match(feedback,/→ combine · .* to start · .* in callback/)
      assert.equal(feedback.includes('1 check pending'),count===1)
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      await jump('Learn 1')
      assert.equal(await row.getByRole('button',{name:/Cited observation/}).count(),count)
    }
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
  }
  await change(5)
  await jump('serial.lain')
  assert.match(await page.innerText('.inspect'),/define parallel false/)
  await jump('Feedback time')
  assert.equal(await page.locator('.revisions li').count(),2)
  const serial=await page.innerText('.revisions')
  assert.match(serial,/endpoint → order/)
  assert.match(serial,/order → combine/)
  assert.doesNotMatch(serial,/check pending/)
  await jump('Learn 1')
  assert.doesNotMatch(await page.innerText('.inspect'),/Learned from order/)
  await jump('Learn 2')
  assert.match(await row.innerText(),/Learned from order/)
  await jump('Verified edit')
  assert.equal(await page.locator('[data-proof].verified').count(),2)
  console.log('Firefox passed parallel and serial revisions, each citation and backjump, launch timing, pending checks, mobile and proofs')
}

async function policyMemory(page,change,jump){
  await change(0)
  await jump('recursive.lain')
  assert.match(await page.innerText('.inspect'),/strategy:learn-with/)
  await jump('Learn 2')
  const latest=await page.innerText('.eventlog li:first-child')
  assert.match(latest,/Learned from minus · Refutation · Patch 2 · Check 1 · Attempt 2/)
  assert.doesNotMatch(latest,/Returned to author/)
  assert.equal(await page.evaluate(()=>cases[0].graph.events.filter(e=>e[2]==='requested').length),1)
  assert.equal(await page.locator('#jump button').filter({hasText:'Inherit'}).count(),0)
  await change(1)
  await jump('remember.lain')
  assert.match(await page.innerText('.inspect'),/strategy:except/)
  await jump('Inherit 2')
  const plan=+await page.inputValue('#tracepos')
  assert.match(await page.innerText('.eventlog li:first-child'),/Inherited revision/)
  await page.getByText('Source of revision',{exact:false}).first().click()
  const lesson=+await page.inputValue('#tracepos')
  assert.ok(lesson<plan)
  assert.match(await page.innerText('.eventlog li:first-child'),/Returned to author.*Learned from minus · Refutation/)
  await page.getByText('Cited observation',{exact:false}).first().click()
  assert.ok(+await page.inputValue('#tracepos')<lesson)
  assert.match(await page.innerText('.eventlog li:first-child'),/Refutation · Patch 2/)
  await page.click('#back-request')
  assert.equal(+await page.inputValue('#tracepos'),lesson)
  await page.getByText('Cited observation',{exact:false}).first().click()
  await page.getByText('Backjump receipt',{exact:false}).first().click()
  assert.match(await page.innerText('.eventlog li:first-child'),/Check 1 · Attempt 2 refuted · Returned to World/)
  await page.locator('.eventlog li:first-child').getByRole('button',{name:'Failed check'}).click()
  assert.match(await page.innerText('.eventlog li:first-child'),/Check 1 · Attempt 2 failed on Patch 2/)
  await jump('Learn 1')
  assert.match(await page.innerText('.eventlog li:first-child'),/Learned from plus · Refutation · Patch 1 · Check 1 · Attempt 1/)
  assert.doesNotMatch(await page.innerText('.inspect'),/Learned from minus/)
  assert.ok(await page.evaluate(()=>{
    for(const field of ['evidence','prior','ops']){
      const graph=structuredClone(cases[1].graph)
      const first=graph.details.find(d=>d.learnedFrom)
      if(field==='evidence')first.learnedFrom=first.visibleAfter
      if(field==='prior')graph.details.findLast(d=>d.inheritedFrom).inheritedFrom=first.visibleAfter
      if(field==='ops')delete first.retainedOps
      if(validGraph(graph))return false
    }
    return true
  }))
  await page.setViewportSize({width:390,height:844})
  for(const [index,count] of [2,2,1,0].entries()){
    await change(index)
    assert.equal(await page.locator('#jump button').filter({hasText:/^Learn /}).count(),count)
    if(count)await jump('Learn '+count)
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
  }
  console.log('Firefox passed direct repair, cited failures, inherited revisions, navigation, mobile and proofs')
}

async function contrast(page,change,jump){
  for(const [index,code] of [0,2,0].entries()){
    await change(index)
    await jump('contrast.lain')
    assert.match(await page.innerText('.inspect'),/strategy:advance/)
    await jump('Shared observation')
    const text=await page.innerText('.eventlog li:first-child')
    assert.ok(text.includes('Shared observation · Trial result · exit '+code))
    assert.match(text,/Retained source · load/)
    assert.equal(text.includes('→ rewrite'),index===1)
    const link=page.locator('.eventlog li:first-child [data-origin]').filter({hasText:'sample'})
    assert.equal(await link.count(),1)
    const before=await page.inputValue('#tracepos')
    await link.click()
    assert.ok(+await page.inputValue('#tracepos')<+before)
    assert.ok((await page.innerText('.eventlog li:first-child')).includes('Trial result · exit '+code))
    await page.click('#back-request')
    assert.equal(await page.inputValue('#tracepos'),before)
    await jump('Verified edit')
    assert.equal(await page.locator('[data-proof].verified').count(),2)
  }
  await jump('Retained revision')
  assert.match(await page.innerText('.eventlog li:first-child'),/Retained source · load → rewrite/)
  assert.ok(await page.evaluate(()=>{
    for(const field of ['op','origin','ms']){
      const graph=structuredClone(cases[2].graph)
      const d=graph.details.find(v=>v.trialInputs)
      if(field==='op')d.retainedOps.push('tell')
      if(field==='origin')d.trialInputs[1].origin=d.visibleAfter
      if(field==='ms')d.trialInputs[0].ms++
      if(validGraph(graph))return false
    }
    return true
  }))
  await page.setViewportSize({width:390,height:844})
  await jump('Shared observation')
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log('Firefox passed common observation, source lineage, revised plan, proof, navigation and mobile layout')
}

async function verify(){
  const browser=await firefox.launch()
  try {
    const page=await browser.newPage({viewport:{width:1366,height:900}})
    const errors=[]
    page.setDefaultTimeout(5000)
    page.on('pageerror',err=>errors.push(err.message))
    await page.goto(file.startsWith('http')?file:pathToFileURL(file).href)
    if(await page.locator('#controls').count()){
      const jump=label=>page.locator('#jump').getByRole('button',{name:label,exact:true}).click()
      const change=i=>page.click('[data-case="'+i+'"]')
      if(await page.getByText('Doubled distance',{exact:true}).count()){
        await questionTests(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Two readings',{exact:true}).count()){
        await hypothesisTests(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Queued repair',{exact:true}).count()){
        await conditionalTools(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('During planning',{exact:true}).count()){
        await continuedWatches(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Two failures',{exact:true}).count()){
        await parallelLearning(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Recursive repair',{exact:true}).count()){
        await policyMemory(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Reversed bounds',{exact:true}).count()){
        await contrast(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Prepare during reply',{exact:true}).count()){
        await soloStartup(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('One reply',{exact:true}).count()){
        await soloTools(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Independent callback',{exact:true}).count()){
        await busyTeam(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Fast reply',{exact:true}).count()){
        await adaptiveWake(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Saved repair',{exact:true}).count()){
        await followUps(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Compiled once',{exact:true}).count()||
         await page.getByText('Linked modules',{exact:true}).count()||
         await page.getByText('Rebuild declarations',{exact:true}).count()||
         await page.getByText('Two readers',{exact:true}).count()&&!await page.getByText('Cold interpreter',{exact:true}).count()){
        await openingClocks(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Cold interpreter',{exact:true}).count()&&
         await page.locator('#jump').getByText('Opening time',{exact:true}).count())
        await openingClocks(page,change,jump)
      if(await page.getByText('Composed route',{exact:true}).count()){
        await guides(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Wait for exit',{exact:true}).count()){
        await outcomes(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Prepared library',{exact:true}).count()){
        await preparation(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Early result',{exact:true}).count()){
        await continuations(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Direct tools',{exact:true}).count()){
        await directJobs(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Bounded repair',{exact:true}).count()){
        await repairDecisions(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('East first',{exact:true}).count()){
        await observedRoutes(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.getByText('Either diagnosis',{exact:true}).count()){
        await alternativeProviders(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.locator('[data-case]').count()===2&&await page.getByText('Share and check',{exact:true}).count()){
        await sharedFinding(page,change,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.locator('[data-case]').count()===1&&await page.getByText('Competing patches',{exact:true}).count()){
        await competingPatches(page,jump)
        assert.deepEqual(errors,[])
        return
      }
      if(await page.locator('.heading').getByText(/temporary Git repository/).count()){
        await gitControls(page,change,jump)
        assert.deepEqual(errors,[])
        console.log('Firefox passed',await page.locator('[data-case]').count(),'Git controls, interpreter timing, deferred verification, skipped editor, mapper source and mobile layout')
        return
      }
      const count=await page.locator('[data-case]').count()
      assert.equal(count,33)
      assert.equal(await page.locator('[data-goal="grade"]').count(),0)
      await jump('Repair context')
      const request=await page.inputValue('#tracepos')
      const refutation=page.locator('[data-origin]').filter({hasText:'Refutation'}).first()
      assert.match(await refutation.innerText(),/implement\/early/)
      assert.equal(await page.locator('[data-goal="implement/slow"].running').count(),1)
      assert.match(await page.innerText('.contexts'),/1 accepted check/)
      if(process.env.CONTEXT_SCREENSHOT)await page.screenshot({path:process.env.CONTEXT_SCREENSHOT})
      await refutation.click()
      assert.ok(+await page.inputValue('#tracepos') < +request)
      assert.equal(await page.locator('[data-goal="implement/early"][aria-pressed=true]').count(),1)
      assert.match(await page.innerText('.inspect'),/Shared · Refutation/)
      await page.click('#back-request')
      assert.equal(await page.inputValue('#tracepos'),request)
      assert.equal(await page.locator('[data-panel="context"][aria-pressed=true]').count(),1)
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[0].graph)
        const item=graph.details.find(d=>d.context)
        item.context.sources=[graph.events.length]
        return validGraph(graph)
      }),false)
      await jump('Backjump')
      assert.equal(await page.locator('[data-proof].repair').count(),1)
      assert.match(await page.innerText('.inspect'),/Returned to World/)
      await jump('Prune')
      assert.match(await page.innerText('.inspect'),/Patch 1 pruned/)
      assert.equal(await page.locator('[data-goal="implement/early"].pruned').count(),1)
      assert.equal(await page.locator('[data-goal="architect"].running').count(),1)
      await page.click('#latest')
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      await change(1)
      assert.equal(await page.locator('[data-goal="implement/slow"].cancelled').count(),1)
      await change(2)
      assert.equal(await page.locator('[data-proof="solver"].verified').count(),2)
      assert.match(await page.innerText('.obligations'),/1 model slot/)
      await page.click('[data-panel="source"]')
      await page.getByText('Scheduling and feedback',{exact:true}).click()
      assert.match(await page.textContent('pre.auxcode'),/swe:deliver/)
      await change(3)
      await jump('schedule.lain')
      assert.match(await page.textContent('pre.eventlog'),/schedule:during/)
      await page.click('#latest')
      await page.click('[data-goal="implement/probe"]')
      await page.click('[data-panel="evidence"]')
      assert.match(await page.innerText('.inspect'),/Scheduled · open · priority 0/)
      await change(4)
      await jump('revise.lain')
      assert.match(await page.textContent('pre.eventlog'),/strategy:fork/)
      await jump('refine.lain')
      assert.match(await page.textContent('pre.eventlog'),/strategy:prior/)
      await page.click('#latest')
      await page.click('#traceplay')
      await page.waitForFunction(()=>+document.querySelector('#tracepos').value<+document.querySelector('#tracepos').max)
      await page.click('#latest')
      await change(5)
      const sent=page.locator('.orders > .orderrow')
      assert.equal(await sent.count(),3)
      assert.equal(await sent.locator('.failed').count(),2)
      assert.equal(await sent.locator('.passed').count(),7)
      assert.equal(await sent.nth(1).locator('.released').count(),2)
      assert.equal(await sent.nth(2).locator('.passed').count(),4)
      assert.match(await sent.nth(1).innerText(),/3 sent · Failed/)
      assert.deepEqual(await sent.nth(2).locator('span').allTextContents(),['4','3','2','1'])
      assert.match(await sent.nth(2).innerText(),/4 sent · Verified/)
      assert.match(await page.innerText('.orders'),/Scripted check durations/)
      assert.match(await page.innerText('.orders'),/3 workers · 21.00s → 1.00s/)
      assert.match(await page.innerText('.orders'),/Planning took /)
      assert.ok(await page.locator('.orders').evaluate(el=>el.scrollHeight<=el.clientHeight))
      if(process.env.ORDER_SCREENSHOT)await page.screenshot({path:process.env.ORDER_SCREENSHOT,fullPage:true})
      await page.click('[data-panel="timing"]')
      assert.match(await page.innerText('.timing'),/to verified join/)
      assert.equal(await page.locator('.timing .lane').count(),6)
      const processes=page.locator('.planners tbody tr td:nth-child(2)')
      assert.deepEqual(await processes.allTextContents(),['New','Reused · 2'])
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[5].graph)
        graph.details.find(d=>d.sandboxUse).sandboxUse=9
        return validGraph(graph)
      }),false)
      const callRow=op=>page.locator('.timing tbody tr').filter({hasText:op})
      assert.equal(await callRow('compare').locator('td').nth(1).innerText(),'2')
      assert.equal(await callRow('dispatch').locator('td').nth(1).innerText(),
        String(await page.evaluate(()=>cases[5].graph.events.filter(e=>e[3]==='dispatch').length)))
      if(process.env.TIMING_SCREENSHOT)await page.screenshot({path:process.env.TIMING_SCREENSHOT,fullPage:true})
      const lanes=await page.evaluate(()=>{
        const events=[[0,'a','requested'],[1,'b','requested'],[2,'c','planning'],[3,'a','answered'],
          [4,'architect','decision','dispatch'],[5,'c','planned'],[6,'x','check-passed'],
          [7,'architect','joined'],[10,'b','retired']]
        const details=[{at:4,visibleAfter:5,ms:2000,verification:[{candidate:'Patch 1',slots:[1,2]}]},
          {at:6,visibleAfter:7,evidence:'check',candidate:'Patch 1',slot:1}]
        return [events,events.slice(0,4)].map(prefix=>{
          const a=activityClock(prefix,details,prefix.at(-1)[0])
          return [a.end,a.covered,a.lanes.map(l=>l.seconds),a.calls.length]
        })
      })
      assert.deepEqual(lanes,[[7,7,[3,2,7,3],1],[3,3,[1,0,3,0],0]])
      await jump('New order')
      assert.equal(await sent.count(),1)
      assert.equal(await page.locator('.orders article').count(),1)
      assert.match(await page.innerText('.orders article'),/Proposal adopted/)
      assert.doesNotMatch(await page.innerText('.orders'),/1.00s → 21.00s/)
      assert.deepEqual(await page.locator('.orders article .orderrow b').allTextContents(),['4 checks','1 check'])
      await page.click('[data-panel="timing"]')
      assert.equal(await callRow('compare').locator('td').nth(1).innerText(),'1')
      assert.deepEqual(await processes.allTextContents(),['New'])
      assert.doesNotMatch(await page.innerText('.timing'),/verified join/)
      await jump('Keep order')
      assert.equal(await sent.count(),1)
      assert.match(await page.locator('.orders article').first().innerText(),/Current order kept/)
      assert.match(await page.locator('.orders article').first().innerText(),/1.00s → 21.00s/)
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[5].graph)
        graph.details.find(d=>d.comparison).comparison.timing.before='<b>bad</b>'
        return validGraph(graph)
      }),false)
      await jump('check-order.lain')
      assert.match(await page.textContent('pre.eventlog'),/reverse-order/)
      await jump('restore-order.lain')
      assert.match(await page.textContent('pre.eventlog'),/strategy:prior/)
      await jump('Verified edit')
      assert.match(await sent.nth(2).innerText(),/Verified/)
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[5].graph)
        graph.details.find(d=>d.comparison).comparison.challenger=[1,1,1,1]
        return validGraph(graph)
      }),false)
      const pairedText=async()=>(await page.locator('.timing .paired').allInnerTexts()).join('\n')
      await change(6)
      await jump('Concurrent work')
      assert.match(await pairedText(),/Plan \+ command · In progress/)
      assert.equal(await processes.count(),0)
      await page.click('#latest')
      assert.match(await pairedText(),/Plan \+ command · Evaluated/)
      assert.match(await page.innerText('[data-goal="solver"]'),/6 actions/)
      assert.deepEqual(await processes.allTextContents(),['New'])
      assert.ok(await page.evaluate(()=>{
        const {events,details}=cases[6].graph
        return activityClock(events,details,events.at(-1)[0]).overlap>0
      }))
      if(process.env.PARALLEL_SCREENSHOT)await page.screenshot({path:process.env.PARALLEL_SCREENSHOT,fullPage:true})
      await change(7)
      await page.click('[data-panel="timing"]')
      assert.match(await pairedText(),/implement · Plan \+ command · Evaluated/)
      await change(8)
      await jump('Concurrent work')
      assert.match(await pairedText(),/Plan \+ try · In progress/)
      await page.click('#latest')
      assert.match(await pairedText(),/Stopped at verification/)
      assert.equal(await processes.count(),0)
      await change(9)
      assert.match(await page.innerText('.orders'),/Check set changed/)
      assert.deepEqual(await sent.last().locator('span').allTextContents(),['1','2','3','4','5'])
      const overlap=await page.evaluate(()=>{
        const events=[[0,'actor','planning','try'],[1,'actor','planned','trials'],
          [2,'one','launched'],[3,'two','launched'],[5,'one','observed'],[6,'actor','planned'],
          [7,'two','observed'],[8,'architect','joined']]
        const t=activityClock(events,[],8)
        return [t.overlap,t.covered,t.lanes[0].seconds,t.lanes.at(-1).seconds]
      })
      assert.deepEqual(overlap,[4,7,6,5])
      const baseOverlap=await page.evaluate(()=>{
        const events=[[0,'solver','working','probe'],[1,'solver','working','command'],
          [3,'solver','worked','command'],[4,'solver','worked','probe'],[5,'architect','joined']]
        const t=activityClock(events,[],5)
        return [t.baseOverlap,t.covered,t.lanes.find(l=>l.name==='Base').seconds,
          t.lanes.find(l=>l.name==='Actions').seconds]
      })
      assert.deepEqual(baseOverlap,[2,4,4,2])
      await change(10)
      await jump('Regression accepted')
      assert.match(await page.innerText('.probe-time'),/Regression accepted at/)
      assert.equal(await page.locator('.milestones,.check-delay').count(),0)
      await jump('First patch')
      assert.match(await page.innerText('.milestones'),/after 2 model requests/)
      assert.match(await page.innerText('.probe-time'),/before first patch/)
      await change(11)
      assert.match(await pairedText(),/solver · probe \+ try/)
      assert.match(await page.innerText('.milestones'),/after 1 model request · First patch check/)
      assert.equal(await page.locator('[data-goal="solver/slow"].cancelled').count(),1)
      assert.equal(await page.locator('[data-goal="solver"].contributed').count(),1)
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      if(process.env.PAIR_SCREENSHOT)await page.screenshot({path:process.env.PAIR_SCREENSHOT,fullPage:true})
      await jump('Check and fix')
      assert.equal(await page.locator('.milestones').count(),0)
      await jump('First patch')
      assert.doesNotMatch(await page.innerText('.milestones'),/First patch check/)
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[11].graph)
        graph.events.find(e=>e[2]==='check-pair')[3]='probe + <bad>'
        return validGraph(graph)
      }),false)
      await change(12)
      await jump('Backjump')
      assert.equal(await page.locator('[data-proof].repair').count(),1)
      await page.click('#latest')
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      await change(13)
      assert.match(await pairedText(),/probe \+ command/)
      await jump('Wait for check')
      assert.equal(await page.locator('[data-proof].verified').count(),0)
      await change(14)
      assert.match(await pairedText(),/guard \+ command/)
      await change(15)
      assert.match(await page.innerText('[data-goal="implement"]'),/2 calls/)
      await change(16)
      assert.match(await page.innerText('[data-goal="implement"]'),/1 call ·/)
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      await change(17)
      await jump('Wait for helper')
      assert.equal(await page.locator('[data-goal="implement"].waiting').count(),1)
      assert.equal(await page.locator('[data-goal="implement/review"]').count(),0)
      assert.match(await page.innerText('.inspect'),/Waiting for author · refutation/)
      await jump('Resume on refutation')
      assert.match(await page.innerText('.inspect'),/Resumed on refutation from author/)
      assert.doesNotMatch(await page.innerText('.inspect'),/Resumed on finding/)
      await jump('wake-finding.lain')
      assert.match(await page.textContent('pre.eventlog'),/strategy:revise strategy:prior/)
      await jump('Resume on finding')
      const resumedAt=await page.inputValue('#tracepos')
      assert.match(await page.innerText('.inspect'),/Resumed on finding from review/)
      if(process.env.WAKE_SCREENSHOT)await page.screenshot({path:process.env.WAKE_SCREENSHOT,fullPage:true})
      await page.locator('[data-resume]').first().click()
      assert.ok(+await page.inputValue('#tracepos') < +resumedAt)
      assert.equal(await page.locator('[data-goal="implement/review"][aria-pressed=true]').count(),1)
      assert.match(await page.innerText('.inspect'),/Shared · Finding/)
      await page.click('#back-request')
      assert.equal(await page.inputValue('#tracepos'),resumedAt)
      assert.equal(await page.locator('[data-panel="evidence"][aria-pressed=true]').count(),1)
      await page.click('#latest')
      await page.click('[data-panel="context"]')
      assert.match(await page.locator('.contexts [data-origin]').first().innerText(),/Finding/)
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[17].graph)
        const item=graph.details.find(d=>d.wake?.origin)
        item.wake.origin=graph.details.findLast(d=>d.fact).visibleAfter
        return validGraph(graph)
      }),false)
      await change(18)
      assert.deepEqual(await processes.allTextContents(),['New'])
      assert.equal(await page.locator('.reservation').count(),0)
      await change(19)
      assert.deepEqual(await processes.allTextContents(),['Reserved'])
      assert.match(await page.innerText('.reservation'),/Used · .* reserved during model calls/)
      if(process.env.RESERVE_SCREENSHOT)await page.screenshot({path:process.env.RESERVE_SCREENSHOT,fullPage:true})
      await jump('Reserve sandbox')
      assert.match(await page.innerText('.reservation'),/Waiting for a plan/)
      assert.equal(await page.locator('[data-goal="implement/author"]').count(),0)
      assert.equal(await processes.count(),0)
      await jump('Start planning')
      assert.match(await page.innerText('.reservation'),/Plan requested/)
      await jump('Use sandbox')
      assert.match(await page.innerText('.reservation'),/Used ·/)
      assert.equal(await processes.count(),0)
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[19].graph)
        graph.events.find(e=>e[2]==='sandbox-reserved')[2]='sandbox-unavailable'
        return validGraph(graph)
      }),false)
      await change(20)
      assert.match(await page.innerText('.reservation'),/Unused at verification/)
      assert.equal(await processes.count(),0)
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      assert.deepEqual(await page.evaluate(()=>{
        const t=activityClock([[0,'model','requested'],[1,'model','sandbox-reserved'],
          [3,'model','answered'],[4,'other','planning'],[5,'other','sandbox-claimed'],
          [6,'other','planned'],[7,'architect','joined']],[],7)
        return [t.reservation.during,t.lanes.at(-1).seconds,t.covered,t.reservation.state]
      }),[2,3,5,'Used'])
      await change(21)
      await jump('First patch')
      assert.equal(await page.locator('.probe-time,.check-delay').count(),0)
      await jump('Wait for probe')
      assert.equal(await page.locator('[data-goal="implement"].waiting').count(),1)
      assert.equal(await page.locator('[data-goal="reproduce"].running').count(),1)
      assert.match(await page.innerText('.inspect'),/Waiting for reproduce · up to 2.00s from Patch 1/)
      assert.doesNotMatch(await page.innerText('.inspect'),/Probe deadline reached/)
      await jump('Probe deadline')
      assert.match(await page.innerText('.inspect'),/Probe deadline reached · 2.00s after Patch 1/)
      assert.equal(await page.locator('[data-proof].verified').count(),0)
      if(process.env.DEADLINE_SCREENSHOT)await page.screenshot({path:process.env.DEADLINE_SCREENSHOT,fullPage:true})
      await jump('Regression accepted')
      assert.match(await page.innerText('.probe-time'),/after first patch/)
      assert.match(await page.innerText('.check-delay'),/before regression acceptance/)
      assert.doesNotMatch(await page.innerText('.conditional'),/check admitted/)
      await page.click('#latest')
      assert.match(await page.innerText('.check-delay'),/1 model request between first patch and first check/)
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[21].graph)
        const d=graph.details.find(d=>d.delay)
        d.delay.provider=d.owner
        return validGraph(graph)
      }),false)
      await change(22)
      assert.equal(await page.locator('#jump').getByText('Wait for probe').count(),0)
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      await change(23)
      await jump('wake-timeout.lain')
      assert.match(await page.textContent('pre.eventlog'),/wake:within/)
      await jump('Wait for helper')
      assert.match(await page.innerText('.inspect'),/1.50s limit for slow/)
      assert.doesNotMatch(await page.innerText('.inspect'),/deadline reached/)
      await page.click('[data-panel="timing"]')
      assert.equal(await page.locator('.feedback').count(),0)
      await jump('Withdraw helper')
      assert.match(await page.innerText('.inspect'),/Helper deadline reached · withdraw slow and dependents/)
      assert.equal(await page.locator('[data-goal="implement/slow"].running').count(),1)
      assert.equal(await page.locator('[data-goal="implement/independent"].running').count(),1)
      await page.click('[data-panel="timing"]')
      assert.match(await page.innerText('.feedback'),/slow · 1.50s limit · withdrawal decision/)
      assert.equal(await page.locator('.feedback li').count(),1)
      await jump('Resume on timeout')
      assert.equal(await page.locator('[data-goal="implement/slow"].cancelled').count(),1)
      assert.equal(await page.locator('[data-goal="implement/dependent"].skipped').count(),1)
      assert.equal(await page.locator('[data-goal="implement/independent"].running').count(),1)
      assert.equal(await page.locator('[data-goal="implement/fresh"]').count(),0)
      assert.match(await page.innerText('.inspect'),/Resumed after helper deadline/)
      if(process.env.DELEGATION_SCREENSHOT)await page.screenshot({path:process.env.DELEGATION_SCREENSHOT,fullPage:true})
      await page.click('[data-panel="timing"]')
      assert.equal(await page.locator('.feedback li').count(),2)
      assert.match(await page.innerText('.feedback'),/after withdrawal decision/)
      assert.doesNotMatch(await page.innerText('.feedback'),/fresh/)
      await jump('wake-reorganize.lain')
      assert.match(await page.textContent('pre.eventlog'),/strategy:revise strategy:prior/)
      await jump('Resume on finding')
      assert.match(await page.innerText('.inspect'),/Resumed on finding from fresh · 6.00s limit for fresh/)
      await page.click('[data-panel="timing"]')
      assert.equal(await page.locator('.feedback li').count(),3)
      assert.match(await page.innerText('.feedback'),/finding from fresh → implement selected in/)
      if(process.env.FEEDBACK_SCREENSHOT)await page.screenshot({path:process.env.FEEDBACK_SCREENSHOT,fullPage:true})
      assert.deepEqual(await page.evaluate(()=>{
        const {events,details,nodes}=cases[23].graph
        const rows=feedbackClock(events,details,nodes)
        const [cut,selected,finding]=rows
        const approval=events.find(e=>e[1]==='implement'&&e[2]==='planned')[0]
        const deadline=events.find(e=>e[2]==='deadline')[0]
        const expired=details.find(d=>d.scheduling==='selected'&&d.wake?.state==='expired').at
        const cause=details.find(d=>d.scheduling==='selected'&&d.wake?.origin)
        return [cut.elapsed===deadline-approval,selected.elapsed===expired-approval,
                selected.afterCut===expired-deadline,finding.elapsed===cause.at-events[cause.wake.origin-1][0],
                feedbackClock(events.slice(0,cause.visibleAfter-1),details,nodes).length]
      }),[true,true,true,true,2])
      await page.click('#latest')
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[23].graph)
        const d=graph.details.find(d=>d.scheduling==='deadline')
        d.wake.target='implement/independent'
        return validGraph(graph)
      }),false)
      assert.deepEqual(await page.evaluate(()=>{
        const events=[[1,'a','candidate'],[1,'a','requested'],[1,'b','verified'],[1,'a','decision'],[1,'b','requested']]
        const details=[{at:1,visibleAfter:3,evidence:'receipt',port:'reproduce',value:true},
          {at:1,visibleAfter:4,verification:[{candidate:'Patch 1',slots:[1]}]}]
        const before=activityClock(events.slice(0,2),details,1)
        const after=activityClock(events,details,1)
        return [before.firstProbe,before.dispatchGap,after.firstProbe,after.dispatchGap,after.extraCalls]
      }),[null,null,1,0,1])
      await change(24)
      await jump('Hold result')
      assert.equal(await page.locator('[data-proof].verified').count(),0)
      assert.match(await page.innerText('.conditional'),/Result held/)
      assert.doesNotMatch(await page.innerText('.conditional'),/confirmed|admitted|Discarded ·/)
      if(process.env.HELD_SCREENSHOT)await page.screenshot({path:process.env.HELD_SCREENSHOT,fullPage:true})
      await jump('Use check')
      assert.equal(await page.locator('[data-proof].verified').count(),1)
      assert.match(await page.innerText('.conditional'),/check admitted · Held for/)
      await page.click('#latest')
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      assert.ok(await page.evaluate(()=>{
        const {events,details}=cases[24].graph
        const {conditional,dispatchGap,lanes}=activityClock(events,details,events.at(-1)[0])
        const row=conditional[0]
        return dispatchGap<0&&conditional.length===1&&row.held<row.release&&
          lanes.find(l=>l.name==='Checks').seconds===row.held-row.at
      }))
      await change(25)
      await jump('Discard result')
      assert.equal(await page.locator('[data-proof].verified').count(),0)
      assert.equal(await page.locator('.conditional li').count(),1)
      assert.match(await page.innerText('.conditional'),/Discarded · regression unconfirmed/)
      await page.click('#latest')
      assert.equal(await page.locator('.conditional li').count(),3)
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      if(process.env.DISCARD_SCREENSHOT)await page.screenshot({path:process.env.DISCARD_SCREENSHOT,fullPage:true})
      assert.equal(await page.evaluate(()=>{
        const graph=structuredClone(cases[25].graph)
        const row=graph.details.find(d=>d.preview==='discard')
        row.preview=graph.events[row.visibleAfter-1][3]='admit'
        row.slot=1
        return validGraph(graph)
      }),false)
      await change(26)
      await jump('Backjump')
      assert.equal(await page.locator('[data-proof].verified').count(),1)
      assert.equal(await page.locator('[data-proof].repair').count(),1)
      await privateCommand(page,change,jump,27)
      await checkFailureOrder(page,change,jump,28,29)
      await checkRelease(page,change,jump,30)
      await change(31)
      assert.equal(await page.locator('[data-proof].verified').count(),2)
      assert.equal(await page.locator('.canvas path title').count(),0)
      await page.setViewportSize({width:1366,height:900})
      await checkDependency(page,change,jump,32,'finding','mapper','editor')
      await change(0)
      if(process.env.CONTROL_SCREENSHOT)await page.screenshot({path:process.env.CONTROL_SCREENSHOT})
      await page.setViewportSize({width:360,height:800})
      for(let i=0;i<count;i++){
        await change(i)
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
        assert.ok(await page.evaluate(()=>[...document.querySelectorAll('.canvas .node')].every(n=>
          n.scrollHeight<=n.clientHeight&&n.lastElementChild.scrollWidth<=n.lastElementChild.clientWidth)))
        await page.click('[data-panel="timing"]')
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
        await page.click('[data-panel="context"]')
        assert.ok(await page.locator('.contexts li').count()>0)
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      }
      await page.evaluate(()=>{location.hash='check-order'})
      await page.reload()
      assert.equal(await page.locator('[data-case="5"][aria-pressed=true]').count(),1)
      assert.equal(await sent.count(),3)
      await page.evaluate(()=>{location.hash='check-order/timing'})
      await page.reload()
      assert.equal(await page.locator('[data-panel="timing"][aria-pressed=true]').count(),1)
      assert.deepEqual(errors,[])
      console.log('Firefox passed',count,'controls, job dependencies, selective release, adaptive ordering, private command references, conditional checks, selective repair, deadlines, planner startup, helper triggers, concurrent work, timing, briefings, proof goals, check order, strategy source, replay and mobile checks')
      return
    }
    const template=await page.content()
    assert.ok(await page.locator('[data-goal="architect"]').count()===1)
    await page.click('[data-goal="architect"]')
    await page.click('[data-panel="source"]')
    assert.ok(await page.locator('pre.eventlog').count()===1)
    await page.click('[data-panel="events"]')
    await page.click('#traceplay')
    await page.waitForFunction(()=>+document.querySelector('#tracepos').value<+document.querySelector('#tracepos').max)
    await page.click('#latest')
    assert.equal(await page.locator('#issues [data-issue]').count(),3)
    if(await page.isVisible('#outcomes'))assert.equal(await page.locator('#outcomes [data-issue]').count(),3)
    await page.click('#issues [data-issue="1"] b')
    assert.match(await page.innerText('#detail'),/SymPy/)
    await page.selectOption('#repo','sphinx')
    assert.equal(await page.locator('#issues [data-issue]').count(),1)
    await page.click('[data-arm="plain"]')
    await page.selectOption('#result','split')
    assert.match(await page.innerText('#detail'),/Sphinx/)
    await page.click('#replay')
    await page.waitForFunction(()=>+document.querySelector('#scrub').value<100)
    await page.click('[data-arm="replay"]')
    assert.match(await page.innerText('#metrics'),/2.43×/)
    await page.selectOption('#repo','')
    await page.click('[data-arm="lain"]')
    await page.selectOption('#result','')
    const fixture=await page.evaluate(()=>JSON.parse(document.querySelector('#snapshot').textContent))
    for(const row of fixture.issues)row.lain={status:'not-started',resolved:null}
    fixture.issues[0].lain={...fixture.issues[0].heuristic,status:'graded',seconds:fixture.issues[0].heuristic.seconds/2}
    const upload=()=>page.setInputFiles('#upload',{name:'data.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(fixture))})
    await upload()
    await page.waitForFunction(()=>document.querySelector('#metrics').innerText.includes('2.00×'))
    await page.selectOption('#result','paired')
    assert.equal(await page.locator('#issues [data-issue]').count(),1)
    await page.selectOption('#result','split')
    assert.equal(await page.locator('#issues [data-issue]').count(),0)
    await page.selectOption('#result','')
    const clock=await page.evaluate(()=>searchClock([[2,'one','planning'],[3,'two','planning'],
      [4,'one','planned'],[6,'two','rejected'],[7,'one','planning'],
      [9,'architect','joined'],[10,'one','retired'],[12,'grade','grading']],15))
    assert.deepEqual(clock,{planning:6,verified:9,cleanup:3})
    const graphControl = await page.evaluate(()=>{
      const n=(id,parent,visibleAfter)=>({id,parent,port:parent?'evidence':'search',
        needs:parent?[parent]:[],at:1,visibleAfter})
      const g={nodes:[n('architect'),n('solver','architect',1),
        n('solver/one','solver',2),n('solver/two','solver',4)]}
      const events=[[0,'architect','planned'],[1,'solver','planned'],[1,'solver/one','observed'],
        [1,'solver','planned'],[2,'solver/two','winner'],[2,'solver/one','retired'],[3,'grade','grading']]
      const state=length=>graphState({graph:g},events.slice(0,length))
      return [state(3).map(n=>n.id), state(7).at(-1).needs,
        state(7).find(n=>n.id==='solver/one').status]
    })
    assert.deepEqual(graphControl,[['architect','solver','solver/one'],['solver/two'],'skipped'])
    fixture.issues[0].lain.branches={implement:{calls:'<bad>',tools:1,retries:1}}
    await upload()
    await page.waitForFunction(()=>document.querySelector('#notice').innerText.includes('Open a three-issue'))
    // A later expansion at the very same timestamp must not replace the
    // earlier child's plan. Keep untrusted source literal and local.
    await page.evaluate(()=>{
      const n=(id,parent,visibleAfter)=>({id,parent,port:parent?'evidence':'search',
        needs:parent?[parent]:[],at:1,visibleAfter})
      const f=(visibleAfter,authored)=>({owner:'solver',controller:'controller',at:1,
        visibleAfter,authored,measurements:[8,5],lineage:[{op:'load',source:'selected'}]})
      const graph={nodes:[n('architect'),n('solver','architect',1),n('solver/one','solver',2),
        n('solver/two','solver',4)],flows:[f(2,'</pre><img src=x>'),f(4,'new plan')],
        events:[[0,'architect','planned'],[1,'solver','planned'],[1,'solver/one','backjump'],[1,'solver','planned']],
        details:[{at:0,owner:'architect',visibleAfter:1,slots:1,goals:[
            {id:'reproduce',actor:'solver',checkpoint:'World 1'},{id:'implement',actor:'solver',checkpoint:'World 2'}]},
          {at:1,owner:'solver/one',visibleAfter:3,tokens:312,ms:7.2,evidence:'receipt',port:'implement',
          experiment:'Test 1',value:false,restored:true,checkpoint:'World 2'},
          {at:1,owner:'solver/one',visibleAfter:3,scheduling:'deferred',candidate:'Patch 1'},
          {at:1,owner:'solver/one',visibleAfter:4,scheduling:'selected',phase:'repair',rank:0}]}
      if(!validGraph(graph))throw Error('Rejected a valid search trace')
      chosen=0
      data.issues[0].lain.graph=graph
      render()
    })
    assert.match(await page.innerText('.obligations'),/1 model slot/)
    assert.equal(await page.locator('[data-proof]').count(),2)
    assert.match(await page.innerText('[data-proof].repair'),/implement · repair · World 2/)
    await page.click('[data-proof].repair')
    assert.match(await page.innerText('.inspect'),/Returned to World 2/)
    assert.match(await page.innerText('.inspect'),/312 tokens · 7.2 ms/)
    assert.match(await page.innerText('.inspect'),/Follow-up deferred for Patch 1/)
    assert.match(await page.innerText('.inspect'),/Scheduled · repair · priority 0/)
    await page.click('[data-panel="source"]')
    assert.equal(await page.textContent('pre.eventlog'),'</pre><img src=x>')
    assert.equal(await page.locator('.inspect img').count(),0)
    assert.match(await page.innerText('.inspect'),/Retained strategy/)
    assert.ok(await page.isDisabled('#save'))
    assert.ok(await page.isHidden('#follow'))
    const seek=n=>page.evaluate(n=>{
      const slider=document.querySelector('#tracepos')
      slider.value=n
      slider.dispatchEvent(new Event('change'))
    },n)
    await seek(1)
    assert.ok(!((await page.textContent('.inspect')).includes('img src')))
    await seek(2)
    assert.equal(await page.locator('[data-proof].open').count(),2)
    await page.click('[data-panel="evidence"]')
    assert.doesNotMatch(await page.innerText('.inspect'),/World 2/)
    await page.click('#latest')
    await page.setViewportSize({width:360,height:800})
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    // Exercise the real polling timer against intercepted loopback responses.
    // The test neither contacts a provider nor depends on a running observer.
    const feed=await page.evaluate(()=>structuredClone(data))
    feed.completion=null
    feed.privateSource=true
    const row=feed.issues[0].lain
    delete row.branches
    row.resolved=null
    row.status='running'
    const initial=structuredClone(feed)
    const first=initial.issues[0].lain.graph
    first.nodes=first.nodes.slice(0,2)
    first.events=first.events.slice(0,1)
    first.details=[]
    first.flows=[]
    const live=await browser.newPage()
    live.on('pageerror',err=>errors.push(err.message))
    const local='http://127.0.0.1:8743/'
    const body=template.replace(/(<script id="snapshot"[^>]*>)[\s\S]*?<\/script>/,
      (_,open)=>open+JSON.stringify(initial).replaceAll('<','\\u003c')+'</script>')
    let polls=0
    await live.route('**/*',route=>{
      const url=route.request().url()
      if(url===local)return route.fulfill({contentType:'text/html',body})
      if(url!==local+'index.json')return route.abort()
      polls++
      return route.fulfill({json:feed})
    })
    await live.goto(local)
    assert.equal(await live.locator('[data-goal="solver/one"]').count(),0)
    await live.waitForSelector('[data-goal="solver/one"]',{timeout:8500})
    assert.ok(polls>0)
    assert.ok(await live.isDisabled('#save'))
    await live.click('[data-goal="solver/one"]')
    await live.click('[data-panel="evidence"]')
    assert.match(await live.innerText('.inspect'),/Returned to World 2/)
    await live.close()
    assert.deepEqual(errors,[])
    console.log('Firefox passed live refresh, graph, timeline, filters, replay, paired timing, private plans, evidence, import and mobile checks')
  }finally{await browser.close()}
}
verify().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)})
