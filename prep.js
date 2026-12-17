(() => {
'use strict';
const id = x => document.getElementById(x);
const E = (value = '') => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const params = new URLSearchParams(location.search);
const fmt = new Intl.NumberFormat('en-US');
const json = async url => { const r = await fetch(url); if (!r.ok) throw Error(url); return r.json(); };
const rolePath = key => '/roles/' + encodeURIComponent(key) + '/';
const card = (u,title,text,tag='') => `<a class="card cardlink" href="${E(u)}">${tag?`<span class="pill">${E(tag)}</span>`:''}<h3>${E(title)}</h3><p class="meta">${E(text)}</p></a>`;
function options(sel, value) { if ([...sel.options].some(o => o.value===value)) sel.value=value; }
const roleOptions = sel => options(sel, params.get('role') || 'registered-nurse');
const err = (target, msg) => { if (target) target.innerHTML=`<p role="status">${E(msg)}</p>`; };

function directory() {
 const out=id('results'), q=id('query'), state=id('state'); let loaded=null;
 const places={AL:'Alabama',AK:'Alaska',AZ:'Arizona',AR:'Arkansas',CA:'California',CO:'Colorado',CT:'Connecticut',DE:'Delaware',DC:'District of Columbia',FL:'Florida',GA:'Georgia',HI:'Hawaii',ID:'Idaho',IL:'Illinois',IN:'Indiana',IA:'Iowa',KS:'Kansas',KY:'Kentucky',LA:'Louisiana',ME:'Maine',MD:'Maryland',MA:'Massachusetts',MI:'Michigan',MN:'Minnesota',MS:'Mississippi',MO:'Missouri',MT:'Montana',NE:'Nebraska',NV:'Nevada',NH:'New Hampshire',NJ:'New Jersey',NM:'New Mexico',NY:'New York',NC:'North Carolina',ND:'North Dakota',OH:'Ohio',OK:'Oklahoma',OR:'Oregon',PA:'Pennsylvania',RI:'Rhode Island',SC:'South Carolina',SD:'South Dakota',TN:'Tennessee',TX:'Texas',UT:'Utah',VT:'Vermont',VA:'Virginia',WA:'Washington',WV:'West Virginia',WI:'Wisconsin',WY:'Wyoming',PR:'Puerto Rico',GU:'Guam',VI:'U.S. Virgin Islands',AS:'American Samoa',MP:'Northern Mariana Islands'};
 const states=Object.keys(places).sort((a,b)=>places[a].localeCompare(places[b]));
 states.forEach(x=>state.add(new Option(places[x]||x,x)));
 let index=0;
 const render=()=>{
   if(!loaded)return;
   const [data,guides]=loaded;
   const term=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean), limit=18;
   const rows=data.facilities.filter(x=>(!state.value||state.value===x.state)&&term.every(w=>`${x.name} ${x.city} ${x.state} ${x.address}`.toLowerCase().includes(w)));
   const start=index*limit;
   out.innerHTML=`<div class="pager"><span role="status">${rows.length?`${fmt.format(start+1)}–${fmt.format(Math.min(start+limit,rows.length))} of ${fmt.format(rows.length)} hospitals`:'No matching hospitals'}</span><div class="actions" style="margin:0"><button type="button" class="btn btn-outline" id="p-prev" ${index?'':'disabled'}>Previous</button><button type="button" class="btn btn-outline" id="p-next" ${start+limit<rows.length?'':'disabled'}>Next</button></div></div>${rows.length?`<div class="grid fixed">${rows.slice(start,start+limit).map(x=>card(guides[x.id]||`/hospital-profile/?id=${encodeURIComponent(x.id)}`,x.name,`${x.city}, ${x.state}`,guides[x.id]?'Sourced RN guide':'Registry record only')).join('')}</div>`:'<p>Try a shorter name or clear the state filter.</p>'}`;
   id('p-prev').onclick=()=>{index--;render();(id('p-prev').disabled?id('p-next'):id('p-prev')).focus();};
   id('p-next').onclick=()=>{index++;render();(id('p-next').disabled?id('p-prev'):id('p-next')).focus();};
 };
 async function search(){index=0;if(!loaded){out.innerHTML='<p role="status">Loading the CMS registry…</p>';try{loaded=await Promise.all([json('/catalog.json'),json('/employers.json')]);}catch{err(out,'The registry could not load. Try again, or read the sourced guides above.');return;}}render();out.scrollIntoView({block:'nearest'});}
 q.oninput=()=>{if(loaded){index=0;render();}};state.onchange=()=>{if(loaded){index=0;render();}};
 id('hospital-filter').onsubmit=ev=>{ev.preventDefault();search();};
}
async function profile(){
 const parts=location.pathname.split('/').filter(Boolean);
 const legacy=parts.length===2&&parts[0]==='hospitals'?parts[1]:null;
 const out=id('profile'), data=await json('/catalog.json'), item=data.facilities.find(x=>x.id===(params.get('id')||legacy));
 if (!item) { err(out,'No matching CMS directory record.'); return; }
 document.querySelector('h1').textContent=item.name;
 document.title=`${item.name} registry profile | Nursing Interview Prep`;
 const routes=await json('/employers.json');
 out.innerHTML=`<h2>CMS registry details</h2><p><strong>Location:</strong> ${E(item.address||'Not listed')}, ${E(item.city)}, ${E(item.state)}</p><p><strong>Facility type:</strong> ${E(item.kind||'Not listed')}</p>${routes[item.id]?`<p><a class="btn" href="${E(routes[item.id])}">Read the RN residency guide</a></p>`:'<p>We have not verified this hospital’s interview format or questions. Use general practice and confirm next steps with the recruiter.</p><p><a class="btn" href="/roles/">Find your role</a></p>'}`;
}
const details = q=>`<details><summary>${E(q.question)}<span>${E(q.topic)}${q.role?` · ${E(q.role)}`:''} · Coaching tip</span></summary><p>${E(q.tip)}</p></details>`;
async function practice(){
 const out=id('practice-out'), rs=id('practice-role'), ts=id('practice-topic');
 const roles=await json('/questions.json'), all=roles.flatMap(r=>r.prompts.map(q=>({...q,role:r.name,key:r.slug})));
 [...new Set(all.map(q=>q.topic))].sort().forEach(topic=>ts.add(new Option(topic,topic)));
 options(rs,params.get('role'));
 const render=()=>{const picked=all.filter(q=>(!rs.value||q.key===rs.value)&&(!ts.value||q.topic===ts.value));out.innerHTML=`<p role="status" class="meta">${picked.length} practice question${picked.length===1?'':'s'}</p>${picked.length?`<div class="prompts">${picked.map(details).join('')}</div>`:'<p>Try changing the topic or role filter.</p>'}`;};
 rs.onchange=ts.onchange=render;render();
}
function story(){
 const key='nip-story-bank-v1', status=id('story-status'), out=id('story-list'), form=id('story-form');let rows=[], available=true;
 function say(text){status.textContent=text;}
 try{const raw=localStorage.getItem(key);if(raw){const val=JSON.parse(raw);if(Array.isArray(val)) rows=val.filter(x=>x&&typeof x.id==='string'&&typeof x.label==='string').slice(0,30);}}
 catch{available=false;say('Browser storage is unavailable. Stories will only last for this visit.');}
 function commit(){if(!available)return false;try{localStorage.setItem(key,JSON.stringify(rows));return true;}catch{available=false;return false;}}
 function reset(){form.reset();id('story-id').value='';id('story-save').textContent='Save example';id('story-cancel').hidden=true;}
 function render(){out.innerHTML=rows.length?rows.map(x=>`<article class="card story-card"><span class="pill">${E(x.topic)}</span><h3>${E(x.label)}</h3><dl><dt>Situation and task</dt><dd>${E(x.context)}</dd><dt>Action</dt><dd>${E(x.action)}</dd><dt>Result or lesson</dt><dd>${E(x.result)}</dd></dl><div class="actions"><button type="button" class="btn btn-outline" data-edit="${E(x.id)}">Edit</button><button type="button" class="btn btn-outline" data-remove="${E(x.id)}">Delete</button></div></article>`).join(''):'<p>No examples saved yet.</p>';id('story-clear').hidden=!rows.length;}
 form.onsubmit=event=>{event.preventDefault();const get=k=>id('story-'+k).value.trim();const label=get('label'), context=get('context'), action=get('action'), result=get('result');
 if(!label||!context||!action||!result){say('Enter a short label, the situation, your action and a result or lesson.');return;}
 const editing=get('id'); if(!editing&&rows.length>=30){say('You have 30 stories. Edit or remove one to add another.');return;}
 const entry={id:editing||crypto.randomUUID(),label,topic:get('topic'),context,action,result};
 rows=editing?rows.map(x=>x.id===editing?entry:x):[entry,...rows];const saved=commit();reset();render();say(saved?'Example saved in this browser.':'Example kept for this visit only. Your browser did not save it.');};
 id('story-cancel').onclick=()=>{reset();say('Edit canceled.');};
 out.onclick=ev=>{const el=ev.target.closest('button');if(!el)return;const entry=rows.find(x=>x.id===(el.dataset.edit||el.dataset.remove));if(!entry)return;
 if(el.dataset.edit){for(const k of ['id','label','topic','context','action','result'])id('story-'+k).value=entry[k]; id('story-save').textContent='Save changes';id('story-cancel').hidden=false;id('story-label').focus();}
 if(el.dataset.remove&&window.confirm('Delete this example from this browser?')){rows=rows.filter(x=>x.id!==entry.id);const saved=commit();if(id('story-id').value===entry.id)reset();render();say(saved?'Example deleted.':'Example removed for this visit. Browser storage could not be updated.');id('story-label').focus();}
 };
 id('story-clear').onclick=()=>{if(!window.confirm('Clear every example saved in this browser?'))return;rows=[];const saved=commit();reset();render();say(saved?'All examples cleared.':'Examples cleared for this visit. Browser storage could not be updated.');id('story-label').focus();};
 render();
}
async function mock(){
 const role=id('mock-role'), form=id('mock-form'), live=id('mock-live'), done=id('mock-done'), status=id('mock-status'), timer=id('mock-clock');
 roleOptions(role);const saved=params.has('brief')?window.NIPBrief.stored():null;const brief=saved?window.NIPBrief.context(saved,await window.NIPBrief.getData()):null;const rows=brief?[]:await json('/questions.json'); let prompts=[], index=0, duration=0, end=0, remain=0, paused=false, interval=null;
 const control=(k)=>id('mock-'+k), clear=()=>{if(interval!==null){clearInterval(interval);interval=null;}};
 if(brief){role.value=saved.role;role.disabled=true;const info=control('from-brief');info.hidden=false;info.textContent=`These are the five ${brief.r.name} questions you picked earlier, in the same order.`;control('brief-return').hidden=false;
 control('note').value=saved.reflection||'';control('reflection').onsubmit=ev=>{ev.preventDefault();const ok=window.NIPBrief.addReflection(saved,control('note').value);control('save-status').textContent=ok?'Saved to your interview notes.':'These notes could not be saved. Copy them before leaving.';};}
 else if(params.has('brief')){const info=control('from-brief');info.hidden=false;info.textContent='No practice questions were saved in this browser. You can still try a mock interview.';}
 control('start').disabled=false;
 function draw(){if(!duration){timer.textContent='Untimed';return;}const secs=Math.max(0,Math.ceil((paused?remain:end-Date.now())/1000));timer.textContent=`${Math.floor(secs/60)}:${String(secs%60).padStart(2,'0')}`;if(secs===0){clear();status.textContent='Time is up. You can finish speaking before moving to the next question.';control('pause').disabled=true;}}
 function resetClock(){clear();paused=false;remain=duration*1000;end=Date.now()+remain;status.textContent='';control('pause').textContent='Pause timer';control('pause').disabled=!duration;control('repeat').hidden=!duration;draw();if(duration)interval=setInterval(draw,180);}
 function question(){const p=prompts[index];control('progress').textContent=`Question ${index+1} of ${prompts.length} · ${p.topic}`;control('question').textContent=p.question;control('tip-copy').textContent=p.tip;control('tip').open=false;control('next').textContent=index===prompts.length-1?'Finish mock':'Next question';resetClock();control('question').focus();}
 function finish(completed){clear();live.hidden=true;done.hidden=false;form.hidden=false;control('recap').textContent=completed?`You reached the end of all ${prompts.length} prompts.`:'You ended the mock early. You can start another round at any time.';done.focus();}
 form.onsubmit=e=>{e.preventDefault();if(brief)prompts=brief.questions;else{const picked=rows.find(r=>r.slug===role.value);if(!picked)return;const core=[...picked.prompts];
 for(let i=core.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[core[i],core[j]]=[core[j],core[i]];}
 prompts=core.slice(0,5);if(prompts.length<5)prompts.push(...rows.find(r=>r.slug==='registered-nurse').prompts.filter(q=>!prompts.some(p=>p.question===q.question)).slice(0,5-prompts.length));}
 duration=Number(id('mock-seconds').value);index=0;form.hidden=true;done.hidden=true;live.hidden=false;question();};
 control('pause').onclick=()=>{if(paused){paused=false;end=Date.now()+remain;interval=setInterval(draw,180);control('pause').textContent='Pause timer';status.textContent='Timer resumed.';}else{remain=Math.max(0,end-Date.now());paused=true;clear();control('pause').textContent='Resume timer';status.textContent='Timer paused.';}draw();};
 control('repeat').onclick=resetClock;
 control('next').onclick=()=>{if(index+1===prompts.length)finish(true);else{index++;question();}};control('stop').onclick=()=>finish(false);
}
const app=document.body.dataset.app;
const route={directory,profile,practice,brief:window.NIPBrief.init,story,mock}[app];
if(route)Promise.resolve().then(route).catch(()=>err(id('results')||id('profile')||id('practice-out')||id('mock-form'),'The practice data could not load. Refresh or try the role guides.'));
})();
