'use strict';
/* AIDEXA ortak arayüz yardımcısı (CSP uyumlu, satır içi betik/stil yok).
   A-28 alan yardımı "?" · A-29 geri düğmesi + ekmek kırıntısı · A-31 Ekle/Düzenle düğme standardı.
   Yardım metinleri field-help-texts.js içindedir (window.AIDEXA_FIELD_HELP[form][alan]). */
(()=>{
if(window.AidexaUI)return;
const NS='http://www.w3.org/2000/svg';
// Paylaşılan SVG ikon kaynağı (portal ve personel ekranları aynı çizimi kullanır).
const ICONS={
 crumb:'<path d="M9 6l6 6-6 6"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',
 pencil:'<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16v4z"/><path d="m13.5 6.5 4 4"/>',
 undo:'<path d="M9 14 4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',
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
 chevronDown:'<path d="M6 9l6 6 6-6"/>',
 chevronRight:'<path d="m9 5 7 7-7 7"/>',
 help:'<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 3l-1 2m0 3h.01"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/>',
 // KAR-032 (23.12.2026, EXA-102): tablo sıralama simgesi SVG; sıralanmamış çift ok, sıralı tek ok (yön değişir).
 sortNone:'<path d="M8 9l4-4 4 4M8 15l4 4 4-4"/>',
 sortUp:'<path d="M12 19V5M6 11l6-6 6 6"/>',
 sortDown:'<path d="M12 5v14M6 13l6 6 6-6"/>'
};
function icon(name){const s=document.createElementNS(NS,'svg');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('class','ui-ico');s.setAttribute('aria-hidden','true');s.setAttribute('focusable','false');s.innerHTML=ICONS[name]||'';return s}
const DEFAULT_MODULE_NAME='Bilgi ve Haber Tanımları',DEFAULT_MODULE_URL='/kaynak-yonetimi',HOME_URL='/panel';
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
 // Modal <dialog> içinde açılan formlarda açılır pencere de dialog içinde olmalı (üst katman).
 const {btn,pop}=helpButton(head,control,info,required,name,id,label.closest('dialog')||document.body);
 registry.set(btn,pop);
}
/* "?" düğmesi + açılır pencere (A-28). addHelp ve DS-03 field() ortak kullanır. */
function helpButton(head,control,info,required,name,id,host){
 const btn=document.createElement('button');
 btn.type='button';btn.className='fh-btn';btn.append(icon('help'));btn.setAttribute('aria-label',name+' hakkında yardım');btn.setAttribute('aria-expanded','false');btn.setAttribute('aria-controls',id);
 const pop=buildPopover(info,required,id);
 host.append(pop);
 head.append(btn);
 control.setAttribute('aria-describedby',[control.getAttribute('aria-describedby'),id].filter(Boolean).join(' '));
 btn.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();if(open&&open.btn===btn)closeHelp();else openHelp(btn,pop)});
 return {btn,pop};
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
 for(const [text,href] of items){const li=document.createElement('li');if(ol.firstChild)li.append(icon('crumb'));if(href)li.append(crumbLink(text,href));else{const s=document.createElement('span');s.textContent=text;s.setAttribute('aria-current','page');li.append(s)}ol.append(li)}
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
const TEXT={loading:'Yükleniyor…',empty:'Kayıt bulunamadı.',error:'İşlem tamamlanamadı. Bağlantınızı kontrol edip tekrar deneyin.',retry:'Tekrar dene',busy:'İşleniyor…',denied:'Bu işlem için yetkiniz yok.',prev:'Önceki',next:'Sonraki',page:'Sayfa',pager:'Sayfalama',confirmTitle:'Onay',confirm:'Onayla',cancel:'Vazgeç',
 requiredNote:'Yalnız * işaretli alanlar zorunludur.',required:'Bu alan zorunludur.'};
// KAR-021 "karar bekliyor": bu TEXT anahtarlarının nihai cümleleri henüz onaylanmadı (mevcut ekran metinleriyle aynı geçici değerler).
const PENDING=['loading','empty','error','retry','busy','denied','confirmTitle','confirm','required'];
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
 // DS-03 form alanları (.ui-field): tarayıcı balonu yerine alanın yanında hata; ilk geçersiz alan odak alır. Diğer denetimler değişmez.
 form.addEventListener('invalid',ev=>{
  const c=ev.target,w=fieldOf(c);if(!w||w.control!==c)return;
  ev.preventDefault();fieldError(w,c.validity.valueMissing?TEXT.required:c.validationMessage,{source:'client'});
  const first=[...form.elements].find(x=>x.willValidate&&!x.validity.valid);if(first===c)focusControl(c);
 },true);
 form.addEventListener('submit',ev=>{
  ev.preventDefault();
  const sub=ev.submitter&&form.contains(ev.submitter)?ev.submitter:form.querySelector('button[type=submit],button:not([type]),input[type=submit]');
  const box=form.querySelector(':scope>.ui-state[data-ui-form-error]');if(box&&!running.has(form))state(box,'clear');
  if(!running.has(form))clearFieldErrors(form);
  // Sunucu alan hataları: handler {fields:{ad:ileti}} taşıyan hata fırlatırsa alanlara yazılır ve ilk hatalı alan odak alır.
  guard(form,()=>handler(new FormData(form),ev),{busyText,busyTarget:sub&&sub.tagName==='BUTTON'?sub:null}).catch(e=>{
   const f=e&&e.fields&&typeof e.fields==='object'?e.fields:null;
   if(f)fieldErrors(form,f);
   if(onError)onError(e);else if(!f||e.message)state(errorBox(form),'error',{text:e&&e.message||TEXT.error});
  });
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
/* EXA-120: bölünmüş düğme. Sol parça ana işlemi yapar; sağdaki ok diğer seçenekleri açar (menü düğmesi deseni).
   items: [{label, icon, onClick, disabled}] ya da {group:'Başlık'}. Dönen kapta open() ve close() vardır. */
// Aç/kapat düğmesi (KAR-040): iç içe listede alt satırları açar, kapatır. Açıkken ok aşağı, kapalıyken sağa bakar; düğme dönerek geçer.
// Satırın sağ ucunda durur: satıra .ui-toggle-row verilir, düğme sona eklenir. Alt satırı olmayan satıra eklenmez.
// remember: verilirse açık/kapalı seçimi o tarayıcıda bu adla hatırlanır.
// target: açılıp kapanan öğe. onToggle(open): kalıcı seçim ya da sunucudan okuma gerekiyorsa çağıran ekranındır.
function treeToggle({label,target,open=true,onToggle=null,remember=''}={}){
 if(!label||!target)throw new TypeError('treeToggle: label ve target gerekli');
 const b=document.createElement('button');b.type='button';b.dataset.ui='toggle';b.className='ui-toggle';b.append(icon('chevronDown'));
 if(!target.id)target.id='ui-toggle-'+(++seq);b.setAttribute('aria-controls',target.id);
 const set=v=>{open=!!v;target.hidden=!open;b.setAttribute('aria-expanded',String(open));const t=label+(open?': alt listeyi kapat':': alt listeyi aç');b.setAttribute('aria-label',t);b.title=t};
 if(remember)try{const k=localStorage.getItem(remember);if(k)open=k==='1'}catch{/* seçim yalnız bu sayfada kalır */}
 b.addEventListener('click',()=>{set(!open);if(remember)try{localStorage.setItem(remember,open?'1':'0')}catch{/* yok */}if(onToggle)onToggle(open)});
 set(open);return b;
}
// Ayar aç/kapat düğmesi (KAR-043): açıkken mavi, kapalıyken kırmızı. onChange(acik): kaydetmek çağıran ekranındır.
function switchToggle({label,checked=false,disabled=false,reason='',onChange=null}={}){
 if(!label)throw new TypeError('switchToggle: label gerekli');
 const b=document.createElement('button');b.type='button';b.dataset.ui='switch';b.className='ui-switch';b.setAttribute('role','switch');b.setAttribute('aria-label',label);b.disabled=disabled;if(reason)b.title=reason;
 b.set=v=>b.setAttribute('aria-checked',String(!!v));b.on=()=>b.getAttribute('aria-checked')==='true';b.set(checked);
 b.addEventListener('click',()=>{b.set(!b.on());if(onChange)onChange(b.on())});return b;
}
// Ayar satırı: solda ad ve açıklama, sağda düğme. Kayıtlı hâlden ayrılınca "Değişti" ve "Geri al" çıkar.
// Dönen satır: set(v), on(), changed(), saved() (kaydedilince yeni hâli kayıtlı sayar).
function switchRow({label,note='',checked=false,disabled=false,reason='',onChange=null}={}){
 let kayitli=!!checked;const w=document.createElement('div'),t=document.createElement('div'),b=document.createElement('b'),m=document.createElement('span'),u=document.createElement('button');
 const bildir=()=>{const d=s.on()!==kayitli;m.hidden=u.hidden=!d};
 const s=switchToggle({label,checked,disabled,reason,onChange:v=>{bildir();if(onChange)onChange(v)}});
 w.className='ui-switch-row';t.className='ui-switch-text';b.textContent=label;m.className='ui-switch-mark';m.textContent='Değişti';
 u.type='button';u.dataset.ui='switch-undo';u.className='ui-switch-undo';u.append(icon('undo'),'Geri al');u.setAttribute('aria-label',label+': geri al');
 u.addEventListener('click',()=>{s.set(kayitli);s.focus();bildir();if(onChange)onChange(kayitli)});
 t.append(b,m);if(note){const n=document.createElement('small');n.textContent=note;t.append(n)}
 w.append(t,u,s);w.set=v=>{s.set(v);bildir()};w.on=s.on;w.changed=()=>s.on()!==kayitli;w.saved=()=>{kayitli=s.on();bildir()};bildir();return w;
}
function splitButton({label,icon:ico='plus',onClick=null,items=[],menuLabel='Diğer seçenekler',onError=null,busyText=null,allowed=true,deniedMode='hide',deniedReason=TEXT.denied}={}){
 if(!label)throw new Error('Düğme metni gerekli');
 const w=document.createElement('div');w.className='ui-split';
 const make=()=>{const b=document.createElement('button');b.type='button';b.dataset.ui='split';b.className='ui-btn btn-primary';return b};
 const main=make(),arrow=make(),menu=document.createElement('div');
 main.append(icon(ico),document.createTextNode(label));main.classList.add('ui-split-main');
 arrow.append(icon('chevronDown'));arrow.classList.add('ui-split-arrow');arrow.setAttribute('aria-label',menuLabel);arrow.title=menuLabel;
 menu.className='ui-split-menu';menu.id='ui-split-'+(++seq);menu.hidden=true;menu.setAttribute('role','menu');menu.setAttribute('aria-label',menuLabel);
 arrow.setAttribute('aria-haspopup','menu');arrow.setAttribute('aria-expanded','false');arrow.setAttribute('aria-controls',menu.id);
 const run=(b,fn,ev)=>guard(b,async()=>fn(ev),{busyText:b===main?busyText:null,lock:[main,arrow]}).catch(e=>report(b,e,onError));
 const list=()=>[...menu.querySelectorAll('[role=menuitem]:not(:disabled)')];
 const outside=e=>{if(!w.contains(e.target))close(false)};
 function close(focus=true){if(menu.hidden)return;menu.hidden=true;arrow.setAttribute('aria-expanded','false');document.removeEventListener('pointerdown',outside,true);if(focus)arrow.focus()}
 function open(last=false){
  if(arrow.disabled||isDenied(w))return;
  menu.hidden=false;arrow.setAttribute('aria-expanded','true');document.addEventListener('pointerdown',outside,true);
  // Düğmenin solundan hizalı açılır; sağda yer yoksa sağa yaslanır (üst çubuk, dar ekran).
  menu.classList.remove('ui-split-right');if(menu.getBoundingClientRect().right>document.documentElement.clientWidth-8)menu.classList.add('ui-split-right');
  const l=list();(last?l[l.length-1]:l[0])?.focus();
 }
 for(const it of items){
  if(it.group){const g=document.createElement('div');g.className='ui-split-group';g.setAttribute('role','presentation');g.textContent=it.group;menu.append(g);continue}
  const b=document.createElement('button');b.type='button';b.dataset.ui='split';b.setAttribute('role','menuitem');b.tabIndex=-1;b.disabled=!!it.disabled;
  b.append(icon(it.icon||'chevronRight'),document.createTextNode(it.label));
  b.addEventListener('click',ev=>{close();if(it.onClick)run(arrow,it.onClick,ev)});menu.append(b);
 }
 if(onClick)main.addEventListener('click',ev=>{close(false);run(main,onClick,ev)});
 arrow.addEventListener('click',()=>menu.hidden?open():close());
 arrow.addEventListener('keydown',e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();open(e.key==='ArrowUp')}});
 menu.addEventListener('keydown',e=>{
  const l=list(),i=l.indexOf(document.activeElement),go={ArrowDown:(i+1)%l.length,ArrowUp:(i-1+l.length)%l.length,Home:0,End:l.length-1}[e.key];
  if(go!==undefined){e.preventDefault();l[go]?.focus()}
  else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close()}
  else if(e.key==='Tab')close(false);
 });
 w.append(main,arrow,menu);w.open=()=>open();w.close=()=>close();
 if(!allowed){permit(w,false,{mode:deniedMode,reason:deniedReason});if(deniedMode==='disable')for(const b of [main,arrow])permit(b,false,{mode:'disable',reason:deniedReason})}
 return w;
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
/* Sayfalama simgeleri: ortak sözlük (window.AIDX_ICONS) varsa oradan, yoksa ui-kit ICONS'tan. Simge aria-hidden; ad metni değişmez. */
function pagerIcon(sharedName,localName){
 if(window.AIDX_ICONS&&typeof window.AIDX_ICONS.icon==='function'){
  const d=new DOMParser().parseFromString(window.AIDX_ICONS.icon(sharedName),'image/svg+xml').documentElement;
  const s=document.importNode(d,true);s.setAttribute('class','ui-ico');s.setAttribute('focusable','false');s.setAttribute('aria-hidden','true');return s;
 }
 return icon(localName);
}
/* Sayfalama: mevcut modüllerdeki "Önceki · Sayfa n · Sonraki" yapısıyla aynı işaretleme; değişim sırasında çift tıklama korunur. */
function pager({page=1,hasMore=false,total=null,onChange=null,label=TEXT.pager}={}){
 const nav=document.createElement('nav');nav.className='pager ui-pager';nav.setAttribute('aria-label',label);
 const prev=document.createElement('button'),info=document.createElement('span'),next=document.createElement('button');
 prev.type=next.type='button';prev.textContent=TEXT.prev;next.textContent=TEXT.next;
 // Oklar (EXA-62, 20.12.2026): ortak sözlükte chevron-left/right varsa onlar; yoksa ui-kit'in kendi chevron simgesi.
 prev.prepend(pagerIcon('chevron-left','chevronLeft'));next.append(pagerIcon('chevron-right','chevronRight'));info.setAttribute('aria-live','polite');info.className='ui-pager-info';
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

/* ---------- DS-03 (EXA-60) ikinci dilim: tablo ve form alanı ----------
   Yalnız AidexaUI.table / AidexaUI.field ile oluşturulan öğeler etkilenir (sınıflar ui-table, ui-field). Mevcut tablolar ve etiketler değişmez. */
const collator=typeof Intl!=='undefined'?new Intl.Collator('tr',{numeric:true,sensitivity:'base'}):null;
function cmp(a,b){
 const na=a==null||a==='',nb=b==null||b==='';if(na||nb)return na&&nb?0:na?1:-1;   // boş değerler her yönde sonda
 if(typeof a==='number'&&typeof b==='number')return a-b;
 return collator?collator.compare(String(a),String(b)):String(a).localeCompare(String(b));
}
function cellContent(td,v){if(v instanceof Node)td.append(v);else if(Array.isArray(v))td.append(...v.map(x=>x instanceof Node?x:document.createTextNode(String(x??''))));else td.textContent=v==null?'':String(v)}
/* Tablo: gerçek <table>, <caption>, <th scope=col>; yatay kaydırmalı sarmal taşınca klavyeyle odaklanır ve başlıkla adlandırılır.
   columns: [{key,label,align:'start'|'center'|'end',numeric,actions,format(value,row),sortable,sortValue(row)}]
   sort: {key,dir:'asc'|'desc'}; onSort({key,dir}) verilirse sıralama ona devredilir (sunucu tarafı; dizi dönerse yeni satırlar, false dönerse değişmez),
   verilmezse istemcide sıralanır. Boş/yükleniyor/hata durumu AidexaUI.state ile tablo gövdesinde tek satırda gösterilir. */
function table({caption,captionHidden=false,columns=[],rows=[],empty=null,sort=null,onSort=null,rowKey=null,cls=''}={}){
 if(!caption)throw new Error('Tablo başlığı (caption) zorunludur.');
 const id='ui-tbl-'+(++seq),wrap=document.createElement('div');wrap.className=(cls?cls+' ':'')+'ui-table';
 const t=document.createElement('table'),cap=document.createElement('caption'),thead=document.createElement('thead'),tbody=document.createElement('tbody'),hr=document.createElement('tr');
 cap.id=id+'-c';cap.textContent=caption;if(captionHidden)cap.className='ui-sr-only';
 const st={rows:[...rows],sort:sort&&sort.key?{key:sort.key,dir:sort.dir==='desc'?'desc':'asc'}:null,view:null},ths=new Map(),sortBtns=[];
 const alignCls=c=>c.numeric||c.align==='end'?'ui-num':c.align==='center'?'ui-center':'';
 for(const c of columns){
  const th=document.createElement('th');th.scope='col';th.dataset.key=c.key;
  const cl=[c.actions?'col-actions':'',alignCls(c)].filter(Boolean).join(' ');if(cl)th.className=cl;
  if(c.sortable&&!c.actions){
   const b=document.createElement('button');b.type='button';b.className='ui-sort';b.dataset.ui='sort';
   const ico=document.createElement('span');ico.className='ui-sort-ico';ico.setAttribute('aria-hidden','true');ico.append(icon('sortNone'));
   b.append(document.createTextNode(c.label??''),ico);b.addEventListener('click',()=>sortBy(c.key,b));th.append(b);sortBtns.push(b);
  }else th.textContent=c.label??'';
  ths.set(c.key,th);hr.append(th);
 }
 thead.append(hr);t.append(cap,thead,tbody);wrap.append(t);
 const drawSort=()=>{for(const [k,th] of ths){const on=st.sort&&st.sort.key===k,ico=th.querySelector('.ui-sort-ico');if(on)th.setAttribute('aria-sort',st.sort.dir==='desc'?'descending':'ascending');else th.removeAttribute('aria-sort');if(ico)ico.replaceChildren(icon(on?(st.sort.dir==='desc'?'sortDown':'sortUp'):'sortNone'))}};
 const sorted=()=>{
  if(!st.sort||onSort)return st.rows;
  const c=columns.find(x=>x.key===st.sort.key);if(!c)return st.rows;
  const val=r=>c.sortValue?c.sortValue(r):r[c.key],m=st.sort.dir==='desc'?-1:1;
  return st.rows.map((r,i)=>[r,i]).sort((x,y)=>{const a=val(x[0]),b=val(y[0]);const na=a==null||a==='',nb=b==null||b==='';if(na||nb)return na&&nb?x[1]-y[1]:na?1:-1;return m*cmp(a,b)||x[1]-y[1]}).map(x=>x[0]);
 };
 const stateRow=(kind,opts={})=>{
  const tr=document.createElement('tr'),td=document.createElement('td'),p=document.createElement('p');tr.className='ui-table-state';td.colSpan=Math.max(1,columns.length);td.append(p);tr.append(td);tbody.replaceChildren(tr);
  state(p,kind,{...opts,region:wrap});st.view=kind;
 };
 const render=()=>{
  wrap.removeAttribute('aria-busy');
  const list=sorted();if(!list.length){stateRow('empty',{text:empty});fit();return}
  const out=[];
  for(const r of list){
   const tr=document.createElement('tr');
   if(rowKey!=null){const k=typeof rowKey==='function'?rowKey(r):r[rowKey];if(k!=null)tr.dataset.key=String(k)}
   for(const c of columns){
    const td=document.createElement('td'),cl=[c.actions?'col-actions':'',alignCls(c)].filter(Boolean).join(' ');if(cl)td.className=cl;
    const v=c.format?c.format(r[c.key],r):r[c.key];
    if(c.actions){const box=document.createElement('div');box.className='actions';cellContent(box,v);td.append(box)}else cellContent(td,v);
    tr.append(td);
   }
   out.push(tr);
  }
  tbody.replaceChildren(...out);st.view='rows';fit();
 };
 // Taşma varsa sarmal odaklanabilir bölge olur (klavyeyle yatay kaydırma); taşma yoksa sekme sırasına girmez.
 const fit=()=>{
  const over=wrap.isConnected&&wrap.scrollWidth>wrap.clientWidth+1;
  if(over){wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-labelledby',cap.id)}
  else{wrap.removeAttribute('tabindex');wrap.removeAttribute('role');wrap.removeAttribute('aria-labelledby')}
 };
 if(typeof ResizeObserver==='function'){const ro=new ResizeObserver(fit);ro.observe(wrap);ro.observe(t)}
 async function sortBy(key,btn){
  const dir=st.sort&&st.sort.key===key&&st.sort.dir==='asc'?'desc':'asc';
  try{await guard(wrap,async()=>{
   if(onSort){const r=await onSort({key,dir});if(r===false)return;st.sort={key,dir};if(Array.isArray(r))st.rows=[...r]}
   else st.sort={key,dir};
   drawSort();render();
  },{lock:sortBtns})}catch(e){report(wrap,e,null)}
  if(btn.isConnected&&(!document.activeElement||document.activeElement===document.body))btn.focus();
 }
 wrap.table=t;
 wrap.update=({rows:r,sort:s,caption:c}={})=>{if(r)st.rows=[...r];if(s!==undefined)st.sort=s&&s.key?{key:s.key,dir:s.dir==='desc'?'desc':'asc'}:null;if(c)cap.textContent=c;drawSort();render();return wrap};
 wrap.state=(kind,opts={})=>{if(kind==='clear'||!kind)render();else stateRow(kind,kind==='empty'?{text:empty,...opts}:opts);return wrap};
 wrap.getState=()=>({rows:[...st.rows],sort:st.sort?{...st.sort}:null,view:st.view});
 drawSort();render();
 return wrap;
}

/* Form alanı: etiket for/id ile bağlı; zorunluysa required + görünür "*" (aria-hidden); ipucu ve hata aria-describedby ile bağlı.
   help ({t,e,r} ya da metin) veya helpKey ('form.alan', A-28 sözlüğü) verilirse etikete "?" yardım düğmesi eklenir.
   type: text|number|date|email|search|textarea|select|checkbox. select için options [{value,label,disabled}|[value,label]|metin], searchable:true → AidexaSelect. */
const FIELD_TYPES=['text','number','date','email','search','textarea','select','checkbox'];
function helpInfo(help,helpKey){
 if(help)return typeof help==='string'?{t:help}:help;
 if(!helpKey)return null;
 const i=helpKey.indexOf('.'),form=i>0?helpKey.slice(0,i):(document.body.dataset.helpForm||''),key=i>0?helpKey.slice(i+1):helpKey;
 const set=helpTexts()[form];return set&&set[key]||null;
}
function describe(control,ids){
 const cur=(control.getAttribute('aria-describedby')||'').split(/\s+/).filter(Boolean),mine=new Set(Object.values(ids.all));
 const keep=cur.filter(x=>!mine.has(x)),add=ids.on();
 const v=[...add,...keep];if(v.length)control.setAttribute('aria-describedby',v.join(' '));else control.removeAttribute('aria-describedby');
}
function field({label,name=null,type='text',required=false,help=null,helpKey=null,hint=null,error=null,options=[],value=null,checked=false,placeholder=null,searchable=false,id=null,attrs={}}={}){
 if(!label)throw new Error('Alan etiketi zorunludur.');
 if(!FIELD_TYPES.includes(type))throw new Error('Desteklenmeyen alan türü: '+type);
 const cid=id||'ui-f-'+(++seq),wrap=document.createElement('div');wrap.className='ui-field'+(type==='checkbox'?' ui-field-check':'');wrap.dataset.uiField=type;
 let control;
 if(type==='textarea'){control=document.createElement('textarea');if(value!=null)control.value=String(value)}
 else if(type==='select'){
  control=document.createElement('select');
  if(placeholder!=null){const o=document.createElement('option');o.value='';o.textContent=placeholder;control.append(o)}
  for(const x of options||[]){const o=document.createElement('option');const [v,l,d]=Array.isArray(x)?x:typeof x==='object'&&x?[x.value,x.label??x.value,x.disabled]:[x,x];o.value=String(v??'');o.textContent=String(l??'');if(d)o.disabled=true;control.append(o)}
  if(value!=null)control.value=String(value);
  if(searchable)control.dataset.searchable='';
 }else{control=document.createElement('input');control.type=type;if(type==='checkbox')control.checked=!!checked;if(value!=null)control.value=String(value)}
 control.id=cid;control.dataset.uiControl='';if(name)control.name=name;if(required)control.required=true;
 if(placeholder!=null&&type!=='select'&&type!=='checkbox')control.placeholder=placeholder;
 for(const [k,v] of Object.entries(attrs||{})){if(v===false||v==null)continue;control.setAttribute(k,v===true?'':String(v))}
 const lab=document.createElement('label');lab.htmlFor=cid;
 // Etiket içeriği tek kapta: modüllerin label{display:grid} kuralında "*" ayrı satıra düşmez.
 const head=document.createElement('span');head.className='ui-label-head';
 const txt=document.createElement('span');txt.className='ui-label-text';txt.id=cid+'-l';txt.textContent=label;head.append(txt);
 if(required){const r=document.createElement('span');r.className='ui-req';r.setAttribute('aria-hidden','true');r.textContent='*';head.append(r)}
 lab.append(head);
 const hintEl=document.createElement('p');hintEl.className='ui-hint';hintEl.id=cid+'-h';
 const errEl=document.createElement('p');errEl.className='ui-field-error';errEl.id=cid+'-e';errEl.hidden=true;
 const ids={all:{h:hintEl.id,e:errEl.id},on:()=>[hint?hintEl.id:null,errEl.hidden?null:errEl.id].filter(Boolean)};
 if(type==='checkbox')wrap.append(control,lab);else wrap.append(lab,control);
 if(hint){hintEl.textContent=hint;wrap.append(hintEl)}
 wrap.append(errEl);
 describe(control,ids);
 const info=helpInfo(help,helpKey);
 if(info){
  head.classList.add('fh-head');txt.classList.add('fh-text');lab.dataset.fh='1';
  // "?" düğmesi erişilebilir adı kirletmez (A-28 ile aynı): ad yalnız etiket metnidir.
  control.setAttribute('aria-labelledby',txt.id);
  const r=typeof info.r==='boolean'?info.r:!!required;
  const h=helpButton(head,control,info,r,label,'fh-pop-'+(++seq),wrap);
  wrap.helpButton=h.btn;
 }
 wrap.control=control;wrap._ids=ids;
 // Kullanıcı düzeltince hata kalkar (istemci hatası yalnız alan geçerli olduğunda, sunucu hatası ilk değişiklikte).
 const recheck=()=>{if(errEl.hidden)return;if(wrap.dataset.uiInvalid==='server'||control.validity.valid)fieldError(wrap,null)};
 control.addEventListener('input',recheck);control.addEventListener('change',recheck);
 if(type==='select'&&searchable){
  control.setAttribute('aria-label',label);   // AidexaSelect görünür düğmesini etiket metniyle adlandırır
  if(window.AidexaSelect)window.AidexaSelect.enhance(control);
 }
 if(error)fieldError(wrap,error);
 return wrap;
}
function fieldOf(el){if(!el)return null;const w=el.classList&&el.classList.contains('ui-field')?el:el.closest&&el.closest('.ui-field');return w&&w.control?w:null}
// AidexaSelect ile geliştirilmiş select: görünür düğme hata ve açıklama bilgisini taşır.
function syncSelect(w){
 const c=w.control;if(c.tagName!=='SELECT')return;const tr=c.closest('.ss')?.querySelector(':scope>.ss-trigger');if(!tr)return;
 const d=c.getAttribute('aria-describedby');if(d)tr.setAttribute('aria-describedby',d);else tr.removeAttribute('aria-describedby');
 if(c.getAttribute('aria-invalid')==='true')tr.setAttribute('aria-invalid','true');else tr.removeAttribute('aria-invalid');
}
/* Alan hatası: message verilirse gösterir (aria-invalid=true, aria-describedby'a eklenir); boşsa temizler. */
function fieldError(el,message,{source='server'}={}){
 const w=fieldOf(el);if(!w)return null;const c=w.control,err=w.querySelector(':scope>.ui-field-error');
 if(message){err.textContent=String(message);err.hidden=false;c.setAttribute('aria-invalid','true');w.dataset.uiInvalid=source}
 else{err.textContent='';err.hidden=true;c.removeAttribute('aria-invalid');delete w.dataset.uiInvalid}
 describe(c,w._ids);syncSelect(w);return w;
}
function clearFieldError(el){return fieldError(el,null)}
function focusControl(c){c.focus();if(c.closest('.ss')){const tr=c.closest('.ss').querySelector(':scope>.ss-trigger');if(tr&&document.activeElement!==tr)tr.focus()}}
/* Birden çok alan hatası (ör. sunucu doğrulaması): {alanAdı: ileti}. İlk hatalı alan (belge sırasıyla) odak alır. */
function fieldErrors(form,map,{focus=true}={}){
 let first=null;
 for(const [n,msg] of Object.entries(map||{})){
  const el=form.elements.namedItem(n);const c=el&&el instanceof RadioNodeList?el[0]:el;const w=fieldOf(c);
  if(!w||!msg)continue;fieldError(w,msg);
  if(!first||(first.compareDocumentPosition(w.control)&Node.DOCUMENT_POSITION_PRECEDING))first=w.control;
 }
 if(focus&&first)focusControl(first);
 return first;
}
function clearFieldErrors(form){for(const w of form.querySelectorAll('.ui-field[data-ui-invalid]'))fieldError(w,null)}
/* "Yalnız * işaretli alanlar zorunludur." notunu formun başına bir kez ekler. */
function requiredNote(form,{text=TEXT.requiredNote}={}){
 let p=form.querySelector(':scope>.ui-required-note');
 if(!p){p=document.createElement('p');p.className='ui-required-note';form.prepend(p)}
 p.textContent=text;return p;
}

/* ---------- ortak tarama ---------- */
function enhance(root=document){
 if(document.body.dataset.uiButtons!=='off')for(const b of root.querySelectorAll('button,a'))decorateButton(b);
 for(const l of root.querySelectorAll('label'))addHelp(l);
 sweepHelp();
}
let queued=false;
function schedule(){if(queued)return;queued=true;Promise.resolve().then(()=>{queued=false;enhance()})}
/* KAR-051: sabit logo bütün ekranlarda aynıdır; dosyaları portal sunar. Sayfa kendi eklediyse yeniden yüklenmez. */
function marka(){
 const T='/portal-v127/marka/';if(document.querySelector(`script[src="${T}marka.js"]`)||!document.querySelector('body>header h1'))return;
 const c=document.createElement('link'),j=document.createElement('script');c.rel='stylesheet';c.href=T+'marka.css';j.src=T+'marka.js';
 c.onload=()=>document.head.append(j);document.head.append(c);
}
function start(){
 marka();
 pageHeader();enhance();
 new MutationObserver(schedule).observe(document.body,{childList:true,subtree:true,characterData:true});
}
window.AidexaUI={icon,ICONS,enhance,closeHelp,ACTIONS,TEXT,PENDING,button,splitButton,treeToggle,switchToggle,switchRow,guard,bindForm,permit,confirm:confirmAction,dialog,state,pager,kpi,table,field,fieldError,clearFieldError,fieldErrors,clearFieldErrors,requiredNote};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
})();
