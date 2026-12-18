'use strict';
/* Nightwatch unit directory. The original profiles, reports and recruitment data
   remain the source of truth for both the homepage and the three unit views. */
window.UIUDirectory = function({el,routeLink,discord,recruitment}){
 const one=(s,parent=document)=>parent.querySelector(s);
 const all=(s,parent=document)=>[...parent.querySelectorAll(s)];
 const get=id=>document.getElementById(id);
 const node=(name,cls,value)=>el(name,value,cls);
 const text=(s,parent)=>one(s,parent)?.textContent.trim()||'';
 const route=(title,hash,cls='nw-text')=>{
  const a=routeLink(title,'unit',hash);a.className=cls;return a;
 };
 function button(label,cls,action){
  const b=node('button',cls,label);b.type='button';b.onclick=action;return b;
 }
 const glyphs={
  pilots:'M30 11 33 16 34 25 49 32 49 36 34 33 33 41 39 45 39 48 30 46 21 48 21 45 27 41 26 33 11 36 11 32 26 25 27 16Z',
  tod:'M13 25 30 14 47 25M15 33 30 23 45 33M19 40 30 33 41 40M30 40v6',
  moot:'M13 39 30 10 47 39ZM11 27Q30 8 49 27Q30 47 11 27ZM35 27a5 5 0 1 1-10 0 5 5 0 0 1 10 0ZM30 42v5',
  finance:'M13 22 30 12 47 22ZM15 39H45M19 26v9m7-9v9m8-9v9m7-9v9M24 44h12',
  'internal-affairs':'M30 12v31m-7 0h14M14 20l16-3 16 3M17 20l-7 12q7 8 14 0ZM43 20l-7 12q7 8 14 0ZM11 32h12m14 0h12',
  adv:'M34 16a4 4 0 1 1-8 0 4 4 0 1 1 8 0M30 20v25M20 24h20M14 31Q16 42 30 45 44 42 46 31M13 37l1-7 6 4m20 0 6-4 1 7',
  tau:'M12 32Q12 26 30 11 48 26 48 32C48 40 37 43 32 36L35 46H25L28 36C23 43 12 40 12 32ZM24 28l6-6 6 6-6 6Z',
  search:'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM16 16l6 6',
  check:'m4 12 5 5L20 6',chevron:'m6 9 6 6 6-6',close:'M5 5l14 14M5 19 19 5',
  person:'M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2',
  chart:'M9 3h6v5H9zM2 16h6v5H2zm14 0h6v5h-6zM12 8v4m-7 4v-4h14v4',
  focus:'M9 3H3v6m12-6h6v6M3 15v6h6m12-6v6h-6M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
  copy:'M8 8h13v13H8ZM16 5V3H3v13h2',
  info:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v5m0-9v.5'
 };
 function mark(key,badge=false){
  const box=node('span',badge?'nw-patch':'nw-icon');
  box.setAttribute('aria-hidden','true');
  const shield='<path d="M30 2 56 10 54 32Q52 47 30 58 8 47 6 32L4 10Z" fill="currentColor" fill-opacity=".08"/>';
  box.innerHTML='<svg viewBox="0 0 '+(badge?'60 60':'24 24')+'" fill="none" stroke="currentColor" stroke-width="'+(badge?'2.5':'1.8')+'" stroke-linecap="round" stroke-linejoin="round">'+(badge?shield:'')+'<path d="'+glyphs[key]+'"/></svg>';
  return box;
 }
 const data={
  pilots:['Tactical Pilots','Pilots','Air support','Impaled','mountain-airfield','Take the controls and move agents between scenes. Coordinate each landing with the team on the ground.'],
  tod:['TOD','TOD','Ground operations','Joe Papa','autumn-patrol','Join the Tactical Operations Division on the ground. Work with other agents to coordinate the response at an incident scene.'],
  moot:['MOOT','MOOT','Occult investigations','SiloMaro','hidden-hell','Study unexplained activity at the scene and connect occult clues to an open case.'],
  finance:['Financial','Finance','Finance & resources','Shaxx','ledger','Follow suspicious payments, trace the trade in anomalous objects and document seized property.'],
  'internal-affairs':['Internal Affairs','IA','Internal review','Shaxx','review','Review reports about staff conduct, check the evidence and document findings for leadership.'],
  adv:['ADV · Vermont','ADV','Maritime operations','andreix','river-flight','Take the investigation offshore with Vermont, the maritime counterpart to TOD. Coordinate agents at sea and on shore.'],
  tau:['TAU · Deadman Hand','TAU','Special operations','Bilybobjohnson87','briefing-room','Join “Deadman Hand” to secure anomalies and high-value targets from hostile Groups of Interest.']
 };
 const departmentCards=all('#departments .department-list article');
 const overview=get('departments'),roster=get('leadership');
 const heroBadge=node('div','nw-egress');heroBadge.setAttribute('aria-hidden','true');
 one('.site-page-heading').append(heroBadge);
 const leaders=all('#leadership .person');
 const groups=all('.leadership',roster);
 groups[2].classList.add('nw-specialists');
 for(const grid of groups){
  const old=grid.previousElementSibling;
  old.replaceWith(node('h2','group-title',old.textContent));
 }
 const profiles=leaders.map(card=>({
  name:text('h3',card),rank:text('.mono',card),code:text('.callsign',card),
  group:groups.indexOf(card.parentElement),photo:one('img',card),card,teams:[],
  bio:one('.role-description',card),duties:one('.duties',card)
 }));
 const teamList=departmentCards.map(card=>{
  const key=card.id.slice('department-'.length);
  const [label,short,division,contact,picture,pitch]=data[key];
  const lead=profiles.find(p=>p.name===contact);
  const name=text('h3',card);
  const team={card,key,name,label,short,division,lead,picture,pitch,
   title:key==='tod'?'Tactical Operations Division':name,
   status:'unconfirmed',notes:all('p',card)};
  lead.teams.push(team);
  const aliases=[...new Set([label,short,team.title])].filter(s=>s!==name&&!name.includes(s));
  card.dataset.lookup=[...aliases,division,contact,lead.code].filter(Boolean).join(' / ');
  return team;
 });
 const teamByKey=new Map(teamList.map(t=>[t.key,t]));
 const groupLabels=['UIU leadership','FBI leadership','Department leadership'];
 const statuses={open:'Accepting members',closed:'Recruitment closed',unconfirmed:'Status unconfirmed'};
 const headerText={
  departments:['Departments','Explore the teams behind each UIU operation.'],
  leadership:['Leadership','Meet the people leading the UIU, the FBI and each specialist team.'],
  recruitment:['Recruitment','Find a role you’d enjoy and get in touch with the right team.']
 };
 function appendPhoto(frame,person){
  if(person.photo){
   const image=person.photo.cloneNode(true);
   image.removeAttribute('class');image.loading='eager';frame.append(image);
  }else if(person.teams.length){
   frame.classList.add('nw-standin');
   frame.append(mark(person.teams[0].key,true));
  }else frame.append(node('span','',person.name.slice(0,2).toUpperCase()));
 }
 function contact(person){
  const b=button('','nw-contact',()=>showProfile(person));
  b.setAttribute('aria-label','View profile of '+person.name);b.setAttribute('aria-haspopup','dialog');
  const photo=node('span','nw-thumb');appendPhoto(photo,person);
  const label=node('span','nw-contact-label');
  label.append(node('small','','Department lead'),node('strong','',person.name));
  if(person.code)label.lastChild.append(node('span','nw-code',person.code));
  b.append(photo,label);return b;
 }
 function status(team){
  const badge=node('span','nw-status',statuses[team.status]);
  badge.dataset.status=team.status;badge.dataset.unitStatus=team.key;return badge;
 }
 function insignia(team){
  const piece=button('','nw-holo');
  piece.title='Spin '+team.short+' insignia';
  piece.setAttribute('aria-label',piece.title);
  const tilt=node('span','nw-tilt'),turn=node('span','nw-turn');
  tilt.setAttribute('aria-hidden','true');
  for(let i=-3;i<=3;i++){
   const face=mark(team.key,true);
   face.style.setProperty('--z',i+'px');
   face.classList.add(Math.abs(i)===3?'nw-enamel':'nw-rim');
   turn.append(face);
  }
  tilt.append(turn);piece.append(tilt);
  const moving=()=>document.documentElement.classList.contains('fx-on');
  piece.onpointermove=e=>{
   if(!moving()||e.pointerType==='touch')return;
   const box=piece.getBoundingClientRect();
   tilt.style.transform='rotateX('+(0.5-(e.clientY-box.top)/box.height)*52+'deg) rotateY('+((e.clientX-box.left)/box.width-0.5)*75+'deg)';
  };
  piece.onpointerleave=()=>tilt.style.transform='';
  piece.onclick=()=>{
   if(!moving()){piece.classList.toggle('nw-lit');return}
   turn.classList.remove('nw-spin');
   void turn.offsetWidth;
   turn.classList.add('nw-spin');
  };
  turn.onanimationend=()=>turn.classList.remove('nw-spin');
  return piece;
 }
 function outfitLink(container,team){
  if(['tod','moot'].includes(team.key)){
   const a=route('Outfits',team.key+'-outfits','nw-line');
   a.setAttribute('aria-label',team.short+' outfits');container.append(a);
  }
 }
 function titleBlock(team){
  const top=node('div','nw-billboard');
  top.dataset.picture=team.picture;
  if(!['ledger','review'].includes(team.picture)){
   const img=node('img','nw-scene');
   img.alt='';img.src='./assets/uiu/'+team.picture+'.webp';top.append(img);
  }else{
   const design=node('div','nw-print');design.append(mark(team.key,true));top.append(design);
  }
  const main=node('div','nw-billboard-type'),role=node('span','nw-kicker',team.division);
  role.prepend(mark(team.key,true));
  main.append(role,node('h3','',team.title));top.append(insignia(team),main);
  return top;
 }
 // One reusable viewer, with keyboard navigation and a return path from the team lead.
 const viewer=node('dialog','nw-viewer');
 viewer.setAttribute('aria-labelledby','nw-detail-title');
 const dismiss=button('','nw-dismiss',()=>viewer.close());
 dismiss.append(mark('close'));dismiss.setAttribute('aria-label','Close profile or briefing');
 const pane=node('div','nw-pane');
 viewer.append(dismiss,pane);document.body.append(viewer);
 let returnTo,moveProfile=null;
 function present(...parts){
  pane.replaceChildren(...parts);
  if(!viewer.open){
   returnTo=document.activeElement;viewer.showModal();
  }
  viewer.scrollTop=0;dismiss.focus({preventScroll:true});
 }
 viewer.addEventListener('close',()=>{moveProfile=null;returnTo?.focus({preventScroll:true})});
 viewer.addEventListener('keydown',e=>{
  if(!moveProfile||e.altKey||e.ctrlKey||e.metaKey)return;
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();moveProfile(e.key==='ArrowLeft'?-1:1)}
 });
 viewer.addEventListener('click',e=>{
  if(e.target.closest('[data-uiu-route]')&&!e.ctrlKey&&!e.metaKey)viewer.close();
  if(e.target!==viewer)return;
  const r=viewer.getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)viewer.close();
 });
 function showProfile(person,list=profiles,from){
  const bio=node('div','nw-bio'),visual=node('div','nw-bio-image');
  appendPhoto(visual,person);
  const name=node('h2','',person.name);name.id='nw-detail-title';
  const unit=node('div','nw-kicker',groupLabels[person.group]);
  if(person.code)unit.append(node('span','nw-code',person.code));
  bio.append(unit,name,node('p','nw-role',person.rank),person.bio.cloneNode(true));
  if(person.duties)bio.append(node('h3','','Responsibilities'),person.duties.cloneNode(true));
  const links=node('div','nw-links');
  for(const t of person.teams)links.append(route(t.label,'department-'+t.key,'nw-line'));
  if(!person.teams.length)links.append(route('Chain of command','chain-of-command','nw-line'));
  bio.append(links);
  const pager=node('div','nw-pager');
  moveProfile=null;
  if(from){
   pager.append(button('Back to team brief','nw-text',()=>showTeam(from)));
  }else if(list.length>1){
   const i=list.indexOf(person);
   moveProfile=d=>showProfile(list[(i+d+list.length)%list.length],list);
   pager.append(button('Previous profile','nw-text',()=>moveProfile(-1)),
    node('span','nw-pagecount',(i+1)+' / '+list.length),button('Next profile','nw-text',()=>moveProfile(1)));
  }
  present(visual,bio,pager);
 }
 function showTeam(team){
  moveProfile=null;
  const head=titleBlock(team),name=one('h3',head);name.id='nw-detail-title';
  const detail=node('div','nw-bio');
  detail.append(status(team));
  team.notes.forEach(p=>detail.append(p.cloneNode(true)));
  const lead=contact(team.lead);lead.onclick=()=>showProfile(team.lead,profiles,team);
  const links=node('div','nw-links');
  outfitLink(links,team);
  links.append(lead,route('Recruitment','recruit-'+team.key,'nw-solid'));
  detail.append(links);
  present(head,detail);
 }
 // Department selector and field photograph.
 const strip=node('div','nw-switches'),stage=node('div','nw-field');
 strip.setAttribute('role','group');strip.setAttribute('aria-label','Choose a department');
 const folder=one('.department-list',overview);
 const stageCopy=node('div','nw-focus');
 stageCopy.id='selected-team';stageCopy.setAttribute('aria-live','polite');stageCopy.setAttribute('aria-atomic','true');
 stage.append(strip,stageCopy);
 const matcher=route('Find my team','team-quiz','nw-text');matcher.prepend(mark('focus'));
 const deptHeading=node('div','nw-bar');
 deptHeading.append(node('h2','','Specialist teams'),matcher);
 overview.replaceChildren(deptHeading,stage,folder);folder.hidden=true;
 for(const t of teamList){
  const detail=button('Team brief','compact-detail-button',()=>showTeam(t));
  detail.setAttribute('aria-haspopup','dialog');
  t.card.append(detail,status(t));t.card.lastChild.classList.add('recruit-badge');
  const tab=route('','department-'+t.key,'nw-tab');
  tab.setAttribute('aria-label',t.label);
  tab.setAttribute('aria-controls','selected-team');
  const names=node('span','nw-tab-name');
  names.append(node('strong','',t.label),node('span','nw-short',t.short),node('small','',t.division));
  tab.append(mark(t.key,true),names);
  strip.append(tab);t.tab=tab;
 }
 let selected;
 function focusTeam(t){
  if(t===selected)return;
  selected=t;
  for(const x of teamList){
   if(t===x)x.tab.setAttribute('aria-current','true');
   else x.tab.removeAttribute('aria-current');
  }
  const hero=titleBlock(t),copy=node('div','nw-pitch');
  const description=node('p','',t.pitch);
  const brief=button('Team brief','nw-line',()=>showTeam(t));brief.setAttribute('aria-haspopup','dialog');
  const buttons=node('div','nw-links');buttons.append(brief);outfitLink(buttons,t);buttons.append(route('Recruitment','recruit-'+t.key,'nw-solid'));
  copy.append(status(t),description,contact(t.lead),buttons);
  stageCopy.replaceChildren(hero,copy);
 }
 focusTeam(teamList[0]);

 // Personnel index. Keep the roster sources available to the global search and chain of command.
 const tools=node('div','nw-tools'),filters=node('div','nw-filters');
 filters.setAttribute('role','group');filters.setAttribute('aria-label','Filter by leadership group');
 const searchWrap=node('label','nw-search'),query=node('input','nw-query');
 query.type='search';query.id='leader-search';query.placeholder='Name, callsign or team';query.setAttribute('aria-label','Find a leader');
 searchWrap.append(mark('search'),query);
 const org=route('Chain of command','chain-of-command','nw-text');org.prepend(mark('chart'));
 const summary=node('div','nw-bar'),hits=node('p','nw-match');
 hits.setAttribute('role','status');
 summary.append(hits,org);tools.append(filters,searchWrap);
 const guide=one('.draft-note',roster);guide.textContent='Role descriptions are a guide. Server rules define each leader’s duties and authority.';
 one('.section-head',roster).replaceWith(tools,summary);
 roster.append(guide);
 const clear=button('Clear filters','nw-line',()=>{resetLeaders();query.focus()});
 summary.after(clear);
 let group=-1;
 const normal=s=>s.toLowerCase().replace(/[^a-z0-9]/g,'');
 const visibleProfiles=()=>profiles.filter(p=>!p.card.hidden);
 for(const p of profiles){
  const {name,code,rank,card}=p;
  const meaning=[rank,code,groupLabels[p.group],...p.teams.flatMap(t=>[t.name,t.short,t.title,t.label])].filter(Boolean).join(' / ');
  card.dataset.lookup=[rank,code,...p.teams.map(t=>t.short)].filter(Boolean).join(' / ');
  card.dataset.searchTerms=meaning;p.index=normal(name+' '+meaning);
  const view=button('','compact-detail-button nw-profile',()=>{
   const list=visibleProfiles();showProfile(p,list.includes(p)?list:profiles);
  });
  view.setAttribute('aria-label','View profile of '+name);view.setAttribute('aria-haspopup','dialog');
  const photo=node('span','nw-headshot');appendPhoto(photo,p);
  const meta=node('span','nw-tag');
  if(code)meta.append(node('span','nw-code',code));
  meta.append(mark('person'));photo.append(meta);
  const label=node('span','nw-profile-name',name);
  const role=node('span','nw-profile-role',rank);
  view.append(photo,label,role);
  // Search and the chain of command use these canonical name and role fields.
  const source=node('div','');source.hidden=true;source.append(...card.children);
  card.replaceChildren(view,source);
 }
 function filterLeaders(){
  const q=normal(query.value);
  for(const p of profiles)p.card.hidden=(group!==-1&&p.group!==group)||(q!==''&&!p.index.includes(q));
  groups.forEach(grid=>{
   const empty=all('.person',grid).every(c=>c.hidden);
   grid.hidden=empty;grid.previousElementSibling.hidden=empty;
  });
  [...filters.children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===group+1)));
  const count=visibleProfiles().length;
  hits.textContent=count?count+' of '+profiles.length+' leaders':'No matches. Try a name, callsign or department.';
  clear.hidden=count>0;
 }
 function resetLeaders(){group=-1;query.value='';filterLeaders()}
 ['All','UIU','FBI','Departments'].forEach((label,i)=>{
  filters.append(button(label,'',()=>{group=i-1;filterLeaders()}));
 });
 query.addEventListener('input',filterLeaders);
 filterLeaders();
 // A two-decision, local roleplay exercise. It never submits an application.
 const quiz=node('div','nw-quiz');quiz.id='team-quiz';
 quiz.setAttribute('role','region');quiz.setAttribute('aria-label','Department match');
 const story={
  start:['A signal goes dark at the harbour. Where do you start?',[
   ['Join the search','search','pilots'],['Track the anomaly','object','moot'],['Check the records','records','review']
  ]],
  search:['The last call came from the docks. Where can you help?',[
   ['Watch from the air','pilots','pilots'],['Search the water','adv','adv'],['Join the ground team','tod','tod']
  ]],
  object:['A crate is repeating the last transmission. What do you do?',[
   ['Study the pattern','moot','moot'],['Help secure the crate','tau','tau']
  ]],
  records:['The cargo log has a gap. Which lead do you follow?',[
   ['Trace the payment','finance','finance'],['Review staff reports','internal-affairs','review']
  ]]
 };
 function drawQuiz(id,focus=true){
  const team=teamByKey.get(id),intro=node('div','nw-story'),opts=node('div','nw-choices');
  const h=node('h2','',team?team.title:story[id][0]);h.tabIndex=-1;
  intro.append(node('span','nw-kicker',team?'Your team match':id==='start'?'Find your team  /  1 of 2':'Find your team  /  2 of 2'),h);
  if(team){
   intro.append(node('p','',team.pitch));
   opts.append(status(team),route('See joining details','recruit-'+team.key,'nw-solid'),route('Explore team','department-'+team.key,'nw-line'));
  }else{
   for(const [choice,next,symbol] of story[id][1]){
    const b=button(choice,'nw-option',()=>drawQuiz(next));
    b.prepend(mark(symbol==='review'?'internal-affairs':symbol,true));opts.append(b);
   }
  }
  if(id!=='start')intro.append(button(team?'Try again':'Back','nw-text',()=>drawQuiz('start')));
  quiz.replaceChildren(intro,opts);
  if(focus)h.focus({preventScroll:true});
 }
 drawQuiz('start',false);
 const vacancies=node('div','nw-openings'),total=node('span','nw-total','Checking openings…');
 const listBar=node('div','nw-bar'),listTitle=node('h2','','Department openings');
 total.setAttribute('role','status');listBar.append(listTitle,total);
 const onboard=node('div','nw-onboard');
 const guideLink=route('New member guide','member-guide','nw-text');
 onboard.append(node('span','','New to the UIU? Run /onboard in Discord to get started.'),guideLink);
 recruitment.removeAttribute('aria-labelledby');recruitment.setAttribute('aria-label','Recruitment');
 recruitment.replaceChildren(quiz,listBar,vacancies,onboard);
 function setOpening(team){
  teamList.forEach(t=>{
   const active=t===team;
   t.openButton.setAttribute('aria-expanded',String(active));t.instructions.hidden=!active;
  });
 }
 function renderInstructions(t){
  const where=t.instructions;
  const record=t.record;
  const info=node('div','nw-details-copy');
  const action=node('div','nw-links');
  const confirmed=record?.updated_at;
  const stamp=confirmed&&Number.isFinite(Date.parse(confirmed))?
   'Confirmed '+new Date(confirmed).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}):'';
  info.append(node('p','',record?.note||'Check with staff in Discord for the latest recruitment information.'));
  if(stamp)info.append(node('span','nw-confirmed',stamp));
  const lead=contact(t.lead);
  const invite=node('a','nw-solid','Join Discord');
  invite.href=discord.href;invite.target='_blank';invite.rel='noopener noreferrer';
  action.append(invite,route('Team brief','department-'+t.key,'nw-line'));
  if(t.status==='open'){
   const message='Hi, I’m interested in joining '+t.title+'. Could you tell me what I need to do to apply?';
   const fallback=node('p','nw-copy-fallback');fallback.hidden=true;
   const copy=button('Copy enquiry','nw-text',async()=>{
    try{
     await navigator.clipboard.writeText(message);
     copy.textContent='Copied';window.setTimeout(()=>{copy.textContent='Copy enquiry';copy.prepend(mark('copy'))},2200);
    }catch{fallback.textContent=message;fallback.hidden=false}
   });
   copy.prepend(mark('copy'));copy.setAttribute('aria-live','polite');action.append(copy);info.append(fallback);
  }
  where.replaceChildren(info,lead,action);
 }
 for(const t of teamList){
  const row=node('article','nw-opening');row.id='recruit-'+t.key;
  const b=button('','nw-opening-toggle',()=>setOpening(t.instructions.hidden?t:null));
  const title=node('span','nw-opening-name',t.title);
  const content=node('div','nw-instructions');content.id='contact-'+t.key;content.hidden=true;
  b.setAttribute('aria-controls',content.id);b.setAttribute('aria-expanded','false');
  b.append(mark(t.key,true),title,status(t),mark('chevron'));
  row.append(b,content);vacancies.append(row);
  t.openButton=b;t.instructions=content;
  renderInstructions(t);
 }
 document.addEventListener('uiu-community',({detail})=>{
  const rows=new Map();
  for(const record of detail.recruitment){
   if(record&&typeof record.department==='string'&&Object.hasOwn(statuses,record.status))rows.set(record.department,record);
  }
  for(const t of teamList){
   t.record=rows.get(t.name);t.status=t.record?.status||'unconfirmed';
   all('[data-unit-status="'+t.key+'"]').forEach(b=>{
    b.textContent=statuses[t.status];b.dataset.status=t.status;
   });
   renderInstructions(t);
  }
  const count=teamList.filter(t=>t.status==='open').length;
  total.textContent=detail.unavailable||!rows.size?'Check Discord for openings':count+' of '+teamList.length+' recruiting';
 });
 function renderDirectory(page,id,heading){
  const section=[overview,roster,recruitment].find(e=>!e.hidden);
  const active=page==='unit'&&section;
  document.body.classList.toggle('nw-directory',!!active);
  const eyebrow=one('.mono',heading);
  eyebrow.textContent='FBI / UIU';
  if(viewer.open)viewer.close();
  if(!active)return;
  const [title,subtitle]=headerText[section.id];
  heading.dataset.view=section.id;eyebrow.textContent='FBI / UIU   /   Our unit';
  one('h1',heading).textContent=title;
  one('p',heading).textContent=subtitle;
  document.title=title+' — FBI / UIU';
  if(section===overview){
   const t=teamList.find(t=>t.card.id===id);
   if(t)focusTeam(t);
  }
  if(section===recruitment){
   if(id==='team-quiz')drawQuiz('start',false);
   setOpening(teamList.find(t=>'recruit-'+t.key===id));
  }
 }
 return {leaders,departmentCards,resetLeaders,renderDirectory};
};
