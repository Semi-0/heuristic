// Check the local fixture and its exact recorded links, without a server.
const {firefox}=require('playwright')
const {pathToFileURL}=require('node:url')
const path=require('node:path')
const assert=require('node:assert/strict')
;(async()=>{
 const root=path.resolve(process.argv[2])
 const browser=await firefox.launch({headless:true}), errors=[]
 try{
 for(const width of [1344,390]){
  const page=await browser.newPage({viewport:{width,height:920}})
  page.setDefaultTimeout(5000)
  page.on('pageerror',err=>errors.push(String(err)))
  page.on('request',req=>{if(!req.url().startsWith('file:')) errors.push(req.url())})
  await page.goto(pathToFileURL(path.resolve(root,'replay.html')).href)
  const {arms}=await page.locator('#ds-offline').evaluate(el=>JSON.parse(el.textContent))
  const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)
  const seek=n=>page.locator('#ds-scrub').evaluate((el,n)=>{
    el.value=n; el.dispatchEvent(new Event('input',{bubbles:true}))
  },n)
  const graph=page.locator('#ds-graph'), detail=page.locator('#ds-detail')
  const paired=graph.locator('[data-node="paired"]'),links=page.locator('#ds-links')
  assert.equal(arms.length,7)
  assert(!JSON.stringify(arms).match(/\/home\/|committed=|git add|git commit|[a-f0-9]{64}/))
  for(const [index,arm] of arms.entries()){
    await page.selectOption('#ds-run',arm.pair+'/ddb')
    assert((await page.locator('#ds-name').innerText()).includes(arm.label))
    assert((await graph.innerText()).includes('Verified · 3 premises'))
    assert(await fits())
    await page.locator('#ds-show-time').click()
    assert.equal(await page.locator('#ds-lanes .pending').count(),0)
    await page.locator('#ds-show-graph').click()
    const {events}=arm
    const action=events.findIndex(e=>e.k==='intent'&&e.action.endsWith('+revise'))
    assert.equal(await paired.count(),Number(action>=0))
    if(action>=0){
      const start=events.findIndex(e=>e.k==='launched'&&e.intent===action)
      const decision=events.findIndex(e=>e.k==='order'&&e.intent===action)
      const end=events.findIndex(e=>e.launch===start)
      assert(start>action&&decision>action&&end>decision)
      await paired.click()
      assert((await detail.innerText()).includes('propose policy'))
      assert((await links.innerText()).includes('Tool start'))
      await links.getByText(/^Policy decision/).click()
      assert.equal(await detail.locator('pre').textContent(),events[decision].source)
      assert((await graph.innerText()).includes('Left proposal'))
      if(events[decision].granted.includes('right')){
        assert((await graph.locator('[data-node="right"]').innerText()).includes('awaiting request'))
        assert(!(await graph.locator('[data-node="idle"]').innerText()).includes('Right'))
      }
      assert((await graph.innerText()).includes('Awaiting result'))
      assert(!(await graph.innerText()).includes('Receipt withdrawn'))
      assert(await fits())
      if(!index){
        await page.screenshot({path:path.join(root,'dispatch-'+width+'.png'),fullPage:true})
      }
      await links.getByText(/^Worker action/).click()
      await links.getByText(/^Tool start/).click()
      assert((await detail.innerText()).includes('Shell started'))
      await links.getByText(/^(Withdrawal|Tool result)/).click()
      assert((await detail.innerText()).includes(events[end].k==='withdraw'?'withdrawn':'Shell exit'))
      await seek(action-1)
      assert.equal(await paired.count(),0)
      assert(!(await graph.innerText()).includes('Left proposal'))
    }
    const invalid=events.findIndex(e=>e.status==='invalid')
    if(invalid>=0){
      await seek(invalid)
      assert((await graph.innerText()).includes('Proposal rejected'))
      assert((await detail.innerText()).includes('"missing"'))
      assert(await fits())
    }
    await page.locator('#ds-live').click()
    assert((await page.locator('#ds-stats').innerText()).includes(arm.calls+' / 24'))
  }
  console.log(width,'passed seven cases, paired links, source, rejection, withdrawal, rewind and settlement')
  await page.close()
 }
 assert.deepEqual(errors,[])
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
