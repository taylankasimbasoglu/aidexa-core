'use strict';
/* AIDEXA ortak arayüz yardımcısı (CSP uyumlu, satır içi betik/stil yok).
   A-28 alan yardımı "?" · A-29 geri düğmesi + ekmek kırıntısı · A-31 Ekle/Düzenle düğme standardı.
   Yardım metinleri field-help-texts.js içindedir (window.AIDEXA_FIELD_HELP[form][alan]). */
(()=>{
if(window.AidexaUI)return;
const NS='http://www.w3.org/2000/svg';
// Paylaşılan SVG ikon kaynağı (portal ve personel ekranları aynı çizimi kullanır).
const ICONS={
 plus:'<path d="M12 5v14M5 12h14"/>',
 pencil:'<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16v4z"/><path d="m13.5 6.5 4 4"/>',
 back:'<path d="M19 12H5m6-6-6 6 6 6"/>'
};
function icon(name){const s=document.createElementNS(NS,'svg');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('class','ui-ico');s.setAttribute('aria-hidden','true');s.setAttribute('focusable','false');s.innerHTML=ICONS[name]||'';return s}
const DEFAULT_MODULE_NAME='Personel ve Organizasyon',DEFAULT_MODULE_URL='/panel/people-v1/admin/ui',HOME_URL='/panel';
// A-33: Personel modülü dışındaki yönetim ekranları (örn. Yenilikler) üst adımı body[data-crumb-module/-url] ile belirler (yalnız aynı kaynak yolu).
const SAFE_URL=/^\/[A-Za-z0-9._~\/-]*$/;
let MODULE_NAME=DEFAULT_MODULE_NAME,MODULE_URL=DEFAULT_MODULE_URL;

/* ---------- A-31 düğmeler ---------- */
function kindOf(b){
 const forced=b.dataset.ui;if(forced)return forced==='add'||forced==='edit'?forced:null;
 const t=(b.textContent||'').trim();
 if(/^(\+\s*)?(Yeni|Ekle)(\s|$)/.test(t))return 'add';
 if(/(^|\s)(Düzenle|düzenle|Güncelle)$/.test(t))return 'edit';
 return null;
}
function decorateButton(b){
 const k=kindOf(b);if(!k)return;
 b.classList.add('ui-btn',k==='add'?'btn-add':'btn-edit');
 const n=[...b.childNodes].find(x=>x.nodeType===3&&x.data.trim());
 if(n&&/^\s*\+\s*/.test(n.data))n.data=n.data.replace(/^\s*\+\s*/,'');
 if(!b.querySelector(':scope>.ui-ico'))b.prepend(icon(k==='add'?'plus':'pencil'));
}

/* ---------- A-28 alan yardımı ---------- */
let seq=0,open=null;const registry=new Map();
const helpTexts=()=>window.AIDEXA_FIELD_HELP||{};
function formKey(el){const f=el.closest('[data-help-form]');return f?f.dataset.helpForm:(document.body.dataset.helpForm||'')}
function lookup(label,control){
 const form=formKey(control),set=helpTexts()[form];if(!set)return null;
 const text=(label.dataset.fhText||'').trim();
 for(const k of [control.dataset.helpField,control.name,control.id,text])if(k&&set[k])return set[k];
 return null;
}
function positionPopover(pop,btn){
 const r=btn.getBoundingClientRect(),w=pop.offsetWidth,h=pop.offsetHeight,vw=window.innerWidth,vh=window.innerHeight;
 let left=Math.min(Math.max(8,r.left),Math.max(8,vw-w-8)),top=r.bottom+6;
 if(top+h>vh-8&&r.top-h-6>=8)top=r.top-h-6;
 pop.style.left=left+'px';pop.style.top=top+'px';
}
function closeHelp(returnFocus=false){
 if(!open)return;const {btn,pop}=open;open=null;pop.hidden=true;btn.setAttribute('aria-expanded','false');if(returnFocus&&btn.isConnected)btn.focus();
}
function openHelp(btn,pop){
 if(open&&open.btn!==btn)closeHelp();
 pop.hidden=false;btn.setAttribute('aria-expanded','true');open={btn,pop};positionPopover(pop,btn);
}
function buildPopover(info,required,id){
 const pop=document.createElement('div');pop.id=id;pop.className='fh-pop';pop.setAttribute('role','tooltip');pop.hidden=true;
 const what=document.createElement('p');what.className='fh-what';what.textContent=info.t;pop.append(what);
 if(info.e){const ex=document.createElement('p');ex.className='fh-example';ex.textContent='Örnek: '+info.e;pop.append(ex)}
 const rq=document.createElement('p'),tag=document.createElement('span');tag.className='fh-req';tag.dataset.required=String(required);tag.textContent=required?'Zorunlu':'İsteğe bağlı';rq.append(tag);pop.append(rq);
 return pop;
}
function addHelp(label){
 if(label.dataset.fh)return;
 const controls=label.querySelectorAll('input:not([type=hidden]),select,textarea');if(controls.length!==1)return;
 const control=controls[0];
 const textNode=[...label.childNodes].find(x=>x.nodeType===3&&x.data.trim());if(!textNode)return;
 label.dataset.fhText=textNode.data.trim();
 const info=lookup(label,control);if(!info)return;
 label.dataset.fh='1';
 const dynamicRequired=control.hasAttribute('data-help-dynamic-required');
 const required=dynamicRequired?(!control.disabled&&control.required):typeof info.r==='boolean'?info.r:control.required;
 const name=label.dataset.fhText.replace(/\s*\((isteğe bağlı|zorunlu)\)\s*$/i,'');
 const head=document.createElement('span');head.className='fh-head';textNode.replaceWith(head);
 const id='fh-pop-'+(++seq),txt=document.createElement('span');txt.id='fh-txt-'+seq;txt.className='fh-text';txt.append(textNode);head.append(txt);
 // Etiket adı yalnızca alan adıdır; "?" düğmesi erişilebilir adı kirletmez.
 if(!control.hasAttribute('aria-labelledby'))control.setAttribute('aria-labelledby',txt.id);
 const btn=document.createElement('button');
 btn.type='button';btn.className='fh-btn';btn.textContent='?';btn.setAttribute('aria-label',name+' hakkında yardım');btn.setAttribute('aria-expanded','false');btn.setAttribute('aria-controls',id);
 const pop=buildPopover(info,required,id);
 // Modal <dialog> içinde açılan formlarda açılır pencere de dialog içinde olmalı (üst katman).
 (btn.closest('dialog')||label.closest('dialog')||document.body).append(pop);
 head.append(btn);
 control.setAttribute('aria-describedby',[control.getAttribute('aria-describedby'),id].filter(Boolean).join(' '));
 registry.set(btn,pop);
 const syncRequired=()=>{if(!dynamicRequired)return;const tag=pop.querySelector('.fh-req'),required=!control.disabled&&control.required;tag.dataset.required=String(required);tag.textContent=control.disabled?'Bu işlemde kullanılmaz':required?'Zorunlu':'İsteğe bağlı'};
 if(dynamicRequired){syncRequired();control.form?.addEventListener('change',syncRequired)}
 btn.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();if(open&&open.btn===btn)closeHelp();else{syncRequired();openHelp(btn,pop)}});
}
function sweepHelp(){for(const [btn,pop] of registry)if(!btn.isConnected){if(open&&open.btn===btn)open=null;pop.remove();registry.delete(btn)}}
document.addEventListener('click',e=>{if(open&&!open.pop.contains(e.target)&&e.target!==open.btn)closeHelp()},true);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&open){e.preventDefault();e.stopPropagation();closeHelp(true)}},true);
window.addEventListener('resize',()=>{if(open)positionPopover(open.pop,open.btn)});
window.addEventListener('scroll',()=>{if(open)positionPopover(open.pop,open.btn)},true);

/* ---------- A-29 başlık: geri düğmesi + ekmek kırıntısı ---------- */
function crumbLink(text,href){const a=document.createElement('a');a.href=href;a.textContent=text;return a}
function pageHeader(){
 const b=document.body;if(b.dataset.uiHeader)return;
 const adminPage=location.pathname.includes('/admin/');
 const sub=b.dataset.crumb||(adminPage?b.dataset.crumbAdmin:'');
 const main=b.hasAttribute('data-crumb-main');
 if(b.dataset.crumbModule&&SAFE_URL.test(b.dataset.crumbModuleUrl||'')&&!(b.dataset.crumbModuleUrl||'').startsWith('//')){MODULE_NAME=b.dataset.crumbModule;MODULE_URL=b.dataset.crumbModuleUrl}
 if(!sub&&!main)return;
 const h1=document.querySelector('header h1');if(!h1)return;
 b.dataset.uiHeader='1';
 const box=h1.parentElement;
 box.querySelector('small')?.remove();
 const nav=document.createElement('nav');nav.className='ui-crumb';nav.setAttribute('aria-label','Konum');
 const ol=document.createElement('ol');
 const items=[[ 'AIDEXA Core',HOME_URL ]];
 if(main)items.push([MODULE_NAME,null]);else{items.push([MODULE_NAME,MODULE_URL]);items.push([sub,null])}
 for(const [text,href] of items){const li=document.createElement('li');if(href)li.append(crumbLink(text,href));else{const s=document.createElement('span');s.textContent=text;s.setAttribute('aria-current','page');li.append(s)}ol.append(li)}
 nav.append(ol);
 box.classList.add('ui-headcol');
 box.prepend(nav);
 if(!main){
  const row=document.createElement('div');row.className='ui-titlerow';
  const back=document.createElement('a');back.className='ui-back';back.href=MODULE_URL;back.title=MODULE_NAME+' ana sayfasına dön';
  back.append(icon('back'),document.createTextNode(MODULE_NAME));
  h1.replaceWith(row);row.append(back,h1);
  const old=document.getElementById('back');if(old)old.hidden=true;
 }
}

/* ---------- ortak tarama ---------- */
function enhance(root=document){
 if(document.body.dataset.uiButtons!=='off')for(const b of root.querySelectorAll('button,a'))decorateButton(b);
 for(const l of root.querySelectorAll('label'))addHelp(l);
 sweepHelp();
}
let queued=false;
function schedule(){if(queued)return;queued=true;Promise.resolve().then(()=>{queued=false;enhance()})}
function start(){
 pageHeader();enhance();
 new MutationObserver(schedule).observe(document.body,{childList:true,subtree:true,characterData:true});
}
window.AidexaUI={icon,ICONS,enhance,closeHelp};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
})();
