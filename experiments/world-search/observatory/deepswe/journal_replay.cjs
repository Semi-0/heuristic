// Exercise a local, self-contained journal replay without exposing raw traces.
const assert=require('node:assert/strict')
const path=require('node:path')
const {pathToFileURL}=require('node:url')
const {firefox}=require('playwright')
;(async()=>{
 const [file,out]=process.argv.slice(2)
 const browser=await firefox.launch({headless:true})
 const failures=[]
 try{
  for(const width of [1344,390]){
   const page=await browser.newPage({viewport:{width,height:920}})
   page.setDefaultTimeout(4000)
   page.on('pageerror',e=>failures.push(e.message))
   page.on('request',req=>{if(!req.url().startsWith('file:'))failures.push('Unexpected request')})
   await page.goto(pathToFileURL(path.resolve(file)).href)
   const select=page.locator('#ds-run')
   const replay=await page.locator('#ds-offline').textContent()
   const arms=JSON.parse(replay).arms
   assert.deepEqual(failures,[])
   assert.equal(await select.locator('option').count(),arms.length)
   assert.equal(new Set(arms.map(a=>a.pair+'/'+a.client)).size,arms.length)
   const graph=page.locator('#ds-graph')
   const node=id=>graph.locator('[data-node="'+id+'"]')
   const latest=()=>page.locator('#ds-live').click()
   const fits=async()=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
   for(let j=0;j<arms.length;j++){
    const a=arms[j]
    await select.selectOption({index:j})
    await fits()
    if(a.authorReview){
      const {mode,case:task}=a.authorReview
      const outcome=a.events.find(e=>e.choice)
      const revised=outcome?.choice==='revision'
      const revisionTitle=a.fixture?'Recorded revision adopted':'Flash revision adopted'
      const context=a.events.findIndex(e=>e.reviewInput)
      const field=page.locator('#ds-detail')
      assert.equal(await node('proof').count(),Number(a.passed))
      assert.equal(await graph.getByText('Scripted planner',{exact:true}).count(),1)
      assert.equal(await graph.getByText(/· Backjump$/).count(),a.events.filter(e=>e.k==='backjump').length)
      assert.equal(await graph.getByText('Reasoning cutoff',{exact:true}).count(),
                   a.events.filter(e=>e.reviewReply==='truncated').length)
      if(a.authorReview.decision!=null){
        const skip=a.events.some(e=>e.reviewSignal==='skip')
        assert.match(await page.locator('#ds-stats').innerText(),/Planner decision/i)
        const choice=graph.getByText('Skip second review',{exact:true})
        assert.equal(await choice.count(),Number(skip))
        if(skip){
          await choice.click()
          assert.match(await field.innerText(),/chose to skip/)
          assert.equal(await node('proof').count(),0)
          await latest()
        }
        if(mode==='history'&&task<=2)
          await page.screenshot({path:path.join(out,'decision-'+task+'-'+width+'.png'),fullPage:true})
      }
      assert.ok(await graph.evaluate(g=>[...g.querySelectorAll('[data-parents]')].every(e=>
        e.dataset.parents.split(' ').every(k=>g.querySelector('[data-node="'+k+'"]')))))
      if(outcome){
        await graph.getByText(revised?revisionTitle:'Original plan resumed',{exact:true}).click()
        assert.equal(await node('proof').count(),0)
        if(outcome.attempt){
          const names=outcome.attempt.workers.map(n=>JSON.stringify(n)).join(' ')
          assert.equal(await field.locator('pre').textContent(),
                       '(define plan (plan:attempt '+outcome.attempt.width+' (data:vector '+names+')))')
          await page.screenshot({path:path.join(out,'revision-'+task+'-'+width+'.png'),fullPage:true})
        }else if(!revised)assert.match(await field.innerText(),/incumbent tries Tool/)
      }
      if(mode==='concurrent'||a.events.some(e=>e.withdrawReview)){
        const late=graph.getByText('Unused reply',{exact:true})
        assert.equal(await late.count(),1)
        if(mode==='during'){
          await late.click()
          assert.match(await field.innerText(),/after proof/)
          if(task===4)await page.screenshot({path:path.join(out,'drain-'+width+'.png'),fullPage:true})
        }
        await node('proof').click()
        if(mode==='during')assert.match(await field.innerText(),/occupied one slot/)
        assert.equal(await late.count(),0)
        assert.equal(a.events.filter(e=>e.together).length,1)
      }
      if(mode==='skip'){
        assert.equal(context,-1)
        assert.equal(a.calls,0)
        assert.match(await page.locator('#ds-stats').innerText(),/No Flash calls/)
        assert.equal(await graph.getByText('Planner invited',{exact:true}).count(),0)
      }else{
        await node('step-'+context).click()
        assert.match(await field.innerText(),a.fixture?/No model is called/:mode==='full'?/attached/:/omitted/)
        if(mode==='during')assert.match(await field.innerText(),/one remaining grant/)
        if(mode==='history'||mode==='blind')
          assert.match(await field.innerText(),mode==='history'?/other four repairs/:/omits all prior timings/)
        assert.equal(await graph.getByText(revisionTitle,{exact:true}).count(),0)
        await page.locator('#ds-links button').filter({hasText:'Refutation · '}).first().click()
        assert.equal(await node('step-'+context).count(),0)
      }
      await node('agent-0').click()
      assert.match(await field.innerText(),/plan:consult-once/)
      const peers=arms.filter(b=>b!==a&&b.authorReview.case===task)
      assert.equal(await page.locator('#ds-third').isVisible(),peers.length===2)
      for(const [i,other] of peers.entries()){
        await page.locator(i?'#ds-third':'#ds-paired').click()
        assert.equal(await select.inputValue(),other.pair+'/'+other.client)
        const back=arms.filter(b=>b!==other&&b.authorReview.case===task).indexOf(a)
        await page.locator(back?'#ds-third':'#ds-paired').click()
        assert.equal(await select.inputValue(),a.pair+'/'+a.client)
      }
      await fits()
    }else if(a.release){
      const released=graph.getByText('Slot released',{exact:true})
      const proof=node('proof')
      const replaced=a.release.reuse!=null
      assert.equal(await released.count(),1)
      assert.equal(await proof.count(),1)
      assert.equal(await graph.getByText('Deadline review',{exact:true}).count(),Number(replaced))
      assert.ok(await graph.evaluate(g=>[...g.querySelectorAll('[data-parents]')].every(e=>
        e.dataset.parents.split(' ').every(k=>g.querySelector('[data-node="'+k+'"]')))))
      if(replaced){
        const index=a.events.findIndex(e=>e.releasedSlot)
        const next=a.journals.findIndex(j=>j.role==='late')
        assert.ok((await node('agent-'+next).getAttribute('data-parents')).split(' ').includes('step-'+index))
      }
      await released.click()
      assert.equal(await proof.count(),Number(!replaced))
      assert.match(await page.locator('#ds-detail').innerText(),/slot is free/)
      if(replaced)await graph.getByText(/· Withdrawn$/).click()
      else await proof.click()
      assert.match(await page.locator('#ds-detail').innerText(),/reservation stays held/)
      assert.equal(await released.count(),0)
      await latest()
    }else if(a.lastGrant){
      const {winner,retired}=a.lastGrant
      const reviews=a.events.filter(e=>e.atLimit!=null)
      const checks=graph.getByText('Budget reviewed',{exact:true})
      assert.equal(a.calls,4)
      assert.equal(await checks.count(),reviews.length)
      assert.equal(reviews[0].atLimit,retired==='late'?2:0)
      assert.equal(await graph.getByText(/Withdrawn$/).count(),Number(retired==='late'))
      assert.equal(await graph.getByText(/Unused reply$/).count(),1)
      assert.equal(await node('proof').count(),1)
      const checked=a.events.findIndex(e=>e.k==='checked'&&e.ok&&e.r===winner)
      assert.equal(await node('proof').getAttribute('data-parents'),'step-'+checked)
      assert.ok(await graph.evaluate(g=>[...g.querySelectorAll('[data-parents]')].every(e=>
        e.dataset.parents.split(' ').every(k=>g.querySelector('[data-node="'+k+'"]')))))
      await checks.first().click()
      assert.equal(await node('proof').count(),0)
      assert.match(await page.locator('#ds-detail').innerText(),/0 issued/)
      await graph.getByText('Scripted planner',{exact:true}).click()
      assert.match(await page.locator('#ds-detail').innerText(),/plan:at-limit/)
      assert.equal(await checks.count(),0)
      await latest()
    }else if(a.competition){
      const n=k=>a.events.filter(e=>e.k===k).length
      assert.equal(await node('proof').count(),Number(a.passed))
      assert.equal(await graph.getByText('Scripted planner',{exact:true}).count(),1)
      assert.equal(await graph.getByText(/· Backjump$/).count(),n('backjump'))
      assert.equal(await graph.getByText('Deadline review',{exact:true}).count(),n('timer'))
      const billed=a.events.filter(e=>e.bill)
      assert.equal(billed.length,a.calls)
      assert.equal(billed.reduce((t,e)=>t+e.bill.used,0),a.used)
      assert.equal(await graph.getByText(/Unused reply$/).count(),billed.filter(e=>e.k!=='model_reply').length)
      assert.equal(await graph.getByText(/Output limit reached$/).count(),billed.filter(e=>e.bill.cut&&e.k==='model_reply').length)
      assert.equal(await graph.getByText(/Withdrawn$/).count(),a.events.flatMap(e=>e.stops||[]).length)
      assert.equal(await node('unverified').count(),Number(!a.passed))
      const delivered=a.events.filter(e=>e.measured&&e.evidence.some(i=>a.events[i].refutedBy!=null))
      assert.equal(await graph.getByText(/Rejection in prompt$/).count(),delivered.length)
      assert.ok(await graph.evaluate(g=>[...g.querySelectorAll('[data-parents]')].every(e=>
        e.dataset.parents.split(' ').every(k=>g.querySelector('[data-node="'+k+'"]')))))
      await graph.getByText('Scripted planner',{exact:true}).click()
      assert.match(await page.locator('#ds-detail').innerText(),/await-job/)
      assert.equal(await node('proof').count(),0)
      await latest()
      for(const context of delivered){
        const id=a.events.indexOf(context)
        await node('step-'+id).click()
        assert.equal(await node('proof').count(),0)
        await page.locator('#ds-links button').filter({hasText:'Refutation · '}).first().click()
        assert.equal(await node('step-'+id).count(),0)
        await latest()
      }
      const retired=billed.find(e=>e.k!=='model_reply')
      if(retired){
        await node('step-'+a.events.indexOf(retired)).click()
        assert.match(await page.locator('#ds-detail').innerText(),/billed and its reply was unused/)
        await latest()
      }
      await fits()
    }else if(a.reconsider){
      const expiry=a.reconsider==='deadline'
      assert.equal(await node('proof').count(),1)
      assert.equal(await node('timer').count(),Number(expiry))
      assert.equal(await node('retry').count(),Number(expiry))
      assert.deepEqual(a.journals.map(j=>j.role),['architect','right','tool','late'])
      assert.equal(await node('kept').getAttribute('data-parents'),'agent-2')
      assert.equal(await node('agent-3').getAttribute('data-parents'),expiry?'timer':'jump')
      assert.equal(await node('delivery').getAttribute('data-parents'),'agent-3 jump')
      await node('delivery').click()
      assert.equal(await node('proof').count(),0)
      await page.locator('#ds-links button').filter({hasText:'Refutation · Right'}).click()
      assert.equal(await node('agent-3').count(),0)
      await latest()
      if(expiry){
        const timer=a.events.find(e=>e.k==='timer')
        await node('timer').click()
        if(timer.lagMs!=null){
          assert.equal(timer.lagMs,a.timerLag)
          assert.match(await page.locator('#ds-detail').innerText(),/after the requested deadline/)
        }
        assert.equal(await node('agent-3').count(),0)
        await latest()
      }
      await node('agent-0').click()
      assert.match(await page.locator('#ds-detail').innerText(),expiry?/plan:delegate jobs/:/plan:delegate-on/)
      assert.equal(await node('jump').count(),0)
      await latest()
    }else if(a.rescue){
      const restored=a.events.findIndex(e=>e.failedWake!=null)
      const failed=a.events[restored].failedWake
      assert.equal(await node('proof').getAttribute('data-parents'),'checked')
      assert.equal(await node('alternate-'+restored).getAttribute('data-parents'),'failure-'+failed)
      assert.equal(await node('duplicate').count(),Number(a.events.some(e=>e.k==='pruned')))
      for(const [index,e] of a.events.entries()){
        if(e.k!=='context')continue
        const notice=e.evidence.find(i=>a.events[i].refutedBy!=null)
        if(notice==null)continue
        const button=node('context-'+index)
        assert.match(await button.innerText(),/Delivered to (Tool|Late)/)
        assert.ok((await button.getAttribute('data-parents')).split(' ').includes('feedback-'+a.events[notice].refutedBy))
        await button.click()
        assert.equal(await node('proof').count(),0)
        await page.locator('#ds-links button').filter({hasText:'Refutation · Tool'}).click()
        assert.match(await page.locator('#ds-detail').innerText(),a.events[notice].legacy?/by digest/:/names the worker/)
        await latest()
      }
      for(const [n,b] of a.journals.entries()){
        if(a.events.some((e,i)=>i>restored&&e.k==='model_reply'&&e.r===b.role&&e.request<restored))
          assert.match(await node('agent-'+n).innerText(),/Continued/)
      }
      for(const row of await graph.locator('[data-parents]').all()){
        for(const parent of (await row.getAttribute('data-parents')).split(' '))assert.equal(await node(parent).count(),1)
      }
      await node('alternate-'+restored).click()
      assert.match(await page.locator('#ds-detail').innerText(),/retained Situation/)
      await page.locator('#ds-links button').filter({hasText:'Failed decision'}).click()
      assert.equal(await node('alternate-'+restored).count(),0)
      assert.match(await page.locator('#ds-detail').innerText(),/No calls were spent/)
      await node('agent-0').click()
      assert.match(await page.locator('#ds-detail').innerText(),/plan:rescue/)
      await latest()
    }else if(a.generationTest){
      for(const [index,name] of ['agent-1','allowance','ordinary'].entries()){
        assert.ok((await node(name).innerText()).includes(a.generationTest[index].toLocaleString('en-US')+' tokens'))
      }
      assert.equal(await node('proof').getAttribute('data-parents'),'ordinary')
      await node('cut').click()
      assert.match(await page.locator('#ds-detail').innerText(),/2,048 for reasoning/)
      assert.equal(await node('allowance').count(),0)
      await latest()
      await node('delivered').click()
      assert.match(await page.locator('#ds-detail').innerText(),/Context/)
      assert.equal(await node('ordinary').count(),0)
      await latest()
      await node('agent-0').click()
      assert.match(await page.locator('#ds-detail').innerText(),/generation:after-cut/)
      await latest()
    }else if(a.question){
      assert.equal(await node('proof').count(),Number(a.passed))
      assert.equal(await graph.locator('[data-node^="jump-"]').count(),a.question.backjumps)
      assert.equal(await graph.locator('[data-node^="agent-"]').count(),a.journals.length)
      for(const row of await graph.locator('[data-parents]').all()){
        for(const parent of (await row.getAttribute('data-parents')).split(' '))assert.equal(await node(parent).count(),1)
      }
      if(a.handoff){
        assert.equal(await node('answer').count(),0)
        assert.equal(await node('later').count(),1)
        if(a.interrupted){
          assert.equal(await node('settled').getAttribute('data-parents'),'halt ask')
          await node('halt').click()
          assert.match(await page.locator('#ds-detail').innerText(),/membership test/)
          assert.equal(await node('settled').count(),0)
        }else{
          for(let n=2;n<5;n++)assert.equal(await node('agent-'+n).getAttribute('data-parents'),'later')
          assert.equal(await node('unused').getAttribute('data-parents'),'ask')
          await node('jump-2').click()
          assert.equal(await node('agent-3').count(),1)
          assert.equal(await node('proof').count(),0)
        }
        await latest()
      }else if(a.question.backjumps){
        const n=a.journals.findIndex(j=>j.role===a.question.choice)
        const jump='jump-'+n
        assert.equal(await node('agent-'+(n+1)).getAttribute('data-parents'),jump)
        await node(jump).click()
        assert.match(await page.locator('#ds-detail').innerText(),/depends on 1 assignment/)
        assert.equal(await node('proof').count(),0)
        assert.equal(await node('agent-'+(n+1)).count(),0)
        await latest()
      }
      await node('ask').click()
      if(a.handoff)assert.equal(await node('later').count(),0)
      assert.equal(await node('answer').count(),0)
      assert.equal(await node('proof').count(),0)
      assert.equal(await node('complete').count(),Number(a.question.mode==='full'))
      assert.match(await page.locator('#ds-detail').innerText(),new RegExp('Context · '+a.question.records+' record'))
      await latest()
      await node('agent-0').click()
      assert.match(await page.locator('#ds-detail').innerText(),/plan:ask-once/)
      await latest()
    }else if(a.workerStudy&&!a.workerStudy.sibling){
      assert.equal(await node('proof').count(),Number(a.passed))
      assert.equal(await node('stopped').count(),Number(!a.passed))
      assert.equal(await graph.locator('[data-node^="reply-"]').count(),a.calls)
      const actions=a.events.filter(e=>e.k==='intent'&&e.r===a.workerStudy.worker)
      assert.equal(await graph.locator('[data-node^="action-"]').count(),actions.length)
      assert.equal(actions.filter(e=>e.action.endsWith('+submit')).length,a.workerStudy.uses)
      if(a.workerStudy.uses)assert.match(await graph.innerText(),/submit on success/)
      if(a.interrupted){
        await node('stopped').click()
        assert.match(await page.locator('#ds-detail').innerText(),/No worker request followed/)
      }
      await node('agent-0').click()
      assert.match(await page.locator('#ds-detail').innerText(),a.workerStudy.caps?/generation:after-cut/:/plan:catalog/)
      if(a.workerStudy.caps){
        await latest()
        const nodes=graph.locator('[data-node^="grant-"]')
        assert.equal(await nodes.count(),a.workerStudy.caps.length)
        for(const [n,cap] of a.workerStudy.caps.entries())
          assert.ok((await nodes.nth(n).innerText()).includes(cap.toLocaleString('en-US')+' tokens'))
        await node('agent-0').click()
      }
      assert.equal(await graph.locator('[data-node^="reply-"]').count(),0)
      await latest()
    }else if(a.workerStudy){
      assert.equal(await node('proof').count(),Number(a.passed))
      assert.equal(await node('jump').count(),1)
      const live=a.events.filter(e=>e.k==='model_reply'&&e.r===a.workerStudy.worker)
      assert.equal(live.length,a.calls)
      assert.equal(live.reduce((n,e)=>n+e.tokens,0),a.used)
      assert.equal(await node('stopped').count(),Number(!a.passed))
      assert.equal(await node('repeat').count(),Number(!!live[1]?.repeat))
      if(live.at(-1).cut)assert.match(await node('later').innerText(),/Output limit reached/)
      for(const row of await graph.locator('[data-parents]').all()){
        for(const parent of (await row.getAttribute('data-parents')).split(' '))assert.equal(await node(parent).count(),1)
      }
      if(a.workerStudy.check!=null){
        assert.equal(await node('poll').count(),Number(!a.workerStudy.priority))
        assert.equal(await node('reply').getAttribute('data-parents'),'delivered consume')
        assert.equal(await node('check').getAttribute('data-parents'),a.workerStudy.priority?'reply':'poll')
        await node('reply').click()
        assert.match(await page.locator('#ds-detail').innerText(),/held delivery/)
        assert.equal(await node('check').count(),0)
        await node('delivered').click()
        assert.match(await page.locator('#ds-detail').innerText(),/Context/)
        assert.equal(await node('proof').count(),0)
        await latest()
      }else if(live[1]?.repeat&&a.events.some(e=>e.legacy&&e.refutedBy!=null)){
        assert.equal(await node('refutation').getAttribute('data-parents'),'repeat jump')
        await node('refutation').click()
        assert.equal(await node('later').count(),0)
        const links=page.locator('#ds-links button')
        await links.filter({hasText:'Refutation · Right'}).click()
        assert.match(await page.locator('#ds-detail').innerText(),/by digest/)
        assert.equal(await node('repeat').count(),0)
        await links.filter({hasText:'DDB backjump'}).click()
        await links.filter({hasText:'Failed check'}).click()
        assert.equal(await node('jump').count(),0)
        await latest()
      }
      await node('agent-0').click()
      assert.match(await page.locator('#ds-detail').innerText(),/plan:attempt/)
      await latest()
    }else if(a.budgets){
      for(const [n,b] of a.journals.entries()){
        const cap=a.events[b.dispatch].outputLimits[b.role].toLocaleString('en-US')
        assert.ok((await node('agent-'+n).innerText()).includes(cap+' tokens'))
        assert.equal(await node('tests-'+n).getAttribute('data-parents'),'answer-'+n)
        await node('answer-'+n).click()
        const detail=await page.locator('#ds-detail').innerText()
        assert.ok(detail.includes('of '+cap+' completion tokens'))
        assert.match(detail,/visible characters/)
        assert.equal(await node('tests-'+n).count(),0)
        await latest()
      }
      await node('objective').click()
      assert.match(await page.locator('#ds-detail').innerText(),/generation:for/)
      assert.equal(await graph.locator('[data-node^="answer-"]').count(),0)
      await latest()
    }else if(!a.fixture){
      assert.equal(a.outputLimit,32768)
      assert.match(await page.locator('#ds-detail').innerText(),/32,768 completion tokens/)
    }
    assert.equal(await graph.locator('[data-node^="agent-"]').count(),a.journals.length)
    if(a.events.some(e=>e.k==='direct')){
      assert.equal(await node('proof').count(),Number(a.passed))
      assert.ok(await graph.evaluate(g=>[...g.querySelectorAll('[data-parents]')].every(e=>
        e.dataset.parents.split(' ').every(k=>g.querySelector('[data-node="'+k+'"]')))))
      for(const [call,request] of a.events.entries()){
        if(!request.consult)continue
        const ctx=a.events.findIndex(e=>e.k==='context'&&e.request===call)
        assert.ok(ctx>call)
        const prompt=node('step-'+ctx)
        const delivered=a.events[ctx].evidence.filter(i=>a.events[i].peerNote)
        const title=await prompt.innerText()
        assert.match(title,/Planner review/)
        assert.equal(title.includes('Note delivered'),delivered.length>0)
        for(const i of delivered)
          assert.ok((await prompt.getAttribute('data-parents')).split(' ').includes('step-'+i))
        const grant=a.events[call].grant
        assert.equal(await graph.locator('[data-node^="grant-'+grant+'-"]').count(),
          a.events[grant].granted.length-1)
        assert.equal(await node('agent-1').getAttribute('data-parents'),'agent-0')
        await prompt.click()
        assert.equal(await node('proof').count(),0)
        assert.equal(await graph.getByText('Policy revised',{exact:true}).count(),0)
        await latest()
      }
    }
    if(a.planner){
      assert.equal(await node('proof').count(),Number(a.proof!=null))
      if(a.interrupted){
        assert.equal(a.passed,false)
        assert.equal(await node('proof').getAttribute('data-parents'),'result')
        assert.equal(await node('review').getAttribute('data-parents'),'note')
        assert.match(await node('settled').innerText(),/No change applied/)
        await node('timeout').click()
        assert.equal(await node('settled').count(),0)
        await node('proof').click()
        assert.match(await page.locator('#ds-detail').innerText(),/never reached/)
        await latest()
      }
      assert.equal(await node('review').count(),Number(a.planner.enabled))
      if(a.planner.enabled){
        assert.match(await node('review').innerText(),/Note delivered/)
        if(a.planner.adopted)assert.match(await node('policy').innerText(),/Revision adopted/)
        await node('review').click()
        assert.equal(await node('choice').count(),0)
        assert.equal(await node('proof').count(),0)
        await latest()
      }
      await node('note').click()
      assert.equal(await node('review').count(),0)
      await latest()
      await node('agent-0').click()
      assert.match(await page.locator('#ds-detail').innerText(),/plan:consult-once/)
      await latest()
    }
    if(a.reviews){
      for(const [n,r] of a.reviews.entries()){
        assert.ok((await node('agent-'+n).innerText()).includes(n?'E1, E2':'E1'))
        assert.ok((await node('answer-'+n).innerText()).includes(
           {verified:'Verified',wrong:'Wrong choice',invalid:'Invalid reply',wait:'Deferred'}[r.result]))
        await node('agent-'+n).click()
        assert.equal(await node('stage-1').count(),n)
        assert.match(await page.locator('#ds-detail').innerText(),/Context/)
        await latest()
      }
    }
    if(a.readers){
      for(const [n,branch] of a.journals.entries()){
        if(!n)continue
        const ctx=a.events.find(e=>e.k==='context'&&e.r===branch.role)
        const delivered=ctx.evidence.some(k=>a.events[k].peerNote)
        const links=(await node('agent-'+n).getAttribute('data-parents')).split(' ')
        assert.equal(links.includes('citation'),delivered)
        for(const link of links)assert.equal(await node(link).count(),1)
        for(const ref of ctx.evidence)assert.ok((await node('agent-'+n).innerText()).includes('E'+a.events[ref].item))
        await node('agent-'+n).click()
        assert.match(await page.locator('#ds-detail').innerText(),/Context/)
        await latest()
        await node('answer-'+n).click()
        assert.match(await page.locator('#ds-detail').innerText(),/completion tokens/)
        await latest()
      }
      const citation=a.events.find(e=>e.citation)
      if(citation){
        await node('citation').click()
        assert.match(await page.locator('#ds-links').innerText(),/Cited evidence/)
        await node('source-'+citation.supports[0]).click()
        assert.equal(await node('citation').count(),0)
        await latest()
      }
    }
    const pageRead=a.events.find(e=>e.memory)
    const origin=pageRead?.link
    if(origin!=null){
      assert.ok(await node('delivery').isVisible())
      assert.match(await node('delivery').innerText(),/Delivered/)
      await node('origin').click()
      assert.match(await page.locator('#ds-stamp').textContent(),new RegExp('Event '+(origin+1)+' /'))
      assert.equal(await node('read').count(),0)
      await latest()
      await node('delivery').click()
      assert.match(await page.locator('#ds-detail').innerText(),/Context/)
      const delivery=a.events.findIndex(e=>e.evidence?.includes(pageRead.pageRef))
      assert.match(await page.locator('#ds-stamp').textContent(),new RegExp('Event '+(delivery+1)+' /'))
      await latest()
    }
    if(a.fixture&&a.journals.some(x=>x.parent===1)){
      assert.equal(await node('agent-2').getAttribute('data-parents'),'agent-1')
      await node('agent-2').click()
      assert.match(await page.locator('#ds-detail').innerText(),/plan:recall/)
      await latest()
    }
    if(j===0||j===1||j===arms.length-1||a.question?.backjumps||(a.workerStudy&&!a.passed))
      await page.screenshot({path:path.join(out,'journal-'+j+'-'+width+'.png'),fullPage:true})
    await page.locator('#ds-show-time').click()
    await fits()
    await page.locator('#ds-prev').click()
    await page.locator('#ds-show-graph').click()
    await latest()
   }
   assert.deepEqual(failures,[])
   console.log(width,arms.length,'assignments with timeline, delegation, delivery, replay and local assets')
   await page.close()
  }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
