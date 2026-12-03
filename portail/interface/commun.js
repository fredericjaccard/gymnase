/* Partagé par le catalogue et les activités. Un jeton aléatoire distinct par activité. */
const FJ = (() => {
  function storage(which, method, key, value) {
    try {return window[which][method](key,value)} catch {return null}
  }
  function save(which,key,value) {
    storage(which,'setItem',key,value);
    if(storage(which,'getItem',key)!==value) throw Error('storage');
  }
  function readLang() {
    const cookie = (() => {try {return document.cookie.match(/(?:^|;\s*)fj-lang=(fr|en)(?:;|$)/)?.[1]} catch {return null}})();
    return (cookie || storage('localStorage','getItem','fj-lang')) === 'en' ? 'en' : 'fr';
  }
  function setLang(lang) {
    storage('localStorage','setItem','fj-lang',lang);
    try {
      const shared = /(^|\.)fredericjaccard\.com$/.test(location.hostname) ? ';domain=.fredericjaccard.com' : '';
      if(location.protocol !== 'file:') document.cookie='fj-lang='+lang+';path=/;max-age=31536000;SameSite=Lax'+shared;
    } catch {}
  }
  const getText = (value,lang) => value?.[lang] || value?.fr || '';
  function localData(id) {
    try {return JSON.parse(storage('localStorage','getItem','fj-v2.usage.'+id) || '{}') || {}} catch {return {}}
  }
  function day() {return new Date().toISOString().slice(0,10)}
  function cutoff() {return new Date(Date.now()-29*86400000).toISOString().slice(0,10)}
  function keyFor(id,type,which) {
    const name='fj-v2.'+type+'.'+id;
    let key=storage(which,'getItem',name);
    if (!key) {
      const buf=new Uint8Array(18);
      crypto.getRandomValues(buf);
      key=Array.from(buf,v=>v.toString(16).padStart(2,'0')).join('');
      save(which,name,key);
    }
    return key;
  }
  function endpoint(config) {
    if(location.protocol==='file:') return '';
    if(config.preview_api) return location.origin+'/api';
    return (config.stats_url||'').replace(/\/$/,'');
  }
  function summaryLocal(ids) {
    const data={};
    for(const id of ids) {
      const row=localData(id);
      const starts=Object.entries(row.days || {}).filter(([k])=>k>=cutoff()).reduce((sum,[,v])=>sum+v,0);
      data[id]={starts,votes:row.rating?1:0,average:row.rating||null};
    }
    return data;
  }
  async function summary(url,ids) {
    if(!url) return summaryLocal(ids);
    const res=await fetch(url+'/stats',{credentials:'omit',cache:'no-store'});
    if(!res.ok) throw Error('stats');
    return (await res.json()).activities;
  }
  async function record(url,id,kind,stars) {
    if(!url) {
      const row=localData(id);
      if(kind==='launch') {
        const key='fj-v2.open.'+id;
        if(storage('sessionStorage','getItem',key)) return;
        row.days=Object.fromEntries(Object.entries(row.days||{}).filter(([k])=>k>=cutoff()));
        row.days[day()]=(row.days[day()]||0)+1;
      } else {row.rating=stars}
      save('localStorage','fj-v2.usage.'+id,JSON.stringify(row));
      if(kind==='launch') storage('sessionStorage','setItem','fj-v2.open.'+id,'1');
      return;
    }
    const token=keyFor(id,kind,kind==='launch'?'sessionStorage':'localStorage');
    const payload={id,token};
    if(kind==='rate') payload.stars=stars;
    const res=await fetch(url+'/'+kind,{method:'POST',headers:{'Content-Type':'application/json'},credentials:'omit',body:JSON.stringify(payload),keepalive:true});
    if(!res.ok) throw Error('record');
    if(kind==='rate') storage('localStorage','setItem','fj-v2.vote.'+new URL(url).host+'.'+id,String(stars));
  }
  function vote(url,id) {
    return Number(url?storage('localStorage','getItem','fj-v2.vote.'+new URL(url).host+'.'+id):localData(id).rating)||0;
  }
  return {readLang,setLang,getText,endpoint,summary,record,vote};
})();
