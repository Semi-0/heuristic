// Check the standalone artifact at both sizes without sending anything off-host.
const {firefox}=require('playwright')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs')
const assert=require('node:assert/strict')
const path=require('node:path')
;(async()=>{
  const root=process.argv[2]
  const report=JSON.parse(fs.readFileSync(path.join(root,'audit.json')))
  const verdict=report.outcome
  const browser=await firefox.launch({headless:true})
  const errors=[]
  try{
    for(const width of [1344,390]){
      const page=await browser.newPage({viewport:{width,height:860}})
      page.setDefaultTimeout(5000)
      page.on('pageerror',err=>errors.push(String(err)))
      page.on('request',req=>{if(!req.url().startsWith('file:'))errors.push('External request')})
      await page.goto(pathToFileURL(path.resolve(root,'replay.html')).href+'#event-4')
      const read=s=>page.locator(s).innerText()
      const seek=i=>page.locator('.tick [data-seq="'+i+'"]').click()
      const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)
      const arms=await page.locator('#data').evaluate(el=>JSON.parse(el.textContent))
      assert.equal(arms.length,3)
      assert.match(await read('.inspector'),/Request a revision/)
      const events=arms[0].events
      const prompts=events.filter(e=>e.action==='compose')
      for(const [i,p] of prompts.entries()){
        await seek(p.seq)
        const detail=await read('.inspector')
        assert(detail.includes('Observed failure · '+['E1','E3','E1'][i]))
        assert(detail.includes('Selection · v'+p.version))
        assert(detail.includes(report.calls[i].prompt+' prompt'))
        assert(detail.includes(verdict.selected[i][0]))
        if(i===2){
          assert.match(detail,/Withdrawn/)
          if(verdict.reused)assert.match(detail,/Evidence covered/)
          assert(await fits())
          await page.screenshot({path:path.join(root,width+'.png'),fullPage:true})
        }
      }
      await seek(events.length-1)
      assert.match(await read('.inspector'),verdict.verified?/2 supporting premises/:/No verification recorded/)
      await page.selectOption('#runs','1')
      assert.equal(await page.locator('.item[data-seq]').count(),10+Number(verdict.verified))
      await page.selectOption('#runs','2')
      const stats=await read('#runStats')
      const stages=arms[2].events
      const end=stages.at(-1)
      for(const ms of [end.ms,end.baseline,end.ms-end.baseline])
        assert(stats.includes((ms/1000).toFixed(3)+'s'))
      assert.equal(end.ms,Math.round(report.wall*1000))
      assert.equal(await page.locator('.phase-bars i').count(),8)
      assert(await fits())
      await page.locator('.phase-row').first().click()
      assert((await read('.inspector')).includes(report.calls[0].completion.toLocaleString('en-US')+' completion'))
      console.log(width,'passed evidence, withdrawal, verdict, grants, clocks')
      if(process.argv[3]){
        await page.goto(pathToFileURL(path.resolve(process.argv[3])).href+'#event-9')
        assert.match(await read('.inspector'),/Recovered for this turn/)
        assert.match(await read('.inspector'),/Selection · v0[\s\S]*E3/)
        await seek(11)
        const detail=await read('.inspector')
        assert.match(detail,/Recovered for this turn/)
        assert.match(detail,/Selection · v0[\s\S]*E1/)
        assert.match(detail,/Withdrawn/)
        assert(await fits())
        await page.screenshot({path:path.join(root,'recovered-'+width+'.png'),fullPage:true})
        await seek(12)
        assert.match(await read('.inspector'),/No verification recorded/)
        console.log(width,'passed recovery without adoption or verification')
      }
      await page.close()
    }
    assert.deepEqual(errors,[])
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
