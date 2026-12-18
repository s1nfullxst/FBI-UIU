(()=>{
'use strict';
const $=(selector,parent=document)=>parent.querySelector(selector);
const root=document.documentElement;
const make=(tag,cls,html='')=>{
 const n=document.createElement(tag); n.className=cls; n.innerHTML=html; return n;
};
const read=k=>{try{return localStorage.getItem(k==='motion'?'uiu-home-motion':'uiu-nightwatch-'+k)}catch{return null}};
const save=(k,v)=>{try{localStorage.setItem(k==='motion'?'uiu-home-motion':'uiu-nightwatch-'+k,v)}catch{}};
const paths={
 radar:'M12 2a10 10 0 1 0 10 10M12 6a6 6 0 1 0 6 6M12 12 21 3M5 5l2 2M17 17l2 2M5 19l2-2',
 eye:'M2 12Q12 -3 22 12Q12 27 2 12ZM16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM12 1v2m0 18v2',
 pin:'M4 6h16v14H4zM8 3h8v6H8zM8 13h8m-8 3h5',
 tune:'M3 6h7m4 0h7M3 18h3m4 0h11M3 12h12m4 0h2M10 4v4m5 2v4M6 16v4',
 cmd:'M4 5l7 7-7 7m9-1h7', cross:'M5 5l14 14M5 19 19 5',
 camera:'M3 6h13v12H3zM16 10l5-3v10l-5-3z',
 phone:'M7 2h10v20H7zM11 18h2', call:'M3 10v4m4-8v12m5-15v18m5-14v10m4-7v4',
 home:'M2 11 12 3l10 8m-17-1v11h14V10M10 21v-7h4v7'
};
const icon=k=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></svg>';
const entry='./?page=archives#published-case-';
const home=$('#overview'), bar=make('div','fx-rail');
bar.innerHTML=`<div class="fx-inner">
 <a href="./" class="fx-brand" aria-label="Nightwatch home">`+icon('radar')+`<span>Nightwatch</span></a>
 <button type="button" class="fx-start" hidden>Run effects</button>
 <a href="`+entry+`2" class="fx-dossier">`+icon('pin')+`<span>Open dossier</span></a>
 <button type="button" class="fx-nv" title="Night vision" aria-pressed="false">`+icon('eye')+`<span>Night vision</span></button>
 <button type="button" class="fx-setup" title="Effects" aria-haspopup="dialog">`+icon('tune')+`<span>Effects</span></button>
</div>`;
$('body>header').after(bar);
const start=$('.fx-start',bar),nv=$('.fx-nv',bar);
const media=matchMedia('(prefers-reduced-motion: reduce)');
let motion=false;
const guide=make('dialog','fx-console fx-guide',`<div class="fx-brow"><span>UIU &nbsp; / &nbsp; Nightwatch</span><button aria-label="Close effects" type="button">`+icon('cross')+`</button></div>
 <h2 id="fx-title">Field controls</h2>
 <p>Move across the terrain to bend its lines. Watch the sweep pick up new signals around the seal.</p>
 <div class="fx-row"><span>Animation <small>Waves, radar, lighting and scanlines</small></span><button class="fx-toggle" type="button"></button></div>
 <a class="fx-row" href="`+entry+`2"><span>Missouri dossier <small>Hold the scanner, then reveal the black bars and inspect the red strings.</small></span>↗</a>
 <a class="fx-row" href="./doppelganger.html"><span>Operation Doppelgänger <small>Track the unknown signal at Gate 04.</small></span>↗</a>
 <a class="fx-row" href="./?page=unit#departments"><span>Department insignias <small>Move over a hologram or tap it to spin.</small></span>↗</a>
 <a class="fx-row" href="./case-trial.html"><span>Training case <small>Review the evidence and link your own clues.</small></span>↗</a>
 <button type="button" class="fx-row fx-hidden"><span>Field terminal <small>Shift + T from any page</small></span>`+icon('cmd')+`</button>`);
guide.setAttribute('aria-labelledby','fx-title');
const term=make('dialog','fx-console fx-terminal',`<div class="fx-brow"><span id="fx-command-title">UIU &nbsp; / &nbsp; Field terminal</span><button type="button" aria-label="Close terminal">`+icon('cross')+`</button></div>
 <div class="fx-output" role="log" aria-live="polite"></div>
 <form><label for="fx-prompt">UIU ›</label><input autofocus id="fx-prompt" spellcheck="false" maxlength="64" autocomplete="off" placeholder="Enter a command"></form>
 <div class="fx-quick"></div>`);
term.setAttribute('aria-labelledby','fx-command-title');
document.body.append(guide,term,make('div','fx-crt'));
for(const d of [guide,term]){
 $('.fx-brow button',d).onclick=()=>d.close();
 d.addEventListener('click',e=>{if(e.target===d&&!(e.clientX>=d.getBoundingClientRect().left&&e.clientX<=d.getBoundingClientRect().right&&e.clientY>=d.getBoundingClientRect().top&&e.clientY<=d.getBoundingClientRect().bottom))d.close()});
}
$('.fx-setup').onclick=()=>guide.showModal();
const toggle=$('.fx-toggle');
function setMotion(value,remember=true){
 motion=value;
 root.classList.toggle('fx-on',motion);
 if(remember)save('motion',motion?'on':'off');
 toggle.textContent=motion?'Pause':'Enable';
 toggle.setAttribute('aria-label',toggle.textContent+' animations');
 start.hidden=motion;
 document.dispatchEvent(new CustomEvent('fx-motion',{detail:motion}));
}
function lights(value){
 root.classList.toggle('fx-night',value);
 nv.setAttribute('aria-pressed',String(value));save('nv',value?'on':'off');
}
lights(root.classList.contains('fx-night'));
toggle.onclick=()=>setMotion(!motion);
nv.onclick=()=>lights(!root.classList.contains('fx-night'));
start.onclick=()=>setMotion(true);
media.addEventListener('change',()=>setMotion(!media.matches));
setMotion(read('motion')?read('motion')==='on':!media.matches,false);
const out=$('.fx-output'),input=$('#fx-prompt');
function log(line,style=''){
 const n=make('div',style);n.textContent=line;
 out.append(n);while(out.children.length>48)out.firstChild.remove();
 out.scrollTop=out.scrollHeight;
}
log('NIGHTWATCH  /  LOCAL SIMULATION','fx-bright');
log('Type help for commands. Press Esc to disconnect.');
function openCase(index){
 const hash='#published-case-'+index;
 term.close();
 if(location.hash===hash&&document.getElementById(hash.slice(1))){
  const file=document.getElementById(hash.slice(1));
  $('#archive-reset')?.click();file.open=true;file.scrollIntoView({block:'start'});
 }else location.assign(entry+index);
}
function command(raw){
 const cmd=raw.trim().toLowerCase().replace(/\s+/g,' ');
 input.value='';input.focus();
 if(!cmd)return;
 log('› '+cmd,'fx-bright');
 switch(cmd){
  case 'help':log('scan · cases · open 01 · open 03 · trial\nsignal · night · motion · home · clear · exit');break;
  case 'scan':log('SIMULATED SIGNALS\n'+Array.from({length:3},(_,i)=>'ECHO 0'+(i+1)+'   '+String(Math.floor(Math.random()*360)).padStart(3,'0')+'°   '+(1+Math.random()*8).toFixed(2)+' km').join('\n'));break;
  case 'cases':log('01   WYOMING   /   BLIND EYE\n03   MISSOURI  /   INTERCEPT\nUse open 01 or open 03 to inspect.');break;
  case 'open 1':case 'open 01':openCase(1);break;
  case 'open 3':case 'open 03':openCase(2);break;
  case 'home':location.assign('./');break;
  case 'signal':case 'echo':location.assign('./doppelganger.html');break;
  case 'trial':location.assign('./case-trial.html');break;
  case 'night':nv.click();log('Night vision '+(root.classList.contains('fx-night')?'enabled':'disabled'));break;
  case 'motion':toggle.click();log('Animation '+(motion?'enabled':'paused'));break;
  case 'clear':out.replaceChildren();break;
  case 'exit':term.close();break;
  default:log('Unknown command. Type help.');
 }
}
for(const label of ['help','scan','cases','signal','night','exit']){
 const b=make('button','',label);b.type='button';b.onclick=()=>command(label);$('.fx-quick').append(b);
}
$('form',term).onsubmit=e=>{e.preventDefault();command(input.value)};
function terminal(){if(guide.open)guide.close();if(!term.open){term.showModal();input.focus()} }
$('.fx-hidden').onclick=terminal;
document.addEventListener('keydown',e=>{
 if(e.repeat||e.defaultPrevented||e.metaKey||e.ctrlKey||e.altKey||e.target.closest('input,textarea,select,[contenteditable]')||$('dialog[open]'))return;
 if(e.shiftKey&&e.key.toLowerCase()==='t'){e.preventDefault();terminal()}
 if(e.key==='Escape'&&!root.classList.contains('fx-alert')&&home&&!home.hidden&&!e.target.closest('header')&&home.getBoundingClientRect().bottom>0)setMotion(!motion);
});
const glow=make('div','fx-glow');
document.body.append(glow);
let raf=0,x=0,y=0;
document.addEventListener('pointermove',e=>{
 if(!motion||e.pointerType==='touch')return;
 x=e.clientX;y=e.clientY;
 if(!raf)raf=requestAnimationFrame(()=>{
  glow.style.transform='translate3d('+x+'px,'+y+'px,0)';glow.style.opacity=1;raf=0;
 });
},{passive:true});
document.addEventListener('pointerleave',()=>glow.style.opacity=0);
if(home){
 // A single, non-blocking simulation. Keep ordinary forms and case work quiet.
 const toast=make('aside','fx-warning','<div><span class="mono">Simulation &nbsp; / &nbsp; Gate 04</span><strong>Containment breach</strong><a href="./doppelganger.html">Investigate signal ↗</a></div><button type="button" aria-label="Dismiss breach">'+icon('cross')+'</button>');
 toast.setAttribute('aria-label','Nightwatch simulation');
 toast.setAttribute('aria-live','polite');
 toast.hidden=true;
 const veil=make('div','fx-veil');veil.setAttribute('aria-hidden','true');
 document.body.append(veil,toast);
 const demo=make('button','fx-row','<span>Simulate breach <small>Preview the Gate 04 alert without sound.</small></span>↗');
 demo.type='button';$('.fx-toggle').parentElement.after(demo);
 let dismiss,alarm,lastFocus;
 function clearAlert(){
  clearTimeout(dismiss);
  if(toast.contains(document.activeElement))lastFocus?.focus?.({preventScroll:true});
  toast.hidden=true;root.classList.remove('fx-alert');
 }
 function breach(){
  clearAlert();lastFocus=document.activeElement;
  toast.hidden=false;root.classList.add('fx-alert');
  dismiss=setTimeout(()=>{if(!toast.matches(':focus-within,:hover'))clearAlert()},11000);
 }
 function later(delay){
  clearTimeout(alarm);
  if(!motion||document.hidden||home.hidden)return;
  alarm=setTimeout(()=>{
   if(!document.hidden&&!home.hidden&&!$('dialog[open]')&&!document.activeElement?.closest('input,textarea,select,[contenteditable]')&&toast.hidden)breach();
   later(105000+Math.random()*80000);
  },delay);
 }
 demo.onclick=()=>{guide.close();breach();later(150000)};
 $('button',toast).onclick=clearAlert;
 for(const ev of ['pointerleave','focusout'])toast.addEventListener(ev,()=>{
  clearTimeout(dismiss);dismiss=setTimeout(()=>{if(!toast.matches(':focus-within,:hover'))clearAlert()},4200);
 });
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!toast.hidden)clearAlert()});
 for(const type of ['fx-motion','visibilitychange','uiu-route'])document.addEventListener(type,()=>{
  clearAlert();later(42000+Math.random()*36000);
 });
 later(42000+Math.random()*36000);
 const scope=$('.fx-scope');
 for(const [angle,distance] of [[35,39],[102,32],[174,43],[232,28],[304,37]]){
  const radians=angle*Math.PI/180;
  const ping=make('i','fx-ping');
  ping.style.left=50+distance*Math.sin(radians)+'%';ping.style.top=50-distance*Math.cos(radians)+'%';
  ping.style.setProperty('--delay',(angle/360-1)*8+'s');scope.append(ping);
 }
 const field=make('div','fx-field');
 $('.seal-ground').append(field);
 for(let i=0;i<3;i++){
  const n=make('span','fx-echo');
  const place=()=>{
   const right=i===0||(i===1&&Math.random()>.5);
   n.style.left=(right?83+Math.random()*12:4+Math.random()*42)+'%';
   n.style.top=((i===1?79:3)+Math.random()*5)+'%';
   n.textContent='E-'+String(10+Math.floor(Math.random()*90));
  };
  n.style.setProperty('--lag',(-3.9*i)+'s');place();
  n.addEventListener('animationiteration',place);field.append(n);
 }
}

// Draw links from rendered pin locations so they also line up after wrapping or zooming.
function strings(board){
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 svg.setAttribute('aria-hidden','true');svg.classList.add('fx-strands');
 board.append(svg);
 let links=[];
 function draw(){
  const bounds=board.getBoundingClientRect();
  if(!bounds.width||!bounds.height)return;
  svg.setAttribute('viewBox','0 0 '+bounds.width+' '+bounds.height);
  const position=id=>{
   const box=$('[data-node="'+id+'"] .fx-pin',board).getBoundingClientRect();
   return [box.left+box.width/2-bounds.left,box.top+box.height/2-bounds.top];
  };
  const keep=new Set();
  for(const [a,b,preview] of links){
   const key=a+'-'+b+(preview?'p':'');
   keep.add(key);
   let path=$('[data-link="'+key+'"]',svg);
   if(!path){
    path=document.createElementNS(svg.namespaceURI,'path');
    path.dataset.link=key;path.setAttribute('pathLength','1');
    if(preview)path.classList.add('fx-provisional');
    svg.append(path);
   }
   const [x,y]=position(a),[u,v]=position(b);
   let curve='M'+x+' '+y;
   if(board.classList.contains('fx-trial-map')){
    // Use the nearest column gap as a vertical channel; keep clue text clear.
    if(Math.abs(y-v)<3)curve+=' Q'+((x+u)/2)+' '+(y-10)+' '+u+' '+v;
    else{
     const cards=Array.from(board.querySelectorAll('.fx-node'),el=>el.getBoundingClientRect());
     const columns=cards.filter(b=>Math.abs(b.top-cards[0].top)<4);
     const gaps=columns.slice(1).map((b,i)=>(b.left+columns[i].right)/2-bounds.left);
     const mid=(x+u)/2;
     const lane=gaps.sort((p,q)=>Math.abs(p-mid)-Math.abs(q-mid))[0]??(bounds.width-6);
     const offset=(Number(a.slice(1))%3-1)*3;
     const track=lane+offset,dir=Math.sign(v-y);
     const bend=Math.min(8,Math.abs(x-track)/3,Math.abs(u-track)/3);
     curve+=' L'+(track+Math.sign(x-track)*bend)+' '+(y+offset)+
      ' Q'+track+' '+(y+offset)+' '+track+' '+(y+offset+dir*bend)+
      ' L'+track+' '+(v+offset-dir*bend)+' Q'+track+' '+(v+offset)+' '+(track+Math.sign(u-track)*bend)+' '+(v+offset)+
      ' L'+u+' '+v;
    }
   }else curve+=' Q'+((x+u)/2+1)+' '+((y+v)/2+14)+' '+u+' '+v;
   path.setAttribute('d',curve);
  }
  for(const p of Array.from(svg.children))if(!keep.has(p.dataset.link))p.remove();
 }
 new ResizeObserver(draw).observe(board);
 return pairs=>{links=pairs;draw()};
}
function play(el,kind){
 if(!motion||!el)return;
 el.classList.remove(kind);
 void el.offsetWidth;
 el.classList.add(kind);
}
const records=[
 {site:'Yellowstone National Park',op:'Blind Eye',nodes:[
  ['First call','call','The dispatch record places the first caller on the park trail.'],
  ['Cell phone','phone','Alpha Team recovered a phone on the trail that they linked to the caller.'],
  ['Building 3','home','Bravo Team traced the later sighting to a building in an abandoned village.']
 ]},
 {site:'Green State Campus',op:'Intercept',nodes:[
  ['Dave Harbor','harbor.jpg','Analysts identified Dave Harbor in the footage. The team could not locate him when it reached the campus.'],
  ['Campus CCTV','camera','The emergency call went silent. Investigators used campus footage to identify two people from earlier files.'],
  ['Emma Jones','jones.jpg','Emma Jones was the second person identified on camera. Her whereabouts remained unknown after the team withdrew.']
 ]}
];
function linkBoard(record,body){
 const box=make('div','fx-board',`<div class="fx-board-top"><span class="fx-small">Evidence board</span><strong>Classified</strong></div>
 <div class="fx-keywords"></div>
 <p class="fx-hint">Hover or tap the black bars to reveal intel. Select a pin to investigate.</p>
 <div class="fx-map"></div><div class="fx-caption" aria-live="polite"></div>`);
 const map=$('.fx-map',box),caption=$('.fx-caption',box);
 for(const [title,word] of [['Location',record.site],['Operation',record.op]]){
  const pair=make('span','',title+' ');
  const redact=make('button','fx-redact','<span>'+word+'</span>');
  redact.type='button';redact.setAttribute('aria-label','Reveal '+title.toLowerCase());
  redact.setAttribute('aria-expanded','false');
  redact.onclick=()=>{
   const reveal=redact.classList.toggle('fx-revealed');
   redact.setAttribute('aria-expanded',String(reveal));
   redact.setAttribute('aria-label',reveal?'Conceal '+word:'Reveal '+title.toLowerCase());
  };
  pair.append(redact);$('.fx-keywords',box).append(pair);
 }
 const connect=strings(map);
 const pins=record.nodes.map(([name,art],i)=>{
  const photo=art.endsWith('.jpg')?'<img alt="" src="./assets/uiu/'+art+'">':icon(art);
  const button=make('button','fx-node','<i class="fx-pin"></i><span>'+photo+'</span><b>'+name+'</b>');
  button.type='button';button.dataset.node=i;
  button.onclick=()=>select(i);
  map.append(button);return button;
 });
 function select(i){
  pins.forEach((pin,j)=>pin.setAttribute('aria-pressed',String(i===j)));
  caption.textContent=record.nodes[i][2];
  connect(i===1?[[1,0],[1,2]]:[[i,1],[1,2-i,true]]);
 }
 body.prepend(box);select(1);
 return ()=>{select(1);play(box,'fx-enter')};
}
const print=`<svg viewBox="0 0 64 64" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round">
 <path d="M17 10C29 1 43 7 48 11M8 24C15 5 45 4 55 25M8 38C10 10 50 7 53 34Q54 41 59 44M6 48Q13 42 13 34C16 14 46 15 47 35Q48 45 55 50M11 53Q18 47 19 35C20 20 41 21 41 36Q43 48 50 55M18 56Q24 47 25 36C26 28 36 28 36 37Q37 50 43 58M26 58Q31 49 31 37M34 59 32 54"/>
</svg>`;
function seal(file,record){
 const body=$('.public-case-body',file);
 const panel=make('div','fx-lock',`<button class="fx-reader" type="button" aria-label="Hold to scan and open the file">`+print+`</button><div>
  <span class="fx-small">Simulated clearance &nbsp; / &nbsp; UIU</span>
  <h3>Hold to open the file</h3>
  <p class="fx-feedback" role="status">Hold the fingerprint for one second. No biometric data is used.</p>
  <button type="button" class="fx-skip">Open without holding</button>
 </div>`);
 body.hidden=true;body.before(panel);
 const button=$('.fx-reader',panel),status=$('.fx-feedback',panel);
 const enter=linkBoard(record,body);
 let anim=0,unlocked=false;
 function reset(){
  if(!anim)return;
  cancelAnimationFrame(anim);anim=0;
  button.classList.remove('fx-scanning');
  button.style.removeProperty('--progress');
  status.textContent='Scan interrupted. Hold for one full second to open.';
 }
 function unlock(){
  if(unlocked)return;
  reset();unlocked=true;panel.hidden=true;body.hidden=false;
  enter();
  const focus=$('.fx-board',body);
  focus.tabIndex=-1;focus.focus({preventScroll:true});
  if(file.getBoundingClientRect().top<40||file.getBoundingClientRect().top>innerHeight*.35)file.scrollIntoView({block:'start'});
 }
 function hold(){
  if(anim||unlocked)return;
  const start=performance.now();
  button.classList.add('fx-scanning');status.textContent='Checking simulated clearance…';
  function scan(now){
   const elapsed=Math.max(0,now-start);
   button.style.setProperty('--progress',Math.min(360,.36*elapsed)+'deg');
   if(elapsed>=1000){unlock();return}
   anim=requestAnimationFrame(scan);
  }
  anim=requestAnimationFrame(scan);
 }
 button.addEventListener('pointerdown',e=>{
  if(e.button!==0||!e.isPrimary)return;
  button.setPointerCapture(e.pointerId);hold();
 });
 button.oncontextmenu=e=>e.preventDefault();
 button.onkeydown=e=>{
  if(e.code==='Space'||e.key==='Enter'){e.preventDefault();if(!e.repeat)hold()}
 };
 button.onkeyup=e=>{if(e.code==='Space'||e.key==='Enter')reset()};
 for(const event of ['pointerup','pointercancel','lostpointercapture','blur'])button.addEventListener(event,reset);
 window.addEventListener('blur',reset);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)reset()});
 $('.fx-skip',panel).onclick=unlock;
 file.addEventListener('toggle',()=>{
  if(!file.open){reset();return}
  if(unlocked)enter();else play(panel,'fx-interference');
 });
 if(file.open)play(panel,'fx-interference');
}
document.querySelectorAll('#case-files .public-case').forEach((file,i)=>{if(records[i])seal(file,records[i])});
const trial=$('#board');
if(trial){
 const map=make('div','fx-map fx-trial-map');
 $('.board-header',trial).after(map);
 const connect=strings(map);
 document.addEventListener('fx-links',({detail})=>{
  const {files,read,pins,solved}=detail;
  for(const {id,title,ref} of files){
   let button=$('[data-node="'+id+'"]',map);
   if(!button){
    button=make('button','fx-node','<i class="fx-pin"></i><b>'+ref+'</b><span>'+title+'</span>');
    button.type='button';button.dataset.node=id;
    button.onclick=()=>{
     document.dispatchEvent(new CustomEvent('fx-open',{detail:id}));
     $('#inspector-body').scrollIntoView({block:'center'});
    };
    map.append(button);
   }
   const pinned=pins.includes(id);
   button.setAttribute('aria-label','Examine '+ref+' '+title+(pinned?', pinned':read.includes(id)?', reviewed':''));
   button.classList.toggle('fx-reviewed',read.includes(id));
   button.classList.toggle('fx-pinned',pinned);
  }
  const pairs=[...solved];
  if(pins.length===2&&!solved.some(p=>pins.every(id=>p.includes(id))))pairs.push([...pins,true]);
  connect(pairs);
 });
 document.addEventListener('fx-inspect',()=>play($('#inspector-body'),'fx-interference'));
 document.dispatchEvent(new Event('fx-ready'));
}
})();
