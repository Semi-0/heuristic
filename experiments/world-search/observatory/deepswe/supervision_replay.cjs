// Check the private four-session export without an HTTP listener.
const assert=require("node:assert/strict")
const path=require("node:path")
const {pathToFileURL}=require("node:url")
const {firefox}=require("playwright")
;(async()=>{
 const b=await firefox.launch({headless:true})
 const failures=[]
 try {
  for(const width of [1344,390]){
   const page=await b.newPage({viewport:{width,height:920}})
   page.setDefaultTimeout(5000)
   page.on("pageerror",e=>{console.error(e.message,e.stack);failures.push(e.message)})
   page.on("request",r=>{if(!r.url().startsWith("file:"))failures.push("remote request")})
   await page.goto(pathToFileURL(path.resolve(process.argv[2])).href)
   const select=page.locator("#ds-run"),g=page.locator("#ds-graph"),details=page.locator("#ds-detail")
   assert.equal(await select.locator("option").count(),4)
   for(let j=0;j<4;j++){
    await select.selectOption({index:j})
    assert.equal(await g.locator('[data-node="proof"]').count(),j===1?0:1)
    assert.equal(await g.getByText('No verified repair',{exact:true}).count(),j===1?1:0)
    assert.equal(await g.getByText('Review expired',{exact:true}).count(),j<2?1:0)
    assert.equal(await g.getByText('Tool · Command started',{exact:true}).count(),j===2?1:0)
    assert.equal(await g.getByText('Tool · Queued reply discarded',{exact:true}).count(),j===3?1:0)
    assert.equal(await g.getByText('Late · Standby grant',{exact:true}).count(),j===1?0:1)
    assert(!/NaN|undefined/.test(await page.locator('#ds-stats').innerText()))
    assert(await g.evaluate(g=>{
     const seen=new Set()
     for(const n of g.querySelectorAll('[data-node]')){
      if(seen.has(n.dataset.node))return false
      if(n.dataset.parents&&!n.dataset.parents.split(' ').every(k=>seen.has(k)))return false
      seen.add(n.dataset.node)
     }
     return true
    }))
    await g.locator("[data-node]").evaluateAll(nodes=>{
     const ids=nodes.map(n=>n.dataset.node)
     for(const id of ids){
       document.querySelector('[data-node="'+id+'"]').click()
       document.querySelector('#ds-live').click()
     }
    })
    await g.getByText('Supervision plan',{exact:true}).click()
    assert.match(await details.innerText(),/plan:supervise/)
    assert.equal(await g.locator('[data-node="proof"]').count(),0)
    await page.locator('#ds-live').click()
    if(j<2){
     await g.getByText('Review expired',{exact:true}).click()
     assert.match(await details.innerText(),j===0?/Late · idle → active/:/Late · idle/)
     assert.match(await details.innerText(),j===0?/Grants · Late/:/Grants · none/)
     assert.equal(await g.getByText('Late · Command started',{exact:true}).count(),0)
     await page.locator('#ds-live').click()
    }
    await page.locator('#ds-show-time').click()
    assert(await page.locator('#ds-lanes').isVisible())
    await page.locator('#ds-show-graph').click()
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
   }
   await page.close()
   console.log(width,'px, four sessions, all nodes, deadlines, directed edges, source, proof and timeline checked')
  }
  assert.deepEqual(failures,[])
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
