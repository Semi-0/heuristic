'use strict'
const $=s=>document.querySelector(s)
let data=JSON.parse($('#snapshot').textContent),arm='lain',chosen=0,timer=null,pos=100,uploaded=false
let autoIssue=true
const local=location.hostname==='127.0.0.1'?location.origin:'http://127.0.0.1:8743'
let following=location.origin===local
const palette=['#087f71','#4666be','#7456b3']
const titles=['Django · 12155','SymPy · 13480','Sphinx · 9230']
const descriptions=['Rendering a docstring that starts on the first line','Substituting integral values into a hyperbolic expression','Rendering a dictionary type in a parameter description']
const ids=data.issues.map(i=>i.id)
const time=s=>{
  const n=Math.round(s),pad=x=>String(x).padStart(2,'0')
  return (n>=3600?Math.floor(n/3600)+'h ':'')+pad(Math.floor(n/60)%60)+'m '+pad(n%60)+'s'
}
const median=a=>a.sort((a,b)=>a-b)[Math.floor(a.length/2)]
const sample=(mode,index=-1)=>median(data.timings.filter(t=>t.mode===mode).map(t=>index<0?t.ms:t.results[index].ms))
const sum=(rows,r,key)=>rows.reduce((n,i)=>n+(key==='calls'?i[r].requests?.length||0:i[r][key]||0),0)
const metric=(label,value,extra,desc,k,n,d=3)=>`<section class="metric" style="--c:${palette[k]}"><div class="key"><i></i>${label}</div><strong>${value}</strong><small>${extra}</small>
<div class="track">${Array.from({length:d},(_,j)=>`<span class="${j<n?'on':''}"></span>`).join('')}</div><p>${desc}</p></section>`
const states={'not-started':'Queued',running:'Running',stopped:'Stopped',grading:'Grading',ungraded:'Ungraded',graded:'Graded'}
const pill=v=>v.resolved==null?`<span class="pill ${['running','grading'].includes(v.status)?'busy':''}">${states[v.status]}</span>`:
  `<span class="pill ${v.resolved?'yes':'no'}">${v.resolved?'Resolved':'Unresolved'}</span>`
const selectedRoles=()=>['heuristic',arm==='lain'?'lain':'plain']
const roleNames={heuristic:'Heuristic',lain:'Lain DDB',plain:'Plain Flash'}
function summary(rows){
  if(arm==='replay'){
    const a=sample('serial'),b=sample('parallel')
    return metric('Serial batch',a,'ms','Three issues, one after another',0,20,20)+metric('Parallel batch',b,'ms','Three independent Lain flows',1,Math.round(20*b/a),20)+metric('Replay speedup',(a/b).toFixed(2)+'×','','All three recorded verdicts matched',2,3)
  }
  const metrics=selectedRoles().map((r,j)=>{
    const solved=rows.filter(i=>i[r].resolved).length
    const graded=rows.filter(i=>i[r].resolved!=null).length
    const onTime=rows.filter(i=>i[r].resolved&&i[r].seconds<=7200).length
    return metric(roleNames[r],solved,'resolved · '+graded+'/3 graded',time(sum(rows,r,'seconds'))+' · '+sum(rows,r,'calls')+' requests · '+onTime+' solved in 2h',j,solved)
  }).join('')
  if(arm==='plain')return metrics+metric('Historical model requests',sum(rows,'heuristic','calls'),'vs '+sum(rows,'plain','calls'),'Heuristic vs Plain Flash',2,3)
  const paired=rows.filter(i=>i.heuristic.resolved&&i.lain.resolved)
  const a=sum(paired,'heuristic','seconds'),b=sum(paired,'lain','seconds')
  if(a&&b>a)return metrics+metric('Time on shared successes',(b/a).toFixed(2)+'×','as long with DDB',
    time(b)+' vs '+time(a)+' · '+paired.length+' shared',2,paired.length)
  return metrics+metric('Time on shared successes',b?(a/b).toFixed(2)+'×':'—',b?'Heuristic / DDB':'Awaiting results',
    b?time(a)+' vs '+time(b)+' · '+paired.length+' shared':'No jointly resolved issues yet',2,paired.length)
}
function outcomes(rows){
  const messages=rows.map(({lain:v})=>{
    if(v.reason==='thermal')return 'Watchdog stopped work at '+Number(data.completion.temperature).toFixed(1)+'°C. No official grade.'
    if(v.reason==='tool-calls')return 'The probe returned tool_calls. The driver stopped before patching or grading.'
    if(v.official)return Number(v.official.FAIL_TO_PASS)+' regression and '+Number(v.official.PASS_TO_PASS)+' existing tests passed. Grading took '+time(v.gradeSeconds)+'.'
    return v.resolved===null?'No official grade.':'Official grade recorded.'
  })
  const head='<div class="outcome headings"><b>Issue</b><b>Heuristic</b><b>Graph time</b><b>Planning</b><b>Graph outcome</b></div>'
  const lines=rows.map(({heuristic:h,lain:v},j)=>{
    const events=v.graph?.events||[]
    const plan=events.find(e=>e[1]==='architect'&&e[2]==='planned')
    const duration=v.seconds==null?'—':time(v.seconds)
    const planning=v.graph?.nodes[0]?.port==='search'?searchClock(events,v.seconds).planning.toFixed(2)+'s isolated':plan?time(plan[0]):v.reason==='thermal'?'All elapsed time':'—'
    return `<button data-issue="${j}" class="outcome"><b>${titles[j]}</b>
       <span><small>Heuristic</small>${time(h.seconds)}<br>${pill(h)}</span>
       <span><small>Graph time</small>${duration}<br>${pill(v)}</span>
       <span><small>Planning</small>${planning}</span>
       <span>${escapeHTML(messages[j])}</span></button>`
  }).join('')
  return '<h2>Official results and interruptions</h2>'+head+lines+
    '<p>Wall times include planning and exclude grading. The watchdog receipt sets the cutoff for the interrupted case. Stopped cases are ungraded. Select an issue to inspect its graph.</p>'
}
const privateView=d=>d.privateSource||d.issues.some(i=>i.lain.graph?.flows.some(f=>
  ['authored','lineage','prior','measurements'].some(k=>Object.hasOwn(f,k))))
function render(){
  const replay=arm==='replay',pilot=arm==='lain',rows=data.issues
  document.querySelectorAll('[data-arm]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.arm===arm)))
  const ended=!!data.completion
  const captured=data.captured?new Date(data.captured).toLocaleString():'Unknown'
  $('#notice').textContent=replay?'Replay uses archived Heuristic patches and grades. Timings cover patch validation only.':
    pilot?(following?'Local feed · ':'Saved snapshot · ')+captured+' · '+(following?'Refreshes every 4 seconds':'Follow on the benchmark machine for live events'):'Archived Flash runs · Single-agent Heuristic and Plain Flash'
  if(ended&&pilot){
    const count=rows.filter(i=>i.lain.resolved!=null).length
    $('#notice').textContent=(data.completion.interrupted?'Run interrupted':'Run complete')+' · '+count+' of 3 officially graded · '+sum(rows,'lain','tokens').toLocaleString('en-US')+' graph tokens vs '+sum(rows,'heuristic','tokens').toLocaleString('en-US')+' Heuristic tokens'
  }
  $('#outcomes').hidden=!ended||!pilot
  if(pilot&&ended)$('#outcomes').innerHTML=outcomes(rows)
  const restricted=privateView(data)
  if(restricted)$('#notice').textContent='Private agent source · Loopback only · '+$('#notice').textContent
  for(const id of ['#save','#load','#upload'])$(id).disabled=restricted
  $('#follow').hidden=restricted||ended||!pilot||location.origin===local||rows.every(i=>i.lain.resolved!=null)
  $('#follow').textContent=following?'Pause local feed':'Follow local run'
  $('#metrics').innerHTML=summary(rows)
  $('#goal').hidden=true
  $('#result').disabled=replay
  if(pilot&&autoIssue){
    const active=rows.findIndex(i=>['running','grading'].includes(i.lain.status))
    if(active>=0&&chosen!==active){resetGraph();chosen=active}
  }
  const filtered=rows.map((i,j)=>j).filter(j=>{
    const i=rows[j],filter=$('#result').value,h=i.heuristic.resolved,c=i[arm]?.resolved
    return (!$('#repo').value||$('#repo').value===i.repo)&&(replay||!filter||(c!=null&&(filter==='paired'?h&&c:h!==c)))
  })
  if(!filtered.includes(chosen))chosen=filtered[0]
  const labels=replay?['Serial','Parallel']:['Heuristic',pilot?'Lain DDB':'Plain']
  const method=replay?'Each task re-applies a frozen patch to a temporary Git index and checks the archived grade through a Lain receipt. The batch finishes sooner because the jobs overlap. The median time for each individual issue increased.':
    pilot&&rows.some(r=>r.lain.graph?.nodes[0]?.port==='search')?'Lain schedules parallel experiments and checks proposals from any branch. Planning and repairs count toward elapsed time. The selected patch must pass every accepted check before official grading.':
    pilot?'A Flash architect writes a Lain graph for each issue. Agents work on isolated copies, can delegate child checks and retry rejected work. Wall time includes planning and repairs. Only the SWE grader decides the result. The time comparison uses only issues both approaches resolved. A single shared success cannot establish a general speed advantage. The historical baseline used one agent.':
    'Both historical arms used the same issue text and repository revisions. Sphinx reached the two-hour limit under Plain Flash and its frozen patch passed. Heuristic’s faster submission failed.'
  $('#issues').innerHTML=`<div class="item labels"><span>Issue</span><span>${labels[0]}</span><span>${labels[1]}</span></div>`+
    filtered.map(j=>`<button class="item" data-issue="${j}" aria-pressed="${j===chosen}"><b>${titles[j]}</b>${replay?['serial','parallel'].map(m=>`<span>${sample(m,j)} ms</span>`).join(''):selectedRoles().map(r=>{
      const task=rows[j][r]
      return `<span>${pill(task)}${task.seconds!=null?'<em>'+time(task.seconds)+'</em>':''}</span>`
    }).join('')}</button>`).join('')+
    `<div class="method"><h3>${replay?'What changed with concurrency':'Reading this comparison'}</h3><p>${method}</p></div>`
  $('#foot').textContent=replay?'Median of three trials per mode · Warm-up excluded':'Flash · Two hours per agent · Grading time excluded'
  if(chosen==null){$('#detail').innerHTML='<p>No issues match these filters.</p>';return}
  const i=rows[chosen]
  if(pilot)showGraph(i)
  $('#detail').innerHTML=`<h2>${titles[chosen]}</h2><p>${descriptions[chosen]}</p><hr>`+
    (replay?`<p>Archived Heuristic verdict</p>${pill(i.heuristic)}<hr>`+
      ['serial','parallel'].map((m,k)=>`<div class="between"><b>${k?'Parallel':'Serial'}</b><span>${sample(m,chosen)} ms</span></div><div class="bar" style="--c:${palette[k]};width:${100*sample(m,chosen)/Math.max(sample('serial',chosen),sample('parallel',chosen))}%"></div>`).join('')+
     '<div class="note">Each row shows task duration within its batch. The three-issue batch totals above use wall time, so concurrent durations overlap.</div>':
    `<div class="between"><button id="replay">${timer?'Pause':'Play'}</button><span id="elapsed" class="count"></span></div>
     <input type="range" min="0" max="100" value="${pos}" aria-label="Elapsed time" id="scrub"><div id="lanes"></div><p>Each tick marks a request start. Both lanes use the same time scale.</p>`)
  if(!replay){
    $('#scrub').oninput=e=>{pause();pos=+e.target.value;lanes(i)}
    $('#replay').onclick=()=>{
      if(timer){pause();return}
      if(pos===100)pos=0
      $('#replay').textContent='Pause'
      timer=setInterval(()=>{pos++;lanes(i);if(pos===100)pause()},90)
    }
    lanes(i)
  }
}
function lanes(i){
  const roles=selectedRoles(),max=Math.max(...roles.map(r=>i[r].seconds||0)),now=max*pos/100
  $('#elapsed').textContent=time(now)+' / '+time(max)
  $('#scrub').value=pos
  $('#lanes').innerHTML=roles.map((r,j)=>{
    const task=i[r]
    if(!task.requests)return '<p>Waiting for the first DDB request</p>'
    const calls=task.requests.filter(t=>t<=now)
    return `<div class="lane"><div class="between"><div class="key" style="--c:${palette[j]}"><i></i>${roleNames[r]}</div><span class="count">${calls.length} / ${task.requests.length} requests</span></div>
      <svg class="graph" viewBox="0 0 400 42" aria-label="Request starts"><rect width="400" height="42" fill="#f3f6f9" rx="4"/>
      <rect width="${400*Math.min(now,task.seconds)/max}" height="42" fill="${palette[j]}" opacity=".09"/>
      ${calls.map(t=>`<path d="M${400*t/max} 7v28" stroke="${palette[j]}" stroke-width="1.6"/>`).join('')}<path d="M${pos*4} 0v42" stroke="#132e45" stroke-width="2"/></svg>
      <div class="legend"><span>${time(task.seconds)} wall time${task.gradeSeconds!=null?' + '+time(task.gradeSeconds)+' grading':''}</span><span>${Number(task.tokens).toLocaleString('en-US')} tokens</span></div></div>`
  }).join('')
}
function pause(){clearInterval(timer);timer=null;if($('#replay'))$('#replay').textContent='Play'}
document.addEventListener('click',e=>{
  const d=e.target.closest('button')?.dataset
  if(d?.arm||d?.issue!=null){
    const fromTable=!!e.target.closest('#outcomes')
    resetGraph();pause();pos=100
    if(d.arm)arm=d.arm
    else{chosen=+d.issue;autoIssue=false}
    if(fromTable){$('#repo').value='';$('#result').value=''}
    render()
    if(fromTable)$('#goal').scrollIntoView()
  }
})
for(const el of document.querySelectorAll('select'))el.onchange=()=>{autoIssue=false;resetGraph();pause();pos=100;render()}
function validate(next){
  const times=v=>Number.isFinite(v.seconds)&&v.seconds>=0&&Number.isFinite(v.tokens)&&Array.isArray(v.requests)&&v.requests.every(Number.isFinite)
  const valid=i=>['plain','heuristic'].every(r=>times(i[r])&&i[r].seconds>0&&typeof i[r].resolved==='boolean')&&
    Object.hasOwn(states,i.lain.status)&&(i.lain.status==='graded'?typeof i.lain.resolved==='boolean':i.lain.resolved===null)&&
    (i.lain.status==='not-started'?i.lain.requests==null&&i.lain.seconds==null:times(i.lain))&&
    validGraph(i.lain.graph)&&
    Object.values(i.lain.branches||{}).every(b=>[b.calls,b.tools,b.retries].every(n=>Number.isSafeInteger(n)&&n>=0))
  if(next.revision!==data.revision||next.issues.length!==3||!ids.every((id,j)=>next.issues[j].id===id&&valid(next.issues[j]))||
    next.timings.length!==6||!['serial','parallel'].every(m=>next.timings.filter(t=>t.mode===m&&Number.isFinite(t.ms)&&t.ms>0&&t.results.length===3&&t.results.every(v=>Number.isFinite(v.ms)&&v.ms>0)).length===3))throw Error()
  return next
}
$('#load').onclick=()=>$('#upload').click()
$('#upload').onchange=async e=>{
  try{
    const file=e.target.files[0]
    if(file.size>5000000)throw Error()
    const next=validate(JSON.parse(await file.text()))
    resetGraph();pause();following=false;uploaded=true;data=next;pos=100;render()
  }catch{$('#notice').textContent='Open a three-issue snapshot from this benchmark.'}
}
$('#save').onclick=()=>{
  if(privateView(data))return
  const link=document.createElement('a')
  link.download='lain-swe-three.json'
  link.href=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}))
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
render()
async function refresh(){
  if(data.completion||uploaded||timer||pos!==100||graphPos!==null||(!following&&location.protocol==='file:'))return
  const source=following
  try{
    const response=await fetch(source?local+'/index.json':'index.json',{
      cache:'no-store',credentials:source?'omit':'same-origin',signal:AbortSignal.timeout(6000)
    })
    if(!response.ok)throw Error()
    const next=validate(await response.json())
    if(source===following&&!uploaded&&!timer&&pos===100&&graphPos===null&&(source||Date.parse(next.captured)>Date.parse(data.captured))){
      data=next;render()
    }
  }catch{
    if(source&&following){
      following=false
      render()
      $('#notice').textContent='Local feed unavailable. Showing the last snapshot. On the benchmark machine, open http://127.0.0.1:8743/ while the pilot runs.'
    }
  }
}
$('#follow').onclick=()=>{
  resetGraph();pause();pos=100;following=!following;uploaded=!following;render()
  if(following)refresh()
}
setInterval(refresh,4000)
