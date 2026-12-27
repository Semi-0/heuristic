// Check the local export against the independently audited controls.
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
      await page.goto(pathToFileURL(path.resolve(root,'replay.html')).href+'#event-8')
      const read=s=>page.locator(s).innerText()
      const seek=i=>page.locator('.tick [data-seq="'+i+'"]').click()
      const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)
      const arms=await page.locator('#data').evaluate(el=>JSON.parse(el.textContent))
      assert.equal(arms.length,9)
      assert.match(await read('.inspector'),/Review in progress/)
      assert.match(await read('.inspector'),/Observed failure · E3/)
      assert(await fits())
      await page.screenshot({path:path.join(root,width+'.png'),fullPage:true})
      for(const [seq,pattern] of [[3,/Invite a separate reviewer/],[4,/Review on a separate grant/],
          [11,/Check on new evidence/],[12,/Adopt proposal/],[13,/Selection · v1/]]){
        await seek(seq)
        assert.match(await read('.inspector'),pattern)
      }
      for(const [i,name] of ['overlap','serial','narrow','stop'].entries()){
        await page.selectOption('#runs',String(i*2))
        const events=arms[i*2].events
        assert.deepEqual(events.filter(e=>e.packet).map(e=>e.review),report[name].reviews)
        await seek(events.length-1)
        assert.match(await read('#runHead'),/Verified/i)
        assert.match(await read('.inspector'),name==='stop'?/Review retired without adoption/:/2 supporting premises/)
        await page.selectOption('#runs',String(i*2+1))
        assert.equal(await page.locator('.item[data-seq]').count(),arms[i*2+1].events.length)
        assert(await fits())
      }
      await page.selectOption('#runs','8')
      const end=arms[8].events.at(-1)
      const stats=await read('#runStats')
      assert.equal(end.ms,Math.round(report.overlap.wall*1000))
      assert.equal(end.baseline,Math.round(report.serial.wall*1000))
      for(const ms of [end.ms,end.baseline,Math.abs(end.ms-end.baseline)])
        assert(stats.includes((ms/1000).toFixed(3)+'s'))
      assert.equal(await page.locator('.phase-bars i').count(),12)
      assert(await fits())
      await page.screenshot({path:path.join(root,'time-'+width+'.png'),fullPage:true})
      console.log(width,'passed concurrent ranking, serial, width, retirement, grants, clocks')
      await page.close()
    }
    assert.deepEqual(errors,[])
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
