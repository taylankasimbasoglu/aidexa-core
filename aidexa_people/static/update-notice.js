'use strict';
/* A-33: Güncelleme bildirimi (sağ altta) ve "Yenilikler" okunmamış nokta bilgisi. CSP uyumlu: harici dosya, satır içi betik/stil yok.
   Hafif uç noktayı ~5 dakikada bir yoklar (dış servis yok). Yayınlamak yalnız duyurur; bu kutu hiçbir güncellemeyi kendisi kurmaz. */
(()=>{
if(window.AidexaUpdateNotice)return;
const BASE='/panel/people-v1',POLL_MS=300000,SNOOZE_MS=3600000,RELEASES_URL='/yenilikler';
const mem={};
const store={
 get(k){try{return localStorage.getItem(k)}catch(e){return Object.prototype.hasOwnProperty.call(mem,k)?mem[k]:null}},
 set(k,v){mem[k]=v;try{localStorage.setItem(k,v)}catch(e){}}
};
const snoozeKey=key=>'aidexa-update-snooze-'+String(key||'').replace(/[^A-Za-z0-9]/g,'').slice(0,40);
function readSnooze(key,id,now){
 try{const o=JSON.parse(store.get(snoozeKey(key))||'null');
  return !!o&&o.id===id&&Number.isFinite(o.until)&&o.until>now&&o.until<=now+SNOOZE_MS+60000}catch(e){return false}
}
function writeSnooze(key,id,now){store.set(snoozeKey(key),JSON.stringify({id,until:now+SNOOZE_MS}))}

/* ---- kaydedilmemiş değişiklik ---- */
const SKIP=['hidden','button','submit','reset','search','file','password','image'];
const baseline=new Map(),extra=[];
const snap=el=>{const t=(el.type||'').toLowerCase();return t==='checkbox'||t==='radio'?String(el.checked):el.value};
const trackable=el=>el&&/^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName)&&!SKIP.includes((el.type||'').toLowerCase())&&!el.disabled&&!el.readOnly&&!el.hasAttribute('data-no-dirty');
document.addEventListener('focusin',e=>{if(trackable(e.target)&&!baseline.has(e.target))baseline.set(e.target,snap(e.target))},true);
document.addEventListener('submit',()=>baseline.clear(),true);
document.addEventListener('reset',()=>baseline.clear(),true);
function hasUnsaved(){
 for(const f of extra){try{if(f()===true)return true}catch(e){}}
 for(const [el,v] of [...baseline]){
  if(!el.isConnected){baseline.delete(el);continue}
  if(el.getClientRects().length&&snap(el)!==v)return true;
 }
 return false;
}

/* ---- kutu ---- */
let box=null,shownId=null,lastCheck=0,timer=null,csrf=null;
function ensureCss(){
 if(document.querySelector('link[data-update-notice]'))return;
 const l=document.createElement('link');l.rel='stylesheet';l.href=BASE+'/home-assets/update-notice.css';l.dataset.updateNotice='1';document.head.append(l);
}
function el(tag,cls,txt){const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e}
function remove(){if(box){box.remove();box=null}shownId=null}
async function token(){
 if(csrf)return csrf;
 const r=await fetch(BASE+'/context',{credentials:'same-origin',cache:'no-store'});
 if(!r.ok)throw Error('csrf');
 csrf=(await r.json()).csrf;return csrf;
}
async function acknowledge(id){
 try{
  const t=await token();
  await fetch(BASE+'/me/releases/read',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json','X-CSRF-Token':t},body:JSON.stringify({scope:'notice',ids:[id]})});
 }catch(e){}
}
function render(update,key){
 ensureCss();remove();
 shownId=update.id;
 box=el('section','un-box');box.setAttribute('role','status');box.setAttribute('aria-live','polite');box.setAttribute('aria-label','Yeni güncelleme yayınlandı');
 box.append(el('h2','un-title','Yeni güncelleme yayınlandı'));
 box.append(el('p','un-sub',update.title));
 const ul=el('ul','un-list');
 for(const i of update.items){const li=el('li');li.append(el('b','un-kind un-'+i.kind,i.kindLabel),document.createTextNode(' '+i.text));ul.append(li)}
 box.append(ul);
 if(update.more>0)box.append(el('p','un-more','+ '+update.more+' madde daha'));
 const msg=el('p','un-warn','Kaydedilmemiş değişiklikleriniz var. Sayfayı yenilerseniz bu değişiklikler kaybolur.');msg.hidden=true;box.append(msg);
 const link=el('a','un-link','Tümünü gör');link.href=RELEASES_URL;box.append(link);
 const row=el('div','un-actions');
 const later=el('button','un-btn un-light','Sonra');later.type='button';
 const now=el('button','un-btn un-primary','Şimdi yenile');now.type='button';
 const stay=el('button','un-btn un-light','Vazgeç');stay.type='button';stay.hidden=true;
 const force=el('button','un-btn un-primary','Yine de yenile');force.type='button';force.hidden=true;
 row.append(later,now,stay,force);box.append(row);
 later.onclick=()=>{writeSnooze(key,update.id,Date.now());remove()};
 const go=async()=>{now.disabled=force.disabled=true;await acknowledge(update.id);api.reload()};
 now.onclick=()=>{if(hasUnsaved()){msg.hidden=false;later.hidden=now.hidden=true;stay.hidden=force.hidden=false;force.focus();return}go()};
 stay.onclick=()=>{msg.hidden=true;later.hidden=now.hidden=false;stay.hidden=force.hidden=true;now.focus()};
 force.onclick=go;
 document.body.append(box);
}
async function check(){
 lastCheck=Date.now();
 let s;
 try{
  const r=await fetch(BASE+'/me/releases/status',{credentials:'same-origin',cache:'no-store'});
  if(!r.ok)return null;
  s=await r.json();
 }catch(e){return null}
 window.AidexaReleaseUnread=Number(s.unread)||0; // EXA-96: portal sonradan yüklenirse son değer uygulanır
 try{window.dispatchEvent(new CustomEvent('aidexa:release-status',{detail:{unread:Number(s.unread)||0}}))}catch(e){}
 const u=s.update;
 if(!u||typeof u.id!=='string'||!Array.isArray(u.items)){remove();return s}
 if(readSnooze(s.key,u.id,Date.now())){if(shownId===u.id)remove();return s}
 if(shownId!==u.id)render(u,s.key);
 return s;
}
function schedule(){
 clearTimeout(timer);
 timer=setTimeout(async()=>{if(!document.hidden)await check();schedule()},POLL_MS);
}
const api={check,hasUnsaved,registerDirty(fn){if(typeof fn==='function')extra.push(fn)},reload(){location.reload()},POLL_MS,SNOOZE_MS};
window.AidexaUpdateNotice=api;
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-lastCheck>60000)check()});
if(!window.AIDEXA_UPDATE_NOTICE_MANUAL){setTimeout(check,800);schedule()}
})();
