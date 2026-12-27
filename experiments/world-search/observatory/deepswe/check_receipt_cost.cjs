// Compare trusted, local, redacted exports. Never evaluate page scripts.
'use strict'
const fs=require('node:fs'),path=require('node:path')
const assert=require('node:assert/strict')
const read=file=>fs.readFileSync(path.join(process.argv[2],file),'utf8')
const costs=require('node:vm').runInNewContext(
  fs.readFileSync(path.join(__dirname,'receipt_cost.js'),'utf8')+'\nreceiptCosts')
function data(file){
  const payload=read(file).split('<script id="ds-offline" type="application/json">')[1].split('</script>')[0]
  return JSON.parse(payload).arms.map(a=>a.events)
}
const [early,paced]=data('flash.html'), [interrupt]=data('interrupt.html'), [repair]=data('backjump.html')
const scc=JSON.parse(read('observed/index.json')).deepswe.arms[0].events
const results={}
for(const [name,events] of Object.entries({early,paced,interrupt,repair,scc})){
  const first=[],retired=[]
  let repeated=0
  for(let i=0;i<events.length;i++){
    const report=costs(events,i)
    assert.deepEqual(report,costs(events.slice(0,i+1),i))
    if(!report)continue
    const {index,deliveries}=report
    const receive=events[index]
    assert.equal(receive.k,'context')
    if(report.retired!=null){
      assert.equal(events[i].k,'retired')
      assert.equal(events[i].request,receive.request)
      retired.push([i,report.retired])
      continue
    }
    for(const d of deliveries){
      assert(receive.evidence.includes(d.id)&&events[d.id].readers.includes(receive.r))
      const earliest=events.findIndex(e=>e.r===receive.r&&e.k==='context'&&e.evidence.includes(d.id))
      if(earliest!==index){
        repeated++
        assert.equal(d.earlier,earliest)
        continue
      }
      assert.equal(d.earlier,null)
      const origin=events[d.source],evidence=events[d.id]
      if(d.kind==='Exit status')assert.equal(evidence.dispatchResult,d.source)
      else if(d.kind==='Backjump')assert.equal(evidence.refutedBy,d.source)
      else if(d.kind==='Note')assert(origin.peerNote&&d.id===d.source)
      else assert.equal(origin.link,d.id)
      assert.equal(receive.t-origin.t,d.elapsed)
      const orders=events.filter(e=>e.k==='order'&&e.t>origin.t&&e.t<=receive.t)
      assert.equal(d.split.count,orders.length)
      assert.equal(d.split.allocation,orders.reduce((t,e)=>t+e.cost,0))
      assert(d.split.allocation<=d.elapsed)
      if(name==='scc')assert.equal(d.split.policy,null)
      else assert.equal(d.split.policy,orders.reduce((t,e)=>t+e.offerMs,0))
      first.push([i,d.source,d.kind,d.elapsed,d.split.allocation,d.split.policy])
    }
  }
  results[name]={first,repeated,retired}
}
assert.deepEqual(results.early,{first:[[18,14,'Tool result',5440,4668,3925],
    [22,14,'Exit status',61092,14899,13220]],repeated:1,retired:[[43,37095]]})
assert.deepEqual(results.paced.first,[[22,19,'Tool result',5533,4699,4025]])
assert.deepEqual(results.interrupt.first,[[19,15,'Tool result',5921,5395,4567],
    [25,21,'Tool result',6432,6122,5302],[29,15,'Exit status',57004,19694,17204],
    [29,21,'Exit status',50789,14299,12637],[37,31,'Note',13836,12708,11006]])
assert.deepEqual(results.repair.first.slice(1),[[26,22,'Backjump',7168,6556,5944],
    [31,22,'Backjump',52314,16510,14332]])
assert.equal(results.scc.first.length,66)
assert.equal(results.scc.repeated,1341)
const overlap=structuredClone(early)
overlap[16].cost=6000
assert.equal(costs(overlap,18).deliveries[0].split,null)
const denied=structuredClone(interrupt)
denied[31].readers=['architect']
assert(!costs(denied,37).deliveries.some(d=>d.id===31))
console.log(JSON.stringify(results,null,2))
