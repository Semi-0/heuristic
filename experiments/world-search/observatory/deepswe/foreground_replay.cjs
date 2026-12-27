// Compare the local Observatory projection with the checked receipts.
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
      await page.goto(pathToFileURL(path.resolve(root,'replay.html')).href+'#event-3')
      const arms=await page.locator('#data').evaluate(el=>JSON.parse(el.textContent))
      const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)
      const seek=i=>page.locator('.tick [data-seq="'+i+'"]').click()
      assert.equal(arms.length,13)
      assert(!JSON.stringify(arms).match(/\/home\/|3\*n\+1|rejected 6|\(define |[a-f0-9]{64}/))
      for(const [i,key] of ['first','proof','wall'].entries()){
        const item=arms[0].events[i]
        assert.equal(item.baseline,Math.round(report.serial[key]*1000))
        assert.equal(item.ms,Math.round(report.parallel[key]*1000))
        await seek(i)
        assert((await page.locator('.inspector').innerText()).includes(item.detail))
      }
      assert.equal(await page.locator('.phase-bars i').count(),6)
      assert(await fits())
      await page.screenshot({path:path.join(root,'timing-'+width+'.png'),fullPage:true})
      for(const [n,id] of ['parallel','serial','reject','revise','single','overlap'].entries()){
        const k=1+n*2
        await page.selectOption('#runs',String(k))
        const ledger=arms[k].events
        const proof=ledger.find(e=>e.action==='verified')
        assert.equal(ledger.at(-1).idle,report[id].slots)
        assert.equal(ledger.flatMap(e=>e.issued).length,report[id].calls)
        await seek(proof.seq)
        assert((await page.locator('body').innerText()).includes('3 supporting premises'))
        if(id==='reject'){
          await seek(ledger.find(e=>e.action==='invalid').seq)
          assert((await page.locator('body').innerText()).includes('No change to the allocation'))
        }
        if(id==='revise')await page.screenshot({path:path.join(root,'revision-'+width+'.png'),fullPage:true})
        assert(await fits())
        await page.selectOption('#runs',String(k+1))
        const events=arms[k+1].events
        assert.equal(events.filter(e=>e.packet).length,report[id].calls)
        await seek(events.length-1)
        assert.match(await page.locator('#runHead').innerText(),/Verified/i)
        assert(await fits())
      }
      console.log(width,'passed all six ledgers, evidence streams and matched timing')
      await page.close()
    }
    assert.deepEqual(errors,[])
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
