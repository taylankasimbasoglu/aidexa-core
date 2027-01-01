'use strict';
/* AIDEXA ortak aranabilir seçim bileşeni (A-32). Yerel <select> üzerine kademeli geliştirme:
   - 8'den fazla seçeneği olan her açılır liste (veya data-searchable) otomatik aranabilir olur; yerel select gerçek değer kaynağı olarak kalır
     (form gönderimi, change olayları ve mevcut testler değişmez).
   - Açılınca üstte arama kutusu, anında süzme (Türkçe ve büyük/küçük harf duyarsız, alt dize, eşleşme vurgulu), ok tuşları + Enter, Esc ile kapanma.
   - optgroup başlıkları korunur; <select multiple> için kaldırma düğmeli çip gösterimi.
   - data-ss-addable: eklenebilir listeler için altta “…” listede yoksa ekle satırı; AidexaSelect.onAdd(select, async (metin, grupOptgroup)=>({value,label})).
   ARIA: combobox (arama kutusu) + listbox + option; CSP uyumlu (satır içi betik/stil yok). */
(()=>{
if(window.AidexaSelect)return;
const THRESHOLD=8;
const fold=s=>String(s??'').toLocaleLowerCase('tr');
let uid=0,openCtl=null;
const adders=new WeakMap(),ctls=new WeakMap();
/* KAR-066: simgeler kütüphanedeki SVG çizimleridir. */
const svgOf=(c,d)=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg');for(const [k,v] of Object.entries({viewBox:'0 0 24 24',class:c,'aria-hidden':'true',focusable:'false'}))s.setAttribute(k,v);s.innerHTML=d;return s};
const mk=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e};

function labelText(sel){
 // Erişilebilir ad: select'in aria-label'ı ya da sarmalayan etiketin metni (DOM değiştirilmez).
 const aria=sel.getAttribute('aria-label');if(aria)return aria;
 const label=sel.closest('label');if(!label)return '';
 const fh=label.querySelector('.fh-text');if(fh)return fh.textContent.trim();
 const node=[...label.childNodes].find(x=>x.nodeType===3&&x.data.trim());return node?node.data.trim():'';
}
function entries(sel){
 const out=[];
 for(const ch of sel.children){
  if(ch.tagName==='OPTGROUP'){out.push({kind:'group',label:ch.label,el:ch});for(const o of ch.children)if(o.tagName==='OPTION')out.push({kind:'option',el:o,group:ch.label})}
  else if(ch.tagName==='OPTION')out.push({kind:'option',el:ch,group:null});
 }
 return out;
}
function highlight(parent,text,q){
 const i=q?fold(text).indexOf(q):-1;
 if(i<0||fold(text).length!==text.length){parent.append(document.createTextNode(text));return}
 parent.append(document.createTextNode(text.slice(0,i)));
 parent.append(mk('mark','ss-mark',text.slice(i,i+q.length)));
 parent.append(document.createTextNode(text.slice(i+q.length)));
}

/* data-ss-sort: eklenen seçenek Türkçe alfabetik konuma yerleşir (Python tarafı titles.tr_sort_key ile aynı sıralama: harf olmayanlar önce, sonra a b c ç d … ı i j … ö … ş … ü … z). */
const TR_ORDER='abcçdefgğhıijklmnoöpqrsştuüvwxyz',TR_UP='ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ';
function trKey(s){return [...String(s).trim().replace(/\s+/g,' ')].map(ch=>{const i=TR_UP.indexOf(ch),c=i>=0?TR_ORDER[i]:ch,k=TR_ORDER.indexOf(c);return k>=0?1000+k:c.codePointAt(0)})}
function trCompare(a,b){const x=trKey(a),y=trKey(b);for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length}
function sortHost(host){const opts=[...host.children].filter(o=>o.tagName==='OPTION'&&o.value!=='');opts.sort((a,b)=>trCompare(a.dataset.name||a.text,b.dataset.name||b.text));for(const o of opts)host.append(o)}

class Ctl{
 constructor(sel){
  this.sel=sel;this.multi=sel.multiple;this.id='ss-'+(++uid);this.q='';this.active=-1;this.visible=[];this.adding=null;
  const wrap=mk('div','ss');sel.before(wrap);wrap.append(sel);this.wrap=wrap;
  sel.classList.add('ss-native');sel.tabIndex=-1;sel.setAttribute('aria-hidden','true');
  if(this.multi){this.chips=mk('div','ss-chips');wrap.append(this.chips)}
  const t=this.trigger=mk('button','ss-trigger');t.type='button';t.setAttribute('aria-haspopup','listbox');t.setAttribute('aria-expanded','false');t.setAttribute('aria-controls',this.id+'-pop');
  const lt=labelText(sel);if(lt)t.setAttribute('aria-label',lt);
  this.tText=mk('span','ss-ttext');const cv=document.createElementNS('http://www.w3.org/2000/svg','svg');cv.setAttribute('viewBox','0 0 24 24');cv.setAttribute('class','ss-caret');cv.setAttribute('aria-hidden','true');cv.setAttribute('focusable','false');cv.innerHTML='<path d="m5 9 7 7 7-7"/>';t.append(this.tText,cv);
  wrap.append(t);
  const pop=this.pop=mk('div','ss-pop');pop.id=this.id+'-pop';pop.hidden=true;
  const s=this.search=mk('input','ss-search');s.type='text';s.autocomplete='off';s.setAttribute('role','combobox');s.setAttribute('aria-autocomplete','list');s.setAttribute('aria-expanded','true');s.setAttribute('aria-controls',this.id+'-list');s.setAttribute('aria-label','Listede ara');s.placeholder='Ara…';
  const ul=this.list=mk('ul','ss-list');ul.id=this.id+'-list';ul.setAttribute('role','listbox');if(this.multi)ul.setAttribute('aria-multiselectable','true');
  if(lt)ul.setAttribute('aria-label',lt);
  this.status=mk('p','ss-status');this.status.setAttribute('role','status');
  ul.addEventListener('click',e=>e.preventDefault(),true);  // <label> içinde olduğundan tıklama gerçek select'e yönlendirilip odağı çalmasın
  pop.append(s,ul,this.status);wrap.append(pop);
  this.bind();this.refresh();
 }
 bind(){
  const {sel,trigger:t,search:s}=this;
  t.addEventListener('click',()=>this.isOpen()?this.close(true):this.open());
  t.addEventListener('keydown',e=>{
   if(['ArrowDown','ArrowUp','Enter',' '].includes(e.key)){e.preventDefault();this.open()}
   else if(e.key.length===1&&!e.ctrlKey&&!e.metaKey&&!e.altKey){e.preventDefault();this.open(e.key)}
  });
  this.wrap.addEventListener('keydown',e=>{if(e.key==='Escape'&&this.isOpen()){e.preventDefault();e.stopPropagation();this.close(true)}});
  s.addEventListener('input',()=>{this.q=fold(s.value.trim());this.adding=null;this.render(true)});
  s.addEventListener('keydown',e=>this.key(e));
  sel.addEventListener('change',()=>this.refresh());
  sel.addEventListener('focus',()=>{if(!this.internalFocus)t.focus()});  // etiket tıklaması gerçek kontrolü odaklar → görünür düğmeye yönlendir
  sel.addEventListener('invalid',()=>t.classList.add('ss-invalid'));
  new MutationObserver(()=>{this.refresh();if(this.isOpen()&&!this.adding)this.render(false)}).observe(sel,{childList:true,subtree:true,attributes:true,characterData:true});
 }
 isOpen(){return !this.pop.hidden}
 open(initial){
  if(this.trigger.disabled)return;
  if(openCtl&&openCtl!==this)openCtl.close();
  openCtl=this;this.refresh();this.pop.hidden=false;this.trigger.setAttribute('aria-expanded','true');
  this.search.value=initial||'';this.q=fold(this.search.value.trim());this.adding=null;this.render(true);this.search.focus();
 }
 close(focus=false){
  if(!this.isOpen())return;this.pop.hidden=true;this.trigger.setAttribute('aria-expanded','false');this.adding=null;if(openCtl===this)openCtl=null;
  if(focus)this.trigger.focus();
 }
 refresh(){
  const {sel}=this;this.trigger.disabled=sel.disabled;this.trigger.classList.remove('ss-invalid');
  if(this.multi){
   this.chips.replaceChildren();const chosen=[...sel.options].filter(o=>o.selected&&o.value!=='');
   for(const o of chosen){const c=mk('span','ss-chip');c.append(mk('span','ss-chip-text',o.text));const x=mk('button','ss-chip-x');x.append(svgOf('ss-i','<path d="M6 6l12 12M18 6L6 18"/>'));x.type='button';x.setAttribute('aria-label',o.text+' seçimini kaldır');x.disabled=sel.disabled;x.addEventListener('click',e=>{e.stopPropagation();o.selected=false;this.fire();this.trigger.focus()});c.append(x);this.chips.append(c)}
   this.chips.hidden=!chosen.length;
   this.tText.textContent=chosen.length?'Seçime ekle…':(sel.dataset.ssPlaceholder||'Seçiniz');this.tText.classList.toggle('ss-placeholder',!chosen.length);
  }else{
   const o=sel.selectedOptions[0];this.tText.textContent=o?o.text:'';this.tText.classList.toggle('ss-placeholder',!o||o.value==='');
  }
 }
 fire(){this.sel.dispatchEvent(new Event('input',{bubbles:true}));this.sel.dispatchEvent(new Event('change',{bubbles:true}))}
 render(resetActive){
  const q=this.q,all=entries(this.sel);this.list.replaceChildren();this.visible=[];
  let pendingGroup=null,groupHasMatch=false,lastHeader=null,n=0;
  const matches=o=>!q||fold(o.text).includes(q);
  for(const e of all){
   if(e.kind==='group'){pendingGroup=e;lastHeader=null;continue}
   const o=e.el;if(!matches(o))continue;
   if(e.group!=null&&pendingGroup&&!lastHeader){lastHeader=mk('li','ss-group',pendingGroup.label);lastHeader.setAttribute('role','presentation');this.list.append(lastHeader)}
   if(e.group==null){lastHeader=null}
   const li=mk('li','ss-opt');li.id=this.id+'-o'+(n++);li.setAttribute('role','option');li.setAttribute('aria-selected',String(o.selected&&!(this.multi&&o.value==='')));li.dataset.value=o.value;
   if(o.disabled){li.setAttribute('aria-disabled','true');li.classList.add('ss-disabled')}
   if(o.selected&&o.value!=='')li.classList.add('ss-selected');
   highlight(li,o.text,q);li.append(svgOf('ss-i ss-tik','<path d="M5 12l5 5L20 7"/>'));
   li.addEventListener('mousedown',ev=>ev.preventDefault());
   li.addEventListener('click',()=>this.choose(o));
   this.list.append(li);this.visible.push({li,o});
  }
  const addable=this.sel.dataset.ssAddable&&adders.has(this.sel)&&this.search.value.trim()&&!all.some(e=>e.kind==='option'&&fold(e.el.text.trim())===q);
  this.addRow=null;
  if(addable){const li=mk('li','ss-opt ss-add');li.id=this.id+'-add';li.setAttribute('role','option');li.setAttribute('aria-selected','false');li.textContent='“'+this.search.value.trim()+'” listede yoksa ekle';li.addEventListener('mousedown',ev=>ev.preventDefault());li.addEventListener('click',()=>this.startAdd());this.list.append(li);this.visible.push({li,add:true});this.addRow=li}
  this.status.textContent=this.visible.length?'':'Sonuç bulunamadı';
  this.status.hidden=!!this.visible.length;
  if(resetActive||this.active>=this.visible.length){const sel=this.visible.findIndex(v=>v.o&&v.o.selected&&v.o.value!=='');this.active=q?(this.visible.length?0:-1):(sel>=0?sel:(this.visible.length?0:-1))}
  this.paintActive();
 }
 paintActive(){
  this.visible.forEach((v,i)=>v.li.classList.toggle('ss-active',i===this.active));
  const cur=this.visible[this.active];
  if(cur){this.search.setAttribute('aria-activedescendant',cur.li.id);cur.li.scrollIntoView({block:'nearest'})}else this.search.removeAttribute('aria-activedescendant');
 }
 move(d){if(!this.visible.length)return;this.active=(this.active+d+this.visible.length)%this.visible.length;this.paintActive()}
 key(e){
  if(this.adding)return;
  if(e.key==='ArrowDown'){e.preventDefault();this.move(1)}
  else if(e.key==='ArrowUp'){e.preventDefault();this.move(-1)}
  else if(e.key==='Enter'){e.preventDefault();const v=this.visible[this.active];if(v){if(v.add)this.startAdd();else this.choose(v.o)}}
  else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();this.close(true)}
  else if(e.key==='Tab')this.close();
 }
 choose(o){
  if(o.disabled)return;
  if(this.multi){
   if(o.value==='')return;o.selected=!o.selected;this.fire();this.refresh();this.render(false);this.search.focus();
  }else{
   this.sel.value=o.value;this.fire();this.refresh();this.close(true);
  }
 }
 /* Eklenebilir liste: grup seçimi zorunlu (optgroup varsa), sonra kayıt eklenir ve seçilir. */
 startAdd(){
  const text=this.search.value.trim();if(!text)return;
  const groups=[...this.sel.querySelectorAll('optgroup')];
  if(!groups.length){this.finishAdd(text,null);return}
  this.adding=text;this.list.replaceChildren();this.status.hidden=true;
  const box=mk('li','ss-addpanel');box.setAttribute('role','presentation');
  const msg=mk('p',null,'“'+text+'” için '+(this.sel.dataset.ssGroupLabel||'unvan')+' grubunu seçin (zorunlu).');
  const gs=mk('select','ss-addgroup');gs.setAttribute('data-ss-skip','1');gs.setAttribute('aria-label','Grup');gs.append(new Option('Grup seçin',''));
  for(const g of groups)gs.append(new Option(g.label,g.label));
  const err=mk('p','ss-err');err.setAttribute('role','alert');err.hidden=true;
  const ok=mk('button','ss-addok','Ekle');ok.type='button';const cancel=mk('button','ss-addcancel','Vazgeç');cancel.type='button';
  ok.addEventListener('click',async()=>{
   if(!gs.value){err.textContent='Grup seçmek zorunludur.';err.hidden=false;gs.focus();return}
   ok.disabled=true;err.hidden=true;
   try{await this.finishAdd(text,groups.find(g=>g.label===gs.value))}catch(ex){err.textContent=ex.message||'Eklenemedi.';err.hidden=false;ok.disabled=false}
  });
  cancel.addEventListener('click',()=>{this.adding=null;this.render(false);this.search.focus()});
  gs.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();this.adding=null;this.render(false);this.search.focus()}});
  const row=mk('div','ss-addrow');row.append(ok,cancel);box.append(msg,gs,err,row);this.list.append(box);gs.focus();
 }
 async finishAdd(text,groupEl){
  const handler=adders.get(this.sel);if(!handler)return;
  const r=await handler(text,groupEl);
  if(!r||r.value==null)throw Error('Kayıt eklenemedi');
  let o=[...this.sel.options].find(x=>x.value===String(r.value));
  if(!o){o=new Option(r.label||text,String(r.value));
   const host=(groupEl&&[...this.sel.querySelectorAll('optgroup')].find(g=>g===groupEl||g.dataset.groupId===groupEl.dataset.groupId))||(r.groupLabel&&[...this.sel.querySelectorAll('optgroup')].find(g=>g.label===r.groupLabel))||this.sel;
   host.append(o);if(this.sel.dataset.ssSort)sortHost(host)}
  if(this.multi)o.selected=true;else this.sel.value=o.value;
  this.adding=null;this.fire();this.refresh();
  if(this.multi){this.search.value='';this.q='';this.render(true);this.search.focus()}else this.close(true);
 }
}

function eligible(sel){
 if(sel.hasAttribute('data-ss-skip')||sel.closest('.ss')||ctls.has(sel))return false;
 if(!sel.multiple&&sel.size>1)return false;
 return sel.hasAttribute('data-searchable')||sel.options.length>THRESHOLD;
}
function enhance(sel){if(!(sel instanceof HTMLSelectElement)||ctls.has(sel))return ctls.get(sel);const c=new Ctl(sel);ctls.set(sel,c);return c}
function sweep(root=document){for(const s of root.querySelectorAll('select'))if(eligible(s))enhance(s)}
document.addEventListener('click',e=>{if(openCtl&&!openCtl.wrap.contains(e.target))openCtl.close()},true);
let queued=false;
function schedule(){if(queued)return;queued=true;Promise.resolve().then(()=>{queued=false;sweep()})}
function start(){sweep();new MutationObserver(schedule).observe(document.body,{childList:true,subtree:true})}
window.AidexaSelect={enhance,sweep,onAdd(sel,fn){adders.set(sel,fn);sel.dataset.ssAddable='1';const c=ctls.get(sel);if(c&&c.isOpen())c.render(false)},THRESHOLD};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
})();
