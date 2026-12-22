const {activities, themes, program, config}=catalogue;
const activityIds=activities.map(a=>a.id);
const $=id=>document.getElementById(id);
const strings={
 fr:{skip:'Aller au contenu',brand:'Gymnase',catalogue:'Catalogue',objectifs:'Objectifs',heroTitle:'Activités interactives',heroIntro:'Construisez des circuits, comparez des algorithmes et explorez les usages du numérique dans des activités pour le gymnase.',searchLabel:'Rechercher une activité',searchPlaceholder:'Un mot-clé, une notion, une activité…',courseLabel:'Cours',themeLabel:'Thème',subthemeLabel:'Sous-thème',objectiveLabel:'Objectif',reset:'Effacer les filtres',sortLabel:'Trier par',emptyTitle:'Aucune activité trouvée',emptyHelp:'Essayez un autre mot-clé ou effacez un filtre.',objectivesTitle:'Objectifs d’apprentissage',objectivesIntro:'Choisissez un objectif pour retrouver ses activités. Les cours sont des propositions pédagogiques. Les liens renvoient aux plans d’études vaudois, édition '+program.edition+'.',navLabel:'Navigation principale',switchLanguage:'Switch to English',fullscreen:'Plein écran',exitScreen:'Quitter le plein écran',allCourses:'Tous les cours',allThemes:'Tous les thèmes',allSubs:'Tous les sous-thèmes',allObjectives:'Tous les objectifs',selection:'Sélection du catalogue',parcours:'Ordre pédagogique',alpha:'Titre de A à Z',starts:'Utilisations sur 30 jours',rating:'Avis des participants',localStarts:'Utilisations sur cet appareil',localRating:'Mes étoiles',goals:'Objectif et réussite',check:'Réussite',oneLaunch:'lancement',launch:'lancements',oneOpinion:'avis',opinions:'avis',local:'cet appareil',loadFailed:'Statistiques momentanément indisponibles.',voteThreshold:'Moyenne dès cinq avis',enrichment:'Enrichissement en mathématiques',noActivity:'À couvrir',activity:'activité',pluralActivity:'activités',myVote:'Mon avis'},
 en:{skip:'Skip to content',brand:'Gymnase',catalogue:'Catalogue',objectifs:'Learning goals',heroTitle:'Interactive activities',heroIntro:'Build circuits, compare algorithms and explore digital society through activities for upper secondary school.',searchLabel:'Find an activity',searchPlaceholder:'A keyword, topic or activity…',courseLabel:'Course',themeLabel:'Topic',subthemeLabel:'Subtopic',objectiveLabel:'Learning goal',reset:'Clear filters',sortLabel:'Sort by',emptyTitle:'No activities found',emptyHelp:'Try a different keyword or clear a filter.',objectivesTitle:'Learning goals',objectivesIntro:'Select a goal to find its activities. Course labels are teaching suggestions. The links lead to the Vaud curricula, '+program.edition+' edition.',navLabel:'Main navigation',switchLanguage:'Passer au français',fullscreen:'Full screen',exitScreen:'Exit full screen',allCourses:'All courses',allThemes:'All topics',allSubs:'All subtopics',allObjectives:'All learning goals',selection:'Catalogue selection',parcours:'Learning sequence',alpha:'Title A–Z',starts:'Starts in the last 30 days',rating:'Participant ratings',localStarts:'Starts on this device',localRating:'My star ratings',goals:'Goal and success criterion',check:'Success criterion',oneLaunch:'start',launch:'starts',oneOpinion:'rating',opinions:'ratings',local:'this device',loadFailed:'Statistics are temporarily unavailable.',voteThreshold:'Average from five ratings',enrichment:'Mathematics enrichment',noActivity:'Not covered yet',activity:'activity',pluralActivity:'activities',myVote:'My rating'}
};
const fold=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/œ/g,'oe').replace(/æ/g,'ae').replace(/[^a-z0-9]+/g,' ').trim();
const compact=s=>fold(s).replace(/ /g,'');
const url=FJ.endpoint(config);
let lang=FJ.readLang(), stats={}, unavailable=false;
const t=k=>strings[lang][k], tr=v=>FJ.getText(v,lang);
const allSubs=Object.assign({},...Object.values(themes).map(v=>v.subthemes));
const searchIndex=new Map();
for(const a of activities){
  const parts=[a.id,a.title,a.description,a.goal,a.success,a.keywords,a.courses,themes[a.theme].title,allSubs[a.sub],...a.objectives.map(id=>program.objectives[id].title)];
  const values=parts.flatMap(p=>typeof p==='object'&&!Array.isArray(p)?Object.values(p):p).flat(Infinity);
  const words=fold(values.join(' '));
  searchIndex.set(a.id,{words,joined:values.map(compact)});
}
const initialTheme=document.body.dataset.initialTheme||'';
const defaultSort=theme=>themes[theme]?.overview?'parcours':'alpha';
const clean=()=>({q:'',cours:'',theme:'',sous:'',objectif:'',tri:defaultSort(''),vue:'catalogue'});
function readState(){
  const params=new URLSearchParams(location.search), s=clean();
  s.q=params.get('q')||'';
  s.cours=Object.hasOwn(program.courses,params.get('cours'))?params.get('cours'):'';
  const theme=params.has('theme')?params.get('theme'):initialTheme;
  s.theme=Object.hasOwn(themes,theme)?theme:'';
  const subs=s.theme?themes[s.theme].subthemes:allSubs;
  s.sous=Object.hasOwn(subs,params.get('sous'))?params.get('sous'):'';
  s.objectif=Object.hasOwn(program.objectives,params.get('objectif'))?params.get('objectif'):'';
  const sort=params.get('tri');
  s.tri=['alpha','selection','starts','rating'].includes(sort)?sort:defaultSort(s.theme);
  s.vue=params.get('vue')==='objectifs'?'objectifs':'catalogue';
  return s;
}
let state=readState();
function updateURL(mode='replace'){
  const target=new URL(location.href);const p=new URLSearchParams();
  for(const [k,v] of Object.entries(state)){
    if(k==='theme'&&initialTheme){if(v!==initialTheme)p.set(k,v||'tous');continue}
    if(v&&v!==(k==='tri'?defaultSort(state.theme):clean()[k]))p.set(k,v);
  }
  target.search=p.toString();target.hash='';
  try{history[mode==='push'?'pushState':'replaceState'](null,'',target)}catch{}
}
function element(tag,cls,text){
  const x=document.createElement(tag);if(cls)x.className=cls;if(text!=null)x.textContent=text;return x;
}
function choices(id,options,selected){
  const el=$(id);const fragment=document.createDocumentFragment();
  for(const [value,text] of options)fragment.append(new Option(text,value));
  el.replaceChildren(fragment);el.value=selected;
}
function labelled(obj){return Object.entries(obj).map(([k,v])=>[k,tr(v)]).sort((a,b)=>a[1].localeCompare(b[1],lang));}
function filters(){
  const courses=[['',t('allCourses')],...Object.entries(program.courses).map(([k,v])=>[k,tr(v)])];
  choices('cours',courses,state.cours);choices('cours-objectifs',courses,state.cours);
  choices('theme',[['',t('allThemes')],...labelled(Object.fromEntries(Object.entries(themes).map(([k,v])=>[k,v.title])))],state.theme);
  choices('sous-theme',[['',t('allSubs')],...labelled(state.theme?themes[state.theme].subthemes:allSubs)],state.sous);
  choices('objectif',[['',t('allObjectives')],...labelled(Object.fromEntries(Object.entries(program.objectives).map(([k,v])=>[k,v.title])))],state.objectif);
  const sequence=themes[state.theme]?.overview?[['parcours',t('parcours')]]:[];
  choices('tri',[...sequence,['alpha',t('alpha')],['selection',t('selection')],['starts',t(url?'starts':'localStarts')],['rating',t(url?'rating':'localRating')]],state.tri);
  $('recherche').value=state.q;
}
const selectionOrder=new Map(config.highlights.map((v,i)=>[v,i]));
function matches(a,tokens){
  if((state.cours&&!a.courses.includes(state.cours))||(state.theme&&a.theme!==state.theme)||(state.sous&&a.sub!==state.sous)||(state.objectif&&!a.objectives.includes(state.objectif)))return false;
  const data=searchIndex.get(a.id);
  return tokens.every(w=>data.words.includes(w) || data.joined.some(x=>x===w));
}
function blankStats(id){return stats[id]||{starts:0,votes:0,average:null}}
function compare(a,b) {
  if(state.tri==='starts'){const delta=blankStats(b.id).starts-blankStats(a.id).starts;if(delta)return delta}
  if(state.tri==='rating'){
    const x=blankStats(a.id),y=blankStats(b.id),delta=(y.average??-1)-(x.average??-1);
    if(delta)return delta;
    if(x.average!=null&&x.votes!==y.votes)return y.votes-x.votes;
  }
  if(state.tri==='selection'){const position=(selectionOrder.get(a.id)??999)-(selectionOrder.get(b.id)??999);if(position)return position}
  return tr(a.title).localeCompare(tr(b.title),lang);
}
function activityCard(a){
  const article=element('article','activity-card');
  const theme=themes[a.theme];
  if(theme.colors){
    article.style.setProperty('--topic-paper',theme.colors.background);
    article.style.setProperty('--topic-edge',theme.colors.border);
    article.style.setProperty('--topic-ink',theme.colors.text);
  }
  const head=element('div','card-head');
  const icon=element('span','card-emoji',a.emoji);
  icon.setAttribute('aria-hidden','true');
  head.append(icon,element('p','card-topic',tr(theme.title)+' / '+tr(theme.subthemes[a.sub])));
  article.append(head);
  const h=element('h2'), anchor=element('a','card-title',tr(a.title));anchor.href=a.file;h.append(anchor);article.append(h);
  article.append(element('p','card-desc',tr(a.description)));
  const more=element('details');more.append(element('summary','',t('goals')),element('p','',tr(a.goal)),element('p','',t('check')+' · '+tr(a.success)));article.append(more);
  const meta=element('div','card-meta');
  for(const k of a.courses)meta.append(element('span','course-tag',tr(program.courses[k])));
  article.append(meta);
  if(state.tri==='starts'||state.tri==='rating'){
    const row=blankStats(a.id);let txt='';
    if(unavailable)txt=t('loadFailed');
    else if(state.tri==='starts')txt=row.starts+' '+t(row.starts===1?'oneLaunch':'launch')+(url?'':' · '+t('local'));
    else if(row.average!=null)txt='★ '+row.average.toLocaleString(lang,{maximumFractionDigits:1})+'/5 · '+(url?row.votes+' '+t(row.votes===1?'oneOpinion':'opinions'):t('myVote'));
    else txt=row.votes+' '+t(row.votes===1?'oneOpinion':'opinions')+(url&&row.votes?' · '+t('voteThreshold'):'');
    meta.append(element('span','card-rank',txt));
  }
  return article;
}
function results(){
  const found=activities.filter(a=>matches(a,fold(state.q).split(' ').filter(Boolean)));
  if(state.tri!=='parcours')found.sort(compare);
  $('resultat-compte').textContent=found.length+' '+t(found.length===1?'activity':'pluralActivity');
  $('vide').hidden=!!found.length;$('cartes').replaceChildren(...found.map(activityCard));
  $('reset').disabled=!(state.q||state.theme||state.cours||state.objectif||state.sous||state.tri!==defaultSort(state.theme));
}
function coverage(){
  const frag=document.createDocumentFragment();
  const sorted=Object.entries(program.objectives).sort((a,b)=>tr(a[1].title).localeCompare(tr(b[1].title),lang));
  for(const [id,obj] of sorted){
    const matched=activities.filter(a=>a.objectives.includes(id)&&(!state.cours||a.courses.includes(state.cours)));
    if(state.cours&&!matched.length&&!obj.courses.includes(state.cours))continue;
    const row=element('article','objective-row'), left=element('div');
    const link=element(matched.length?'a':'span','objective-title',tr(obj.title));
    if(matched.length)link.href='index.html?'+new URLSearchParams(Object.assign({objectif:id},state.cours?{cours:state.cours}:{}));
    left.append(link);
    const refs=element('p');
    obj.references.forEach((k,i)=>{if(i)refs.append(' / ');const ref=program.references[k],a=element('a','',tr(ref.title));a.href=program.sources[ref.source].url;refs.append(a)});
    if(!obj.references.length)refs.textContent=t('enrichment');
    left.append(refs);
    const number=element('span','objective-count',matched.length?matched.length+' '+t(matched.length===1?'activity':'pluralActivity'):t('noActivity'));
    row.append(left,number);frag.append(row);
  }
  $('liste-objectifs').replaceChildren(frag);
}
function syncFullscreen(){
 const enabled=document.fullscreenElement||document.webkitFullscreenElement;
 const text=t(enabled?'exitScreen':'fullscreen');
 $('fullscreen').setAttribute('aria-label',text);$('fullscreen').title=text;
}
function render(){
  document.documentElement.lang=lang;
  document.querySelectorAll('[data-i18n]').forEach(x=>x.textContent=t(x.dataset.i18n));
  document.querySelectorAll('[data-i18n-aria]').forEach(x=>x.setAttribute('aria-label',t(x.dataset.i18nAria)));
  document.querySelectorAll('[data-i18n-placeholder]').forEach(x=>x.placeholder=t(x.dataset.i18nPlaceholder));
  $('language').textContent=lang==='fr'?'EN':'FR';syncFullscreen();
  const cat=state.vue==='catalogue';
  $('catalogue-view').hidden=!cat;$('objectifs-view').hidden=cat;
  $('catalogue-tab').setAttribute('aria-pressed',String(cat));$('objectifs-tab').setAttribute('aria-pressed',String(!cat));
  const topic=themes[state.theme], overview=topic?.overview;
  $('catalogue-title').textContent=topic?tr(topic.title):t('heroTitle');
  $('course-overview').hidden=!overview;
  if(overview){
    $('catalogue-intro').textContent=tr(overview.intro);
    $('course-label').textContent=tr(overview.label);
    $('course-overview').href=overview.folder+'/'+(location.protocol==='file:'?'index.html':'');
  }
  document.title=(cat?$('catalogue-title').textContent:t('objectivesTitle'))+' · Gymnase — Frédéric Jaccard';
  filters();if(cat)results();else coverage();
}
$('recherche').addEventListener('input',e=>{state.q=e.target.value;updateURL();results()});
const fields={cours:'cours','cours-objectifs':'cours',theme:'theme','sous-theme':'sous',objectif:'objectif',tri:'tri'};
Object.entries(fields).forEach(([id,key])=>$(id).addEventListener('change',e=>{
  const previous=state.theme;
  state[key]=e.target.value;
  if(key==='theme'){
    state.sous='';
    if(defaultSort(previous)!==defaultSort(state.theme))state.tri=defaultSort(state.theme);
  }
  updateURL('push');render();
}));
$('reset').addEventListener('click',()=>{state=clean();updateURL('push');render();$('recherche').focus()});
for(const view of ['catalogue','objectifs'])$(view+'-tab').addEventListener('click',()=>{if(state.vue!==view){state.vue=view;updateURL('push');render()}});
$('language').addEventListener('click',()=>{lang=lang==='fr'?'en':'fr';FJ.setLang(lang);render()});
$('fullscreen').addEventListener('click',async()=>{try{if(document.fullscreenElement||document.webkitFullscreenElement){await(document.exitFullscreen||document.webkitExitFullscreen)?.call(document)}else{const el=document.documentElement;await(el.requestFullscreen||el.webkitRequestFullscreen)?.call(el)}}catch{}});
document.addEventListener('fullscreenchange',syncFullscreen);document.addEventListener('webkitfullscreenchange',syncFullscreen);
window.addEventListener('popstate',()=>{state=readState();render()});
async function refreshStats(){
  try{stats=await FJ.summary(url,activityIds);unavailable=false}catch{unavailable=true}
  if(state.vue==='catalogue'&&['rating','starts'].includes(state.tri)) results();
}
render();refreshStats();
window.addEventListener('pageshow',evt=>{if(evt.persisted){lang=FJ.readLang();render();refreshStats()}});
