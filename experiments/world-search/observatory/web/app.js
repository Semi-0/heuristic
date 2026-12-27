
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
  if(step.some(e=>e.id===id&&e.type==='unavailable'&&e['transport-loss']))return 'unavailable'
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
const names={pass:'Verified',fail:'Failed',running:'Running',pending:'Pending',closed:'Superseded',unavailable:'Unavailable'}
function header() {
  const start=events[0],last=step.at(-1),stats=last.metrics
  const stop=last.type==='stopped',done=last.type==='accepted'
  const calls=step.filter(e=>e.type==='dispatch').length, repairs=step.filter(e=>e.type==='dispatch'&&e.kind==='repair').length
  const held=stats?.['awaiting-release']??step.reduce((n,e)=>n+(e.type!=='arrival'?0:e.outcome==='unconfirmed'?1:e.outcome==='confirmed'?-1:0),0)
  const passed=jobs.filter(j=>status(j.id)==='pass').length
  const mode=start.mode==='live'?'Live model · '+(start.model||'Flash'):start.mode==='replay'?'Computational replay':'Scripted · '+title(start.mode)
  $('#runHead').innerHTML=`<div class="row"><h1>${esc(start.title)}</h1>${pill(stop?'Stopped':done?'Verified':'In progress',stop?'fail':done?'pass':'running')}</div>
    <p>${esc(mode)} &nbsp; / &nbsp; ${plan?`${passed} of ${jobs.length} jobs verified`:'Planning'} &nbsp; / &nbsp; ${esc(stop?title(last.reason):stats?.checks?stats.checks+' checks passed':clock(last.ms))}${held>0?' · '+esc(held)+' awaiting provider release':''}</p>`
  $('#runStats').innerHTML='<div class="kicker">Run summary</div>'+Object.entries({
    'Duration':clock(last.ms),'Requests':calls,'Repairs':repairs,'Peak in flight':stats?.['peak-requests']??'–','Events':step.length
  }).map(([k,v])=>`<div class="stat"><span>${k}</span><b>${esc(v)}</b></div>`).join('')
}
function graphNode(id,label,sub,x,y) {
  const s=status(id),color={pass:'#098572',fail:'#cb522e',pending:'#a6b0bd',running:'#346acc',closed:'#788496',unavailable:'#956325'}[s]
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
      status(j.id)==='unavailable'?'Connection lost':status(j.id)==='closed'?'Superseded':decision?.held?.includes(j.id)?'Checking sibling':
      decision?.exhausted?.includes(j.id)?'At request limit':
      group&&status(j.id)==='pass'?'Selected result':
      waiting&&decision.admitted.includes(j.id)?'Selected':
      waiting&&decision.ready.includes(j.id)&&decision.credits&&!decision.credits.includes(j.id)?'Held by policy':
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
  if(!scene&&step.some(e=>e.type==='unavailable'&&e['transport-loss']))legend.push(['#956325','Unavailable'])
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
function callbackTiming(e){
  if(e['callback-ms']==null)return ''
  const summary='<br>Policy &nbsp; '+esc(e['callback-ms'])+' ms · '+(e['cached-callback']?'resumed':'rebuilt')
  const parts=[['render','Prepare observations'],['extend','Extend world and run policy'],
               ['observe','Read result'],['project','Validate and return decision']]
  const ns=e['phases-ns']
  if(!parts.every(([key])=>Number.isFinite(ns?.[key])&&ns[key]>=0))return summary
  return summary+'<details class="callback"><summary>Inside the isolated callback</summary>'+
    parts.map(([key,label])=>label+' &nbsp; '+(ns[key]/1e6).toFixed(2)+' ms').join('<br>')+
    '</details>'
}
function citation(seq,basis){
  const cited=step.find(s=>s.seq===basis&&s.seq<seq&&
    (s.type==='reopen'||s.type==='joint'&&s.pass))
  return cited?`<div class="basis">
    <b>Policy cites ${esc(cited.check||cited.id)}</b> · ${cited.pass?'passed':cited.reused?'reused failure':'failed'}
    <div class="history"><button data-seq="${cited.seq}">View evidence</button>
    ${(cited.authors||[]).map((author,i)=>{
      const turn=cited.turns[i]
      const grant=step.find(a=>a.type==='admit'&&a.turn===turn&&a.admitted.includes(author))
      return grant?`<button data-seq="${grant.seq}">${esc(author)} · lease ${esc(turn)}</button>`:''
    }).join('')}</div></div>`:''
}
function retainedSource(actions){
  const sources=(actions||[]).map(action=>
    `<div class="blocktitle">${esc(title(action.op))} ${esc(action.name||'source')}</div>${code(action.source)}`).join('')
  return sources?`<details><summary>Retained Lain source</summary>${sources}</details>`:''
}
const hasStrategy=e=>e?.trials||e?.strategy?.length||e?.learned?.length||e?.basis!=null
function strategyInfo(e){
  if(!hasStrategy(e))return ''
  const history=step.filter(s=>s.seq<e.seq&&hasStrategy(s))
  const previous=history.at(-1),context=e['repair-context']
  const learned=e.learned||[]
  const primary=learned.find(hit=>hit.basis===e.basis)
  const order=xs=>esc(xs.join(' → ')||'none')
  return `<section class="hint experiment"><strong>Author strategy ${history.length+1}</strong>
    ${context?`<br>Reopened &nbsp; ${esc(context.pivot)} · previously ${order(context.displaced)}
      <br>Participating authors &nbsp; ${order(context.participants)}
      <br>Retained authors &nbsp; ${order(context.retained)}`:''}
    ${(e.trials||[]).map((roles,i)=>`<br>${i?'Other order':'Chosen order'} &nbsp; ${order(roles)}`).join('')}
    ${primary?'':citation(e.seq,e.basis)}
    ${learned.map(hit=>`<div class="learned"><strong>${esc(title(hit.goal))}</strong> · ${esc(hit.role)}
      ${citation(e.seq,hit.basis)}${retainedSource(hit.strategy)}</div>`).join('')}
    ${previous?`<br><button data-seq="${previous.seq}">Previous strategy</button>`:''}
    ${primary&&JSON.stringify(primary.strategy)===JSON.stringify(e.strategy)?'':retainedSource(e.strategy)}</section>`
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
  const jump=step.findLast(e=>e.type==='reopen'&&e.invalidated.includes(group?.id||selected))
  const recovery=recoveryInfo(jump)
  const reuse=result?.type==='recheck'?'<section class="hint">'+(result.reused?'Reused a check for identical sources.':'Rechecked the saved source with its current dependencies.')+' No author request was needed for this check.</section>':''
  const src=sourceFor(selected,revision)
  const decision=step.at(-1)?.type==='admit'?step.at(-1):null
  const assignment=decision?`<section class="hint dispatch-info"><b>${esc(title(decision.phase))} · ${esc(decision.slots)} free of ${esc(decision.provider?decision.slots+decision.active.length+(decision.awaiting?.length||0):events[0].capacity)} slots</b>
    ${decision.provider?'<br>Shared provider &nbsp; '+esc(decision.provider.outside)+' of '+esc(decision.provider.limit)+' held by other solves · '+esc(decision.provider.unresolved)+' awaiting release':''}
    ${decision.awaiting?.length?'<br>Awaiting provider release &nbsp; '+esc(decision.awaiting.join(', ')):''}
    ${decision.stranded?'<br>No remaining author can supply evidence':''}
    ${callbackTiming(decision)}
    <br>Selected &nbsp; ${esc(decision.admitted.join(', ')||'none')}
    ${decision.covered?'<br><b>Allocation deferred</b> · Active workers cover all ready groups. Wait for a reply or the next wake.':decision.consume?'<br>Consume queued feedback before revising the team':''}
    ${decision.idle!=null?'<br>After dispatch &nbsp; '+esc(decision.idle)+' idle · '+esc(decision.remaining)+' calls left':''}
    ${decision.credits?.length?'<br>Turn order &nbsp; '+esc(decision.credits.join(', ')):''}
    ${decision.withdrawn?.length?'<br>Withdrawn &nbsp; '+esc(decision.withdrawn.join(', ')):''}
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
   <div class="tabbody"><section style="margin-top:14px">${assignment}${strategyInfo(decision)}${recovery}${reuse}${race}${versions}${body}</section></div></div></div>`
}
function description(e) {
  switch(e.type){
    case 'allocation':return allocationSummary(e)
    case 'provider':return providerSummary(e)
    case 'context':return contextSummary(e)
    case 'workspace':return workspaceSummary(e)
    case 'phase':return e.label+' · '+clock(e.duration)
    case 'step':return `${title(e.op)} · ${e.ready} ready · ${e.waiting} waiting${e.parked?' · '+e.parked+' tickets held':''} · ${e.joins} joins`
    case 'dispatch':return `${title(e.kind)} · revision ${e.revision} · from ${short(e.parent)}`
    case 'admit':{
      if(e.covered)return 'Allocation deferred · '+e.active.join(', ')+' still working'
      if(e.stranded)return 'No remaining author can supply evidence'
      if(e.consume)return 'Consume queued feedback · '+e.queued.join(', ')
      const decision=e.trials?'Author comparison · '+e.trials.map(xs=>xs.join(', ')||'none').join(' vs ')+' · '+e['callback-ms']+' ms':
        `${title(e.phase)} · ${e.admitted.length?'Start '+e.admitted.join(', '):'No new requests'} · ${e.active.length} in flight · ${e.blocked.length} blocked`+(e.idle!=null?` · ${e.idle} idle · ${e.remaining} calls left`:'')
      return decision+(e.learned?.length?' · Learned from '+e.learned.map(hit=>hit.role).join(', '):'')
    }
    case 'arrival':
      if(e.outcome==='unconfirmed')return 'Client disconnected · '+title(e.request[1])+' still occupies a slot'
      if(e.outcome==='confirmed')return 'Provider released slot · '+title(e.request[1])
      return e.request?`${title(e.outcome)} · ${title(e.request[1])} · lease ${e.request[0]}`:'Recheck allocation'
    case 'promote':return `${title(e.winner)} verified ${e.id} · Superseded ${e.superseded.join(', ')}`
    case 'retire':return e['transport-loss']?'Withdrawn request disconnected · awaiting release':`Stopped waiting for ${e.id} v${e.revision} · ${e.cause==='withdrawn'?'Inputs invalidated':title(e.goal)+' verified'}`
    case 'unavailable':return e['transport-loss']?'Connection lost · no evidence received':`${title(e.reason)} · No proof received`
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
  const kinds={source:['reply','plan'],agents:['admit','arrival','dispatch','reply','promote','retire','unavailable'],worlds:[...tests,'join','backjump','reopen'],evidence:[...tests,'join','promote','reopen'],recovery:['backjump','reopen','rejected','stopped','unavailable']}
  const filtered=step.filter(e=>((view==='recovery'||view==='worlds'||view==='source')&&hasStrategy(e))||!kinds[view]||kinds[view].includes(e.type)||view==='recovery'&&tests.includes(e.type)&&!e.pass)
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
  const ticks=events.map((evt,i)=>{
    const context=evt.type==='context'
    const label=context?contextActions[evt.action]||'Context':evt.type==='phase'?evt.label:title(evt.type)
    const kind=evt.pass===false||['rejected','stopped'].includes(evt.type)?'error':evt.type
    const action=context&&Object.hasOwn(contextActions,evt.action)?evt.action:''
    return `<button data-seq="${i}" title="${esc((i+1)+' · '+label+' '+(evt.id||evt.op||''))}" aria-label="Event ${i+1}" class="${inView(evt,'timeline')?'tracked':''} ${esc(kind)} ${esc(action)} ${i===at?'current':i>at?'future':''}"></button>`
  }).join('')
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
const requestLabel=([v,w])=>w+' · v'+v
const allocationNames={open:'Ledger opened',observed:'Evidence updated',invalid:'Invalid proposal',wake:'Recheck allocation',
  unconfirmed:'Awaiting provider release',confirmed:'Provider release confirmed',
  verified:'Objective verified',
  stale:'Stale proposal',scheduled:'Team revised',continued:'Credits reconsidered',
  retired:'Exit confirmed',accepted:'Reply accepted'}
function allocationSummary(e){
  const parts=[]
  if(e.trials)parts.push('Selected '+(e.trials[0].join(' → ')||'none')+' from '+e.trials.length+' alternatives')
  if(e.experiment?.prior!=null)parts.push('Prior rule available')
  if(e.covered)parts.push('Allocation deferred · Active workers cover all ready groups')
  else if(e.consume)parts.push('Consume queued feedback · '+e['queued-count']+' waiting')
  if(e.action==='unconfirmed')parts.push('Client disconnected · slot still occupied')
  if(e.stranded)parts.push('No remaining author can supply evidence')
  if(e.sealed&&e.unconfirmed?.length)parts.push(e.unconfirmed.length+' awaiting provider release')
  if(e.action==='confirmed')parts.push('Provider released slot')
  if(e.provider)parts.push(e.provider.outside+' of '+e.provider.limit+' slots used by other solves · '+e.provider.unresolved+' awaiting release')
  if(e.action==='verified')parts.push('Verified at search revision '+e['proof-version']+' · '+e['premise-count']+' supporting premises')
  if(e.signals){
    parts.push(e.wake?'Callback':'New source')
    if('tokens-free' in e.signals)parts.push(e.signals['tokens-free'].toLocaleString('en-US')+' tokens free at decision')
    for(const key of ['progress','uncertain','waiting','backjumps']){
      if(key in e.signals)parts.push(title(key)+' '+e.signals[key])
    }
  }
  if(e.receipt)parts.push(requestLabel(e.receipt))
  if(e.cancel.length)parts.push('Stop requested for '+e.cancel.map(requestLabel).join(', '))
  if(e.issued.length)parts.push('Started '+e.issued.map(requestLabel).join(', '))
  if(e.waiting.length)parts.push('Waiting for space · '+e.waiting.join(', '))
  if(['invalid','stale'].includes(e.action))parts.push('No change to the allocation')
  if(!parts.length)parts.push(e.idle+' idle · '+e.remaining+' turns left')
  return parts.join(' / ')
}
const providerLabels={starting:'Solver started',exit:'Solver exited',reaped:'Workspace cleanup',
  sandbox:'Sandbox ready',committed:'Patch committed','tool-feedback':'Tool feedback arrived',
  backjump:'Backjump',released:'Provider settled',settled:'Final balance',complete:'Supervisor finished'}
function providerSummary(e) {
  switch(e.action){
    case 'starting':return 'New session · '+e.clientName
    case 'exit':return e.interrupted?'Interrupted · '+e.balance.held.toLocaleString('en-US')+' tokens still reserved':'Repair verified in the fixture'
    case 'reaped':return e.removed+(e.removed===1?' container removed':' containers removed')
    case 'sandbox':return 'Isolated tool workspace opened'
    case 'committed':return 'Committed bytes checked before interruption'
    case 'tool-feedback':return 'Shell result reached the next request while another session held a slot'
    case 'backjump':return 'Public check failed · a peer still holds one slot'
    case 'released':return 'Usage confirmed after exit · one slot returned'
    case 'settled':return 'Replacement finished with no outstanding requests'
    case 'complete':return 'All clients closed and descendants reaped'
  }
}
function providerView(){
  const names=new Map(step.filter(e=>e.action==='starting').map(e=>[e.client,e.clientName]))
  const balances=new Map(step.filter(e=>e.balance).map(e=>[e.subject,e.balance]))
  const total=key=>[...balances.values()].reduce((s,b)=>s+b[key],0)
  const removed=step.reduce((n,e)=>n+(e.removed||0),0)
  $('nav').innerHTML='<button class="active" aria-label="Provider" disabled>'+icon('agents')+'<span>Provider</span></button>'
  $('#runHead').innerHTML=`<div class="row"><h1>Shared inference</h1>${pill('Scripted')}</div>
    <p>${esc(events[0].limit)} slots · Independent sessions · Supervisor clock</p>`
  $('#runStats').innerHTML='<div class="kicker">Recorded balances</div>'+Object.entries({
    'Sessions':names.size,'Calls':total('calls'),'Awaiting release':total('busy'),'Containers removed':removed
  }).map(([k,v])=>`<div class="stat"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join('')
  const list=step.slice().reverse().map(e=>`<button data-seq="${esc(e.seq)}" class="item ${e===step.at(-1)?'active':''}">
    <time>${clock(e.ms)}</time><span class="grow"><b>${esc(providerLabels[e.action])}</b>
    <p>${esc(providerSummary(e))}</p></span>${pill(e.action==='complete'?'All':names.get(e.action==='released'?e.subject:e.client),e.interrupted?'fail':e.action==='released'?'pass':'')}</button>`).join('')
  const details=[...names].map(([key,name])=>{
    const b=balances.get(key)
    return `<section class="hint"><div class="row"><b>${esc(name)}</b>
      ${pill(!b?'Active':b.busy?'Awaiting release':'Settled',!b?'running':b.busy?'fail':'pass')}</div>
      <p>${b?esc(b.calls)+' calls · '+esc(b.used.toLocaleString('en-US'))+' tokens used · '+esc(b.held.toLocaleString('en-US'))+' held':'No closing balance yet'}</p></section>`
  }).join('')
  return `<div class="beside"><section class="panel"><div class="bar"><h2>${icon('agents')}Supervisor events</h2></div>
    <div class="list">${list}</div></section><section class="panel inspector"><div class="bar"><h2>Session balances</h2></div>
    <div class="scroll detail">${details}<p>Each balance appears when the solver exits. Only final provider usage releases a pending reservation.</p>
    <p>Use the session selector to inspect individual DDB grants.</p></div></section></div>${timeline()}`
}
// A retained action records available source. It doesn't tell us whether
// the policy called it. The evaluator's reuse bit describes a continuation.
function orderHistory(){
  const history=new Map()
  let previous,change,advanced
  for(const e of step){
    if(e.action!=='scheduled')continue
    const info=e.experiment, actions=info?.actions
    if(!Array.isArray(actions)){previous=change=advanced=undefined;continue}
    // Resampling preserves a callback even after a cold evaluator rebuild.
    // Never infer its history across a new policy, checkpoint or missing data.
    const tracked=e.wake&&typeof info.resample==='boolean'&&info.restart==null
    if(!tracked)advanced=undefined
    const same=(a,b)=>a.op===b.op&&a.name===b.name&&a.source===b.source
    const extendsPrior=previous&&actions.length>=previous.length&&previous.every((a,i)=>same(a,actions[i]))
    const unchanged=extendsPrior&&previous.length===actions.length
    const added=extendsPrior?actions.slice(previous.length):actions
    const state=!actions.length?'No retained source':unchanged?'Retained source unchanged':
      previous&&!extendsPrior?'Retained source replaced':'Source retained'
    const names=added.map(a=>a.name||a.op).join(', ')
    const mode=info.reused===true?'Continuation in memory':info.reused===false?'Continuation rebuilt':
      e.wake?'Callback':'New policy'
    const callback=tracked?(info.resample?'Callback unchanged':'Callback advanced'):''
    history.set(e,{mode,state,names,change,callback,advanced})
    if(tracked&&!info.resample)advanced=e
    if(!unchanged)change=actions.length||previous?.length?e:undefined
    previous=actions
  }
  return history
}
function orderCosts(info){
  // The result phase includes its own subphases. Count it just once.
  const ns=info['phases-ns'], keys=['world','bindings','source','result']
  if(!ns||!keys.every(k=>Number.isSafeInteger(ns[k])&&ns[k]>=0)||
     !Number.isFinite(info.duration)||info.duration<=0)return ''
  const ms=keys.map(k=>ns[k]/1e6), other=info.duration-ms.reduce((x,y)=>x+y)
  if(other<0)return ''
  const labels=['World','Bindings','Load source','Evaluate','Outside evaluator']
  return `<div class="order-cost">${[...ms,other].map((t,i)=>
    `<span>${labels[i]}</span><span class="meter"><i style="width:${100*t/info.duration}%"></i></span>
     <span>${t>0&&t<1?'&lt;1':Math.round(t)} ms</span>`).join('')}</div>`
}
function orderDetail(e,history){
  const latest=step.findLast(s=>s.action==='scheduled')
  if(!history.has(latest))return ''
  if(latest!==e)return `<div class="history"><button data-seq="${esc(latest.seq)}">Last decision · ${clock(latest.experiment.duration)}</button></div>`
  const {mode,state,names,change,callback,advanced}=history.get(e),info=e.experiment
  const assigned=e.issued.map(([,w])=>events[0].scripted?.[w]||w)
  return `<section class="hint experiment order">
    <strong>${esc(mode)} · ${clock(info.duration)}</strong>
    <div>${assigned.length?'Started '+esc(assigned.join(', ')):'No new grants'} · ${esc(e.idle)} idle</div>
    ${orderCosts(info)}
    ${callback?`<div>${callback}</div>`:''}
    ${advanced?`<div><button data-seq="${esc(advanced.seq)}">Previous callback update · event ${esc(advanced.seq+1)}</button></div>`:''}
    <strong>${state}</strong>${names?' · '+esc(names):''}
    ${info.restart!=null?`<div>Checkpoint saved · label ${esc(info.restart)}</div>`:''}
    ${change?`<div><button data-seq="${esc(change.seq)}">Previous source change</button></div>`:''}
    ${retainedSource(info.actions)}
    ${info.actions.length?'<p>These definitions were available. Individual calls are untraced.</p>':''}
  </section>`
}
function allocationExperiment(e){
  const info=e.experiment
  if(!info)return ''
  // Only an explicitly annotated scripted export includes the grant brief.
  // Keep author claims separate from receipts and measured evaluator times.
  const brief=events[0].scripted&&info.brief
  const advisory=brief?`<section class="context-packet advisory">
    <h2>Author brief · unverified</h2>
    ${Object.entries(brief).map(([key,value])=>
      `<div class="row"><span>${esc(title(key))}</span><b>${esc(JSON.stringify(value))}</b></div>`).join('')}
  </section>`:''
  const rows=info.events.map(row=>{
    const outcome=row.kind==='trial'?'shared tool exit '+row.exit:
      row.kind.startsWith('signal-')?'Worker signal · '+row.kind.slice(7)+' (unverified)':title(row.kind)
    const id=Number.isSafeInteger(row.id)?'#'+row.id+' · ':''
    return `<div class="check"><b>${esc(row.source)}</b><span>${id}${esc(outcome)}</span><small>${clock(row.ms)}</small></div>`
  }).join('')
  return `${strategyInfo(e)}${advisory}
    <section class="context-packet"><h2>Policy feedback</h2>
    <p>Order took ${clock(info.duration)} · Observations since workspace setup</p>
    ${rows}
    ${info.prior!=null?`<div class="history"><button data-seq="${esc(info.prior)}">View retained rule</button></div>`:''}
    <details class="workspace-code"><summary>Active Lain policy</summary>${code(info.source)}</details></section>`
}
function allocationView(){
  const e=step.at(-1), order=e.offer, roles=events[0].roles
  const history=orderHistory()
  const sample=step.findLast(s=>Number.isSafeInteger(s.signals?.['tokens-free']))
  const allowance=sample?.signals
  const units=key=>esc(allowance[key]?.toLocaleString('en-US')??'Unknown')
  const budget=sample?`<section class="hint allowance"><b>Inference budget at decision ${esc(sample.seq+1)}</b>
    <p>${units('tokens-free')} tokens free · ${units('tokens-held')} reserved · ${units('tokens-spent')} spent</p>
    ${units('calls-free')} calls available before grants</section>`:''
  const list=xs=>esc(xs?.join(' → ')||'None')
  $('nav').innerHTML='<button class="active" aria-label="Allocation" disabled>'+icon('agents')+'<span>Allocation</span></button>'
  $('#runHead').innerHTML=`<div class="row"><h1>Worker allocation</h1>${pill(events[0].scripted?'Offline fixture':'Redacted')}${e.sealed?pill('Verified','pass'):''}</div>
    <p>${esc(e.busy.length)} of ${esc(e.capacity)} slots occupied · ${esc(e.idle)} idle · ${esc(e.remaining)} turns left</p>`
  $('#runStats').innerHTML='<div class="kicker">Resource use</div>'+Object.entries({
    'Peak occupied':Math.max(...step.map(s=>s.busy.length)),'Turns spent':events[0].remaining-e.remaining,
    'Stopping':e.draining.length,'Released':step.filter(s=>['accepted','retired','confirmed'].includes(s.action)).length
  }).map(([k,v])=>`<div class="stat"><span>${k}</span><b>${esc(v)}</b></div>`).join('')
  const decisions=step.slice().reverse().map(s=>{
    const entry=history.get(s)
    const label=entry?entry.mode+' · '+clock(s.experiment.duration):
      s.trials?'Strategies compared':allocationNames[s.action]
    return `<button data-seq="${esc(s.seq)}" class="item ${s===e?'active':''}">
      <time>${clock(s.ms)}</time><span class="grow"><b>${esc(label)}</b>
      ${entry?`<p>${entry.callback?entry.callback+' · ':''}${esc(entry.state)}${s.experiment.restart!=null?' · Checkpoint saved':''}</p>`:''}
      <p>${esc(allocationSummary(s))}</p></span>${pill(s.busy.length+'/'+s.capacity,s.draining.length?'fail':s.busy.length?'running':'')}</button>`
  }).join('')
  const workers=roles.map(w=>{
    const active=e.busy.find(t=>t[1]===w), stopping=e.draining.some(t=>t[1]===w)
    const pending=e.unconfirmed?.some(t=>t[1]===w)
    const label=pending?'Awaiting release':stopping?'Stopping':active?'Running':e.waiting.includes(w)?'Waiting':e.ready.includes(w)?'Ready':'Idle'
    const name=events[0].scripted?.[w]
    return `<div class="check"><b>${esc(name?w+' · '+name:w)}</b>${pill(label,stopping?'fail':active?'running':'')}
      <small>${active?'v'+esc(active[0]):''} ${e.protected.includes(w)?'Protected':''}</small></div>`
  }).join('')
  return `<div class="beside"><section class="panel"><div class="bar"><h2>${icon('agents')}Decisions and receipts</h2>
    <span class="small">Version ${esc(e.version)}</span></div><div class="list">${decisions}</div></section>
    <section class="panel inspector"><div class="bar"><h2>Workers</h2>${pill(e.idle+' idle slot'+(e.idle===1?'':'s'))}</div>
    <div class="scroll detail allocation">${e.provider?`<section class="hint supply">Shared provider · ${esc(e.provider.limit)} slots<br>Other solves · ${esc(e.provider.outside)} occupied · ${esc(e.provider.unresolved)} awaiting release<br>This solve · current limit ${esc(e.capacity)} of ${esc(e.ceiling)}</section>`:''}
    ${orderDetail(e,history)}${allocationExperiment(e)}${budget}${workers}<p>Stopping workers hold their slots until release is confirmed.</p>
    <h2>Team</h2><p>${list(order?.team)}</p><h2>Unspent grants in order</h2><p>${list(order?.credits)}</p>
    ${order?.coverage?`<h2>Coverage groups</h2><p>${[...new Set(order.coverage)].map(key=>
      esc(roles.filter((_,i)=>order.coverage[i]===key).join(' + '))).join(' · ')}</p>`:''}
    ${order?'<p>Wake delay · '+esc(order['wake-ms'])+' ms</p>':''}</div></section></div>${timeline()}`
}
const contextActions={open:'Session opened',remember:'Evidence added',withdraw:'Support withdrawn',
  compose:'Prompt measured',offer:'Ranking received',trial:'Ranking trial',verified:'Objective verified',closed:'Session closed'}
const trialNames={retain:'Adopt proposal',restore:'Restore earlier rule',revise:'Request a revision',
  keep:'Keep incumbent',validate:'Check on new evidence',
  invalid:'Invalid ranking',stale:'Stale trial',missing:'Evidence unavailable'}
const reviewNames={covered:'Evidence covered',limited:'Preserve final grant',
  invite:'Invite a separate reviewer',delegated:'Review on a separate grant',reviewing:'Review in progress',
  expired:'Evidence withdrawn',defer:'Different turn settings',unreachable:'Support cannot fit or is unavailable',
  blocked:'Dispatch blocked',...trialNames}
const labels=ids=>ids?.join(' · ')||'None'
function contextSummary(e){
  switch(e.action){
    case 'open':return 'Each R label identifies a reader and subject. E labels identify observations.'
    case 'remember':return e.id+' · '+e.tokens+' tokens'+(e.needs.length?' · Requires '+labels(e.needs):'')
    case 'withdraw':return labels(e.ids)+' · Dependent claims lose this support'
    case 'compose':return [e.scope,'v'+e.version,e.author?'Author':'Solver',
      e.background?'Prepared in parallel':'',
      e.observed?.length?'Observed failure · '+labels(e.observed):'',
      reviewNames[e.review],e['author-blocked']?'Author blocked · '+e['author-blocked']:'',
      e.rescue==='selected'?'Recovered for this turn':e.rescue?'Recovery unavailable · '+e.rescue:'',
      e.packet.status==='ready'?e.packet.tokens+' prompt tokens':title(e.packet.status),
      e.packet.error?'Fallback · '+e.packet.error:title(e.packet.path)].filter(Boolean).join(' · ')
    case 'offer':return [e.scope,'v'+e.parent,e.status==='retired'?'Review retired without adoption':title(e.status)].join(' · ')
    case 'trial':return [e.scope,trialNames[e.status],e.ancestor==null?'':'Earlier rule v'+e.ancestor,
      e.error,e.targets?.length?'Required '+labels(e.targets):'',
      'v'+e.version].filter(Boolean).join(' · ')
    case 'verified':return e['premise-count']+' supporting premises'
    default:return 'No verification recorded'
  }
}
function contextView(){
  const e=step.at(-1), trials=step.filter(s=>s.action==='trial'), packets=step.filter(s=>s.packet)
  const sources=new Map(step.filter(s=>s.action==='remember').map(s=>[s.id,s]))
  const removed=new Set(step.filter(s=>s.action==='withdraw').flatMap(s=>s.ids))
  // Follow recorded edges only. An absent edge says nothing about whether
  // a reader was permitted to retrieve the observation or a verifier used it.
  const affected=new Set(removed)
  for(const [id,s] of sources)if(s.needs.some(n=>affected.has(n)))affected.add(id)
  const edges=[...sources.values()].filter(s=>s.needs.length||removed.has(s.id))
  const evidence=edges.map(s=>{
    const state=removed.has(s.id)?'Withdrawn':affected.has(s.id)?'Lost support':'Recorded'
    return `<button class="context-edge" data-seq="${esc(s.seq)}">
      <span>${esc(s.id)}${s.needs.length?' ← '+esc(labels(s.needs)):''}</span>
      ${pill(state,affected.has(s.id)?'fail':'')}</button>`
  }).join('')
  const elapsed=ns=>(ns/1e6).toFixed(1)+' ms'
  $('nav').innerHTML='<button class="active" disabled>'+icon('evidence')+'<span>Context</span></button>'
  $('#runHead').innerHTML=`<div class="row"><h1>${esc(step[0].title||'Evidence ranking')}</h1>${pill('Redacted')}${step.some(s=>s.action==='verified')?pill('Verified','pass'):''}</div>
    <p>${sources.size} observations · ${removed.size} withdrawn · ${packets.length} measured prompts</p>`
  $('#runStats').innerHTML='<div class="kicker">Through this event</div>'+Object.entries({
    'Comparisons':trials.filter(t=>t.candidate).length,'Retained':trials.filter(t=>t.status==='retain').length,
    'Author prompts':packets.filter(p=>p.author).length,'Trial time':clock(trials.reduce((n,t)=>n+t['elapsed-ns'],0)/1e6)
  }).map(([k,v])=>`<div class="stat"><span>${k}</span><b>${esc(v)}</b></div>`).join('')
  const list=step.slice().reverse().map(s=>`<button data-seq="${esc(s.seq)}" class="item ${s===e?'active':''}">
    <time>${clock(s.ms)}</time><span class="grow"><b>${esc(contextActions[s.action])}</b>
    <p>${esc(contextSummary(s))}</p></span>${s.status==='retain'?pill('Retained','pass'):s.status==='invalid'?pill('Rejected','fail'):''}</button>`).join('')
  function packet(name,p){
    const hits=e.targets?.filter(id=>p.ids.includes(id)).length
    const badge=e.targets&&p.status==='ready'?pill(hits+'/'+e.targets.length+' required',hits===e.targets.length?'pass':'fail'):pill(title(p.status))
    return `<section class="context-packet"><div class="row"><h2>${esc(name)}</h2>${badge}</div>
      <p>${p.tokens==null?'':esc(p.tokens)+' prompt + '}${esc(p.reserve)} reserved · ${esc(p.limit)} limit</p>
      ${p.ids.map(id=>`<div class="check">${pill(id,e.targets?.includes(id)?'pass':'')}
        ${sources.get(id)?.needs.length?' Requires '+esc(labels(sources.get(id).needs)):''}</div>`).join('')}
      ${p.error?'<p>Default ordering used · '+esc(p.error)+'</p>':''}</section>`
  }
  const prior=trials.findLast(t=>t.candidate&&(!e.scope||t.scope===e.scope))
  const revisions=trials.filter(t=>['retain','restore'].includes(t.status)).map(t=>
    `<button class="context-edge" data-seq="${esc(t.seq)}"><span>${esc(t.scope)} · v${esc(t.parent)} → v${esc(t.version)}</span>
     ${pill(t.status==='restore'?'Restored v'+t.ancestor:'Retained','pass')}</button>`).join('')
  const details=e.candidate?packet('Incumbent · v'+e.parent,e.incumbent)+
    packet(e.ancestor==null?'Proposal':'Earlier rule · v'+e.ancestor,e.candidate):
    e.packet?packet('Selection · v'+e.version,e.packet):''
  const worker=e['worker-ns']??e.packet?.['worker-ns']
  return `<div class="beside"><section class="panel"><div class="bar"><h2>${icon('timeline')}Session history</h2>
    <span class="small">Event ${at+1}</span></div><div class="list">${list}</div></section>
    <section class="panel inspector"><div class="bar"><h2>${icon('evidence')}${esc(contextActions[e.action])}</h2></div>
    <div class="scroll detail allocation"><div class="hint">${esc(contextSummary(e))}</div>${details}
    ${e['elapsed-ns']!=null?'<p>Trial · '+elapsed(e['elapsed-ns'])+'</p>':''}
    ${worker!=null?'<p>Isolated worker · '+elapsed(worker)+'</p>':''}
    ${!details&&prior?`<button class="bordered" data-seq="${esc(prior.seq)}">Last comparison ${icon('arrow')}</button>`:''}
    ${revisions?`<section class="context-packet"><h2>Policy history</h2>${revisions}</section>`:''}
    ${evidence?`<section class="context-packet"><h2>Support links</h2>
      <p>Each claim points to the records it needs.</p>${evidence}</section>`:''}
    <p>Labels are local to this session. Messages and source stay private.</p></div></section></div>${timeline()}`
}
function phaseView(){
  const e=step.at(-1), origin=events[0]
  const seconds=ms=>(ms/1000).toFixed(3)+'s'
  const scale=Math.max(1,...step.flatMap(p=>[p.duration,p.prior]))
  const delta=e.baseline-e.ms, source=step.find(p=>p.source)?.source
  const [left,right]=origin.series||['Original','Prepared']
  const difference=ms=>seconds(Math.abs(ms))+(origin.series?' apart':ms>=0?' saved':' longer')
  const rows=step.map(p=>`<button class="phase-row ${p===e?'active':''}" data-seq="${esc(p.seq)}" aria-current="${p===e?'step':'false'}">
    <strong>${esc(p.label)}</strong><span class="phase-value">${difference(p.prior-p.duration)}</span>
    <span class="phase-bars" aria-hidden="true"><i style="width:${100*p.prior/scale}%"></i><i style="width:${100*p.duration/scale}%"></i></span>
    <span class="phase-numbers"><span>${seconds(p.prior)}</span><b>${seconds(p.duration)}</b></span></button>`).join('')
  $('nav').innerHTML='<button class="active" disabled>'+icon('clock')+'<span>Timing</span></button>'
  $('#runHead').innerHTML=`<div class="row"><h1>${esc(origin.title)}</h1>${pill('Offline replay')}</div><p>${esc(origin.note)}</p>`
  const gap=origin.series||!e.baseline?['Gap',seconds(Math.abs(delta))]:
    ['Change',(100*Math.abs(delta)/e.baseline).toFixed(1)+'% '+(delta>=0?'less':'more')]
  $('#runStats').innerHTML='<div class="kicker">Through this event</div>'+
    [[left,seconds(e.baseline)],[right,seconds(e.ms)],gap].map(([k,v])=>
      `<div class="stat"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join('')
  return `<div class="beside phases">
    <section class="panel"><div class="bar"><h2>${icon('clock')}Time per stage</h2>
      <span class="phase-key"><i></i>${esc(left)}<i></i>${esc(right)}</span></div>
      <div class="list phase-list">${rows}</div>
    </section>
    <section class="panel inspector"><div class="bar"><h2>${icon('timeline')}Elapsed time</h2>${pill('Step '+step.length)}</div>
      <div class="scroll detail allocation">
        <h3>${esc(e.label)}</h3>
        <div class="phase-total"><span>${seconds(e.baseline)}</span>${origin.series?' / ':icon('arrow')}<b>${seconds(e.ms)}</b></div>
        <p>${difference(delta)} through this event.</p>
        <section class="hint phase-hint"><b>${esc(e.detail)}</b><p>${esc(origin.note)}</p></section>
        ${e.grant?`<section class="context-packet"><h2>First allocation</h2>
          <p>${esc(title(e.grant))} · ${esc(e.idle)} slots idle · ${esc(e.remaining)} turns left</p>
          <p>The isolated interpreter spent ${seconds(e.library)} preparing trusted code. This work overlaps the recorded stages.</p></section>`:''}
        ${source?`<details class="workspace-code"><summary>Open Lain preparation policy</summary><pre>${esc(source)}</pre></details>`:''}
      </div>
    </section>
  </div>${timeline()}`
}
function workspaceSummary(e){
  switch(e.action){
    case 'resize':return 'Budget set to '+e.units[e.role]+' of 8 units'
    case 'runtime':return e.fresh==null?'Session ready':e.fresh?'New interpreter ready':'Idle interpreter reused'
    case 'proposal':return ({split:e.count?'Open '+e.count+' branches':'Open three branches',await:'Wait for surviving branches',
      check:'Check '+title(e.target)+' with '+e.grant+' units',
      retain:'Keep '+title(e.selected)+' and release peers',promote:'Promote '+title(e.selected)})[e.effect]+' · '+e.cost+' ms'
    case 'screened':return e.result||(e.pass?'Public check passed':'Public check failed')
    case 'holding':return 'Tool holds an open file on its private disk'
    case 'lost':return 'Controller exited · recovering owned tools'
    case 'recovered':return 'Branches removed after controller exit'
    case 'opened':return 'Isolated repository opened'
    case 'order':return e.queued?'Allocation deferred · reply already queued':
      e.granted==null?'Three model grants · one slot idle':
      (e.source?'New Lain policy · ':'')+e.granted+' model grant'+(e.granted===1?'':'s')+
      ' · '+e.held+' tokens held · '+e.cost+' ms'
    case 'model_request':return 'Scripted request'
    case 'context':return (e.author?'Ranking request':'Prompt')+' · '+e.tokens+' tokens · '+
      (e.ids.join(' + ')||'no evidence yet')+(e.review?' · '+reviewNames[e.review]:'')
    case 'ranking':return 'Lain ranking proposal received'
    case 'intent':return ({share:'Share tool result',inspect:'Inspect privately',
      revise:'Propose new Lain policy',submit:'Submit committed patch'})[e.intent]
    case 'evidence':return e.ref+' · '+(e.readers.length===1?'Private to '+title(e.role):'Shared with team')
    case 'output':return e.ref+' · '+e.size.toLocaleString('en-US')+' bytes received · '+e.kept.toLocaleString('en-US')+' retained'+
      (e.preview==null?'':' · '+e.preview.toLocaleString('en-US')+' in preview')+
      (e.stored==null?'':' · '+e.stored.toLocaleString('en-US')+' in temporary file · '+e.free.toLocaleString('en-US')+' storage bytes free')
    case 'page':return e.ref+' · Read '+e.size+' bytes from '+e.parent+' '+e.stream+' at byte '+e.offset.toLocaleString('en-US')+
      (e.gap==null?' · '+e.cost+' ms':' · '+e.gap+' ms between model turns')
    case 'launched':return 'Tool started'
    case 'arrived':return 'Tool exited · '+e.exit
    case 'checked':return e.pass?'Committed bytes passed':'Committed bytes rejected'
    case 'backjump':return 'Failed commit recorded · repair ticket renewed'
    case 'release-requested':return e.busy?'Cancel running tool':'Release requested'
    case 'released':return 'Container and resource group removed'
    case 'promoted':return 'Committed patch transferred'
    case 'submitted':return 'Handoff submitted to supervisor'
    case 'graded':return 'Independent grade · '+e.grade
    case 'observed':return 'Tool completion reported'
    case 'space':return 'Log full at '+e.written+' MiB · '+e.restored+' MiB reclaimed'
    case 'pruned':return 'Duplicate rejected patch · skipped another check'
    case 'verified':return e.premises==null?'Handoff verified · two premises':
      'Handoff verified · '+e.premises+' premises · '+e.held+' tokens held'
    case 'retired':return 'Late response discarded'
    case 'settled':return 'All model reservations released'
    case 'cutoff':return ({timeout:'Deadline reached',disconnect:'Provider stream lost',
      tokens:'Insufficient tokens for a worker turn',calls:'Call limit reached'})[e.cause]+' · admission closed'
    case 'removed':return 'All tool containers removed · '+(e.unresolved?'Provider release unconfirmed':'No outstanding reservations')
    default:return ''
  }
}
function workspaceView(){
  const e=step.at(-1), units=step.findLast(s=>s.units).units
  const scratch=e.scratch, sample=step.findLast(s=>s.action==='space')
  const mib=n=>Number(n).toLocaleString('en-US')+' MiB'
  const native=events[0].native
  const first=step.find(s=>s.startup), runtime=step.find(s=>s.action==='runtime')
  const startupLabels={resize:'Collector limits',runtime:'Interpreter',opening:'Open portfolio',base:'Open counted solve',
    split:'Check base',order:'Open branches',model_request:'First grant'}
  const roles=['collector',...events[0].roles],active=Object.values(units).reduce((a,b)=>a+b,0)
  const winner=step.findLast(s=>s.selected)?.selected
  const stop=step.findLast(s=>s.action==='cutoff')
  const source=step.findLast(s=>s.source)?.source
  const ranking=step.findLast(s=>s.ranking)?.ranking
  const evidence=step.filter(s=>s.action==='evidence')
  const prompt=step.findLast(s=>s.action==='context')
  const outputs=step.filter(s=>s.action==='output')
  const pages=step.filter(s=>s.action==='page')
  const rows=roles.map(role=>{
    const last=step.findLast(s=>s.role===role&&s.action!=='retired'), cost=units[role]||0
    const action=last?.action,chosen=role===winner
    const state=!last?'Pending':action==='removed'||(action==='settled'&&!cost)||(!cost&&step.some(s=>s.action==='recovered'))?'Released':action==='release-requested'?'Stopping':action==='launched'||action==='holding'?'Running':
      action==='arrived'?'Exited':action==='released'?'Released':action==='promoted'?'Promoted':
      action==='pruned'?'Duplicate':action==='model_request'||action==='context'?'Requested':
      action==='backjump'||last.pass===false?'Refuted':last.pass?'Passed':chosen?'Selected':'Ready'
    return `<div class="workspace-role"><div class="row"><b>${esc(title(role))}</b>${pill(state,
      ['Selected','Promoted','Passed'].includes(state)?'pass':['Stopping','Refuted'].includes(state)?'fail':state==='Running'?'running':'')}</div>
      <div class="shares" aria-label="${esc(cost)} units">${Array.from({length:8},(_,i)=>'<i'+(i<cost?' class="used"':'')+'></i>').join('')}</div>
      <p>${esc(cost/4)} CPU · ${esc(cost)} GiB · ${esc(cost*32)} tasks</p>
      ${scratch&&cost?`<p>Writable mounts · ${mib(scratch.mib[role])}</p>`:''}</div>`
  }).join('')
  const list=step.slice().reverse().map(s=>`<button data-seq="${esc(s.seq)}" class="item ${s===e?'active':''}">
   <time>${clock(s.ms)}</time><span class="grow"><b>${esc(title(s.role))}</b>
   <p>${esc(workspaceSummary(s))}</p></span>${s.pass!=null?pill(s.pass?'Pass':'Fail',s.pass?'pass':'fail'):''}</button>`).join('')
  $('nav').innerHTML='<button class="active" disabled>'+icon('worlds')+'<span>Workspaces</span></button>'
  $('#runHead').innerHTML=`<div class="row"><h1>${native?'Autolith workspace':'Parallel workspaces'}</h1>${pill('Scripted control')}${winner?pill(title(winner)+' selected','pass'):''}</div>
    <p>Shared limit · 2 CPUs · 8 GiB · 256 tasks · no swap</p>`
  $('#runStats').innerHTML='<div class="kicker">Granted now</div>'+Object.entries({
    'CPUs':active/4, 'Memory':active+' GiB', 'Tasks':active*32, 'Refutations':step.filter(s=>s.action==='backjump'||(s.action==='screened'&&!s.pass)).length
  }).map(([k,v])=>`<div class="stat"><span>${k}</span><b>${esc(v)}</b></div>`).join('')
  return `<div class="beside"><section class="panel"><div class="bar"><h2>${icon('timeline')}Branch history</h2>
    <span class="small">Session time</span></div><div class="list">${list}</div></section>
    <section class="panel inspector"><div class="bar"><h2>Kernel limits</h2>${pill(active+'/8 granted')}</div>
    <div class="scroll detail allocation">
    ${events[0].note?`<section class="context-packet workspace-note"><b>${esc(events[0].note)}</b><p>${esc(workspaceSummary(e))}</p></section>`:''}
    ${scratch?`<section class="context-packet workspace-storage">
      <h2>Writable mounts · ${mib(events[0].ceiling)}</h2>
      <p>${mib(events[0].ceiling-scratch.free)} assigned · ${mib(scratch.free)} unassigned</p>
      <p>These temporary files use each tool’s memory allowance. Mount sizes are ceilings.</p>
      ${sample?`<div class="hint"><b>${esc(title(sample.role))} · Log limit reached</b>
        <p>Writing ${mib(sample.written)} charged ${mib(sample.charged)} of memory.
        Deleting the file returned ${mib(sample.restored)}.</p></div>`:''}</section>`:''}
    ${stop?`<section class="hint workspace-stop"><b>${esc(workspaceSummary(stop))}</b><br>
      No verified solution · ${esc(stop.calls)} model call${stop.calls===1?'':'s'}<br>
      ${e.action==='removed'?`${esc(e.used)} tokens charged · ${esc(e.held)} still held<br>${esc(workspaceSummary(e))}`:
      `${esc(stop.held)} tokens held at cutoff · cleanup in progress`}</section>`:''}
    ${e.grade!=null?`<div class="hint">Independent fixture grade · ${esc(e.grade)}<br>Total wall · ${clock(e.wall)} including ${clock(e.verifier)} verification</div>`:''}
    ${first?`<section class="context-packet workspace-startup">
      <h2>First model request · ${(first.first/1000).toFixed(3)}s</h2>
      <p>${runtime?.fresh?'Cold start':'Warm start'} · New solve and private archive</p>
      ${Object.entries(startupLabels).map(([key,label])=>`<div class="row"><span class="grow">${label}</span>
        <b>${esc(first.startup[key].toLocaleString('en-US'))} ms</b></div>`).join('')}
      </section>`:''}
    ${native&&e.frames?`<p class="workspace-io">${esc(e.calls)} model calls · ${esc(e.tokens.toLocaleString('en-US'))} prompt tokens<br>
      ${esc(e.frames)} ACP messages · up to ${esc(e.peak.toLocaleString('en-US'))} bytes buffered</p>`:''}
    ${outputs.length?`<section class="context-packet workspace-output"><h2>Tool output</h2>
      ${outputs.map(o=>`<button class="bordered" data-seq="${esc(o.seq)}">${esc(workspaceSummary(o))}</button>`).join('')}
      ${pages.map(p=>`<button class="bordered" data-seq="${esc(p.seq)}">${esc(workspaceSummary(p))}</button>`).join('')}
      <p>${outputs.length} shell commands · ${pages.length} private page ${pages.length===1?'read':'reads'}</p></section>`:''}
    ${native&&prompt?`<section class="context-packet workspace-prompt"><h2>Latest prompt</h2>
      <p>${esc(workspaceSummary(prompt))}</p><p>Output times mark the first request carrying each result.</p></section>`:''}
    ${events[0].dialogue&&prompt?`<section class="context-packet workspace-prompt">
      <h2>Latest prompt · ${esc(title(prompt.role))}</h2>
      <p>${esc(workspaceSummary(prompt))}</p>
      ${evidence.map(s=>`<button class="bordered" data-seq="${esc(s.seq)}">
        ${esc(workspaceSummary(s))} · ${s.seq>prompt.seq?'New':prompt.ids.includes(s.ref)?'Included':
         s.readers.includes(prompt.role)?'Omitted':'Restricted'}</button>`).join('')}
      </section>`:''}
    ${rows}<p>One unit grants 0.25 CPU, 1 GiB and 32 tasks. Released capacity becomes available after removal.</p>
    ${prompt?.observed?.length?`<div class="hint workspace-review">Observed failure · ${esc(labels(prompt.observed))}<br>
      ${esc(reviewNames[prompt.review])} · v${esc(prompt.version)}</div>`:''}
    ${ranking?`<details class="workspace-code workspace-ranking"><summary>Open proposed ranking</summary><pre>${esc(ranking)}</pre></details>`:''}
    ${source?`<details class="workspace-code"><summary>Open Lain policy</summary><pre>${esc(source)}</pre></details>`:''}
    </div></section></div>${timeline()}`
}
// Keep every tick clickable on long histories. The range spans the
// entire replay while the scrollable strip follows the current event.
function centerTick(){
  const tick=$('.tick .current')
  if(!tick)return
  const strip=tick.parentElement
  strip.scrollLeft=tick.offsetLeft+(tick.offsetWidth-strip.clientWidth)/2
}
window.addEventListener('resize',centerTick)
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
  const dedicated=new Map([['context',contextView],['allocation',allocationView],['workspace',workspaceView],
    ['provider',providerView],['phase',phaseView]]).get(events[0].type)
  if(!dedicated)header()
  $('#workspace').innerHTML=dedicated?dedicated():plan?.layout?layout(plan.layout):`<div class="beside">${view==='graph'?canvas():items()}${inspector()}</div>${timeline()}`
  centerTick()
  if($('.scroll')&&(!dedicated||dedicated===allocationView))$('.scroll').scrollTop=scroll
  if($('.list')&&!dedicated)$('.list').scrollTop=previousList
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
    if(hasStrategy(event))view='graph'
    if(view==='timeline'||['admit','arrival','joint','reopen','recheck'].includes(event.type)){pause();seek(event.seq);return}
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
