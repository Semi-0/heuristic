// Run on the private HTML from check_expansion.clj. No service or provider.
'use strict'
const {firefox}=require(process.env.PLAYWRIGHT_PATH||'../../../../lain-editor/node_modules/playwright')
const {pathToFileURL}=require('node:url')
const {join}=require('node:path')
const assert=require('node:assert/strict')

async function check(browser,width){
  const page=await browser.newPage({viewport:{width,height:870}})
  page.setDefaultTimeout(4500)
  const errors=[]
  page.on('pageerror',err=>errors.push(err.message))
  page.on('request',req=>{if(!req.url().startsWith('file:'))errors.push(req.url())})
  await page.goto(pathToFileURL(process.argv[2]).href)
  const runs=await page.locator('#data').evaluate(el=>JSON.parse(el.textContent))
  const seek=e=>page.locator('.tick [data-seq="'+e.seq+'"]').click()
  const inspector=page.locator('.inspector .allocation')
  const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)
  assert.equal(runs.length,1)
  assert.doesNotMatch(JSON.stringify(runs),/\/home\/|"observations"|"roster"|"library"/)
  const orders=runs[0].events.filter(e=>e.action==='scheduled')
  assert.deepEqual(orders.map(e=>e.seq),[2,5,8])
  for(const [i,order] of orders.entries()){
    await seek(order)
    const role=i===2?'width':'height'
    const text=await inspector.innerText()
    assert(text.includes('Started '+role+' · 1 idle'),text)
    assert(text.includes(i===1?'Retained source unchanged':'Source retained'),text)
    const summary=await inspector.locator('.advisory').innerText()
    const bounds=await inspector.locator('.advisory .row').evaluateAll(rows=>rows.map(el=>{
      const {top,bottom}=el.getBoundingClientRect()
      return {top,bottom}
    }))
    assert.equal(bounds.length,7)
    // Firefox rounds the adjacent top and bottom independently.
    assert(bounds.every((box,j)=>!j||box.top+0.001>=bounds[j-1].bottom))
    for(const word of ['unverified','Chosen tells','Other tells','Kept answers',
                       i===2?'[0,1]':'[1,0]',i===1?'false':'true'])
      assert(summary.includes(word),summary)
    assert.equal(await inspector.locator('.order-cost .meter').count(),5)
    assert(await fits())
    if(i===2&&process.argv[3]){
      await inspector.locator('.advisory').scrollIntoViewIfNeeded()
      await page.screenshot({path:join(process.argv[3],width+'.png'),fullPage:true})
    }
    await inspector.locator('.workspace-code summary').click()
    assert.match(await inspector.innerText(),/study:explore/)
    assert(await fits())
  }
  await inspector.getByText('Previous source change').click()
  assert.match(await inspector.innerText(),/Started height/)
  await seek(runs[0].events[0])
  assert.equal(await inspector.locator('.advisory').count(),0)
  await page.evaluate(()=>document.querySelector('#live').click())
  await page.evaluate(()=>{
    const run=JSON.parse(document.querySelector('#data').textContent)[0]
    run.events[2].experiment.brief.label='<img src=x onerror=alert(1)>'+'X'.repeat(120)
    receive([{name:run.name,events:run.events.slice(0,3)}])
  })
  assert.match(await inspector.locator('.advisory').innerText(),/<img src=x/)
  assert.equal(await inspector.locator('.advisory img').count(),0)
  assert(await fits())
  assert.deepEqual(errors,[])
  console.log(width,'passed grants, costs, advisory fields, source history, rewind and escaped labels')
  await page.close()
}
;(async()=>{
  const browser=await firefox.launch()
  try{for(const width of [1344,390])await check(browser,width)}
  finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
