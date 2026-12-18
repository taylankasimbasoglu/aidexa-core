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
 back:'<path d="M19 12H5m6-6-6 6 6 6"/>',
 save:'<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/>',
 trash:'<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
 close:'<path d="M6 6l12 12M18 6 6 18"/>',
 check:'<path d="m5 12 5 5L20 7"/>',
 ban:'<circle cx="12" cy="12" r="8"/><path d="m6.5 6.5 11 11"/>',
 download:'<path d="M12 4v11m-5-5 5 5 5-5M5 20h14"/>',
 refresh:'<path d="M20 11a8 8 0 0 0-14.5-4.5L4 8m0-4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16m0 4v-4h-4"/>',
 filter:'<path d="M4 5h16l-6 7v6l-4 2v-8z"/>',
 // K-7 (18.12.2026): ikonsuz düğmeler için eklenen çizimler (chevron ve saat merkezi KAR-014 sözlüğüyle aynı).
 send:'<path d="M21 3 10 14"/><path d="m21 3-7 18-4-7-7-4z"/>',
 eye:'<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
 chevronLeft:'<path d="m15 5-7 7 7 7"/>',
 chevronRight:'<path d="m9 5 7 7-7 7"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/>'
};
function icon(name){const s=document.createElementNS(NS,'svg');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('class','ui-ico');s.setAttribute('aria-hidden','true');s.setAttribute('focusable','false');s.innerHTML=ICONS[name]||'';return s}
const DEFAULT_MODULE_NAME='Personel ve Organizasyon',DEFAULT_MODULE_URL='/personel',HOME_URL='/panel';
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
 const a=ACTIONS[b.dataset.ui];
 if(a){b.classList.add('ui-btn','btn-'+a.variant);if(!b.querySelector(':scope>.ui-ico')){if(a.iconEnd)b.append(icon(a.icon));else b.prepend(icon(a.icon))}return}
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
 const required=typeof info.r==='boolean'?info.r:control.required;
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
 btn.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();if(open&&open.btn===btn)closeHelp();else openHelp(btn,pop)});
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
 const adminPage=/^\/(personel|yenilikler\/yonetim)(\/|$)/.test(location.pathname);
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

/* ---------- DS-03 (EXA-60): ortak eylemler, çift gönderim koruması, onay, durum, sayfalama, KPI ----------
   Yalnız açıkça çağrılan veya data-ui="save|delete|cancel|approve|reject|export|refresh|filter" ile işaretlenen öğeler etkilenir.
   İstemci tarafı yetki kontrolü yalnız arayüz kolaylığıdır; asıl yetki her zaman sunucudadır.
   Metinler KAR-021 Türkçe arayüz metin standardına uyar. pending:true / PENDING listesindeki metinler için kullanıcı kararı bekleniyor
   (geçici varsayılan; karar çıkınca yalnız bu tablolar güncellenir). */
const ACTIONS={
 save:{label:'Kaydet',icon:'save',variant:'primary'},
 delete:{label:'Sil',icon:'trash',variant:'danger',confirm:{title:'Kayıt silinsin mi?',titleFor:item=>item+' silinsin mi?',message:'Bu işlem geri alınamaz.',confirmText:'Sil'}},
 cancel:{label:'Vazgeç',icon:'close',variant:'secondary'},
 approve:{label:'Onayla',icon:'check',variant:'primary',pending:true},
 reject:{label:'Reddet',icon:'ban',variant:'danger',pending:true,confirm:{title:'Kayıt reddedilsin mi?',titleFor:item=>item+' reddedilsin mi?',message:'',confirmText:'Reddet'}},
 export:{label:'Dışa aktar',icon:'download',variant:'secondary',pending:true},
 refresh:{label:'Yenile',icon:'refresh',variant:'secondary',pending:true},
 filter:{label:'Filtrele',icon:'filter',variant:'secondary',pending:true},
 // K-7 (18.12.2026): yalnız ikon + görünüm türü; düğme metni sayfadaki mevcut metindir.
 send:{label:'Gönder',icon:'send',variant:'primary'},
 view:{label:'Ayrıntı',icon:'eye',variant:'secondary'},
 prev:{label:'Önceki',icon:'chevronLeft',variant:'secondary'},
 next:{label:'Sonraki',icon:'chevronRight',variant:'secondary',iconEnd:true},
 schedule:{label:'Sonra yayınla',icon:'clock',variant:'secondary'}
};
const TEXT={loading:'Yükleniyor…',empty:'Kayıt bulunamadı.',error:'İşlem tamamlanamadı. Bağlantınızı kontrol edip tekrar deneyin.',retry:'Tekrar dene',busy:'İşleniyor…',denied:'Bu işlem için yetkiniz yok.',prev:'Önceki',next:'Sonraki',page:'Sayfa',pager:'Sayfalama',confirmTitle:'Onay',confirm:'Onayla',cancel:'Vazgeç'};
// KAR-021 "karar bekliyor": bu TEXT anahtarlarının nihai cümleleri henüz onaylanmadı (mevcut ekran metinleriyle aynı geçici değerler).
const PENDING=['loading','empty','error','retry','busy','denied','confirmTitle','confirm'];
const running=new WeakSet();
function isDenied(el){return !!el&&el.dataset&&el.dataset.uiDenied==='true'}
/* Yetki: allowed=false ise öğe varsayılan olarak gizlenir; mode:'disable' ile görünür ama devre dışı kalır ve nedeni okunur. */
function permit(el,allowed,{mode='hide',reason=TEXT.denied}={}){
 if(allowed){if(el.dataset.uiDenied==='true'){delete el.dataset.uiDenied;if(el.dataset.uiDeniedHidden){el.hidden=false;delete el.dataset.uiDeniedHidden}if(el.dataset.uiDeniedDisabled){el.disabled=false;delete el.dataset.uiDeniedDisabled}if(el.dataset.uiDeniedTitle!==undefined){if(el.dataset.uiDeniedTitle)el.title=el.dataset.uiDeniedTitle;else el.removeAttribute('title');delete el.dataset.uiDeniedTitle}el.removeAttribute('aria-disabled')}return el}
 if(el.dataset.uiDenied==='true')return el;
 el.dataset.uiDenied='true';
 if(mode==='disable'){if('disabled' in el&&!el.disabled){el.disabled=true;el.dataset.uiDeniedDisabled='1'}el.setAttribute('aria-disabled','true');el.dataset.uiDeniedTitle=el.getAttribute('title')||'';el.title=reason}
 else if(!el.hidden){el.hidden=true;el.dataset.uiDeniedHidden='1'}
 return el;
}
/* Çift gönderim koruması: aynı öğe (düğme/form) için iş sürerken ikinci çağrı yok sayılır (undefined döner).
   Süre boyunca aria-busy=true; düğmeler (form ise tüm gönder düğmeleri) devre dışı kalır, sonra önceki hâline döner. */
async function guard(el,fn,{busyText=null,busyTarget=null,lock=[]}={}){
 if(!el)return fn();
 if(running.has(el)||isDenied(el))return undefined;
 running.add(el);
 const own=el.tagName==='FORM'?[...el.querySelectorAll('button[type=submit],button:not([type]),input[type=submit]')]:[el];
 const targets=[...new Set([...own,...lock])].filter(x=>x&&'disabled' in x),prev=targets.map(x=>x.disabled);
 const bt=busyTarget||(el.tagName==='BUTTON'?el:null);let label=null,labelText=null;
 if(busyText&&bt){label=[...bt.childNodes].find(x=>x.nodeType===3&&x.data.trim());if(label){labelText=label.data;label.data=busyText}}
 el.setAttribute('aria-busy','true');for(const x of targets)x.disabled=true;
 try{return await fn()}
 finally{running.delete(el);el.removeAttribute('aria-busy');targets.forEach((x,i)=>{if(!x.dataset.uiDeniedDisabled)x.disabled=prev[i]});if(label)label.data=labelText}
}
function report(el,e,onError){if(onError)return onError(e);el.dispatchEvent(new CustomEvent('aidexa-ui-error',{bubbles:true,detail:e}))}
/* Form: gönderim tarayıcı doğrulamasından sonra tek kez çalışır; hata varsa onError'a, yoksa formun durum alanına yazılır. */
function bindForm(form,handler,{onError=null,busyText=null}={}){
 form.addEventListener('submit',ev=>{
  ev.preventDefault();
  const sub=ev.submitter&&form.contains(ev.submitter)?ev.submitter:form.querySelector('button[type=submit],button:not([type]),input[type=submit]');
  const box=form.querySelector(':scope>.ui-state[data-ui-form-error]');if(box&&!running.has(form))state(box,'clear');
  guard(form,()=>handler(new FormData(form),ev),{busyText,busyTarget:sub&&sub.tagName==='BUTTON'?sub:null}).catch(e=>{if(onError)onError(e);else state(errorBox(form),'error',{text:e&&e.message||TEXT.error})});
 });
 return form;
}
function errorBox(form){let p=form.querySelector(':scope>.ui-state[data-ui-form-error]');if(!p){p=document.createElement('p');p.className='ui-state';p.dataset.uiFormError='1';form.append(p)}return p}
/* Genel modal pencere (<dialog>): Esc ve Vazgeç kapatır, odak pencere içinde kalır ve kapanınca önceki öğeye döner. */
function dialog({title=TEXT.confirmTitle,body='',actions=[]}={}){
 return new Promise(resolve=>{
  const back=document.activeElement,d=document.createElement('dialog');d.className='ui-dialog';
  const id='ui-dlg-'+(++seq),h=document.createElement('h2');h.id=id+'-t';h.textContent=title;d.setAttribute('aria-labelledby',h.id);
  const msg=document.createElement('div');msg.className='ui-dialog-body';msg.id=id+'-b';if(body instanceof Node)msg.append(body);else msg.textContent=String(body??'');if(msg.textContent.trim()||msg.children.length)d.setAttribute('aria-describedby',msg.id);else msg.hidden=true;
  const bar=document.createElement('div');bar.className='ui-dialog-actions';
  let done=false;
  const finish=v=>{if(done)return;done=true;if(d.open)d.close();d.remove();if(back&&back.isConnected&&typeof back.focus==='function')back.focus();resolve(v)};
  let focusBtn=null;
  for(const a of actions){
   const b=button(a.kind||'cancel',{label:a.label});b.dataset.uiValue=String(a.value);
   b.addEventListener('click',()=>finish(a.value));bar.append(b);if(a.focus)focusBtn=b;
  }
  d.addEventListener('cancel',e=>{e.preventDefault();finish(null)});
  d.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();finish(null)}});
  d.append(h,msg,bar);document.body.append(d);
  if(typeof d.showModal==='function')d.showModal();else d.setAttribute('open','');
  (focusBtn||bar.querySelector('button'))?.focus();
 });
}
/* Onay: true/false döner. Tehlikeli eylemlerde varsayılan odak Vazgeç düğmesindedir. */
async function confirmAction({title=TEXT.confirmTitle,message='',confirmText=TEXT.confirm,cancelText=TEXT.cancel,danger=false}={}){
 if(typeof HTMLDialogElement==='undefined')return window.confirm([title,message].filter(Boolean).join('\n'));
 const v=await dialog({title,body:message,actions:[{kind:'cancel',label:cancelText,value:false,focus:danger},{kind:danger?'delete':'approve',label:confirmText,value:true,focus:!danger}]});
 return v===true;
}
/* Eylem düğmesi fabrikası: tür, Türkçe varsayılan metin, ikon; onClick çift gönderime karşı korunur; delete/reject önce onay ister. */
function button(kind,{label=null,onClick=null,onError=null,confirm=undefined,allowed=true,deniedMode='hide',deniedReason=TEXT.denied,busyText=null,type='button'}={}){
 const a=ACTIONS[kind];if(!a)throw new Error('Bilinmeyen eylem: '+kind);
 const b=document.createElement('button');b.type=type;b.dataset.ui=kind;b.append(document.createTextNode(label||a.label));decorateButton(b);
 const ask=confirm===undefined?a.confirm:confirm;
 if(onClick)b.addEventListener('click',ev=>{
  guard(b,async()=>{
   if(ask){const c=typeof ask==='object'?ask:{};if(!await confirmAction({title:c.title||(c.item&&a.confirm?.titleFor?a.confirm.titleFor(c.item):a.confirm?.title)||TEXT.confirmTitle,message:c.message||a.confirm?.message||'',confirmText:c.confirmText||label||a.label,danger:a.variant==='danger'}))return false}
   return onClick(ev);
  },{busyText}).catch(e=>report(b,e,onError)).finally(()=>{if(b.isConnected&&!b.disabled&&(!document.activeElement||document.activeElement===document.body))b.focus()});
 });
 if(!allowed)permit(b,false,{mode:deniedMode,reason:deniedReason});
 return b;
}
/* Durum alanı: loading | empty | error | clear. Hata role=alert, diğerleri role=status (canlı bölge). */
function state(target,kind,{text=null,onRetry=null,region=null}={}){
 target.classList.add('ui-state');
 if(region){region.classList.add('ui-busy-region');if(kind==='loading')region.setAttribute('aria-busy','true');else region.removeAttribute('aria-busy')}
 if(kind==='clear'||!kind){delete target.dataset.uiState;target.replaceChildren();target.setAttribute('role','status');return target}
 target.dataset.uiState=kind;target.setAttribute('role',kind==='error'?'alert':'status');
 target.replaceChildren(document.createTextNode(text||TEXT[kind]||''));
 if(kind==='error'&&onRetry){const r=button('refresh',{label:TEXT.retry,onClick:onRetry});target.append(r)}
 return target;
}
/* Sayfalama: mevcut modüllerdeki "Önceki · Sayfa n · Sonraki" yapısıyla aynı işaretleme; değişim sırasında çift tıklama korunur. */
function pager({page=1,hasMore=false,total=null,onChange=null,label=TEXT.pager}={}){
 const nav=document.createElement('nav');nav.className='pager ui-pager';nav.setAttribute('aria-label',label);
 const prev=document.createElement('button'),info=document.createElement('span'),next=document.createElement('button');
 prev.type=next.type='button';prev.textContent=TEXT.prev;next.textContent=TEXT.next;info.setAttribute('aria-live','polite');info.className='ui-pager-info';
 nav.append(prev,info,next);
 const st={page,hasMore,total};
 const draw=()=>{info.textContent=TEXT.page+' '+st.page+(st.total?' / '+st.total:'');prev.disabled=st.page<=1;next.disabled=st.total?st.page>=st.total:!st.hasMore};
 const go=async(d,btn)=>{const to=st.page+d;if(to<1||(d>0&&next.disabled)||(d<0&&prev.disabled))return;
  try{await guard(nav,async()=>{const r=onChange?await onChange(to):undefined;if(r!==false)st.page=to},{lock:[prev,next]})}catch(e){report(nav,e,null)}draw();if(btn.disabled)(btn===prev?next:prev).focus()};
 prev.addEventListener('click',()=>go(-1,prev));next.addEventListener('click',()=>go(1,next));
 nav.update=o=>{Object.assign(st,o||{});draw();return nav};
 nav.state=()=>({...st});
 draw();return nav;
}
/* KPI göstergesi: modüldeki .metric görünümüyle aynı yapı (etiket, güçlü değer, isteğe bağlı açıklama). */
function kpi({label,value,hint=null,cls='metric'}={}){
 const d=document.createElement('div');d.className=(cls?cls+' ':'')+'ui-kpi';d.setAttribute('role','group');d.setAttribute('aria-label',label);
 const l=document.createElement('span');l.textContent=label;const v=document.createElement('strong');v.textContent=value==null||value===''?'—':String(value);d.append(l,v);
 if(hint){const h=document.createElement('small');h.textContent=hint;d.append(h)}
 return d;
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
window.AidexaUI={icon,ICONS,enhance,closeHelp,ACTIONS,TEXT,PENDING,button,guard,bindForm,permit,confirm:confirmAction,dialog,state,pager,kpi};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
})();
