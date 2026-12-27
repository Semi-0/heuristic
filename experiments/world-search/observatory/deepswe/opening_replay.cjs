// Read-only checks on the redacted standalone Observatory export.
const {firefox}=require('playwright')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const path=require('node:path')
;(async()=>{
  const browser=await firefox.launch({headless:true}), errors=[]
  try{
    for(const width of [1344,390]){
      const page=await browser.newPage({viewport:{width,height:860}})
      page.setDefaultTimeout(5000)
      page.on('pageerror',err=>errors.push(String(err)))
      page.on('request',req=>{if(!req.url().startsWith('file:'))errors.push('Non-local request')})
      await page.goto(pathToFileURL(process.argv[2]).href)
      const arms=await page.locator('#data').evaluate(el=>JSON.parse(el.textContent))
      assert.equal(arms.length,2)
      for(const [index,run] of arms.entries()){
        const rows=run.events, latest=rows.at(-1)
        await page.selectOption('#runs',String(index))
        assert.equal(await page.locator('.phase-row').count(),index?5:6)
        const times=await page.locator('.phase-total').innerText()
        for(const ms of [latest.ms,latest.baseline]) assert(times.includes((ms/1000).toFixed(3)+'s'))
        assert.match(await page.locator('.inspector').innerText(),/Architect · 3 slots idle · 3 turns left/)
        assert.equal(await page.locator('.phase-bars i').count(),rows.length*2)
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth))
        if(!index&&process.argv[3])
          await page.screenshot({path:path.join(process.argv[3],width+'.png'),fullPage:true})
        await page.locator('.workspace-code summary').click()
        assert.match(await page.locator('.workspace-code').innerText(),/schedule:opening/)
        await page.locator('.phase-row').first().click()
        assert.equal(await page.locator('.phase-row').count(),1)
        assert.doesNotMatch(await page.locator('.inspector').innerText(),/Architect ·/)
        assert.equal(await page.locator('.workspace-code').count(),Number(index===1))
        await page.locator('#next').click()
        assert.equal(await page.locator('.phase-row').count(),2)
        await page.locator('.tick button').last().click()
        assert.equal(await page.locator('.phase-row').count(),rows.length)
      }
      console.log(width,'passed both phase comparisons, policy, scrub and time labels')
      await page.close()
    }
    assert.deepEqual(errors,[])
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
