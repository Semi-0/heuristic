
'use strict'
const $ = s => document.querySelector(s)
const esc = s => String(s ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const paths = {
 graph:'M9 3h6v5H9z M3 16h6v5H3z M15 16h6v5h-6z M12 8v4m-6 4v-4h12v4',
 source:'m8 6-6 6 6 6m8-12 6 6-6 6M14 4l-4 16',
 agents:'M14 20v-1a6 5 0 0 0-12 0v1M8 4a3.5 3.5 0 1 1 0 7 3.5 3.5 0 0 1 0-7M16 4a3.5 3.5 0 0 1 0 7m1 3q5 1 5 6',
 worlds:'m12 2 10 5-10 5L2 7zM2 12l10 5 10-5M2 17l10 5 10-5',
 evidence:'m12 2 8 3v6q0 7-8 11-8-4-8-11V5zM8 11l3 3 5-5',
 recovery:'M3 11a9 9 0 1 1 2 7M3 4v7h7M12 7v5l3 2',
 timeline:'M2 12h4l3-9 5 18 3-9h5', run:'M5 5h14M5 12h14M5 19h14M2 5h.2M2 12h.2M2 19h.2',
 download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5', check:'m5 12 4 4L19 6',
 plus:'M5 12h14M12 5v14',minus:'M5 12h14',fit:'M9 3H3v6M15 3h6v6M3 15v6h6M21 15v6h-6',
 next:'m7 6 8 6-8 6zM18 5v14',prev:'m17 6-8 6 8 6zM6 5v14',
 play:'m6 4 13 8-13 8z',pause:'M8 5v14M16 5v14',cross:'m6 6 12 12M6 18 18 6',
 arrow:'m9 6 6 6-6 6',back:'m10 5-7 7 7 7m-7-7h18',info:'M3 5h18v14H3zM14 5v14',
 expand:'M5 10V5h5m4 0h5v5M5 14v5h5m9-5v5h-5M5 5l5 5m4 4 5 5',
 clock:'M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18M12 7v5l4 2'
}
const icon = (id,n=17) => `<svg aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" fill="${id==='play'?'currentColor':'none'}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[id]||paths.info}"/></svg>`
const btn = (id,label,ico=id) => `<button id="${id}" title="${label}" aria-label="${label}">${icon(ico,16)}</button>`
const title = s => String(s||'').replace(/-/g,' ').replace(/^\w/,c=>c.toUpperCase())
const clock = ms => (ms/1000).toFixed(2)+'s'
const short = s => String(s??'').slice(0,8)
const clip = (s,n=21) => s.length>n ? s.slice(0,n-1)+'…' : s
const pill = (text,status='') => `<span class="pill ${status}">${status==='pass'?icon('check',13):'<i class="dot"></i>'}${esc(text)}</span>`
const views = {graph:'Goal graph',source:'Source',agents:'Agents',worlds:'Worlds',evidence:'Evidence',recovery:'Recovery',timeline:'Timeline'}
const online = ['http:','https:'].includes(location.protocol)
const localFeed = !!$('meta[name=watch]')
let runs=JSON.parse($('#data').textContent), run, events=[], at=0, step=[], plan, jobs, selected, tab, rev, view='graph'
let timer, following=online||localFeed, streamState=online||localFeed?'Connecting':'Offline replay', network=false, inner=false, zoom=1, pan=[0,0], drag
function focus(id) {
  selected=id
  rev=null
  tab=id==='accepted'||obligation(id)?'inspect':'source'
  network=false
  resetZoom()
}
function choose(next) {
  pause()
  run=next
  events=run?.events || []
  at=Math.max(0,events.length-1)
  focus(events.find(e=>e.type==='reopen')?.id||events.find(e=>e.type==='promote')?.id||events.find(e=>e.type==='backjump')?.id||events.find(e=>e.type==='plan')?.waves[0][0].id||'architect')
  view='graph'
  render()
}
function seek(i,auto=true) {
  at=Math.max(0,Math.min(i,events.length-1))
  const e=events[at]
  if(auto && e.id && e.id!==selected) focus(e.id)
  if(auto && ['joint','reopen','recheck'].includes(e.type))tab='inspect'
  if(auto && e.type==='admit') focus(e.admitted[0]||e.active[0]||'accepted')
  rev=null
  if(at<events.length-1) following=false
  render()
}
function pause() { clearInterval(timer);timer=null }
function play() {
  if(timer){pause();render();return}
  following=false
  if(at===events.length-1) seek(0)
  timer=setInterval(()=>{
    if(at+1===events.length-1) pause()
    seek(at+1)
  },350)
  render()
}
function resetZoom(){zoom=1;pan=[0,0]}
const inView=(event,kind)=>!event.views||event.views.includes(kind)
function records(id=selected){return step.filter(e=>e.id===id)}
function attempts(id=selected){return records(id).filter(e=>e.type==='reply')}
function obligation(id){return plan?.obligations?.find(j=>j.id===id)}
function invalidatedAt(id){
  const role=groupFor(id)?.id||id
  return step.findLast(e=>e.type==='reopen'&&e.invalidated.includes(role))?.seq??-1
}
function promotion(id){
  const after=invalidatedAt(id)
  return step.findLast(e=>e.id===id&&e.seq>after&&
    (e.type==='promote'||(e.type==='recheck'&&e.pass&&e.winner!==id)))
}
function groupFor(id){return jobs.find(j=>j.alternatives?.some(a=>a.id===id))}
function check(id=selected,r=null){
  const win=promotion(id)
  const after=invalidatedAt(id)
  return step.findLast(e=>(e.id===id||e.id===win?.winner)&&
    ['checked','join','rejected','joint','recheck'].includes(e.type)&&
    (r?e.revision===r:e.seq>after))
}
function status(id) {
  if(id==='architect'&&plan)return 'pass'
  if(id==='accepted'&&step.at(-1)?.type==='stopped')return 'fail'
  if(id==='accepted'&&!check(id)&&[...jobs,...(plan?.obligations||[])].some(j=>status(j.id)!=='pass'))return 'pending'
  const parent=groupFor(id),win=parent&&promotion(parent.id)
  if(win)return win.winner===id?'pass':'closed'
  const race=jobs.find(j=>j.id===id)?.alternatives
  if(race&&!promotion(id))return race.some(a=>status(a.id)==='running')?'running':'pending'
  const e=records(id).filter(e=>inView(e,'graph')).at(-1)
  if(invalidatedAt(id)>=(e?.seq??0))return 'pending'
  if(!e||e.cause==='withdrawn')return 'pending'
  if(['plan','dispatch','reply','resume','backjump'].includes(e.type))return 'running'
  return e.pass||e.type==='accepted'?'pass':'fail'
}
const names={pass:'Verified',fail:'Failed',running:'Running',pending:'Pending',closed:'Superseded'}
function header() {
  const start=events[0],last=step.at(-1),stats=last.metrics
  const stop=last.type==='stopped',done=last.type==='accepted'
  const calls=step.filter(e=>e.type==='dispatch').length, repairs=step.filter(e=>e.type==='dispatch'&&e.kind==='repair').length
  const passed=jobs.filter(j=>status(j.id)==='pass').length
  const mode=start.mode==='live'?'Live model · '+(start.model||'Flash'):start.mode==='replay'?'Computational replay':'Scripted · '+title(start.mode)
  $('#runHead').innerHTML=`<div class="row"><h1>${esc(start.title)}</h1>${pill(stop?'Stopped':done?'Verified':'In progress',stop?'fail':done?'pass':'running')}</div>
    <p>${esc(mode)} &nbsp; / &nbsp; ${plan?`${passed} of ${jobs.length} jobs verified`:'Planning'} &nbsp; / &nbsp; ${esc(stop?title(last.reason):stats?.checks?stats.checks+' checks passed':clock(last.ms))}</p>`
  $('#runStats').innerHTML='<div class="kicker">Run summary</div>'+Object.entries({
    'Duration':clock(last.ms),'Requests':calls,'Repairs':repairs,'Peak in flight':stats?.['peak-requests']??'–','Events':step.length
  }).map(([k,v])=>`<div class="stat"><span>${k}</span><b>${esc(v)}</b></div>`).join('')
}
function graphNode(id,label,sub,x,y) {
  const s=status(id),color={pass:'#098572',fail:'#cb522e',pending:'#a6b0bd',running:'#346acc',closed:'#788496'}[s]
  const repaired=records(id).some(e=>['backjump','reopen'].includes(e.type))
  return `<g class="node ${s==='pass'?'passed':s==='fail'?'failed':''} ${selected===id?'selected':''}" data-id="${esc(id)}" tabindex="0" role="button" aria-label="${esc(label)} · ${names[s]}" transform="translate(${x-101},${y-32})">
    <rect class="card" width="202" height="64" rx="11"/>
    <circle cx="23" cy="32" r="10" fill="${color}" opacity="${s==='pending'?.25:1}"/>
    <path d="${s==='pass'?'m18 32 3 3 6-7':s==='fail'?'m19 28 8 8m-8 0 8-8':'M20 32h6'}" fill="none" stroke="white" stroke-width="2" stroke-linecap="round"/>
    <text x="42" y="27">${esc(clip(label,17))}</text><text x="42" class="desc" y="47">${esc(clip(sub,18))}</text>
    ${repaired?'<g transform="translate(193,-4)"><circle r="11" fill="#ffebda" stroke="#f4b77d"/><path d="M-5 0a5 5 0 1 1 1 3M-5-4v4h4" fill="none" stroke="#be502b" stroke-width="1.5"/></g>':''}</g>`
}
function graph() {
  const waves=[[{id:'architect',needs:[]}]]
  for(const wave of plan?.waves||[]){
    const alternatives=wave.flatMap(j=>j.alternatives||[])
    if(alternatives.length)waves.push(alternatives)
    waves.push(wave)
  }
  const decision=step.findLast(e=>e.type==='admit')
  if(plan?.obligations?.length)waves.push(plan.obligations)
  const goals=[...jobs,...(plan?.obligations||[])]
  const terminals=goals.filter(j=>!goals.some(k=>k.needs.includes(j.id)))
  if(plan) waves.push([{id:'accepted',needs:terminals.map(j=>j.id)}])
  const width=Math.max(450,...waves.map(w=>w.length*226+36)),height=waves.length*112
  const coords=new Map()
  let cards='',edges=''
  waves.forEach((wave,i)=>wave.forEach((j,k)=>{
    const x=width/2+(k-(wave.length-1)/2)*226,y=56+i*112
    const root=j.id==='accepted',author=j.id==='architect'
    const waiting=decision&&status(j.id)==='pending',missing=waiting?j.needs.filter(id=>status(id)!=='pass'):[]
    const win=promotion(j.id),group=groupFor(j.id)
    const desc=root?(check(j.id)?.checks?.length?check(j.id).checks.length+' checks':'Integration'):author?'Goal graph':
      obligation(j.id)?'Public check':check(j.id)?.type==='recheck'?'Rechecked source':
      status(j.id)==='pending'&&invalidatedAt(j.id)>=0?
        (attempts(j.id).length?'Needs recheck':'Waiting for inputs'):
      win?'Via '+title(win.winner):j.alternatives?j.alternatives.length+' alternatives':
      status(j.id)==='closed'?'Superseded':decision?.held?.includes(j.id)?'Checking sibling':
      decision?.exhausted?.includes(j.id)?'At request limit':
      group&&status(j.id)==='pass'?'Selected result':
      waiting&&decision.admitted.includes(j.id)?'Selected':
      waiting&&decision.ready.includes(j.id)?'Waiting for slot':
      waiting&&decision.blocked.includes(j.id)?(missing.length>1?'Needs '+missing.length+' results':missing.length?'Needs '+missing[0]:'Ready'):
      j.owns.join(', ') + (attempts(j.id).length>1?' · v'+attempts(j.id).length:'')
    coords.set(j.id,[x,y])
    cards+=graphNode(j.id,root?'Acceptance':title(j.id),desc,x,y)
    const inputs=j.alternatives?.map(a=>a.id)||j.needs
    for(const id of inputs.length?inputs:author?[]:['architect']) {
      const [a,b]=coords.get(id),mid=(y+b)/2
      const on=j.alternatives?win?.winner===id:status(id)==='pass'
      // Take long edges around intermediate rows so they never appear to
      // enter an unrelated job. Split their endpoints from the short edges.
      const side=a<width/2?-1:1,rail=side<0?14:width-14
      const long=y-b>112,end=long?x+side*54:x
      const route=long?
        `C${a} ${b+70},${rail} ${b+42},${rail} ${b+76} V${y-76} C${rail} ${y-42},${end} ${y-70},${end} ${y-33}`:
        `C${a} ${mid+14},${x} ${mid-14},${x} ${y-33}`
      edges+=`<path class="edge ${on?'on':''} ${j.alternatives?'choice':''}" d="M${a} ${b+32} ${route}"/><circle cx="${end}" cy="${y-33}" r="3" fill="${on?'#63a797':'#abb9c8'}"/>`
    }
  }))
  return [width,height,edges+cards]
}
function semantic(scene) {
  const nodes=scene.nodes
  const xs=nodes.map(n=>n.position[0]),ys=nodes.map(n=>n.position[1])
  const x0=Math.min(...xs)-88,y0=Math.min(...ys)-54
  const width=Math.max(...xs)-x0+88,height=Math.max(...ys)-y0+54
  const pos=i=>[xs[i]-x0,ys[i]-y0]
  const links=scene.edges.map(([a,b])=>{
    const [x,y]=pos(a),[u,v]=pos(b)
    return `<path class="edge" d="M${x} ${y} L${u} ${v}"/><circle cx="${.4*x+.6*u}" cy="${.4*y+.6*v}" r="3" fill="#5f94c0"/>`
  }).join('')
  return [width,height,links+nodes.map(n=>{
    const [x,y]=pos(n.id),prop=n.kind==='propagator'
    return `<g transform="translate(${x},${y})"><title>${esc(n.kind+' · '+n.label)}</title><rect x="-63" y="-22" rx="${prop?6:22}" width="126" height="44" fill="${prop?'#e1f6ef':'#fff'}" stroke="${prop?'#75bbaa':'#b8c5d6'}"/><text text-anchor="middle" fill="#24374e" font-size="13" y="4">${esc(clip(n.label,16))}</text></g>`
  }).join('')]
}
function canvas(){
  const capture=check(selected,rev)?.scene
  if(!capture) network=false
  const scene=network?(inner&&capture.inner?.nodes.length?capture.inner:capture):null
  const [width,height,content]=scene?semantic(scene):graph()
  const legend=scene?[['#63bbaa','Propagator'],['#b8c5d6','Cell']]:[['#098572','Verified'],['#346acc','Running'],['#a6b0bd','Pending'],['#e58a52','Backjump'],['#cb522e','Failed']]
  if(!scene&&jobs.some(j=>j.alternatives))legend.push(['#788496','Superseded'])
  return `<div class="panel"><div class="bar"><h2>${scene?btn('returnGraph','Return to graph','back')+esc(title(selected)):icon('graph')+'Goal graph'}</h2>
    <div class="tools">${scene&&capture.inner?`<button id="scope" class="smallbtn">${inner?'Outer':'Inner'} scope</button>`:''}
    ${btn('minus','Zoom out')}<span class="mono" id="scale">${Math.round(zoom*100)}%</span>${btn('plus','Zoom in')}<i class="divider"></i>${btn('fit','Fit graph')}</div></div>
    <div class="canvas"><svg viewBox="0 0 ${width} ${height}" aria-label="${scene?'Semantic network':'Goal dependencies'}">
    <g id="plane" transform="translate(${pan.join(' ')}) scale(${zoom})">${content}</g></svg></div>
    <div class="legend">${legend.map(([c,t])=>`<span><i class="dot" style="color:${c}"></i>${t}</span>`).join('')}${scene?`<span>${scene.nodes.length} nodes · ${scene.edges.length} edges</span>`:''}</div></div>`
}


function code(text,other,style='changed'){
  return `<pre class="code">${String(text).split('\n').map((line,i)=>{
    const html=esc(line).replace(/\b(define|network|if|job|all-goals|recover|agent|verify)\b/g,'<b>$1</b>').replace(/\b([0-9]+)\b/g,'<em>$1</em>')
    return `<span class="${other&&other.split('\n')[i]!==line?style:''}"><i>${i+1}</i>${html}</span>`
  }).join('')}</pre>`
}
function checks(e) {
  if(!e?.checks)return '<p>No checks have settled yet.</p>'
  return e.checks.map(c=>`<div class="check ${c.pass?'':'bad'}">${icon(c.pass?'check':'cross',15)}<code>${esc(c.expression)}</code><b>${esc(c.actual)}${c.pass?'':' ≠ '+esc(c.expected)}</b></div>`).join('')
}
function proof(e){
  if(!e?.support||!inView(e,'inspect'))return ''
  return `<section><div class="blocktitle">TTMS support</div>${e.support.map(p=>`<div class="check">${icon('evidence',15)}${esc(p.id)}<b>${esc(p.status)} · v${esc(p.version)}</b></div>`).join('')}
    <p>Checkpoint <code>${esc(short(e.world))}</code></p></section>`
}
function sourceFor(id,r){
  if(id==='accepted'||obligation(id))return plan&&inView(plan,'source')?plan.controller:null
  const replies=attempts(promotion(id)?.winner||id).filter(e=>inView(e,'source'))
  return (r?replies.find(e=>e.revision===r):replies.at(-1))?.source
}
function recoveryInfo(jump){
  if(!jump)return ''
  const outstanding=step.filter(e=>e.seq<jump.seq&&e.type==='dispatch'&&
    !step.some(a=>a.seq<jump.seq&&a.id===e.id&&a.revision===e.revision&&['retire','unavailable','reply'].includes(a.type)))
  const running=outstanding.map(e=>groupFor(e.id)?.id||e.id)
  const pending=(jump.deferred||[]).filter(id=>!running.includes(id))
  const reopened=jump.invalidated.filter(id=>!pending.includes(id))
  const failure=step.findLast(e=>e.seq<jump.seq&&e.type==='joint'&&e.id===jump.check&&!e.pass&&
    e.versions.every((v,i)=>jump.versions[i]===v))
  return `<section class="hint recovery"><strong>${jump.reused?'Reused failure':'Dependency backjump'} · ${esc(title(jump.pivot))}</strong>
     <br>${esc(jump.reason)}
     <br>Support &nbsp; ${esc(jump.involved.map((id,i)=>id+' #'+jump.versions[i]).join(', '))}
     <br>Retained &nbsp; ${esc(jump.retained.join(', ')||'none')}
     <br>Reopened &nbsp; ${esc(reopened.join(', '))}
     ${running.length?'<br>Still running &nbsp; '+esc([...new Set(running)].join(', ')):''}
     ${pending.length?'<br>Waiting for inputs &nbsp; '+esc(pending.join(', ')):''}
     <div class="history">${failure?'<button data-seq="'+failure.seq+'">Failed check</button>':''}
       <button data-seq="${jump.seq}">View event ${jump.seq+1}</button></div></section>`
}
function inspector(labels=['source','inspect']){
  const group=groupFor(selected)
  const job=jobs.find(j=>j.id===selected)||group?.alternatives.find(a=>a.id===selected)
  const contest=group||(job?.alternatives?job:null),win=contest&&promotion(contest.id)
  const race=contest?`<section class="hint contest"><strong>${win?'Verified via '+esc(title(win.winner)):'First verified result wins'}</strong>
     <div class="history">${[contest,...contest.alternatives].map(j=>`<button data-id="${esc(j.id)}" class="${j.id===selected?'active':''}">${esc(title(j.id))} · ${names[status(j.id)]}</button>`).join('')}</div>
     ${win?'Only '+esc(title(win.winner))+' supplies '+esc(contest.owns.join(', '))+'.':'All authors share the same contract.'}</section>`:''
  const replies=attempts(),revision=rev||replies.at(-1)?.revision
  const result=check(selected,rev),state=rev&&result?(result.pass?'pass':'fail'):status(selected)
  const gate=obligation(selected)
  const brief=job?.brief||(gate?'Public check over '+gate.needs.join(', ')+'.':selected==='architect'?'Decompose the problem into jobs and assign output ports.':'Join the verified implementations and run the complete test suite.')
  const jump=step.findLast(e=>e.type==='reopen'&&e.invalidated.includes(selected))
  const recovery=recoveryInfo(jump)
  const reuse=result?.type==='recheck'?'<section class="hint">'+(result.reused?'Reused a check for identical sources.':'Rechecked the saved source with its current dependencies.')+' No author request was needed for this check.</section>':''
  const src=sourceFor(selected,revision)
  const decision=step.at(-1)?.type==='admit'?step.at(-1):null
  const assignment=decision?`<section class="hint dispatch-info"><b>${esc(title(decision.phase))} · ${decision.slots} free of ${events[0].capacity} slots</b>
    <br>Selected &nbsp; ${esc(decision.admitted.join(', ')||'none')}
    <br>In flight &nbsp; ${esc(decision.active.join(', ')||'none')}
    ${decision.queued?.length?'<br>Replies queued &nbsp; '+esc(decision.queued.join(', ')):''}
    ${decision.held?.length?'<br>Awaiting sibling check &nbsp; '+esc(decision.held.join(', ')):''}
    ${decision.exhausted?.length?'<br>At request limit &nbsp; '+esc(decision.exhausted.join(', ')):''}
    <br>Waiting for evidence &nbsp; ${esc(decision.blocked.join(', ')||'none')}
    <br>Verified &nbsp; ${esc(decision.done.join(', ')||'none')}</section>`:''
  const policy=selected==='accepted'&&src&&plan?.policy?`<section><div class="blocktitle">team.lain ${icon('source',15)}</div>${code(plan.policy)}</section>`:''
  const versions=replies.length<2?'':`<div class="history">${replies.map(r=>`<button data-rev="${r.revision}" class="${r.revision===revision?'active':''}">v${r.revision} · ${names[check(selected,r.revision)?.pass?'pass':check(selected,r.revision)?'fail':'running']}</button>`).join('')}</div>`
  const prev=replies.find(e=>e.revision===revision-1)
  const compare=prev?`<section><div class="blocktitle">Previous revision · v${prev.revision}</div>${code(prev.source,src,'removed')}</section>`:''
  const warning=result?.reason?`<section class="hint warn">${esc(result.reason)}${result.reused?'<br>Reused check from '+esc(title(result.reused.id))+' v'+esc(result.reused.revision):''}</section>`:''
  const expand=result?.scene?`<button class="bordered" id="network">${icon(network?'back':'expand',15)}${network?'Return to goal graph':'Inspect network'}</button>`:''
  const body=tab==='source'?`<section><div class="blocktitle">${esc(selected==='accepted'||gate?'controller':selected)}.lain${icon('source',15)}</div>${src?code(src,prev?.source):'<p>Awaiting source.</p>'}${expand}</section>
  ${policy}${warning}${result?.checks?`<section><div class="blocktitle">Checks <span>${result.checks.filter(c=>c.pass).length} / ${result.checks.length}</span></div>${checks(result)}</section>`:''}${compare}`:
  `${warning}<section>${checks(result)}${expand}</section>${proof(result)}${job?`<section class="hint">Owns ${esc(job.owns.join(', '))}<br>Requires ${esc(job.needs.join(', ')||'no other jobs')}</section>`:''}`
  return `<div class="panel inspector"><div class="bar"><h2>${icon('info')}Inspector</h2>${pill(names[state],state)}</div>
   <div class="scroll"><div class="detail"><h3>${esc(title(selected))}</h3><p>${esc(brief)}</p></div>
   <div class="tabs">${labels.map(k=>`<button data-tab="${k}" class="${tab===k?'active':''}">${icon(k==='source'?'source':'evidence',15)}${k==='source'?'Source':'Evidence'}</button>`).join('')}</div>
   <div class="tabbody"><section style="margin-top:14px">${assignment}${recovery}${reuse}${race}${versions}${body}</section></div></div></div>`
}
function description(e) {
  switch(e.type){
    case 'step':return `${title(e.op)} · ${e.ready} ready · ${e.waiting} waiting${e.parked?' · '+e.parked+' tickets held':''} · ${e.joins} joins`
    case 'dispatch':return `${title(e.kind)} · revision ${e.revision} · from ${short(e.parent)}`
    case 'admit':return `${title(e.phase)} · ${e.admitted.length?'Start '+e.admitted.join(', '):'No new requests'} · ${e.active.length} in flight · ${e.blocked.length} blocked`
    case 'promote':return `${title(e.winner)} verified ${e.id} · Superseded ${e.superseded.join(', ')}`
    case 'retire':return `Stopped waiting for ${e.id} v${e.revision} · ${e.cause==='withdrawn'?'Inputs invalidated':title(e.goal)+' verified'}`
    case 'unavailable':return `${title(e.reason)} · No proof received`
    case 'reply':return `Revision ${e.revision} · ${e.latency} ms worker${e['queue-ms']!=null?' · '+e['queue-ms']+' ms queued':''}${e.tokens?' · '+e.tokens+' tokens':''}`
    case 'reopen':return `${e.reused?'Reused failure for':'Failed'} ${e.check} · Repair ${e.pivot} · Kept ${e.retained.join(', ')||'no other jobs'}`
    case 'recheck':return e.reason||`Rechecked ${e.id} v${e.revision} with updated dependencies`
    case 'joint':case 'checked':case 'join':return e.reason||`${e.checks?.filter(c=>c.pass).length||0} of ${e.checks?.length||0} checks passed`
    case 'plan':return `${e.waves.flat().length} jobs · ${e.waves.length} dependency levels`
    case 'backjump':return `Restored ${short(e.world)} from ${short(e.from)}. Retained ${e.retained.join(', ')||'no sibling jobs'}.`
    case 'accepted':return `Verified all ${e.metrics.checks} checks · held out [${e.metrics.held.join(', ')}]`
    case 'start':return e.problem
    default:return title(e.reason||e.kind||e.type)
  }
}
function lanes(){
  const calls=step.filter(e=>e.type==='dispatch')
  if(!calls.length)return ''
  return '<div class="lanes"><div class="blocktitle">Open requests · event order</div>'+calls.map(e=>{
    const stop=step.find(r=>['reply','unavailable','retire'].includes(r.type)&&r.revision===e.revision&&r.id===e.id)
    const start=e.seq/step.length*100, width=((stop?.seq??step.length)-e.seq)/step.length*100
    return `<button data-event="${e.seq}"><span>${esc(clip(title(e.id),14))} · ${e.revision}</span><i><b style="left:${start}%;width:${width}%;background:${e.kind==='repair'?'#d78750':'#369b91'}"></b></i></button>`
  }).join('')+'</div>'
}
function items(){
  const tests=['checked','joint','recheck']
  const kinds={source:['reply','plan'],agents:['admit','dispatch','reply','promote','retire','unavailable'],worlds:[...tests,'join','backjump','reopen'],evidence:[...tests,'join','promote','reopen'],recovery:['backjump','reopen','rejected','stopped','unavailable']}
  const filtered=step.filter(e=>!kinds[view]||kinds[view].includes(e.type)||view==='recovery'&&tests.includes(e.type)&&!e.pass)
  const list=filtered.map(e=>{
    const state=e.pass===false||['backjump','reopen','rejected','stopped'].includes(e.type)?'fail':e.pass?'pass':''
    const desc=view==='worlds'&&e.type!=='backjump'?`${short(e.parent||'join')} → ${short(e.world)} · ${description(e)}`:description(e)
    return `<button data-event="${e.seq}" class="item ${e.id===selected&&(!rev||e.revision===rev)?'active':''}"><time>${clock(e.ms)}</time><span class="grow"><b>${esc(title(e.id||e.op||e.type))}</b><p>${esc(desc)}</p></span>${pill(title(e.type),state)}${icon('arrow',14)}</button>`
  }).join('')
  return `<div class="panel"><div class="bar"><h2>${icon(view)}${views[view]}</h2><span class="small">${filtered.length} events</span></div>
    <div class="list">${view==='agents'?lanes():''}${list||'<div class="empty">No matching events at this step.</div>'}</div></div>`
}
function timeline(){
  const e=events[at]
  const ticks=events.map((evt,i)=>`<button data-seq="${i}" title="${esc((i+1)+' · '+title(evt.type)+' '+(evt.id||evt.op||''))}" aria-label="Event ${i+1}" class="${inView(evt,'timeline')?'tracked':''} ${evt.pass===false||['rejected','stopped'].includes(evt.type)?'error':evt.type} ${i===at?'current':i>at?'future':''}"></button>`).join('')
  return `<div class="panel timeline">
   <div class="bar"><h2>${icon('timeline')}Timeline</h2><div class="playback">${btn('prev','Previous event')}${btn('play',timer?'Pause':'Play replay',timer?'pause':'play')}${btn('next','Next event')}<span class="divider"></span><span class="mono">${at+1} / ${events.length}</span></div></div>
   <div class="tick">${ticks}</div><input id="scrub" aria-label="Replay position" type="range" min="0" max="${events.length-1}" value="${at}">
   <div id="caption"><div><b>${esc(title(e.type))}</b> &nbsp; ${esc(description(e))}</div><time>${clock(e.ms)} / ${clock(events.at(-1).ms)}</time></div>
   </div>`
}
// The declared layout only selects known, read-only view constructors.
function layout(d){
  switch(d.kind){
    case 'link':return layout(d.args[1])
    case 'below':case 'beside':return `<div class="${d.kind}">${d.args.map(layout).join('')}</div>`
    case 'tabs':return inspector(d.args[0].map(t=>t.kind).filter(k=>['source','inspect'].includes(k)))
    case 'graph':return view==='graph'?canvas():items()
    case 'timeline':return timeline()
    case 'inspect':case 'source':return inspector([d.kind])
    default:return ''
  }
}
function render(){
  const scroll=$('.scroll')?.scrollTop||0,previousList=$('.list')?.scrollTop||0
  $('nav').innerHTML=Object.entries(views).map(([id,label])=>`<button title="${label}" aria-label="${label}" data-view="${id}" class="${id===view?'active':''}">${icon(id,18)}<span>${label}</span></button>`).join('')
  $('#observer').innerHTML='<i class="dot"></i><span class="connection">'+streamState+'</span>'
  $('#live').hidden=!online&&!localFeed
  $('#live').textContent=following?'Following live':'Follow live'
  $('#runs').innerHTML=runs.map((r,i)=>`<option value="${i}" ${run===r?'selected':''}>${esc(r.events[0].title)} · ${esc(r.events[0].mode)} · ${i+1}</option>`).join('')
  $('#download').disabled=!events.length
  if(!events.length){
    $('#workspace').innerHTML='<div class="empty">Waiting for the first recorded run.</div>'
    return
  }
  step=events.slice(0,at+1)
  plan=step.find(e=>e.type==='plan')
  jobs=plan?.waves.flat()||[]
  if(!plan) focus('architect')
  header()
  const main=plan?.layout?layout(plan.layout):`<div class="beside">${view==='graph'?canvas():items()}${inspector()}</div>${timeline()}`
  $('#workspace').innerHTML=main
  if($('.scroll'))$('.scroll').scrollTop=scroll
  if($('.list'))$('.list').scrollTop=previousList
  $('#prev').disabled=at===0
  $('#next').disabled=at===events.length-1
  $('#play').disabled=events.length<2
  $('#scrub').oninput=e=>{
    pause()
    // Keep the native range element under the pointer throughout a drag.
    const input=e.target
    seek(+input.value)
    $('#scrub').replaceWith(input)
    input.focus({preventScroll:true})
  }
}
function changeZoom(factor) {
  const box=$('.canvas svg').viewBox.baseVal
  const next=Math.max(.35,Math.min(4,zoom*factor))
  pan=pan.map((p,i)=>(p-[box.width,box.height][i]/2)*next/zoom+[box.width,box.height][i]/2)
  zoom=next
  transform()
}
function transform(){
  $('#plane').setAttribute('transform',`translate(${pan.join(' ')}) scale(${zoom})`)
  $('#scale').textContent=Math.round(zoom*100)+'%'
}
document.addEventListener('pointerdown',e=>{
  if(!e.target.closest('.canvas')||e.target.closest('[data-id]'))return
  const rect=$('.canvas').getBoundingClientRect(),box=$('.canvas svg').viewBox.baseVal
  drag={x:e.clientX,y:e.clientY,pan,ratio:Math.max(box.width/rect.width,box.height/rect.height)}
  e.target.setPointerCapture(e.pointerId)
})
document.addEventListener('pointermove',e=>{
  if(!drag||!$('#plane'))return
  pan=[drag.pan[0]+drag.ratio*(e.clientX-drag.x),drag.pan[1]+drag.ratio*(e.clientY-drag.y)]
  transform()
})
for(const type of ['pointerup','pointercancel']) document.addEventListener(type,()=>drag=null)
document.addEventListener('wheel',e=>{
  if(e.target.closest('.canvas')&&e.ctrlKey){e.preventDefault();changeZoom(e.deltaY<0?1.18:1/1.18)}
},{passive:false})
document.addEventListener('keydown',e=>{
  if(e.target.closest('[data-id]')&&['Enter',' '].includes(e.key)){e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}))}
  if(!events.length||['SELECT','INPUT','BUTTON'].includes(e.target.tagName))return
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){pause();seek(at+(e.key==='ArrowRight'?1:-1))}
})
document.addEventListener('click',e=>{
  const target=e.target.closest('button,[data-id]')
  if(!target||!events.length)return
  const d=target.dataset
  if(d.view){view=d.view;network=false;resetZoom();tab=view==='evidence'?'inspect':'source'}
  if(d.id)focus(d.id)
  if(d.seq){pause();seek(+d.seq);return}
  if(d.tab)tab=d.tab
  if(d.rev){rev=+d.rev;resetZoom()}
  if(d.event){
    const event=events[+d.event]
    if(view==='timeline'||['admit','joint','reopen','recheck'].includes(event.type)){pause();seek(event.seq);return}
    focus(event.id)
    rev=event.revision
    if(view==='evidence'||view==='worlds')tab='inspect'
  }
  switch(target.id){
    case 'play':play();return
    case 'next':case 'prev':pause();seek(at+(target.id==='next'?1:-1));return
    case 'plus':case 'minus':changeZoom(target.id==='plus'?1.18:1/1.18);return
    case 'fit':resetZoom();transform();return
    case 'scope':inner=!inner;resetZoom();break
    case 'returnGraph':network=false;resetZoom();break
    case 'network':view='graph';network=!network;inner=false;resetZoom();break
    case 'live':following=true;choose(runs[0]);return
    case 'download':{
      const a=document.createElement('a')
      a.href=URL.createObjectURL(new Blob([events.map(e=>JSON.stringify(e)).join('\n')+'\n'],{type:'application/x-ndjson'}))
      a.download=run.name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);return
    }
  }
  if($('.scroll'))$('.scroll').scrollTop=0
  render()
})
$('#runs').onchange=e=>{following=false;choose(runs[+e.target.value])}
$('#pickIcon').innerHTML=icon('run',15)
$('#download').innerHTML=icon('download',16)
choose(runs[0])
function jumpToEvent(){
  const event=location.hash.match(/^#event-([1-9]\d*)$/)
  if(event&&events.length&&Number(event[1])<=events.length){pause();seek(Number(event[1])-1)}
}
jumpToEvent()
window.addEventListener('hashchange',jumpToEvent)
function receive(incoming){
    if(!incoming.length)return
    runs=incoming
    const next=following?runs[0]:runs.find(r=>r.name===run?.name)
    if(!next){runs.push(run);render();return}
    if(next.name!==run?.name){choose(next);return}
    run=next;events=run.events;at=following?events.length-1:Math.min(at,events.length-1)
    render()
}
if(online){
  const stream=new EventSource('/events')
  stream.onmessage=message=>receive(JSON.parse(message.data))
  stream.onopen=()=>{streamState='Connected';render()}
  stream.onerror=()=>{streamState='Reconnecting';render()}
}


if(localFeed){
  const frame=document.createElement('iframe')
  frame.hidden=true
  frame.setAttribute('sandbox','allow-scripts')
  document.body.appendChild(frame)
  let previous
  addEventListener('message',e=>{
    if(e.source!==frame.contentWindow||typeof e.data!=='string'||e.data===previous)return
    previous=e.data
    streamState='Local feed'
    receive(JSON.parse(e.data))
  })
  const poll=()=>{frame.src='current.html?tick='+Date.now()}
  poll()
  setInterval(poll,700)
}
