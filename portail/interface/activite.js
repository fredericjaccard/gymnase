(() => {
  const {activity:a, config, references}=window.FJ_ACTIVITY;
  const url=FJ.endpoint(config);
  const labels={
    fr:{goal:'Objectif',pass:'Pour vérifier votre réussite',related:'Retrouver des activités sur cet objectif',plan:'Repère du plan d’études',rating:'Cette activité vous a-t-elle aidé à atteindre son objectif ?',local:'Avis sur cet appareil',group:'Avis du catalogue',ok:'Votre avis a été enregistré.',error:'Enregistrement indisponible. Réessayez.',star:'sur 5'},
    en:{goal:'Learning goal',pass:'How to check your work',related:'Find activities for this objective',plan:'Curriculum link',rating:'Did this activity help you reach its learning goal?',local:'Rating on this device',group:'Catalogue rating',ok:'Your rating has been saved.',error:'Unable to save your rating. Please try again.',star:'out of 5'}
  };
  const details=document.createElement('details'); details.className='fj-objectifs';
  const summary=document.createElement('summary'), goal=document.createElement('span'); summary.append(goal);details.append(summary);
  const pass=document.createElement('p'), rep=document.createElement('p'), related=document.createElement('p');
  rep.className='fj-repere'; details.append(pass,rep,related);
  const head=document.querySelector('header, .topbar') || document.querySelector('h1');
  if(head) head.after(details); else document.body.prepend(details);
  const panel=document.createElement('div');panel.className='fj-avis';
  const question=document.createElement('p'), stars=document.createElement('div'), note=document.createElement('small');
  stars.className='fj-stars';stars.setAttribute('role','group');note.setAttribute('role','status');
  panel.append(question,stars,note);
  const footer=document.querySelector('footer');if(footer)footer.before(panel);else document.body.append(panel);
  const buttons=[]; let value=FJ.vote(url,a.id), status='', busy=false;
  function lang(){return document.documentElement.lang.toLowerCase().startsWith('en')?'en':'fr'}
  function draw(){
    const l=lang(), t=labels[l]; const tr=v=>FJ.getText(v,l);
    goal.textContent=t.goal+' · '+tr(a.goal);pass.textContent=t.pass+' · '+tr(a.success);
    rep.replaceChildren();rep.hidden=!references.length;
    if(references.length){
      rep.append(document.createTextNode(t.plan+' · '));
      references.forEach((ref,i)=>{if(i)rep.append(' / ');const link=document.createElement('a');link.href=ref.url;link.textContent=tr(ref.title);rep.append(link)});
    }
    related.replaceChildren();
    const link=document.createElement('a');link.textContent=t.related;link.href=(config.catalogue_url||'index.html')+'?objectif='+encodeURIComponent(a.objectives[0]);related.append(link);
    question.textContent=t.rating;stars.setAttribute('aria-label',t.rating);
    buttons.forEach((btn,i)=>{btn.textContent=i+1<=value?'★':'☆';btn.setAttribute('aria-pressed',String(value===i+1));btn.setAttribute('aria-label',(i+1)+' '+t.star);btn.disabled=busy});
    note.textContent=(url?t.group:t.local)+(status?' · '+t[status]:'');
  }
  for(let i=1;i<=5;i++){
    const btn=document.createElement('button');btn.type='button';buttons.push(btn);stars.append(btn);
    btn.addEventListener('click',async()=>{if(busy)return;busy=true;status='';draw();
      try {await FJ.record(url,a.id,'rate',i);value=i;status='ok'}catch{status='error'}finally{busy=false;draw()}
    });
  }
  draw();new MutationObserver(()=>{if(FJ.readLang()!==lang())FJ.setLang(lang());draw()}).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  let counted=false, sending=false;
  async function start(event) {
    if(counted||sending||!event.isTrusted)return;
    const target=event.target instanceof Element ? event.target:null;
    if(!target || target.closest('.fj-objectifs,.fj-avis,header,footer,.topbar,a,nav,[data-fj-ignore]'))return;
    if(!target.closest('button,input,select,textarea,canvas,svg,[role="button"],[draggable="true"],[tabindex],.cell,.tile,.cardApp'))return;
    sending=true;
    try{await FJ.record(url,a.id,'launch');counted=true;for(const kind of ['click','input','change','pointerdown'])document.removeEventListener(kind,start,true)}catch{}finally{sending=false}
  }
  for(const kind of ['click','input','change','pointerdown'])document.addEventListener(kind,start,true);
})();
