const {firefox}=require(process.env.PLAYWRIGHT_PATH||'../../../../../lain-editor/node_modules/playwright')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const [mode,dir]=process.argv.slice(2)
;(async()=>{
 const b=await firefox.launch()
 try{
  const p=await b.newPage({ignoreHTTPSErrors:true,viewport:{width:1250,height:940}})
  const errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  const home=mode==='local'?'http://localhost:9000/':process.env.OBSERVATORY_URL
  assert.ok(home,'Set OBSERVATORY_URL for a remote check')
  let calls=0
  if(mode==='local'){
   const data=JSON.parse(fs.readFileSync(dir+'/stage/index.json','utf8'))
   data.flash.status='running'
   await p.route('**/*',r=>{
    if(r.request().url().endsWith('index.json')){
     data.flash.at=Date.now()/1000
     if(calls++)data.flash.trials.findLast(j=>j.events.length).events.push({k:'model_request',a:'construct',t:300})
     return r.fulfill({json:data})
    }
    return r.fulfill({path:dir+'/stage/index.html',contentType:'text/html'})
   })
  }
  p.setDefaultTimeout(7500)
  await p.goto(home+'#flash')
  await p.waitForFunction(()=>document.querySelector('#fx-graph .fx-lane'))
  assert.equal(await p.locator('.fx-port').count(),8)
  const before=await p.innerText('#fx-counts')
  console.log('Initial',await p.innerText('#fx-title'),before,await p.innerText('#fx-status'))
  if(mode==='local')await p.waitForFunction(v=>document.querySelector('#fx-counts').innerText!==v,before)
  await p.selectOption('#fx-job','1')
  await p.selectOption('#fx-filter','jump')
  assert.equal(await p.locator('#fx-log button').count(),5)
  await p.click('#fx-log button:first-child')
  assert.equal(await p.innerText('#fx-status'),'Replay')
  await p.selectOption('#fx-filter','probe')
  await p.click('#fx-log button:first-child')
  assert.match(await p.innerText('#fx-split'), /hypotheses fit/)
  await p.click('#fx-play');await p.waitForTimeout(500);await p.click('#fx-play')
  await p.selectOption('#fx-filter','key')
  await p.selectOption('#fx-job','0')
  await p.selectOption('#fx-job','1')
  assert.match(await p.innerText('#fx-graph'),/Delivered/)
  await p.screenshot({path:dir+'/'+mode+'-desktop.png'})
  await p.setViewportSize({width:375,height:812})
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await p.click('#fx-now')
  await p.screenshot({path:dir+'/'+mode+'-mobile.png'})
  await p.click('#fx header a[href="#goal"]')
  assert.ok(await p.isVisible('#goal'))
  await p.click('#flash-link')
  assert.ok(await p.isVisible('#fx-graph'))
  if(new URL(p.url()).hash==='#slots'){
    await p.waitForSelector('#fx-graph .fx-lane')
    if((await p.innerText('#fx-run')).includes('Campaign complete')){
      const data=(await (await p.request.get(new URL('/index.json',home).href)).json()).slots
      assert.equal(data.status,'complete')
      assert.equal(await p.locator('#fx-results button:enabled').count(),data.trials.length)
      for(const [i,t] of data.trials.entries()){
        await p.selectOption('#fx-job',String(i))
        assert.equal(await p.locator('.fx-lane').count(),t.events.filter(e=>e.k==='admitted').length)
        assert.match(await p.innerText('#fx-graph'),t.delivered?/Delivered/:t.correct?/Correct without delivery/:/Failed grading/)
      }
      console.log('Verified',data.trials.length,'completed slot trials')
      await p.click('#fx-now')
    }
    const ceiling=Number((await p.innerText('#fx-title')).match(/(4|8) slots/)[1])
    const lanes=await p.locator('.fx-lane').count()
    assert.ok(lanes>=2&&lanes<=ceiling)
    if((await p.innerText('#fx-status'))==='Stopped'){
      assert.match(await p.innerText('#fx-split'),/unanswered at stop/)
      assert.match(await p.innerText('#fx-graph'),/No independent grade/)
      assert.doesNotMatch(await p.innerText('#fx-results'),/Running|Queued/)
      assert.equal(await p.locator('[data-began]').count(),0)
      await p.click('#fx-prev')
      assert.match(await p.innerText('#fx-split'),/requests in flight/)
      await p.click('#fx-now')
    }else assert.match(await p.innerText('#fx-split'),/requests in flight/)
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await p.click('#fx-other')
    await p.waitForSelector('#fx-graph .fx-lane')
    assert.equal(await p.locator('.fx-lane').count(),2)
  }
  assert.deepEqual(errors,[])
  console.log('Replay, choices, filters, grades, mobile width and archive navigation passed')
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
