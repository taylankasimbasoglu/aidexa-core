'use strict';
/* A-33: Yenilikler. Personel görünümü (/me/releases-ui) ve yönetici ekranı (/admin/releases-ui) aynı dosyadır.
   Yayınlamak yalnız duyurur; hiçbir kurulum/güncelleme tetiklemez. */
(()=>{
const $=id=>document.getElementById(id),root='/panel/people-v1',admin=location.pathname.endsWith('/admin/releases-ui');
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
  const add=(label,fn,cls)=>{const b=e('button',label);b.type='button';if(cls)b.className=cls;b.onclick=fn;box.append(b);return b};
  add('Düzenle',()=>openEditor(n));
  if(n.effective_status!=='published'){
   add('Şimdi yayınla',()=>askPublishNow(n));
   add('Sonra yayınla',()=>askSchedule(n));
   if(n.status==='scheduled')add('Zamanlamayı iptal et',()=>run(()=>req(root+'/admin/releases/'+n.id+'/publish','POST',{mode:'draft',version:n.version}),'Zamanlama iptal edildi; not taslak.'));
   if(n.status==='draft')add('Sil',()=>askDelete(n));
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

// Keep the existing release server contract: VERSION_RE, MAX_ITEMS, future ISO timestamp.
const MAX_ITEMS=40;
const validReleaseVersion=v=>/^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(v.trim());
const localMinute=d=>{const p=x=>String(x).padStart(2,'0');return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+'T'+p(d.getHours())+':'+p(d.getMinutes())};
const nextMinute=now=>new Date((Math.floor(now/60000)+1)*60000);
function itemRow(it,onChange){
 const row=e('div','','row');row.dataset.row='1';
 const kind=e('select');kind.name='kind';kind.required=true;for(const k of meta.kinds)kind.append(new Option(k.title,k.key));kind.value=it.kind||'yeni';
 const mod=e('select');mod.name='module';mod.required=true;
 const seen=new Map();
 for(const o of meta.modules){let g=o.group?seen.get(o.group):null;if(o.group&&!g){g=e('optgroup');g.label=o.group;seen.set(o.group,g);mod.append(g)}(g||mod).append(new Option(o.title,o.key))}
 mod.value=it.module||'genel';
 const txt=e('textarea');txt.name='text';txt.maxLength=500;txt.required=true;txt.value=it.text||'';
 const rm=e('button','Kaldır');rm.type='button';rm.onclick=()=>{if(document.querySelectorAll('#editor [data-row]').length>1){row.remove();onChange()}else notice('En az bir madde gerekli.')};
 row.append(labelled('Tür',kind),labelled('Modül',mod),labelled('Açıklama',txt),rm);return row;
}
function openEditor(n){
 closePanels();notice('');
 editing=n?{id:n.id,version:n.version}:{id:uid(),version:null};
 const f=$('editor');f.hidden=false;
 f.append(e('h2',n?'Notu düzenle':'Yeni not'));
 const form=e('form');
 const ver=input('appVersion','text',n?n.app_version:meta.running,true);ver.maxLength=64;const syncVersion=()=>ver.setCustomValidity(!ver.value||validReleaseVersion(ver.value)?'':'Sürüm harf veya rakamla başlamalı; yalnız harf, rakam, nokta, tire ve alt çizgi içerebilir.');ver.addEventListener('input',syncVersion);syncVersion();
 const useRun=e('button','Çalışan sürümü kullan');useRun.type='button';useRun.disabled=!meta.running;useRun.onclick=()=>{ver.value=meta.running;syncVersion()};
 const line=e('div','','inline');line.append(labelled('Sürüm',ver),useRun);
 const title=input('title','text',n?n.title:'',true);title.maxLength=200;
 const list=e('div');list.id='itemList';
 const addb=e('button','Madde ekle');addb.type='button';addb.dataset.ui='add';
 const count=e('p','','muted');count.setAttribute('role','status');const syncItems=()=>{const n=list.querySelectorAll('[data-row]').length;count.textContent=n+' / '+MAX_ITEMS+' madde';addb.disabled=n>=MAX_ITEMS};
 for(const it of (n?n.items:[{}]))list.append(itemRow(it,syncItems));
 addb.onclick=()=>{if(list.querySelectorAll('[data-row]').length<MAX_ITEMS){list.append(itemRow({},syncItems));syncItems()}};syncItems();
 const save=e('button','Kaydet');save.type='submit';save.className='primary';
 const cancel=e('button','Vazgeç');cancel.type='button';cancel.onclick=closePanels;
 const acts=e('div','','formactions');acts.append(save,cancel);
 form.append(line,labelled('Başlık',title),e('h3','Maddeler'),list,count,addb,acts);
 form.onsubmit=ev=>{ev.preventDefault();
  const items=[...list.querySelectorAll('[data-row]')].map(r=>({kind:r.querySelector('[name=kind]').value,module:r.querySelector('[name=module]').value,text:r.querySelector('[name=text]').value}));
  if(!validReleaseVersion(ver.value)){syncVersion();ver.reportValidity();return}if(items.length<1||items.length>MAX_ITEMS){notice('En az bir, en fazla 40 madde girilmeli.');return}
  run(()=>req(root+'/admin/releases/'+editing.id,'PUT',{appVersion:ver.value.trim(),title:title.value,items,version:editing.version}),'Kaydedildi.');
 };
 f.append(form);ver.focus();
}
function confirmPanel(title,text,okLabel,fn,extra){
 closePanels();const p=$('panel');p.hidden=false;p.append(e('h2',title),e('p',text));
 if(extra)p.append(extra);
 const ok=e('button',okLabel);ok.type='button';ok.className='primary';ok.onclick=()=>fn(ok);
 const no=e('button','Vazgeç');no.type='button';no.onclick=closePanels;
 const a=e('div','','formactions');a.append(ok,no);p.append(a);ok.focus();
}
function askPublishNow(n){
 confirmPanel('Şimdi yayınla','“'+n.title+'” notu yetkili tüm kullanıcılara duyurulacak. Yayınlamak yalnız duyurur; hiçbir güncellemeyi kurmaz.','Yayınla',()=>run(()=>req(root+'/admin/releases/'+n.id+'/publish','POST',{mode:'now',version:n.version}),'Not yayınlandı.'));
}
function askSchedule(n){
 const at=input('publishAt','datetime-local','',true);
 at.min=localMinute(nextMinute(Date.now()));
 const l=labelled('Yayın zamanı',at);
 confirmPanel('Sonra yayınla','Seçtiğiniz zaman tarayıcınızın yerel saat dilimine göre değerlendirilir. Liste Türkiye saatiyle gösterilir. Zaman geldiğinde not kendiliğinden yayınlanır. Yayınlamak yalnız duyurur; hiçbir güncellemeyi kurmaz.','Zamanla',()=>{
  if(!at.value){notice('Yayın zamanı seçin.');return}
  const t=new Date(at.value);if(Number.isNaN(t.getTime())||t.getTime()<=Date.now()){notice('Yayın zamanı gelecekte olmalı.');return}
  run(()=>req(root+'/admin/releases/'+n.id+'/publish','POST',{mode:'schedule',at:t.toISOString(),version:n.version}),'Yayın zamanlandı.');
 },l);
}
function askDelete(n){
 confirmPanel('Taslağı sil','“'+n.title+'” taslağı kalıcı olarak silinecek.','Sil',()=>run(()=>req(root+'/admin/releases/'+n.id,'DELETE',{version:n.version}),'Taslak silindi.'));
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
