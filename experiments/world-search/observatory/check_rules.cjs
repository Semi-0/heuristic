// Run on the private HTML from check_rules.clj. No service or provider.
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
  assert.equal(runs.length,2)
  assert.doesNotMatch(JSON.stringify(runs),/\/home\/|"observations"|"roster"|"library"/)
  for(const [index,run] of runs.entries()){
    await page.selectOption('#runs',String(index))
    const orders=run.events.filter(e=>e.action==='scheduled')
    assert.equal(orders.length,8)
    assert.equal(await page.locator('#runStats .stat').filter({hasText:'Released'}).locator('b').textContent(),'7')
    await inspector.getByText('Last decision',{exact:false}).click()
    assert.match(await inspector.innerText(),/Started hall/)
    for(const [i,e] of orders.entries()){
      await seek(e)
      const card=inspector.locator('.order')
      const detail=await card.innerText()
      assert(detail.includes(([2,4].includes(i)?'Continuation rebuilt':i?'Continuation in memory':'New policy')))
      assert.equal(detail.includes('Checkpoint saved · label 47'),[1,3].includes(i))
      assert.equal(detail.includes('Retained source unchanged'),![0,3].includes(i))
      assert.equal(detail.includes('hour-v1'),i===3)
      assert.equal(detail.includes('No new grants · 2 idle'),i===6)
      const values=await card.locator('.meter').evaluateAll(nodes=>nodes.map(el=>parseFloat(el.firstChild.style.width)))
      assert.equal(values.length,5)
      assert(Math.abs(values.reduce((a,b)=>a+b)-100)<0.001)
      const ns=e.experiment['phases-ns']
      for(const [j,key] of ['world','bindings','source','result'].entries())
        assert(Math.abs(values[j]-ns[key]/1e4/e.experiment.duration)<0.001)
      if(i===3&&process.argv[3]){
        await inspector.evaluate(el=>el.scrollTop=0)
        await page.screenshot({path:join(process.argv[3],index+'-'+width+'.png'),fullPage:true})
      }
      await card.locator('summary').click()
      const expanded=await card.innerText()
      assert.match(expanded,/strategy:instrument/)
      assert.equal(expanded.includes('hour-v1'),i>=3)
      assert(await fits())
    }
    await inspector.getByText('Previous source change').click()
    assert.match(await inspector.innerText(),/Started clock/)
    await inspector.getByText('Previous source change').click()
    assert.match(await inspector.innerText(),/Started venue/)
    assert.doesNotMatch(await inspector.innerText(),/hour-v1|Previous source change|Checkpoint saved/)
    await inspector.locator('.workspace-code summary').click()
    assert.equal((await inspector.innerText()).includes('study:remember'),run.name==='Remember rules')
    await seek(run.events[0])
    assert.doesNotMatch(await inspector.innerText(),/Last decision|Continuation|Retained Lain source/)
  }
  // Stream the same receipts into the viewer in two prefixes. The
  // intermediate render has no access to the second retained action.
  await page.evaluate(()=>document.querySelector('#live').click())
  const prefix=async n=>page.evaluate(n=>{
    const run=JSON.parse(document.querySelector('#data').textContent)[0]
    receive([{name:run.name,events:run.events.slice(0,n)}])
  },n)
  await prefix(9)
  assert.match(await inspector.innerText(),/Continuation rebuilt/)
  assert.doesNotMatch(await inspector.innerText(),/hour-v1/)
  await prefix(12)
  assert.match(await inspector.innerText(),/Source retained · hour-v1/)
  await page.click('#prev')
  assert.doesNotMatch(await inspector.innerText(),/hour-v1/)
  assert.deepEqual(errors,[])
  console.log(width,'passed two rule histories, grants, checkpoints, duration breakdowns and rewind')
  await page.close()
}
;(async()=>{
  const browser=await firefox.launch()
  try{for(const width of [1344,390])await check(browser,width)}
  finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
