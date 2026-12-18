/* Nightwatch section views. The original guide, feed, forms and reports keep
   their existing controls and remain the source of the visible content. */
(()=>{
'use strict';
const one=(s,p=document)=>p.querySelector(s),many=(s,p=document)=>Array.from(p.querySelectorAll(s));
const get=id=>document.getElementById(id);
function make(tag,cls='',text){
 const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;
}
function action(text,fn,cls='fg-action'){
 const b=make('button',cls,text);b.type='button';b.onclick=fn;return b;
}
const glyphs={
 flight:'M22 15v-3L14 7l-1-4-1-1-1 1-1 4-8 5v3l8-2v5l-3 2v2l5-1 5 1v-2l-3-2v-5z',
 clock:'M12 6v6l4 2 M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
 layers:'M2 7 12 2l10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
 shield:'M12 2 3 6l1 8q1 5 8 8 7-3 8-8l1-8zM8 12l3 3 5-6',
 folder:'M2 6a2 2 0 0 1 2-2h6l2 3h8a2 2 0 0 1 2 2v10H2zM3 11h18',
 radio:'M12 12h.01M7 6a8 8 0 0 0 0 12M17 6a8 8 0 0 1 0 12M4 3a12 12 0 0 0 0 18M20 3a12 12 0 0 1 0 18M9 21l3-9 3 9M10 18h4',
 lens:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6M7 10a3 3 0 0 1 3-3',
 team:'M11 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M1 21v-2a6 5 0 0 1 12 0v2M15 5a4 4 0 0 1 0 7M17 15q5 1 5 6',
 calendar:'M3 5h18v16H3zM7 2v6m10-6v6M3 11h18M8 16h3',
 report:'M5 2h10l4 4v16H5zM14 2v6h5M9 12h6m-6 4h4',
 copy:'M9 9h11v12H9zM15 6V3H4v12h2',
 pin:'M17 9a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 14v8',
 sound:'M3 9v6M7 5v14M12 2v20M17 6v12M21 9v6',
 flag:'M5 22V3h9l5 4-5 5H5',
 arrow:'M4 12h16m-6-6 6 6-6 6',
 bookmark:'M6 3h12v18l-6-4-6 4z',
 next:'M9 5l7 7-7 7',lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3'
};
function icon(name){
 const n=make('span','fg-glyph');n.setAttribute('aria-hidden','true');
 n.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+glyphs[name]+'"/></svg>';
 return n;
}
function link(text,href,cls='fg-go'){
 const a=make('a',cls,text);a.href=href;
 if(href.startsWith('?')||href.startsWith('#'))a.dataset.uiuRoute='true';
 if(href.startsWith('https://')){a.target='_blank';a.rel='noopener noreferrer'}
 if(cls==='fg-go')a.append(icon('arrow'));return a;
}
function photo(id){
 const pic=make('img','fg-pic');pic.alt='';pic.src='./assets/uiu/'+id+'.webp';pic.loading='lazy';return pic;
}
function title(name,glyph){
 const h=make('h2','fg-title',name);h.prepend(icon(glyph));return h;
}
function bottom(parent,links){
 const nav=make('div','fg-actions');for(const pair of links)nav.append(link(...pair));parent.append(nav);
}
function cases(where){
 const set=make('div','fg-cases');
 for(const [name,href,info,label,image] of [
  ['The Second Tide','./case-trial.html','Follow a distress call through eight pieces of evidence at Bellwether Harbour.','TR-017  /  Maritime','river-flight'],
  ['Operation Doppelgänger','./doppelganger.html','Five agents came back from a four-person assignment. Find the copy at Gate 04.','GATE 04  /  Identity','hidden-hell']
 ]){
  const c=link('',href,'fg-case'),heading=make('h3','',name),cta=make('span','fg-go','Start case');
  cta.append(icon('arrow'));c.append(photo(image),make('span','mono',label),heading,make('p','',info),cta);set.append(c);
 }
 where.append(title('Practice cases','lens'),set);
}
function wave(){
 const signal=make('span','fg-wave');signal.setAttribute('aria-hidden','true');
 for(let i=0;i<56;i++){
  const bar=make('i');bar.style.height=(9+76*Math.pow(Math.sin(i*.22-.5),2)*(.6+.4*Math.cos(i*.9)))+'%';signal.append(bar);
 }
 return signal;
}
function documentView(){
 const main=one('main'),root=make('div','fg-policy'),nav=make('nav','fg-index'),article=make('article','fg-policy-body');
 const head=make('div','fg-document-title');nav.setAttribute('aria-label','On this page');
 const sections=many('main h2');
 if(!sections.length)return;
 const first=sections[0];
 for(const item of many('main > .eyebrow,main > h1,main > .date'))head.append(item);
 nav.append(make('strong','mono','On this page'));
 for(const [i,h] of sections.entries()){
  h.id=h.id||'section-'+(i+1);
  const a=make('a','',h.textContent);a.href='#'+h.id;nav.append(a);
 }
 const picker=make('select','fg-jump');picker.setAttribute('aria-label','Jump to section');
 picker.add(new Option('Jump to section…',''));for(const h of sections)picker.add(new Option(h.textContent,h.id));
 picker.onchange=()=>{if(picker.value)location.hash=picker.value};
 const sync=()=>{
  const el=sections.filter(h=>h.getBoundingClientRect().top<=155).at(-1)||first;
  for(const a of many('a',nav))if(a.hash==='#'+el.id)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');
 };
 article.append(...main.childNodes);root.append(nav,article);
 main.append(head,picker,root);const top=make('a','fg-go','Back to top ↑');top.href='#top';head.id='top';article.append(top);
 const current=one('header nav a[href="'+location.pathname.split('/').pop()+'"]');current?.setAttribute('aria-current','page');
 document.addEventListener('scroll',sync,{passive:true});sync();
 const target=get(location.hash.slice(1));if(target&&article.contains(target))target.scrollIntoView();
}
if(document.body.matches('.policy')){documentView();return}
if(get('board')){
 const box=one('.hero .brief'),banner=make('div','fg-radio-log');
 banner.append(icon('radio'),wave(),make('span','mono','TR–017'));box.prepend(banner);
 const nav=make('nav','fg-stage');nav.setAttribute('aria-label','Case stages');
 for(const [key,name] of [['evidence','Evidence'],['board','Links'],['timeline','Timeline'],['conclusion','Verdict']]){
  const a=make('a','',name);a.href='#'+key;nav.append(a);
 }
 one('.hero').after(nav);
 one('#complete')?.append(link('Try Operation Doppelgänger','./doppelganger.html'));
 return;
}
if(!get('overview'))return;
const unit='?page=unit#',ops='?page=operations#',arc='?page=archives#',discord=one('header .site-actions a').href;
const copy={
 'member-guide':['Member guide','From your first Discord check-in to your first operation.'],
 about:['About the UIU','Investigate the unexplained with a fictional Roblox unit in ERLC and BRM5.'],
 community:['Community standards','How we share the scene, communicate and look out for one another.'],
 glossary:['Unit glossary','Look up a callsign, department, or term you heard in a briefing.'],
 resources:['Unit resources','Find your chain of command, prepare a report or open a private outfit gallery.'],
 support:['Help & support','Find the right contact or prepare a website report for staff.'],
 operations:['Operations board','Check the live schedule and explore proposed missions in ERLC and BRM5.'],
 'training-schedule':['Training','Check upcoming sessions and learn how to sign up in Discord.'],
 'operation-calendar':['Operation calendar','Select a date to see its sessions. Times are shown in your time zone.'],
 gallery:['Field photos','Browse screenshots from UIU operations and training.'],
 games:['Where we play','Explore the two Roblox games where UIU runs its investigations.'],
 'case-files':['Case archives','Open a published dossier to examine the evidence and read the full report.'],
 'saved-reports':['Saved reports','Your bookmarked case files stay in this browser.'],
 'case-managers':['Case managers','These Discord members can open, assign, update and close UIU cases.'],
 briefings:['Roleplay briefings','Choose a fictional scenario to explore with your team. These ideas have no scheduled dates.'],
 experience:['How a case unfolds','Follow one fictional investigation from the first report to the debrief.'],
 'uiu-week':['This week in UIU','The next seven days of operations and training, plus recent announcements.'],
 announcements:['Announcements','Read updates from community staff and check Discord for full briefings.']
};
const heading=one('.site-page-heading');
for(const id of Object.keys(copy)){
 const section=get(id);section.classList.add('fg-section');
 const head=one(':scope > .section-head',section);
 if(head)head.hidden=true;
 else{
  const h=one(':scope > h2',section);h.hidden=true;
  const eyebrow=one(':scope > .mono',section);if(eyebrow)eyebrow.hidden=true;
  if(h.nextElementSibling?.matches('p:not([role])'))h.nextElementSibling.hidden=true;
 }
}
function updateHeading(){
 const section=one('main > section.fg-section:not([hidden])');
 if(!section)return;
 const [name,desc]=copy[section.id];
 const group={unit:'Our unit',home:'Unit feed',archives:'Archives',operations:'Operations'}[section.dataset.uiuPage];
 one('h1',heading).textContent=name;one('p',heading).textContent=desc;one('.mono',heading).textContent='FBI / UIU   /   '+group;
 heading.dataset.view=section.id;document.title=name+' — FBI / UIU';
}
document.addEventListener('uiu-route',updateHeading);updateHeading();

// A shared step viewer keeps every real link, saved checkbox and original text node.
function journey(section,list,items,labels,images){
 const shell=make('div','fg-journey'),controls=make('div','fg-step-list'),stage=make('div','fg-step-body');
 controls.setAttribute('role','group');controls.setAttribute('aria-label',section.id==='experience'?'Case stages':'Getting started');
 const cover=make('div','fg-cover'),stamp=make('span','mono'),btns=[];
 const next=action('Next',()=>select((current+1)%items.length),'fg-go');
 const foot=make('div','fg-step-foot');let current=0;
 function select(i){
  current=i;
  btns.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
  items.forEach((item,j)=>item.hidden=i!==j);
  stamp.textContent='0'+(i+1)+'   /   '+labels[i];
  cover.replaceChildren(photo(images[i]),stamp);
  next.textContent=i===items.length-1?'Back to start':'Next step';next.append(icon('arrow'));
  foot.replaceChildren(make('span','mono','0'+(i+1)+'  /  0'+items.length),next);
 }
 for(const [i,item] of items.entries()){
  const b=action('',()=>select(i),'fg-step');
  b.append(make('span','mono','0'+(i+1)),make('strong','',labels[i]),icon('next'));
  b.setAttribute('aria-controls',section.id+'-step-'+i);item.id=section.id+'-step-'+i;
  btns.push(b);controls.append(b);
  const a=one('a',item);if(a){
   a.textContent=['Join Discord','Explore teams','See upcoming sessions','Open Ops Board'][i];a.className='fg-go';a.append(icon('arrow'));
  }
 }
 list.before(shell);list.classList.add('fg-story');stage.append(cover,list,foot);shell.append(controls,stage);select(0);
}
const guide=get('member-guide'),steps=one('.member-steps',guide),checklist=one('.join-checklist',guide);
const print=one('#investigation-trial');
print.replaceChildren();print.className='fg-practice';guide.append(print);
guide.prepend(title('Getting started','flag'));
journey(guide,steps,[...steps.children],['Meet the community','Find your team','Attend training','Join an operation'],['briefing-room','autumn-patrol','mountain-airfield','river-flight']);
one('.fg-journey',guide).after(checklist);
const status=one('progress',checklist),ring=make('span','fg-ring');
ring.setAttribute('aria-hidden','true');checklist.prepend(ring);
function ringUpdate(){ring.style.setProperty('--arc',status.value/status.max*360+'deg');ring.textContent=status.value+'/'+status.max}
checklist.addEventListener('change',ringUpdate);one('button',checklist).addEventListener('click',ringUpdate);ringUpdate();
cases(print);
const flow=one('#experience .case-flow');
const beats=[
 'A dispatcher hears a boat call for help from a harbour that closed years ago.',
 'The team compares the recording with tide tables. The same voice called at the last low tide.',
 'A harbour crew checks the empty dock while an analyst listens for the next transmission.',
 'The call stops. An agent logs a final detail for the next shift. The tide is still falling.'
];
for(const [i,step] of [...flow.children].entries()){
 const note=make('blockquote','fg-sample',beats[i]);step.append(note);
}
journey(get('experience'),flow,[...flow.children],['Report','Investigation','Response','Debrief'],['river-flight','hidden-hell','autumn-patrol','briefing-room']);
cases(get('experience'));

// Keep the roster and their visibility rules shared with the department directory.
for(const row of many('.coc-person')){
 const label=one('strong',row).textContent;
 const profile=many('.nw-profile').find(p=>one('.nw-profile-name',p)?.textContent===label);
 const image=profile&&one('.nw-headshot img,.nw-headshot .nw-patch',profile);
 const avatar=make('span','fg-avatar');avatar.setAttribute('aria-hidden','true');
 if(image)avatar.append(image.cloneNode(true));else avatar.textContent=label.slice(0,2).toUpperCase();
 row.prepend(avatar);
}
many('.resource-switch a').forEach((a,i)=>a.prepend(icon(['team','report','shield','lock','lock'][i])));
for(const [id,key,img] of [['tod','tod','autumn-patrol'],['moot','moot','hidden-hell']]){
 const card=get(id+'-outfits'),tag=make('div','fg-clearance'),label=make('span','mono','Members only');
 tag.append(photo(img),label);
 const badge=one('.nw-tab[href$="department-'+key+'"] .nw-patch');
 if(badge)tag.append(badge.cloneNode(true));
 card.prepend(tag);
}
const help=one('#support .support-form'),text=get('issue-description'),count=make('span','fg-count');
text.after(count);function length(){count.textContent=text.value.length+' / '+text.maxLength}
text.addEventListener('input',length);length();
one('h3',help).prepend(icon('report'));one('h3',help.nextElementSibling).prepend(icon('radio'));
const helpLinks=make('div','fg-actions');
helpLinks.append(link('Read FAQ',unit+'questions'),link('Chain of command',unit+'chain-of-command'));help.nextElementSibling.append(helpLinks);
for(const [section,icons] of [['about',['lens','team','report']],['community',['shield','radio','team']]]){
 const block=get(section),cards=many('.operation',block);
 const hero=make('div','fg-feature'),note=make('div','');
 hero.append(photo(section==='about'?'mountain-airfield':'autumn-patrol'),note);block.prepend(hero);
 note.append(make('span','mono',section==='about'?'Unusual Incidents Unit':'UIU / Roleplay'),make('h2','',section==='about'?'From the first signal':'Share the scene'));
 if(section==='about'){
  note.append(make('p','','Build a character and investigate strange events alongside other players.'),link('Meet the teams',unit+'departments'));
 }else{
  note.append(make('p','','Agree on boundaries before you start. Check the Discord rules for formal expectations.'),link('Open Discord',discord));
 }
 cards.forEach((card,i)=>{
  one('.mono',card).prepend(icon(icons[i]));
  if(section==='about')card.append(link(...[['Browse reports',arc+'case-files'],['See operations',ops+'operations'],['Pick a scenario',arc+'briefings']][i]));
 });
}
bottom(one('#community .contact-note'),[['Find a lead',unit+'leadership'],['Get help',unit+'support']]);

// Operations and dispatch. Only the live feed writes times, totals and connection state.
const opsBoard=get('operations'),live=one('.live-panel',opsBoard);
const signal=wave();one('.live-heading',live).insertBefore(signal,get('bot-connection'));
const liveActions=make('div','fg-live-actions');
const liveGame=get('live-game');const label=one('label[for="live-game"]',live);label.before(liveActions);
liveActions.append(label,liveGame,get('live-state'));
liveActions.append(link('Calendar',ops+'operation-calendar'));
const banner=one('.ops-banner');
banner.replaceChildren(title('Proposed operations','layers'),make('p','','These are roleplay ideas. Leadership confirms dates and attendance in Discord.'));
const images=['hidden-hell','autumn-patrol','mountain-airfield'];
for(const [i,card] of many('.ops-card').entries()){
 const cover=make('div','fg-cover');cover.append(photo(images[i]),one('.ops-card-top',card));card.prepend(cover);
 const detail=one('details',card),open=one('summary',detail);
 const update=()=>open.textContent=detail.open?'Close briefing':'Open briefing';update();detail.addEventListener('toggle',update);
}
const currentTime=make('time','fg-clock');
const clock=new Intl.DateTimeFormat(undefined,{hour:'2-digit',minute:'2-digit',timeZoneName:'short'});
function tick(){if(!document.hidden){const now=new Date();currentTime.dateTime=now.toISOString();currentTime.textContent=clock.format(now)}}
tick();setInterval(tick,15000);document.addEventListener('visibilitychange',tick);
const calendar=get('operation-calendar'),clockbar=make('div','fg-between');
clockbar.append(title('Session planner','calendar'),currentTime);calendar.prepend(clockbar);
const agenda=one('.fg-agenda',calendar),schedule=make('div','fg-planner');
agenda.before(schedule);schedule.append(one('.cal-grid',calendar),agenda);
bottom(calendar,[['View Ops Board',ops+'operations'],['Training',ops+'training-schedule']]);
const training=get('training-schedule');
const trainingInfo=make('div','fg-feature'),intro=make('div','');
intro.append(make('span','mono','Training / Discord'),make('h2','','Your first session'),make('p','','Find a session in the bot, then use its ID to join before it starts.'),link('Open Discord',discord));
trainingInfo.append(photo('briefing-room'),intro);training.prepend(trainingInfo);
trainingInfo.after(title('Upcoming sessions','clock'));
const hints=make('div','fg-command-list');
training.append(title('Training commands','radio'),hints);
for(const [cmd,label] of [['/training sessions','List upcoming sessions'],['/training join','Join with a session ID'],['/training results','Check your results']]){
 const row=make('div','');row.append(make('code','',cmd),make('span','',label));hints.append(row);
}
function commandCopy(root){
 for(const cmd of many('code',root)){
  if(cmd.dataset.copy||!cmd.textContent.startsWith('/'))continue;
  cmd.dataset.copy='true';
  const btn=action('Copy',async()=>{
   try{await navigator.clipboard.writeText(cmd.textContent);btn.textContent='Copied';setTimeout(()=>btn.textContent='Copy',1500)}
   catch{
    const box=make('input','fg-manual');box.value=cmd.textContent;box.readOnly=true;box.setAttribute('aria-label','Copy command manually');
    btn.replaceWith(box);box.select();
   }
  },'fg-copy');btn.setAttribute('aria-label','Copy '+cmd.textContent);cmd.after(btn);
 }
}
// Inline commands are also keyboard-accessible, even with site text selection off.
for(const cmd of many('code',guide)){
 const value=cmd.textContent;
 if(!value.startsWith('/'))continue;
 const button=action('',async()=>{
  try{
   await navigator.clipboard.writeText(value);
   badge.textContent='✓';button.setAttribute('aria-label','Copied '+value);
   clearTimeout(reset);reset=setTimeout(()=>{badge.replaceChildren(icon('copy'));button.setAttribute('aria-label','Copy '+value)},1600);
  }catch{
   const manual=make('input','fg-manual');manual.value=value;manual.readOnly=true;
   manual.setAttribute('aria-label','Copy command manually');button.replaceWith(manual);manual.select();
  }
 },'fg-inline');
 const badge=make('span','');badge.setAttribute('aria-hidden','true');badge.append(icon('copy'));let reset;
 button.setAttribute('aria-label','Copy '+value);button.title='Copy '+value;
 cmd.replaceWith(button);button.append(cmd,badge);
}
for(const id of ['training-schedule','uiu-week']){
 const el=get(id);commandCopy(el);
 new MutationObserver(()=>commandCopy(el)).observe(el,{childList:true,subtree:true});
}
for(const [i,card] of many('.game-grid article').entries()){
 const top=make('div','fg-cover');top.append(photo(['autumn-patrol','mountain-airfield'][i]),one('.mono',card));card.prepend(top);
 const launch=link('See '+(i?'BRM5':'ERLC')+' operations',ops+'operations');
 launch.addEventListener('click',e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||e.shiftKey)return;
  liveGame.value=i?'BRM5':'ERLC';liveGame.dispatchEvent(new Event('change'));
  one('[data-ops-filter="'+liveGame.value.toLowerCase()+'"]').click();
 });card.append(launch);
}
const gallery=get('gallery'),tools=one('.resource-tools',gallery);
tools.append(one('.resource-note',gallery));gallery.prepend(title('Photo archive','layers'));
const managers=get('case-managers');
managers.prepend(title('Discord roster','team'));
bottom(managers,[['Read reports',arc+'case-files'],['Get help',unit+'support']]);
const week=get('uiu-week');
week.prepend(title('Weekly briefing','calendar'));
many('.week-column h3').forEach((h,i)=>h.prepend(icon(['layers','flag','radio'][i])));
bottom(week,[['Full calendar',ops+'operation-calendar'],['Training schedule',ops+'training-schedule']]);
const updates=get('announcements'),dispatch=make('div','fg-dispatch');
dispatch.append(title('Staff updates','radio'),wave(),link('Open Discord',discord));
updates.prepend(dispatch);bottom(updates,[['This week','#uiu-week'],['Operations board',ops+'operations']]);

// Open the original dossier, including its access animation and evidence links.
for(const [i,file] of many('.public-case').entries()){
 const head=one(':scope > summary',file),name=one('span:nth-child(2)',head),hint=one('.public-case-hint',head);
 const place=make('span','fg-place'),folder=make('span','fg-folder');
 const correctDate=many('dt',file).find(dt=>dt.textContent.trim()==='File date')?.nextElementSibling?.textContent.split('/')[0].trim();
 const sketch=make('span','fg-map');
 sketch.setAttribute('aria-hidden','true');
 const outline=i?'M20 14 92 14 92 21 86 25 94 32 91 37 97 46 106 54 103 64 114 72 112 83 105 85 104 92 94 92 98 82 30 82 30 41 24 33 25 28 20 24Z':'M17 20 112 25 108 90 12 84Z';
 sketch.innerHTML='<svg viewBox="0 0 128 106" fill="none" stroke="currentColor"><path d="'+outline+'" fill="currentColor" fill-opacity=".09" stroke-width="1.5"/><g transform="translate('+(i?'72 51':'31 37')+')"><circle r="14" opacity=".38"/><circle r="7"/><circle r="3" fill="currentColor"/><path d="M-23 0H-5M23 0H5M0 -23V-5M0 23V5" opacity=".6"/></g></svg>';
 const sub=make('small','',i?'Operation Intercept':'Operation Blind Eye');
 place.append(one('.mono',head),name,sub);
 folder.append(one('.archive-badge',head),make('span','fg-file-date',correctDate||''),hint);
 head.replaceChildren(sketch,place,folder);
 const update=()=>{hint.textContent=file.open?'Close file':'Open file';hint.append(icon('next'))};update();file.addEventListener('toggle',update);
}
const archive=get('case-files'),foot=one(':scope > p.dashboard-note',archive);
if(foot)archive.append(foot);
bottom(archive,[['Saved reports',arc+'saved-reports'],['Case process',arc+'experience']]);
get('saved-reports').prepend(title('Bookmarks','bookmark'));
for(const [i,brief] of many('.briefing-card').entries()){
 const cover=make('span','fg-cover');cover.append(photo(['hidden-hell','river-flight','briefing-room'][i]),one('.case-mark',brief),icon(['sound','radio','report'][i]));
 brief.prepend(cover);one('.mono',brief).textContent='Scenario 0'+(i+1);
}
get('briefings').prepend(title('Choose a scenario','radio'));
bottom(get('briefings'),[['How a case unfolds',arc+'experience'],['Browse reports',arc+'case-files']]);
const search=get('site-search-dialog');
one('.compact-dialog-head h2',search).prepend(icon('lens'));
one('#command-dialog-title').prepend(icon('radio'));
})();
