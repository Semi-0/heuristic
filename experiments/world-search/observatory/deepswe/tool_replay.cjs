// Check the local export against every infrastructure measurement.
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
      page.on('request',req=>{if(!req.url().startsWith('file:'))errors.push('External request')})
      await page.goto(pathToFileURL(path.resolve(root,'replay.html')).href+'#event-10')
      const arms=await page.locator('#data').evaluate(el=>JSON.parse(el.textContent))
      assert.equal(arms.length,2)
      assert(!JSON.stringify(arms).match(/\/home\/|diff --git|[a-f0-9]{64}|model\.patch/))
      for(const [i,key] of ['elapsed','wall'].entries()){
        if(i) await page.selectOption('#runs',String(i))
        const events=arms[i].events
        assert.equal(events.length,10)
        for(const [j,row] of [...report.rows,report.project_go].entries()){
          const e=events[j]
          assert.equal(e.prior,Math.round(row.branch[key]*1000))
          assert.equal(e.duration,Math.round(row.native[key]*1000))
          await page.locator('.tick [data-seq="'+j+'"]').click()
          assert((await page.locator('.inspector').innerText()).includes(e.detail))
        }
        assert.equal(await page.locator('.phase-bars i').count(),20)
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth))
      }
      await page.screenshot({path:path.join(root,width+'.png'),fullPage:true})
      console.log(width,'passed both clocks, nine image pairs, cached Go and local-only rendering')
      await page.close()
    }
    assert.deepEqual(errors,[])
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
