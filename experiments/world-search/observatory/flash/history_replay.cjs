const {firefox}=require(process.env.PLAYWRIGHT_PATH||'../../../../../lain-editor/node_modules/playwright')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
;(async()=>{
 const b=await firefox.launch({headless:true})
 try{
  const errors=[]
  for(const width of [1344,390]){
   const p=await b.newPage({viewport:{width,height:845}})
   p.setDefaultTimeout(5000)
   p.on('pageerror', e=>errors.push(String(e)))
   await p.goto(pathToFileURL(process.argv[2]).href+'#event-513')
   const visible=async()=>assert(await p.evaluate(()=>{
    const bar=document.querySelector('.tick').getBoundingClientRect()
    const button=document.querySelector('.tick .current').getBoundingClientRect()
    return button.width>=12 && button.left>=bar.left && button.right<=bar.right
   }))
   await visible()
   const read=async()=>await p.innerText('.inspector')
   const seek=async seq=>p.locator('.tick [data-seq="'+seq+'"]').click({timeout:3800})
   const check=async (...terms)=>{const s=await read();assert(terms.every(t=>s.includes(t)),s)}
   await check('Request a revision','Observed failure · E3')
   assert(!(await read()).includes('E512'))
   await seek(516)
   await check('Required E3','1/1 required','0/1 required','Requires E2')
   await seek(517)
   await check('Required E512','Adopt proposal','Requires E2','v0 → v1')
   assert(!(await read()).includes('Withdrawn'))
   await seek(520)
   await check('Observed failure · E3','E512 ← E2','Withdrawn','Selection · v1','Requires E2')
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth))
   await p.locator('.inspector .context-edge[data-seq="3"]').click()
   await check('E3','Requires E2')
   await visible()
   await seek(521)
   await visible()
   await check('2 supporting premises')
   assert.equal(await p.locator('.item[data-seq]').count(),522)
   await p.close()
   console.log(width,'passed original miss, new cursor, withdrawal, early source jump and verified endpoint')
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exit(1)})
