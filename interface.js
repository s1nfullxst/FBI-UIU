/* Public UIU portal */
(() => {
 'use strict';
 const $=id=>document.getElementById(id);
 const icons={
  glass:'<circle cx="10.5" cy="10.5" r="6.8"/><path d="m16 16 5 5"/>',
  terminal:'<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m6 9 3 3-3 3m6 0h5"/>',
  team:'<circle cx="9" cy="8" r="3.3"/><path d="M2 20v-1a6 6 0 0 1 6-6h2a6 6 0 0 1 6 6v1m0-16a4 4 0 0 1 0 8m2-8a5 5 0 0 1 0 8m1 1a5 5 0 0 1 3 5v2"/>',
  folder:'<path d="M3 19V5a1 1 0 0 1 1-1h5l3 3h7a1 1 0 0 1 1 1v2M3 20h16l3-10H6l-3 9z"/>',
  layers:'<path d="M2 7 12 2l10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5"/>',
  done:'<path d="M14 2H5v20h14V7l-5-5v5h5M8 14l3 3 5-6"/>',
  join:'<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a6 6 0 0 1 6-6h2q4 0 6 4m3-8v6m-3-3h6"/>',
  calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4m8-4v4M7 14h2m3 0h2m-7 3h2"/>',
  radio:'<circle cx="12" cy="12" r="1.5"/><path d="M8 8a6 6 0 0 0 0 8m8-8a6 6 0 0 1 0 8M5 5a10 10 0 0 0 0 14m14-14a10 10 0 0 1 0 14"/>',
  right:'<path d="M3 12h17m-6-6 6 6-6 6"/>',left:'<path d="M21 12H4m6-6-6 6 6 6"/>',down:'<path d="M12 3v17m-6-6 6 6 6-6"/>',
  menu:'<path d="M3 6h18M3 12h18M3 18h18"/>',close:'<path d="m5 5 14 14M5 19 19 5"/>',
  discord:'<path fill="currentColor" stroke="none" fill-rule="evenodd" d="M4.6 4.7A18 18 0 0 1 9 3.3l.6 1.3a16 16 0 0 1 4.8 0l.6-1.3a18 18 0 0 1 4.5 1.4c2.8 4 3.6 8.2 3.2 12.1-1.7 1.4-3.5 2.3-5.6 3l-1.2-1.9a10 10 0 0 0 2.1-1l-.5-.4a14.4 14.4 0 0 1-11 0l-.5.4 2.1 1-1.2 1.9a17 17 0 0 1-5.6-3C1 12.9 1.8 8.7 4.6 4.7ZM7 12.3a1.9 2.2 0 1 0 3.8 0 1.9 2.2 0 1 0-3.8 0Zm6.2 0a1.9 2.2 0 1 0 3.8 0 1.9 2.2 0 1 0-3.8 0Z"/>'
 };
 const icon=key=>'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icons[key]+'</svg>';
 document.querySelectorAll('[data-icon]').forEach(i=>i.outerHTML=icon(i.dataset.icon));
 const navbar=document.querySelector('header nav'),actions=document.querySelector('.site-actions');
 const search=actions.querySelector('[aria-controls="site-search-dialog"]');
 const commands=actions.querySelector('[aria-controls="command-dialog"]');
 for(const [button,key,shortcut] of [[search,'glass',' /'],[commands,'terminal','']]){
  const label=button.textContent;
  button.setAttribute('aria-label',label);button.title=label+shortcut;button.innerHTML=icon(key);
 }
 const invite=actions.querySelector('a');
 invite.insertAdjacentHTML('afterbegin',icon('discord'));
 invite.target='_blank';invite.rel='noopener noreferrer';
 navbar.id='site-nav';
 const menu=document.createElement('button');
 menu.type='button';menu.className='menu-button';menu.setAttribute('aria-controls',navbar.id);
 function toggle(open=false){
  menu.setAttribute('aria-expanded',String(open));
  menu.setAttribute('aria-label',open?'Close navigation':'Open navigation');
  menu.innerHTML=icon(open?'close':'menu');
  navbar.classList.toggle('expanded',open);
 }
 toggle();actions.append(menu);
 menu.onclick=()=>{toggle(!navbar.classList.contains('expanded'));if(navbar.classList.contains('expanded'))navbar.querySelector('a').focus({preventScroll:true})};
 document.addEventListener('click',e=>{if(!e.composedPath().includes(menu)&&navbar.classList.contains('expanded'))toggle()});
 document.addEventListener('focusin',e=>{if(!e.target.closest('header')&&navbar.classList.contains('expanded'))toggle()});
 document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&navbar.classList.contains('expanded')){toggle();menu.focus()}
  if(document.querySelector('dialog[open]')||e.target.closest('input,textarea,select,[contenteditable]')||e.altKey)return;
  if((e.key==='/'&&!e.metaKey&&!e.ctrlKey)||((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k')){
   e.preventDefault();toggle();search.click();
  }
 });
 const departments=[
  ['tau','Secure anomalies','TAU','Join “Deadman Hand” to recover anomalies and secure high-value targets from hostile Groups of Interest.'],
  ['pilots','Fly support','Air support','Move agents between locations and coordinate the next landing with the team on the ground.'],
  ['adv','Work at sea','ADV','Take the investigation offshore with Vermont, the unit’s maritime counterpart to TOD.'],
  ['moot','Investigate the occult','MOOT','Look for signs of occult activity at the scene and connect your findings to an ongoing case.'],
  ['tod','Join ground operations','TOD','Work with the Tactical Operations Division on the ground. Ask the director about roles and training.'],
  ['finance','Follow the money','Finance','Trace suspicious payments through front companies to find out who is trading anomalous objects.'],
  ['internal-affairs','Review conduct','IA','Investigate concerns within the unit, document the evidence and report findings to leadership.']
 ];
 const picker=$('team-picks'), teamButtons=new Map();
 let activeTeam;
 function readStatus(){
  const badge=activeTeam?.querySelector('.recruit-badge');
  $('team-state').textContent=badge?.textContent||'Status unconfirmed';
  $('team-state').dataset.status=badge?.dataset.status||'unconfirmed';
 }
 function chooseTeam(card,code,summary){
  activeTeam=card;
  for(const [key,button] of teamButtons)button.setAttribute('aria-pressed',String(card===key));
  $('team-code').textContent=code;
  $('team-title').textContent=card.querySelector('h3').textContent;
  $('team-summary').textContent=summary;
  document.querySelector('.team-links a').href='?page=unit#recruit-'+card.id.slice('department-'.length);
  readStatus();
 }
 for(const [key,label,code,summary] of departments){
  const card=$('department-'+key);
  if(!card?.querySelector('.compact-detail-button'))continue;
  const button=document.createElement('button');button.type='button';button.textContent=label;
  button.onclick=()=>chooseTeam(card,code,summary);
  button.setAttribute('aria-pressed','false');
  picker.append(button);teamButtons.set(card,button);
  if(!activeTeam)chooseTeam(card,code,summary);
 }
 if(activeTeam){
  picker.closest('.finder').hidden=false;
  $('team-details').onclick=()=>activeTeam.querySelector('.compact-detail-button').click();
  document.addEventListener('uiu-community',readStatus);
 }
 $('find-command').onclick=()=>commands.click();
 $('dept-total').textContent=document.querySelectorAll('.department-list article').length;
 const hero=$('overview'),motion=matchMedia('(prefers-reduced-motion: reduce)');
 // The compass and terrain share motion preferences, visibility and Escape.
 const canvas=hero.querySelector('.contours'),ctx=canvas?.getContext('2d');
 if(ctx){
  let width=0,height=0,scale=1,visible=false,raf=0,previous=0,elapsed=0;
  let paused=true;
  const cursor={x:0,y:0,power:0,target:0};
  function track(event){
   if(paused)return;
   const box=canvas.getBoundingClientRect();
   cursor.x=event.clientX-box.left;
   cursor.y=event.clientY-box.top;
   cursor.target=1;
  }
  hero.addEventListener('pointermove',track,{passive:true});
  hero.addEventListener('pointerdown',track,{passive:true});
  for(const name of ['pointerleave','pointercancel','pointerup']){
   hero.addEventListener(name,event=>{if(name!=='pointerup'||event.pointerType!=='mouse')cursor.target=0});
  }
  const ground=canvas.parentElement;
  function size(){
   const w=canvas.clientWidth,h=canvas.clientHeight;
   if(!w||!h)return;
   const dpr=Math.min(devicePixelRatio||1,1.6,2200/w);
   if(width===w&&height===h&&scale===dpr)return;
   width=w;height=h;scale=dpr;
   canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
   ctx.setTransform(scale,0,0,scale,0,0);
   const light=ctx.createLinearGradient(0,0,width,0);
   light.addColorStop(0,'#52dec8');
   light.addColorStop(.24,'#65b4bb');
   light.addColorStop(.51,'#65dbd2');
   light.addColorStop(.78,'#53b7c9');
   light.addColorStop(1,'#73f4cd');
   ctx.strokeStyle=light;
   draw(elapsed);
   ground.classList.add('has-contours');
  }
  function draw(t){
   ctx.clearRect(0,0,width,height);
   const unit=Math.min(1.3,Math.max(.69,width/1320)),rise=.35;
   const spacing=13*unit,step=12*unit,amplitude=unit*68;
   const offset=width*rise/2+amplitude*2;
   // Neighbouring contours share a travelling crest, with a slight phase
   // shift from one elevation to the next so the lines gather and spread.
   cursor.power+=(cursor.target-cursor.power)*.16;
   const radius=175*unit;
   const count=Math.ceil((height+offset*2)/spacing);
   for(let row=0;row<=count;row++){
    const base=row*spacing-offset;
    const depth=(base-height/2)/amplitude;
    const slope=base+width*rise/2;
    const a=depth*.43-t*.64, b=depth*.31+t*.42, c=depth*.7-t*.85;
    ctx.beginPath();
    for(let i=0,x=0;x<=width+step;i++,x=i*step){
     const u=x/amplitude;
     let y=slope-x*rise+amplitude*(
      .91*Math.sin(u*.55+a)+.49*Math.sin(u*.94-b)+
      .24*Math.cos(u*1.52+c)+.125*Math.sin(u*2.08+a*.75));
     if(cursor.power>.01&&Math.abs(x-cursor.x)<radius){
      const dx=x-cursor.x,dy=y-cursor.y;
      const weight=Math.max(0,1-(dx*dx+dy*dy)/(radius*radius));
      y+=cursor.power*weight*weight*(dy*1.35+9*Math.sin(t*3+dx/35));
     }
     if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
    }
    const crest=.5+.5*Math.cos(row*.24-t*.92);
    ctx.globalAlpha=(row%6===0 ? .19 : .095)+.085*crest;
    ctx.lineWidth=row%6===0?1.12:.8;
    ctx.stroke();
   }
  }
  function frame(now){
   if(!previous)previous=now;
   const delta=now-previous;
   if(delta>=1000/40-1){
    elapsed+=Math.min(delta,64)/1000;
    previous=now;
    draw(elapsed);
   }
   raf=requestAnimationFrame(frame);
  }
  function syncFlow(){
   cancelAnimationFrame(raf);raf=0;previous=0;
   const onscreen=visible&&!document.hidden&&!hero.hidden;
   if(onscreen)size();
   const running=onscreen&&!paused&&width>0;
   if(running)ground.classList.add('compass-enabled');
   ground.classList.toggle('compass-paused',!running);
   if(running)raf=requestAnimationFrame(frame);
  }
  new ResizeObserver(size).observe(canvas);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;syncFlow()}).observe(hero);
  document.addEventListener('visibilitychange',syncFlow);
  document.addEventListener('uiu-route',syncFlow);
  document.addEventListener('fx-motion',event=>{
   paused=!event.detail;
   if(paused)cursor.power=cursor.target=0;
   syncFlow();
  });
  size();
 }
 $('down').onclick=()=>document.querySelector('.home-tools').scrollIntoView({behavior:motion.matches?'instant':'smooth'});
 function tick(){const d=new Date();$('clock').dateTime=d.toISOString();$('clock').textContent=d.toISOString().slice(11,19)+' UTC'}
 tick();setInterval(()=>{if(!document.hidden&&!hero.hidden)tick()},1000);
 const wave=document.querySelector('.wave');
 for(let i=0;i<80;i++){
  const bar=document.createElement('i');
  bar.style.height=(9+Math.pow(Math.sin(i*.18),2)*Math.abs(Math.cos(i*.28))*82)+'%';wave.append(bar);
 }
 let spot=0,repeat=0;
 const spotLink=$('spot-link'),compare=$('compare'),copy=$('spot-text');
 const stories=[
  {title:'The Second Tide',meta:'TR-017 / Interactive case',body:copy.textContent,action:'Start investigation',href:'./case-trial.html',ref:'E-01 / Radio transcript'},
  {title:'Wyoming',meta:'UIU File 01 / Closed',body:'A distress call leads the unit to Yellowstone National Park. Follow the investigation through the field reports for Operation Blind Eye.',action:'Read report',href:'?page=archives#published-case-1',ref:'Dispatch / Wyoming',excerpt:'“We were getting reports of stuff people couldn’t explain.”',date:'07 Sep 2026'},
  {title:'Missouri',meta:'UIU File 03 / Closed',body:'A call from Green State Campus falls silent. Compare the dispatch account with the CCTV footage described in the case file.',action:'Read report',href:'?page=archives#published-case-2',ref:'Dispatch / Missouri',excerpt:'“The dispatcher kept calling his name, but he did not respond.”',date:'05 Oct 2026'}
 ];
 const clues=['14:02:08 · Original call','14:03:12 · No incoming signal','14:04:16 · No incoming signal'];
 function showSignal(){
  $('signal-meta').textContent=clues[repeat];
  compare.innerHTML=['Compare repeat','Next repeat','Original call'][repeat]+icon('right');
  wave.dataset.repeat=repeat;
 }
 compare.onclick=()=>{repeat=(repeat+1)%3;showSignal()};
 function showStory(n){
  spot=(n+stories.length)%stories.length;
  const story=stories[spot];repeat=0;
  $('case-index').textContent='0'+(spot+1)+' / 03';$('spot-title').textContent=story.title;
  $('spot-meta').textContent=story.meta;copy.textContent=story.body;
  spotLink.innerHTML=story.action+icon('right');spotLink.href=story.href;
  spotLink.toggleAttribute('data-uiu-route',spot>0);
  $('exhibit-id').textContent=story.ref;
  $('transcript').textContent=story.excerpt||'“Harbour office. Keep Berth Three clear.”';
  compare.hidden=spot!==0;wave.hidden=spot!==0;
  if(spot)$('signal-meta').textContent='Report filed · '+story.date;else showSignal();
 }
 $('prev-case').onclick=()=>showStory(spot-1);$('next-case').onclick=()=>showStory(spot+1);
 function progress(){
  try{
   const state=JSON.parse(localStorage.getItem('uiu-second-tide-v2'));
   const complete=state?.complete===true,started=state?.read?.length>0;
   $('trial-link').querySelector('span').textContent=complete?'Review case':started?'Resume case':'Try a case';
   stories[0].action=complete?'Review case':started?'Continue investigation':'Start investigation';
   stories[0].meta='TR-017 / '+(complete?'Case solved':started?Math.min(8,state.read.length)+' of 8 files reviewed':'Interactive case');
   showStory(spot);
  }catch{}
 }
 window.addEventListener('pageshow',progress);window.addEventListener('storage',progress);
 const navSelect=document.createElement('select');navSelect.className='mobile-sections';navSelect.setAttribute('aria-label','Switch section');
 const sub=document.querySelector('.subpage-menu');
 sub.before(navSelect);
 function onRoute(){
  document.body.classList.toggle('has-sections',!sub.hidden);
  const sectionIcons={'member-guide':'join',departments:'layers',leadership:'team',about:'folder',recruitment:'join',community:'discord',glossary:'glass',resources:'terminal',support:'radio',operations:'layers','training-schedule':'team','operation-calendar':'calendar',gallery:'folder',games:'terminal','case-files':'folder','saved-reports':'done','case-managers':'team',briefings:'radio',experience:'glass',overview:'layers','uiu-week':'calendar',announcements:'radio'};
  for(const item of sub.children){
   if(!item.querySelector('svg'))item.insertAdjacentHTML('afterbegin',icon(sectionIcons[item.hash?.slice(1)]||'glass'));
  }
  tick();navSelect.hidden=sub.hidden;
  navSelect.replaceChildren();
  for(const a of sub.children){const opt=new Option(a.textContent,navSelect.length);opt.selected=a.hasAttribute('aria-current');navSelect.add(opt)}
  if(document.body.classList.contains('page-home')&&!sub.hidden){
    document.querySelector('.site-page-heading').hidden=false;
    document.querySelector('.site-page-heading h1').textContent='Unit feed';
    document.querySelector('.site-page-heading p').textContent='Read announcements and check the next seven days.';
  }
  requestAnimationFrame(()=>{if(typeof updateProgress==='function')updateProgress()});
 }
 navSelect.onchange=()=>{const el=sub.children[navSelect.selectedIndex];if(!el)return;el.click();if(el.tagName==='BUTTON')onRoute()};
 document.addEventListener('uiu-route',onRoute);onRoute();
 document.querySelectorAll('dialog').forEach(dialog=>dialog.addEventListener('click',e=>{
  if(e.target!==dialog)return;
  const r=dialog.getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();
 }));
})();
(() => {
 'use strict';
 const reel=document.querySelector('.reel');
 if(!reel)return;
 const stage=reel.querySelector('.reel-stage'), list=reel.querySelector('.reel-list');
 const byId=id=>document.getElementById(id);
 const motion=matchMedia('(prefers-reduced-motion: reduce)');
 const viewer=document.createElement('dialog');
 viewer.className='reel-zoom';
 viewer.setAttribute('aria-label','Full-size community photos');
 viewer.innerHTML='<div class="pager"><button type="button" aria-label="Previous enlarged photo">←</button><span></span><button type="button" aria-label="Next enlarged photo">→</button><button type="button" aria-label="Close photo">×</button></div><img alt="">';
 document.body.append(viewer);
 const full=viewer.querySelector('img'), controls=viewer.querySelectorAll('button'), play=byId('photo-play');
 let current=0,playing=!motion.matches,visible=false,timer,swipedUntil=0;
 function schedule(){
   clearTimeout(timer);
   if(visible && playing && !document.hidden && !document.querySelector('dialog[open]'))timer=setTimeout(()=>show(current+1),7000);
 }
 function playback(go){
   playing=go;
   play.title=go?'Pause slideshow':'Play slideshow';
   play.setAttribute('aria-label',play.title);
   play.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24" fill="currentColor"><path d="'+(go?'M6 4h4v16H6zm8 0h4v16h-4z':'M6 3v18l14-9z')+'"/></svg>';
   byId('frame-label').setAttribute('aria-live',go?'off':'polite');
   schedule();
 }
 function show(n){
   const count=stage.children.length;
   if(!count)return;
   current=(n+count)%count;
   const active=stage.children[current], num=String(current+1).padStart(2,'0')+' / '+String(count).padStart(2,'0');
   for(let i=0;i<count;i++){
     stage.children[i].classList.toggle('shown',i===current);
     stage.children[i].setAttribute('aria-hidden',String(i!==current));
     list.children[i].setAttribute('aria-pressed',String(i===current));
   }
   byId('photo-number').textContent=num;
   byId('frame-label').textContent=active.alt;
   stage.setAttribute('aria-label','Enlarge '+active.alt);
   if(viewer.open){full.src=active.src;full.alt=active.alt;viewer.querySelector('span').textContent=num+' · '+active.alt;}
   schedule();
 }
 function advance(step){show(current+step)}
 function open(){if(Date.now()<swipedUntil)return;viewer.showModal();show(current);controls[2].focus()}
 function bindSwipe(node){
   let start;
   node.addEventListener('touchstart',e=>{start=e.touches.length===1?e.touches[0]:null;clearTimeout(timer)},{passive:true});
   node.addEventListener('touchcancel',()=>{start=null;schedule()});
   node.addEventListener('touchend',e=>{
     if(start){
       const x=e.changedTouches[0].clientX-start.clientX,y=e.changedTouches[0].clientY-start.clientY;
       if(Math.abs(x)>38&&Math.abs(x)>Math.abs(y)*1.4){swipedUntil=Date.now()+420;advance(x<0?1:-1)}
     }
     start=null;schedule();
   },{passive:true});
 }
 bindSwipe(stage);bindSwipe(full);
 for(const region of [reel,viewer])region.addEventListener('keydown',e=>{
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();advance(e.key==='ArrowLeft'?-1:1)}
 });
 play.onclick=()=>playback(!playing);
 byId('back-photo').onclick=controls[0].onclick=()=>advance(-1);
 byId('next-photo').onclick=controls[1].onclick=()=>advance(1);
 controls[2].onclick=()=>viewer.close();
 viewer.onclick=e=>{if(e.target===viewer)viewer.close()};
 viewer.onclose=schedule;
 byId('zoom-photo').onclick=stage.onclick=open;
 motion.addEventListener('change',e=>{if(e.matches)playback(false)});
 document.addEventListener('visibilitychange',schedule);
 document.addEventListener('uiu-route',()=>{if(viewer.open)viewer.close();schedule()});
 new MutationObserver(schedule).observe(document.body,{subtree:true,attributes:true,attributeFilter:['open']});
 const observer=new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;schedule()},{threshold:0.1});
 observer.observe(stage);
 function mount(frames){
   frames.filter(Boolean).forEach(img=>{
     const thumb=document.createElement('button'),idx=stage.children.length;
     thumb.type='button';thumb.setAttribute('aria-label','Show '+img.alt);
     const tiny=img.cloneNode();tiny.alt='';
     const title=document.createElement('span');title.textContent=img.alt;
     thumb.append(tiny,title);
     thumb.onclick=()=>show(idx);list.append(thumb);stage.append(img);
   });
   if(!stage.children.length)return;
   reel.hidden=false;
   if(stage.children.length===1){reel.querySelector('.pager').hidden=true;list.hidden=true;}
   playback(playing);show(0);
 }
 function loadPhotos(photos){
   if(!Array.isArray(photos)||!photos.length)return;
   const shots=photos.slice(0,5).map(photo=>new Promise(resolve=>{
     const image=new Image();image.alt=photo.caption;image.draggable=false;
     image.onload=()=>resolve(image);image.onerror=()=>resolve(null);
     image.src=photo.url.href;
   }));
   Promise.all(shots).then(mount);
 }
 if(Array.isArray(window.uiuPhotos))loadPhotos(window.uiuPhotos);
 else document.addEventListener('uiu-photos',event=>loadPhotos(event.detail),{once:true});
})();
