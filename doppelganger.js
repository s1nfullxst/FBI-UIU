(()=>{
'use strict';
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
const key='uiu-nightwatch-gate04-v1';
const fresh=()=>({copy:Math.random()<.5?2:4,issued:['SSL','LSS','LLS','SLL'][Math.floor(Math.random()*4)],seen:[],record:false,radio:false,uv:false,closed:false});
let state=fresh(),frame=0,interval;
try{
 const old=JSON.parse(localStorage.getItem(key));
 if([2,4].includes(old?.copy)&&['SSL','LSS','LLS','SLL'].includes(old.issued)&&Array.isArray(old.seen)){
  state={...state,...old,seen:old.seen.filter(n=>[1,2,3,4,5].includes(n))};
 }
}catch{}
const save=()=>{
 try{localStorage.setItem(key,JSON.stringify(state))}
 catch{$('#save-status').textContent='Temporary session only'}
};
const people=[
 ['Bolt','Driver','SLS'],['Kite','Field agent',state.issued],['Vale','Medic','LSL'],['Moss','Observer','LLL']
];
const gate=[0,1,2,1,3],time=['07','15','28','36','51'];
const unit=n=>'0'+n;
const reverse=s=>[...s].reverse().join('');
// Gate 04 writes samples newest first. The copy transmits the opposite rhythm.
function recorded(i){
 const pulse=people[gate[i]][2];
 return state.copy===i+1?pulse:reverse(pulse);
}
const spell=s=>[...s].map(c=>c==='L'?'long':'short').join(' · ');
function display(s){
 const art=document.createElement('span');art.className='rhythm';
 for(const c of s){
  const bit=document.createElement('i');bit.className=c;art.append(bit);
 }
 art.setAttribute('aria-hidden','true');
 const desc=document.createElement('span');desc.textContent=spell(s);
 return [art,desc];
}
const nav=all('.sources button'),audio=$('audio');
const tasks=[
 ['Gate camera','Find both returns listed as Kite.'],
 ['Personnel','Check the beacon assigned to Kite.'],
 ['Radio','Play the TOC call or read its transcript.'],
 ['Service tag','Recover the hidden service mark.']
];
function render(){
 const both=state.seen.includes(2)&&state.seen.includes(4);
 const flags=[both,state.record,state.radio,state.uv];
 const lines=[
  [2,4].filter(n=>state.seen.includes(n)).map(n=>unit(n)+' — '+spell(recorded(n-1))).join('\n'),
  'Kite was issued '+spell(state.issued)+'.',
  'The copy gets the wrist beacon rhythm wrong.',
  'Read each camera trace from right to left.'
 ];
 const count=flags.filter(Boolean).length;
 $('#count').textContent=count+' / 4';
 all('.meter i').forEach((el,i)=>el.classList.toggle('filled',i<count));
 flags.forEach((v,i)=>{
  nav[i].classList.toggle('done',v);
  const title=$('#notes-'+i+' b'),body=$('#notes-'+i+' span');
  title.textContent=tasks[i][0]+(v?' ✓':'');
  body.textContent=v?lines[i]:((i===0&&lines[0])?lines[0]+'\nFind the other Kite.':tasks[i][1]);
 });
 $('#report').disabled=count<4;
 $('#report').textContent=state.closed?'View debrief ↗':'File verdict ↗';
 $('#report').classList.toggle('cleared',state.closed);
 save();
}
function pause(){
 clearInterval(interval);interval=null;$('#play').textContent='▶ Play';
}
function selectTab(i){
 pause();if(i!==2)audio.pause();
 nav.forEach((n,j)=>{
  n.setAttribute('aria-pressed',String(i===j));$('#'+n.getAttribute('aria-controls')).hidden=i!==j;
 });
}
nav.forEach((n,i)=>{
 n.onclick=()=>selectTab(i);
 const li=document.createElement('li'),jump=document.createElement('button');
 jump.id='notes-'+i;jump.innerHTML='<b></b><span></span>';
 jump.onclick=()=>{selectTab(i);nav[i].focus({preventScroll:true});$('.desk').scrollIntoView({block:'nearest'})};
 li.append(jump);$('#notes').append(li);
});
function showFrame(i){
 frame=i;
 const n=i+1,name=people[gate[i]][0];
 if(!state.seen.includes(n))state.seen.push(n);
 $('#stamp').textContent='22:41:'+time[i];
 $('#identity').textContent=name;
 $('#return-number').textContent=unit(n);
 $('#target').style.setProperty('--pos',[46,60,37,53,43][i]+'%');
 $('#target svg').style.transform='scaleX('+(i%2?-1:1)+')';
 $('#trace').replaceChildren(...display(recorded(i)));
 all('#frames button').forEach((b,j)=>{
  b.setAttribute('aria-pressed',String(i===j));
  b.classList.toggle('seen',state.seen.includes(j+1));
 });
 $('.monitor').setAttribute('aria-label','22:41:'+time[i]+'. Return '+unit(n)+', '+name+'.');
 render();
}
gate.forEach((p,i)=>{
 const b=document.createElement('button');b.textContent=unit(i+1);b.setAttribute('aria-label','Return '+unit(i+1));
 b.onclick=()=>{pause();showFrame(i)};$('#frames').append(b);
});
$('#play').onclick=()=>{
 if(interval){pause();return}
 if(frame===4)showFrame(0);
 $('#play').textContent='Ⅱ Pause';
 interval=setInterval(()=>{showFrame(frame+1);if(frame===4)pause()},1900);
};
document.addEventListener('visibilitychange',()=>{if(document.hidden){pause();audio.pause()}});
people.forEach(([name,job,pulse],i)=>{
 const b=document.createElement('button');
 b.innerHTML='<b>'+name+'</b><span>'+job+'</span>';
 b.setAttribute('aria-pressed','false');
 b.onclick=()=>{
  all('#roster button').forEach(n=>n.setAttribute('aria-pressed',String(n===b)));
  const label=document.createElement('b');label.textContent=name+'  /  Issued pulse';
  $('#agent-file').replaceChildren(label,...display(pulse));
  if(i===1){state.record=true;render()}
 };$('#roster').append(b);
});
const wave=[34,28,4,87,38,96,16,4,28,62,30,100,60,58,17,4,4,4,4,83,44,81,68,28,68,54,35,58,7,4,4,4,4,64,50,55,74,72,67,74,71,76,59,60,19,4,4,4,4,44,89,51,52,62,75,67,67,17,4,4,59,88,65,62,50,75,71,78,10,4,4,4,4,64,48,50,77,61,55,73,76,54,86,77,64,64,6,4,4,4,4,70,46,4,4,4,4,4,39,13];
const duration=16.437; // Fallback for hosts that stream WAV without a length.
const bars=wave.map(h=>{const b=document.createElement('i');b.style.height=h+'%';$('#waveform').append(b);return b});
audio.ontimeupdate=()=>bars.forEach((b,i)=>b.classList.toggle('heard',i<bars.length*audio.currentTime/(Number.isFinite(audio.duration)?audio.duration:duration)));
audio.onerror=()=>{const note=document.createElement('p');note.textContent='Audio unavailable. Open the transcript to review the call.';audio.after(note)};
audio.onended=()=>{state.radio=true;render()};
$('#transcript').ontoggle=()=>{if($('#transcript').open){state.radio=true;render()}};
function scan(on){
 $('.metal').classList.toggle('exposed',on);
 $('#secret').hidden=!on;$('#uv').textContent=on?'Turn off UV':'Scan with UV';
 $('#uv').setAttribute('aria-pressed',String(on));
 if(on){state.uv=true;render()}
}
$('#uv').onclick=()=>scan($('#secret').hidden);
const dialog=$('#decision');
function prompt(id,title){
 pause();audio.pause();
 for(const part of ['verdict','solved','restart'])$('#'+part).hidden=part!==id;
 $('#prompt').textContent=title;
 if(!dialog.open)dialog.showModal();
}
function debrief(){
 const real=6-state.copy;
 $('#solved p').textContent='Return '+unit(state.copy)+' was the copy. Reading the trace for '+unit(real)+' backwards gives '+spell(state.issued)+', the exact rhythm issued to Kite. TOC has cleared the other four agents.';
 prompt('solved','Case closed');
}
$('#report').onclick=()=>state.closed?debrief():prompt('verdict','Identify the duplicate');
$('#reset').onclick=()=>prompt('restart','Restart investigation?');
all('.close').forEach(b=>b.onclick=()=>dialog.close());
$('#wipe').onclick=()=>{
 state=fresh();save();dialog.close();location.reload();
};
$('#verdict').onsubmit=e=>{
 e.preventDefault();
 const suspect=Number(new FormData(e.target).get('suspect'));
 if($('#reason').value!=='flip'||suspect!==state.copy){
  $('#feedback').textContent=$('#reason').value!=='flip'?'Check the service tag again. What does it say about the order of the pulses?':'That trace matches Kite after correction. You’re looking for the one that differs.';
  return;
 }
 state.closed=true;render();debrief();$('#solved button').focus();
};
// Twin fingerprint contours for the incident file.
for(let i=1;i<=13;i++){
 const w=4*i,h=5*i;
 const line=document.createElementNS('http://www.w3.org/2000/svg','path');
 line.setAttribute('d','M'+(-w*.73)+' '+h+' C'+(-w*.055)+' '+(h*.42)+' '+(-w*1.35)+' '+(-h*.2)+' '+(-w*.64)+' '+(-h*.78)+' S'+(w*.98)+' '+(-h*.9)+' '+(w*.93)+' '+(-h*.16)+' Q'+(w*.91)+' '+(h*.62)+' '+(w*.55)+' '+(h*1.03));
 if(i%3===0)line.setAttribute('stroke-dasharray','29 4 100 8');
 $('#ridges').append(line);
}
showFrame(0);
if(state.record)all('#roster button')[people.findIndex(([name])=>name==='Kite')].click();
if(state.uv)scan(true);
if(state.radio)$('#transcript').open=true;
})();
