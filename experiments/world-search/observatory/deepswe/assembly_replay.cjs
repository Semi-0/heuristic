// Check the local replay and the information it makes visible.
const {firefox}=require('playwright')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs')
const assert=require('node:assert/strict')
const path=require('node:path')
;(async()=>{
  const root=process.argv[2]
  const report=JSON.parse(fs.readFileSync(path.join(root,'audit.json')))
  const browser=await firefox.launch({headless:true})
  const errors=[]
  try{
    for(const width of [1344,390]){
      const page=await browser.newPage({viewport:{width,height:860}})
      page.setDefaultTimeout(5000)
      page.on('pageerror',err=>errors.push(String(err)))
      page.on('request',req=>{if(!req.url().startsWith('file:')) errors.push(req.url())})
      await page.goto(pathToFileURL(path.resolve(root,'replay.html')).href+'#event-7')
      const arms=await page.locator('#data').evaluate(el=>JSON.parse(el.textContent))
      const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)
      const seek=i=>page.locator('.tick [data-seq="'+i+'"]').click()
      const text=()=>page.locator('.inspector').innerText()
      assert.equal(arms.length,7)
      assert(!JSON.stringify(arms).match(/\/home\/|PATCH_RECORDED|git add|git commit|[a-f0-9]{64}/))
      for(const [i,key] of ['worker','author','tool','proof','submitted','removed','wall'].entries()){
        const item=arms[0].events[i]
        assert.equal(item.baseline,Math.round(report.late.times[key]*1000))
        assert.equal(item.ms,Math.round(report.revise.times[key]*1000))
        await seek(i)
        assert((await text()).includes(item.detail))
      }
      assert.equal(await page.locator('.phase-bars i').count(),14)
      assert(await fits())
      await page.screenshot({path:path.join(root,'timing-'+width+'.png'),fullPage:true})
      for(const [n,id] of ['revise','late'].entries()){
        const k=1+n*3
        const work=arms[k].events
        const row=report[id]
        await page.selectOption('#runs',String(k))
        const orders=work.filter(e=>e.source)
        assert.equal(orders.length,1+row.revisions)
        for(const [i,event] of orders.entries()){
          await seek(event.seq)
          await page.locator('.workspace-code summary').click()
          assert.match(await page.locator('.workspace-code pre').innerText(),
                       i===0 ? /portfolio:advise/ : /portfolio:front 2/)
          assert(await fits())
          if(i)await page.screenshot({path:path.join(root,'revision-'+width+'.png'),fullPage:true})
        }
        await seek(work.find(e=>e.action==='verified').seq)
        assert((await text()).includes('3 premises · '+row.held+' tokens held'))
        assert.equal(work.find(e=>e.action==='retired').role,row.stop)
        await seek(work.length-1)
        assert.match(await text(),/Independent fixture grade · 1/)
        assert(await fits())
        await page.selectOption('#runs',String(k+1))
        const ledger=arms[k+1].events
        assert.equal(ledger.at(-1).idle,4)
        assert.equal(ledger.flatMap(e=>e.issued).length,row.calls)
        await seek(ledger.find(e=>e.action==='verified').seq)
        assert((await page.locator('body').innerText()).includes('3 supporting premises'))
        assert(await fits())
        await page.selectOption('#runs',String(k+2))
        const packets=arms[k+2].events
        assert.equal(packets.filter(e=>e.packet).length,row.calls)
        await seek(packets.length-1)
        assert.match(await page.locator('#runHead').innerText(),/Verified/i)
        assert(await fits())
      }
      console.log(width,'passed both Git handoffs, ledgers, evidence streams and timing')
      await page.close()
    }
    assert.deepEqual(errors,[])
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
