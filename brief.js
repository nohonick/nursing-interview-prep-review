(() => {
'use strict';
const BRIEF_KEY='nip-prep-brief-v2', STORIES_KEY='nip-story-bank-v1';
const id=x=>document.getElementById(x);
const E=(x='')=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const STAGE={new:'New grad or new to this job',experienced:'I’ve done this job before',switch:'I’m switching specialties'};
const STAGE_TIP={new:'Use a true example from a rotation, simulation, school project or previous work. Say what you personally did and what you learned.',experienced:'Use a real example and give one specific result, observed change or lesson. Do not imply you did someone else’s work.',switch:'Link one real action to the new role, then name the training or feedback you would seek. Do not claim a competency you have not practiced.'};
const END_TIP={new:'Prepare a question about how orientation feedback works and what support is available if you need more time.',experienced:'Prepare a question about this unit’s expectations in the first month and how they judge a good fit.',switch:'Ask which parts of orientation are designed for nurses new to this specialty and how supervised readiness is checked.'};
const MATCHES={Teamwork:['team','collabor','handoff','communication'],Feedback:['feedback','development','learn','performance'],Conflict:['conflict','disagree','management'], 'Speaking up':['speak','safety','escalat','uncertainty','discrepancy'], 'Patient communication':['patient','family','communication','dignity'], Prioritization:['priorit','pressure','shift','coordination'], 'Learning a skill':['learn','training','workflow','development','feedback']};
const read=(key,fallback)=>{try { const raw=localStorage.getItem(key);return raw?JSON.parse(raw):fallback; }catch{return fallback;}};
const save=(key,object)=>{try{localStorage.setItem(key,JSON.stringify(object)); return true;}catch{return false;}};
const stories=()=>{const a=read(STORIES_KEY,[]); return Array.isArray(a)?a.filter(s=>s&&typeof s.id==='string'&&typeof s.label==='string'&&typeof s.topic==='string'):[];};
let dataPromise;
function getData(){if(!dataPromise)dataPromise=fetch('/brief-data.json').then(r=>{if(!r.ok)throw Error('brief');return r.json();});return dataPromise;}
const stored=()=>{const b=read(BRIEF_KEY,null);return b&&typeof b.role==='string'&&Object.hasOwn(STAGE,b.stage)?b:null;};
const signature=b=>[b.role,b.stage,b.employer||''].join(':');
const addReflection=(b,note)=>{const now=stored();return now&&signature(now)===signature(b)&&save(BRIEF_KEY,{...now,reflection:note.trim().slice(0,350)});};
function context(b,data){
 const r=data.roles[b.role];if(!r||!Object.hasOwn(STAGE,b.stage))return null;
 const emp=b.role==='registered-nurse'&&b.stage==='new'?data.employers[b.employer]||null:null;
 const first=r.brief[b.stage].map(([topic,question])=>({topic,question,tip:STAGE_TIP[b.stage]}));
 const rest=r.guide.drills.map(([topic,question,tip])=>({topic,question,tip}));
 const greeting={new:'Name one example from your training or prior work before trying to explain your whole background.',experienced:'Pick a recent example with a concrete action and outcome, not a general claim about how you work.',switch:'Name a transferable strength, then the learning gap you won’t gloss over.'};
 return {b,r,emp,questions:[...first,...rest],stageLabel:STAGE[b.stage],stageTip:greeting[b.stage]};
}
function choose(which,q,list){
 if(which==='none')return null;
 if(typeof which==='string'&&which!=='auto')return list.find(s=>s.id===which)||null;
 const topic=q.topic.toLowerCase(), exact=list.find(s=>s.topic.toLowerCase()===topic);
 return exact||list.find(s=>(MATCHES[s.topic]||[]).some(t=>topic.includes(t)))||null;
}
const compact=(v,n=135)=>{const s=String(v||'').replace(/\s+/g,' ').trim();return s.length>n?s.slice(0,n-1).trimEnd()+'…':s;};
function storySummary(st){if(!st)return '';return [st.context,st.action,st.result].map(v=>compact(v,100)).filter(Boolean).join(' → ');}
function textBrief(c){
 const lines=[`${c.r.name} interview notes`,c.stageLabel,c.r.brief.focus,'','Before you practice',...c.r.brief.prep.map(x=>`• ${x}`),`• ${c.stageTip}`,'','Your five practice questions'];
 const all=stories();
 c.questions.forEach((q,i)=>{const st=choose(c.b.matches?.[i],q,all);lines.push(`${i+1}. ${q.question}`); if(st)lines.push(`   Your example: ${compact(st.label,80)} — ${storySummary(st)}`);});
 if(c.emp)lines.push('','Employer-published program information: '+c.emp.name,...c.emp.facts.map(f=>`• ${f}`),`Source: ${c.emp.source} (checked ${c.emp.checked})`);
 lines.push('','Ask the interviewer',`• ${c.emp?c.emp.ask:c.r.guide.ask}`,`• ${END_TIP[c.b.stage]}`);
 if(c.b.reflection)lines.push('','What I’ll say differently: '+c.b.reflection);
 lines.push('','Independent coaching. Original prompts are not confirmed employer questions.');return lines.join('\n');
}
function init(){
 const form=id('brief-form'), section=id('brief-result'), status=id('brief-status'), role=id('brief-role'), stage=id('brief-stage'), employer=id('brief-employer');
 const url=new URLSearchParams(location.search), previous=stored(); let live=null, config=null;
 function say(t){status.textContent=t;}
 function displayOptions(){const allowed=role.value==='registered-nurse'&&stage.value==='new';id('brief-employer-area').hidden=!allowed;
 if(allowed && employer.value)id('brief-employer-area').open=true;}
 const set=(node,v)=>{if([...node.options].some(o=>o.value===v))node.value=v;};
 if(url.has('resume')&&previous){set(role,previous.role);set(stage,previous.stage);set(employer,previous.employer);}
 else {set(role,url.get('role'));set(stage,url.get('stage'));set(employer,url.get('employer'));}
 role.onchange=stage.onchange=displayOptions;displayOptions();
 function render(focus=false){
   const c=context(live,config), all=stories(); if(!c)return;
   const program=c.emp?`<section class="brief-block"><div class="label-row"><span class="badge">Employer-published</span><span class="meta">Checked ${E(c.emp.checked)}</span></div><h3>${E(c.emp.name)}: program facts</h3><ul>${c.emp.facts.map(f=>`<li>${E(f)}</li>`).join('')}</ul><p class="source-line"><a href="${E(c.emp.source)}">${E(c.emp.label)}</a> · <a href="${E(c.emp.url)}">Read this program guide</a></p></section>`:'';
   section.innerHTML=`<article id="brief-sheet" class="brief-sheet"><header class="brief-title"><div class="kicker">Your interview notes</div><h2 id="brief-heading" tabindex="-1">${E(c.r.name)}</h2><p class="brief-stage">${E(c.stageLabel)}</p><p>${E(c.r.brief.focus)}</p><p class="brief-quick no-print"><a href="/story-bank/?brief=1">Add or edit my examples</a><a href="#brief-export">Go to practice, print or copy</a></p></header><section class="brief-block"><h3>Before you practice</h3><ul>${[...c.r.brief.prep,c.stageTip].map(x=>`<li>${E(x)}</li>`).join('')}</ul></section><section class="brief-block"><div class="label-row"><span class="badge neutral">Practice questions, not employer questions</span></div><h3>Your five practice questions</h3><p class="no-print meta">${all.length?'We matched examples by topic. Choose a different example if it fits better.':'No examples saved yet. Add one from your own experience and match it to a question.'}</p><ol class="brief-questions">${c.questions.map((q,i)=>{
     const m=c.b.matches?.[i], st=choose(m,q,all);const co=(v)=>m===v||(!m&&v==='auto')?' selected':'';
     return `<li><p class="brief-question">${E(q.question)}</p><p class="meta q-topic">${E(q.topic)}</p>${st?`<p class="brief-story-summary"><strong>Your example: ${E(compact(st.label,80))}.</strong> ${E(storySummary(st))}</p>`:''}${all.length?`<label class="no-print brief-picker">Choose an example for question ${i+1}<select data-match="${i}"><option value="auto"${co('auto')}>${st&&(!m||m==='auto')?`Suggested: ${E(st.label)}`:'Suggest an example'}</option><option value="none"${co('none')}>No example for this question</option>${all.map(a=>`<option value="${E(a.id)}"${co(a.id)}>${E(a.label)} · ${E(a.topic)}</option>`).join('')}</select></label>`:''}<details class="no-print"><summary>Coaching tip</summary><p>${E(q.tip)}</p></details></li>`;
   }).join('')}</ol></section>${program}<section class="brief-block"><h3>Ask the interviewer</h3><ul><li>${E(c.emp?c.emp.ask:c.r.guide.ask)}</li><li>${E(END_TIP[c.b.stage])}</li></ul></section>${c.b.reflection?`<section class="brief-block"><h3>What I’ll say differently</h3><p>${E(c.b.reflection)}</p></section>`:''}<p class="brief-print-footer">Nursing Interview Prep · Independent interview coaching</p></article><section id="brief-export" class="brief-export no-print"><h3>Practice out loud or save your notes</h3><p>The mock interview uses these five questions. Your examples and notes are saved in this browser, not uploaded.</p><div class="actions"><a class="btn" id="brief-mock" href="/mock-interview/?brief=1">Practice these questions out loud</a><a class="btn btn-outline" href="/story-bank/?brief=1">${all.length?'Add or edit my examples':'Add an example'}</a><button type="button" class="btn btn-outline" id="brief-print">Print my notes</button><button type="button" class="btn btn-outline" id="brief-copy">Copy my notes</button></div><p id="brief-copy-status" role="status" class="meta"></p><textarea id="brief-copy-fallback" aria-label="Interview notes to copy manually" hidden readonly rows="8"></textarea></section>`;
   section.hidden=false;
   for(const p of section.querySelectorAll('select[data-match]'))p.onchange=()=>{const idx=Number(p.dataset.match);live={...live,matches:{...live.matches,[idx]:p.value}};const ok=save(BRIEF_KEY,live);render();section.querySelector(`select[data-match="${idx}"]`)?.focus();if(!ok)say('This browser could not save your choices.');};
   id('brief-print').onclick=()=>window.print();
   id('brief-copy').onclick=async()=>{const body=textBrief(context(live,config)), output=id('brief-copy-status');try{await navigator.clipboard.writeText(body);output.textContent='Interview notes copied.';}catch{const field=id('brief-copy-fallback');field.value=body;field.hidden=false;field.focus();field.select();output.textContent='Select and copy your notes below.';}};
   id('brief-mock').onclick=ev=>{if(!save(BRIEF_KEY,live)){ev.preventDefault();say('This browser won’t save your questions for the mock interview. You can still copy or print your notes.');}};
   if(focus)id('brief-heading').focus();
 }
 form.onsubmit=ev=>{ev.preventDefault();if(!config)return;const fresh={role:role.value,stage:stage.value,employer:id('brief-employer-area').hidden?'':employer.value,matches:{},reflection:''};const now=stored();live=now&&signature(fresh)===signature(now)?now:fresh;const ok=save(BRIEF_KEY,live);render(true);say(ok?'Your questions are ready.':'Your questions are ready, but this browser will not save them when you leave the page.');};
 getData().then(d=>{config=d;id('brief-build').disabled=false;if(previous&&(url.has('resume')||(!url.has('role')&&!url.has('stage')&&!url.has('employer')))){set(role,previous.role);set(stage,previous.stage);set(employer,previous.employer);displayOptions();live=previous;render(url.has('resume')&&!location.hash);if(location.hash==='#brief-export')id('brief-export').scrollIntoView();}}).catch(()=>say('Your questions couldn’t load. Refresh the page or browse interview questions.'));
}
window.NIPBrief={init,getData,stored,context,addReflection};
})();
