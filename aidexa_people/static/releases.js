'use strict';
/* A-33: Yenilikler. Personel görünümü (/yenilikler) ve yönetici ekranı (/yenilikler/yonetim) aynı dosyadır.
   Yayınlamak yalnız duyurur; hiçbir kurulum/güncelleme tetiklemez. */
(()=>{
const $=id=>document.getElementById(id),root='/panel/people-v1',admin=location.pathname==='/yenilikler/yonetim';
let csrf='',notes=[],meta={running:'',modules:[],kinds:[]},editing=null,busy=false;
const STATE={draft:'Taslak',scheduled:'Zamanlandı',published:'Yayında'};
function e(tag,text,cls){const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x}
function notice(s){$('notice').textContent=s||''}
const when=s=>s?new Date(s).toLocaleString('tr-TR',{timeZone:'Europe/Istanbul',dateStyle:'medium',timeStyle:'short'}):'—';
const uid=()=>crypto.randomUUID?crypto.randomUUID():'00000000-0000-4000-8000-'+String(Math.random()).slice(2,14).padEnd(12,'0');
async function req(url,method='GET',body){
 const r=await fetch(url,{method,credentials:'same-origin',cache:'no-store',headers:body?{'Content-Type':'application/json','X-CSRF-Token':csrf}:{},body:body?JSON.stringify(body):undefined});
 if(!r.ok){let d={};try{d=await r.json()}catch(x){}throw Error(r.status===401||r.status===403?'Oturum veya yetki doğrulanamadı.':(d.error||'İşlem tamamlanamadı ('+r.status+')'))}
 return r.json();
}

/* ---------------- personel görünümü ---------------- */
function drawStaff(d){
 $('runInfo').textContent=d.running?'Çalışan sürüm: '+d.running:'';
 const box=$('notes');box.replaceChildren();
 for(const n of d.items){
  const c=e('article','','card');
  c.append(e('h2',n.title));
  const m=e('p','','meta');m.append(document.createTextNode('Sürüm '+n.appVersion+' · '+when(n.publishedAt)));
  if(!n.read)m.append(e('span','Yeni','badge-new'));
  c.append(m);
  const ul=e('ul','','items');
  for(const i of n.items){const li=e('li');li.append(e('span',i.kindLabel,'kind '+i.kind),document.createTextNode(i.text));if(i.module!=='genel')li.append(e('span',i.moduleTitle,'mod'));ul.append(li)}
  c.append(ul);box.append(c);
 }
 $('empty').hidden=d.items.length>0;
}
async function startStaff(){
 $('staff').hidden=false;
 const ctx=await req(root+'/context');csrf=ctx.csrf;
 const d=await req(root+'/me/releases');drawStaff(d);
 // Yönetici ise yönetim ekranına bağlantı (sol menü girişi kaldırıldı, EXA-96).
 req(root+'/admin/context').then(()=>{const a=$('adminLink');if(a)a.hidden=false}).catch(()=>{});
 // Liste açıldı: okundu işaretlenir (menüdeki nokta ve güncelleme kutusu kapanır). "Yeni" etiketleri bu açılış için görünür kalır.
 try{await req(root+'/me/releases/read','POST',{scope:'list'})}catch(x){}
}

/* ---------------- yönetici ---------------- */
function stateLabel(n){
 if(n.effective_status==='published')return n.status==='scheduled'?'Yayında (zamanlanmıştı)':'Yayında';
 if(n.status==='scheduled')return 'Zamanlandı: '+when(n.scheduled_at);
 return STATE.draft;
}
function drawRows(){
 $('adminRun').textContent=meta.running?'Çalışan sürüm: '+meta.running:'Çalışan sürüm bilinmiyor (güncelleme kutusu bu sürümde gösterilmez).';
 const body=$('rows');body.replaceChildren();
 for(const n of notes){
  const tr=e('tr');
  const st=e('span',stateLabel(n),'state');st.dataset.s=n.effective_status==='published'?'published':n.status;
  const td=e('td');td.append(st);
  for(const v of [n.app_version,n.title]){const c=e('td',v);tr.append(c)}
  tr.append(td,e('td',String(n.items.length)));
  const ac=e('td','','col-actions'),box=e('div','','actions');
  const add=(label,fn,ui)=>{const b=e('button',label);b.type='button';if(ui)b.dataset.ui=ui;b.onclick=fn;box.append(b);return b};
  add('Düzenle',()=>openEditor(n));
  if(n.effective_status!=='published'){
   add('Şimdi yayınla',()=>askPublishNow(n),'send');
   add('Sonra yayınla',()=>askSchedule(n),'schedule');
   if(n.status==='scheduled')add('Zamanlamayı iptal et',()=>run(()=>req(root+'/admin/releases/'+n.id+'/publish','POST',{mode:'draft',version:n.version}),'Zamanlama iptal edildi; not taslak.'),'cancel');
   if(n.status==='draft')add('Sil',()=>askDelete(n),'delete');
  }
  ac.append(box);tr.append(ac);body.append(tr);
 }
 $('adminEmpty').hidden=notes.length>0;
}
async function loadAdmin(){
 const d=await req(root+'/admin/releases');notes=d.items;meta=d;drawRows();
}
async function run(fn,okMsg){
 if(busy)return;busy=true;notice('');
 try{await fn();closePanels();await loadAdmin();notice(okMsg||'')}catch(x){notice(x.message)}finally{busy=false}
}
function closePanels(){editing=null;for(const id of ['editor','panel']){$(id).hidden=true;$(id).replaceChildren()}}
function labelled(text,control){const l=e('label');l.append(document.createTextNode(text),control);return l}
function input(name,type,val,req){const x=e('input');x.name=name;x.id=name;x.type=type;x.value=val??'';x.required=!!req;return x}

function itemRow(it){
 const row=e('div','','row');row.dataset.row='1';
 const kind=e('select');kind.name='kind';for(const k of meta.kinds)kind.append(new Option(k.title,k.key));kind.value=it.kind||'yeni';
 const mod=e('select');mod.name='module';
 const seen=new Map();
 for(const o of meta.modules){let g=o.group?seen.get(o.group):null;if(o.group&&!g){g=e('optgroup');g.label=o.group;seen.set(o.group,g);mod.append(g)}(g||mod).append(new Option(o.title,o.key))}
 mod.value=it.module||'genel';
 const txt=e('textarea');txt.name='text';txt.maxLength=500;txt.required=true;txt.value=it.text||'';
 const rm=e('button','Kaldır');rm.dataset.ui='delete';rm.type='button';rm.onclick=()=>{if(document.querySelectorAll('#editor [data-row]').length>1)row.remove();else notice('En az bir madde gerekli.')};
 row.append(labelled('Tür',kind),labelled('Modül',mod),labelled('Açıklama',txt),rm);return row;
}
function openEditor(n){
 closePanels();notice('');
 editing=n?{id:n.id,version:n.version}:{id:uid(),version:null};
 const f=$('editor');f.hidden=false;
 f.append(e('h2',n?'Notu düzenle':'Yeni not'));
 const form=e('form');
 const ver=input('appVersion','text',n?n.app_version:meta.running,true);ver.maxLength=64;
 const useRun=e('button','Çalışan sürümü kullan');useRun.dataset.ui='refresh';useRun.type='button';useRun.disabled=!meta.running;useRun.onclick=()=>{ver.value=meta.running};
 const line=e('div','','inline');line.append(labelled('Sürüm',ver),useRun);
 const title=input('title','text',n?n.title:'',true);title.maxLength=200;
 const list=e('div');list.id='itemList';
 for(const it of (n?n.items:[{}]))list.append(itemRow(it));
 const addb=e('button','Madde ekle');addb.type='button';addb.dataset.ui='add';addb.onclick=()=>list.append(itemRow({}));
 const save=e('button','Kaydet');save.dataset.ui='save';save.type='submit';save.className='primary';
 const cancel=e('button','Vazgeç');cancel.dataset.ui='cancel';cancel.type='button';cancel.onclick=closePanels;
 const acts=e('div','','formactions');acts.append(save,cancel);
 form.append(line,labelled('Başlık',title),e('h3','Maddeler'),list,addb,acts);
 form.onsubmit=ev=>{ev.preventDefault();
  const items=[...list.querySelectorAll('[data-row]')].map(r=>({kind:r.querySelector('[name=kind]').value,module:r.querySelector('[name=module]').value,text:r.querySelector('[name=text]').value}));
  run(()=>req(root+'/admin/releases/'+editing.id,'PUT',{appVersion:ver.value,title:title.value,items,version:editing.version}),'Kaydedildi.');
 };
 f.append(form);ver.focus();
}
function confirmPanel(title,text,okLabel,fn,extra,ui='send'){
 closePanels();const p=$('panel');p.hidden=false;p.append(e('h2',title),e('p',text));
 if(extra)p.append(extra);
 const ok=e('button',okLabel);ok.dataset.ui=ui;ok.type='button';ok.className='primary';ok.onclick=()=>fn(ok);
 const no=e('button','Vazgeç');no.dataset.ui='cancel';no.type='button';no.onclick=closePanels;
 const a=e('div','','formactions');a.append(ok,no);p.append(a);ok.focus();
}
function askPublishNow(n){
 confirmPanel('Şimdi yayınla','“'+n.title+'” notu yetkili tüm kullanıcılara duyurulacak. Yayınlamak yalnız duyurur; hiçbir güncellemeyi kurmaz.','Yayınla',()=>run(()=>req(root+'/admin/releases/'+n.id+'/publish','POST',{mode:'now',version:n.version}),'Not yayınlandı.'));
}
function askSchedule(n){
 const at=input('publishAt','datetime-local','',true);
 const d=new Date(Date.now()+3600000);d.setMinutes(0,0,0);const p=x=>String(x).padStart(2,'0');at.min=d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+'T'+p(d.getHours())+':'+p(d.getMinutes());
 const l=labelled('Yayın zamanı',at);
 confirmPanel('Sonra yayınla','Seçtiğiniz zaman geldiğinde not kendiliğinden yayınlanır. Yayınlamak yalnız duyurur; hiçbir güncellemeyi kurmaz.','Zamanla',()=>{
  if(!at.value){notice('Yayın zamanı seçin.');return}
  const t=new Date(at.value);if(Number.isNaN(t.getTime())||t.getTime()<=Date.now()){notice('Yayın zamanı gelecekte olmalı.');return}
  run(()=>req(root+'/admin/releases/'+n.id+'/publish','POST',{mode:'schedule',at:t.toISOString(),version:n.version}),'Yayın zamanlandı.');
 },l,'schedule');
}
function askDelete(n){
 confirmPanel('Taslağı sil','“'+n.title+'” taslağı kalıcı olarak silinecek.','Sil',()=>run(()=>req(root+'/admin/releases/'+n.id,'DELETE',{version:n.version}),'Taslak silindi.'),null,'delete');
}
async function startAdmin(){
 $('adminView').hidden=false;$('pageTitle').textContent='Yenilikler yönetimi';$('scope').textContent='Sürüm notlarını hazırlayın, yayınlayın veya zamanlayın.';
 const ctx=await req(root+'/admin/context');csrf=ctx.csrf;
 await loadAdmin();
 $('refresh').onclick=()=>run(()=>Promise.resolve(),'Liste yenilendi.');
 $('new').onclick=()=>openEditor(null);
}
(admin?startAdmin():startStaff()).catch(x=>notice(x.message));
})();
