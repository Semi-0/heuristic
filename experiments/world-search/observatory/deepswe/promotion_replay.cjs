// Check selection, cancellation, terminal grading and forced retirement in a private export.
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
      await page.goto(pathToFileURL(path.resolve(root,'replay.html')).href+'#event-19')
      const read=s=>page.locator(s).innerText()
      const seek=i=>page.locator('.tick [data-seq="'+i+'"]').click()
      const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)
      const arms=await page.locator('#data').evaluate(el=>JSON.parse(el.textContent))
      assert.equal(arms.length,2)
      assert(!JSON.stringify(arms).match(/\/home\/|diff --git|[a-f0-9]{64}|model\.patch/))
      assert.match(await read('.workspace-note'),/Check Right with 4 units/)
      assert.match(await read('.inspector'),/Refuted/)
      assert(await fits())
      await page.screenshot({path:path.join(root,width+'.png'),fullPage:true})
      await seek(21)
      assert.equal(await page.locator('.shares .used').count(),8)
      await page.locator('.workspace-code summary').click()
      assert.match(await read('.workspace-code'),/workspace:first-checked/)
      for (const [seq,pattern] of [[2,/Open 4 branches/],[17,/Empty diff rejected/],
          [25,/Offline build and patch check passed/],[32,/Cancel running tool/],
          [40,/Committed patch transferred/],[43,/Independent grade · 1/]]){
        await seek(seq)
        assert.match(await read('.workspace-note'),pattern)
      }
      assert.equal(arms[0].events.at(-1).ms,Math.round(report.reference.wall*1000))
      assert.equal(await page.locator('.shares .used').count(),0)
      await page.selectOption('#runs','1')
      await seek(7)
      assert.match(await read('.workspace-note'),/Controller exited/)
      await seek(9)
      assert.match(await read('.workspace-note'),/skipped two resize events/)
      assert(!arms[1].events.some(e=>e.grade!==undefined))
      assert.equal(await page.locator('.shares .used').count(),0)
      assert(await fits())
      console.log(width,'passed policy, selective check, cancellation, grade, forced exit and release')
      await page.close()
    }
    assert.deepEqual(errors,[])
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
