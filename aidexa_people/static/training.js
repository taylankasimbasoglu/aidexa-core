'use strict';
/* A-30 / A-37: Eğitim ve Yetkinlik Yönetimi (yalnız yönetici+MFA).
   Bölümler: Eğitim girişi (toplu), Oturumlar ve rapor, Ayarlar ve Tanımlar › Eğitimler / Yetkinlikler (katalog yönetimi).
   CSP uyumlu: satır içi betik/stil yok. Tüm metinler textContent ile yazılır. */
(()=>{
const root='/panel/people-v1',$=id=>document.getElementById(id),view=$('view'),tabs=$('tabs'),notice=$('notice');
let csrf,people=[],units=[],unitMap=new Map(),page='entry',epoch=0;
const ATT={attended:'Katıldı',absent:'Katılmadı',partial:'Kısmen katıldı'};
const CAT={trainings:{word:'eğitim',Word:'Eğitim',plural:'Eğitimler',idKey:'trainingId'},competencies:{word:'yetkinlik',Word:'Yetkinlik',plural:'Yetkinlikler',idKey:'competencyId'}};
const el=(tag,text,attrs={})=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);return e};
const tell=(t,error=false)=>{notice.textContent=t;notice.className=error?'error':''};
const trCmp=(a,b)=>String(a).localeCompare(String(b),'tr');
const cap=s=>s[0].toLocaleUpperCase('tr')+s.slice(1);
async function api(path,method='GET',data){
 const r=await fetch(root+path,{method,credentials:'same-origin',cache:'no-store',headers:method==='GET'?{}:{'Content-Type':'application/json','X-CSRF-Token':csrf},...(data!==undefined?{body:JSON.stringify(data)}:{})});
 let j;try{j=await r.json()}catch{}
 if(!r.ok)throw Error(j?.error||`İşlem başarısız (${r.status}). Yetkinizi ve MFA oturumunuzu kontrol edin.`);return j}
const card=(title,cls='')=>{const d=el('article',null,{class:'card '+cls});if(title)d.append(el('h2',title));view.append(d);return d};
const addBtn=(t,fn,cls='')=>{const b=el('button',t,{type:'button',class:cls});b.dataset.ui='add';b.onclick=async()=>{b.disabled=true;try{await fn()}catch(e){tell(e.message,true)}finally{b.disabled=false}};return b};
const btn=(t,fn,cls='')=>{const b=el('button',t,{type:'button',class:cls});b.onclick=async()=>{b.disabled=true;try{await fn()}catch(e){tell(e.message,true)}finally{b.disabled=false}};return b};
function field(parent,key,label,{type='text',value='',options,required=false,attrs={}}={}){
 const l=el('label',label);let i;
 if(options){i=el('select',null,{name:key});for(const [v,t] of options)i.append(el('option',t,{value:v}))}
 else if(type==='textarea')i=el('textarea',null,{name:key});
 else i=el('input',null,{name:key,type});
 for(const [k,v] of Object.entries(attrs))i.setAttribute(k,v);
 if(type==='checkbox')i.checked=!!value;else i.value=value??'';
 i.required=required;l.append(i);parent.append(l);return i}
// Gruplu katalog seçimi: grup başlıkları, Türkçe alfabetik (sunucu sırası), listede yoksa "ekle" satırı (grup zorunlu).
function catalogSelect(parent,key,label,kind,cat,current,{required=true}={}){
 const c=CAT[kind],s=field(parent,key,label,{options:[['',cap(c.word)+' seçiniz']],required});
 s.dataset.searchable='1';s.dataset.ssSort='1';s.dataset.ssGroupLabel=c.word;s.dataset.ssPlaceholder=cap(c.word)+' seçiniz';
 fillCatalog(s,cat,current);
 window.AidexaSelect?.onAdd(s,async(text,groupEl)=>{const r=await api('/admin/'+kind,'POST',{name:text,groupId:groupEl?.dataset.groupId});if(r.created)tell('“'+r.name+'” eklendi; artık herkes seçebilir.');return {value:r.id,label:r.name,groupLabel:groupEl?.label}});
 return s}
function fillCatalog(s,cat,current){
 for(const g of cat.groups||[]){const og=el('optgroup');og.label=g.name;og.dataset.groupId=g.id;
  for(const it of (cat.items||[]).filter(i=>i.group_id===g.id&&(i.active||i.id===current))){const o=el('option',it.name+(it.active?'':' (pasif)'),{value:it.id});o.dataset.name=it.name;if(it.id===current)o.selected=true;og.append(o)}
  if(og.children.length||g.sort_order<90)s.append(og)}}
const unitLabel=u=>{const p=[];for(let c=u,n=0;c&&n<20;c=c.parent_id?unitMap.get(c.parent_id):null,n++)p.unshift(c.name);return p.join(' › ')};
const personLabel=p=>p.last_name+' '+p.first_name+' · '+(p.registry_no||'sicil yok')+' · '+(p.unit||'birim yok');
const unitOptions=()=>[['','Birim / konum seçiniz'],...units.filter(u=>u.active).map(u=>[u.id,unitLabel(u)]).sort((a,b)=>trCmp(a[1],b[1]))];
function colHead(tr,text,key){ // sütun başlığına "?" yardımı (gizli vekil kontrol ile ortak yardım bileşeni kullanılır)
 const th=el('th'),l=el('label',text,{class:'fh-col'}),p=el('input',null,{name:key,type:'text',disabled:'',tabindex:'-1','aria-hidden':'true'});l.append(p);th.append(l);tr.append(th)}
function table(parent,heads,rows,{empty='Kayıt yok.'}={}){
 const wrap=el('div',null,{class:'scroll'}),t=el('table'),h=el('thead'),tr=el('tr');
 for(const x of heads){const th=el('th',x);if(x==='İşlem')th.className='col-actions';tr.append(th)}h.append(tr);t.append(h);
 const b=el('tbody');for(const row of rows){const r=el('tr');row.forEach((x,i)=>{const td=el('td');if(heads[i]==='İşlem')td.className='col-actions';td.append(x instanceof Node?x:document.createTextNode(String(x??'—')));r.append(td)});b.append(r)}
 t.append(b);wrap.append(t);parent.append(wrap);if(!rows.length)parent.append(el('p',empty,{class:'muted'}));return t}
const csvCell=c=>{let s=String(c??'');if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
const csv=rows=>'﻿'+rows.map(r=>r.map(csvCell).join(';')).join('\r\n')+'\r\n';
function download(name,text){const a=el('a',null,{download:name});a.href=URL.createObjectURL(new Blob([text],{type:'text/csv;charset=utf-8'}));document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
const num=v=>String(v??'').replace('.',',');

/* ================= A-37: Eğitim girişi ================= */
let S=null; // {id,version,ref,participants:[{subject,name,registryNo,unit,attendance,hours,certNo,score}]}
const blank=()=>({id:null,version:null,ref:null,participants:[],values:{}});
async function renderEntry(sessionId){
 const my=++epoch;
 const [cat]=await Promise.all([api('/admin/trainings'),sessionId?null:null]);
 if(my!==epoch)return;
 if(sessionId){const d=await api('/admin/training-sessions/'+encodeURIComponent(sessionId));if(my!==epoch)return;
  S={id:d.id,version:d.version,ref:d.ref,values:{training:d.training_id,started:d.started,ended:d.ended,hours:d.hours,trainer:d.trainer,trainerSubject:d.trainer_subject||'',trainerKind:d.trainer_subject?'ic':'dis',venueType:d.venue_type,venue:d.venue,certificateGiven:d.certificate_given,validityMonths:d.validity_months,description:d.description},
   participants:d.participants.map(p=>({subject:p.subject,name:(p.first_name+' '+p.last_name).trim(),registryNo:p.registry_no,unit:p.unit,attendance:p.attendance,hours:p.attendance==='partial'?String(p.hours):'',certNo:p.cert_no||'',score:p.score==null?'':String(p.score)}))}}
 else if(!S||S.id)S=blank();
 if(my!==epoch)return;
 view.replaceChildren();
 const v=S.values,editing=!!S.id;
 const c=card(editing?'Eğitim oturumunu düzenle — '+S.ref:'Eğitim girişi (toplu)');
 c.append(el('p',editing?'Değişiklikler kaydedilince katılımcıların dosyalarındaki bağlı kayıtlar da güncellenir; listeden çıkarılan katılımcının kaydı pasif olur.':'Bir eğitim oturumunu ve katılımcılarını girin. “Kaydet ve dosyalara aktar” ile katılanların kişisel gelişim dosyasına “tamamlandı” kaydı açılır; katılmayanlar için kayıt açılmaz.',{class:'muted'}));
 const f=el('form');f.dataset.helpForm='training';f.noValidate=false;c.append(f);
 const g=el('div',null,{class:'grid'});f.append(g);
 const tr=catalogSelect(g,'training','Eğitim','trainings',cat,v.training||'');
 const started=field(g,'started','Başlangıç tarihi',{type:'date',value:v.started,required:true}),ended=field(g,'ended','Bitiş tarihi',{type:'date',value:v.ended,required:true});
 const hours=field(g,'hours','Süre (saat)',{type:'number',value:v.hours??'',required:true,attrs:{min:'0.25',max:'1000',step:'0.25'}});
 // A-280: kurum içi eğitmen personel listesinden seçilir; dışarıdan gelen elle yazılır.
 const tk=field(g,'trainerKind','Eğitmen',{options:[['ic','Kurum içinden (personel listesi)'],['dis','Dışarıdan (kişi veya kurum)']],value:v.trainerKind||'ic'});
 const tp=field(g,'trainerSubject','Kurum içi eğitmen',{options:[['','Personel seçiniz'],...people.map(p=>[p.subject,personLabel(p)])]});tp.dataset.searchable='1';tp.dataset.ssPlaceholder='Personel seçiniz';
 if(v.trainerSubject&&![...tp.options].some(o=>o.value===v.trainerSubject))tp.append(el('option',v.trainer+' (listede yok)',{value:v.trainerSubject}));tp.value=v.trainerSubject||'';
 const trainer=field(g,'trainer','Eğitmenin veya kurumun adı',{value:v.trainerKind==='ic'?'':v.trainer,attrs:{maxlength:'180'}});
 const trainerSync=()=>{const ic=tk.value==='ic';tp.closest('label').hidden=!ic;trainer.closest('label').hidden=ic;trainer.required=!ic};
 tk.onchange=trainerSync;trainerSync();
 const vt=field(g,'venueType','Yer türü',{options:[['place','Yer (fiziksel)'],['online','Çevrimiçi']],value:v.venueType||'place'});
 const venue=field(g,'venue','Yer / platform',{value:v.venue,attrs:{maxlength:'200'}});
 const cert=field(g,'certificateGiven','Sertifika verildi',{type:'checkbox',value:!!v.certificateGiven});
 const validity=field(g,'validityMonths','Sertifika geçerlilik süresi (ay)',{type:'number',value:v.validityMonths??'',attrs:{min:'1',max:'600',step:'1'}});
 const desc=field(g,'description','Açıklama',{type:'textarea',value:v.description,attrs:{maxlength:'1000'}});desc.parentElement.classList.add('wide');
 const sync=()=>{venue.required=vt.value==='place';validity.disabled=!cert.checked;if(!cert.checked)validity.value='';drawParts()};
 vt.onchange=sync;cert.onchange=sync;hours.oninput=drawParts;
 // --- katılımcı ekleme ---
 f.append(el('h3','Katılımcılar'));
 const tools=el('div',null,{class:'tools'});f.append(tools);
 const t1=el('div',null,{class:'tool'});t1.append(el('h3','1) Kişi seç'));
 const pick=field(t1,'personPick','Personel ara ve ekle',{options:[['','Personel seçiniz'],...people.map(p=>[p.subject,personLabel(p)])]});pick.dataset.searchable='1';pick.dataset.ssPlaceholder='Personel seçiniz';
 pick.onchange=()=>{if(!pick.value)return;const p=people.find(x=>x.subject===pick.value);pick.value='';pick.dispatchEvent(new Event('change'));if(p){const r=addPeople([personRow(p)]);tell(r.added?personName(p)+' eklendi.':personName(p)+' zaten listede.')}};
 const t2=el('div',null,{class:'tool'});t2.append(el('h3','2) Birim / konumdakileri ekle'));
 const up=field(t2,'unitPick','Birim veya konum',{options:unitOptions()});up.dataset.searchable='1';up.dataset.ssPlaceholder='Birim / konum seçiniz';
 const sub=field(t2,'unitSub','Alt birimleri de dahil et',{type:'checkbox',value:true});
 t2.append(addBtn('Birimdekileri ekle',async()=>{if(!up.value)throw Error('Önce bir birim veya konum seçin.');const r=await api('/admin/training-lookup/unit?unit_id='+encodeURIComponent(up.value)+'&sub='+(sub.checked?'1':'0'));
  if(!r.items.length){tell('Bu birimde aktif personel bulunamadı.',true);return}
  const a=addPeople(r.items.map(x=>({subject:x.subject,name:(x.first_name+' '+x.last_name).trim(),registryNo:x.registry_no,unit:x.unit})));tell(a.added+' kişi eklendi'+(a.skipped?' ('+a.skipped+' kişi zaten listedeydi)':'')+'. Gerekirse listeden tek tek çıkarabilirsiniz.')}));
 const t3=el('div',null,{class:'tool lookup'});t3.append(el('h3','3) Sicil numaralarını yapıştır'));
 const paste=field(t3,'registryPaste','Sicil numaraları',{type:'textarea',attrs:{placeholder:'P3407001\nP3407002',maxlength:'20000'}});
 const res=el('div',null,{role:'status'});
 t3.append(addBtn('Eşleştir ve ekle',async()=>{const r=await api('/admin/training-lookup/registry','POST',{registryNos:paste.value});
  const a=addPeople(r.matched.map(x=>({subject:x.subject,name:(x.first_name+' '+x.last_name).trim(),registryNo:x.registry_no,unit:x.unit})));
  res.replaceChildren(el('p',a.added+' kişi eklendi'+(a.skipped?' ('+a.skipped+' zaten listedeydi)':'')+(r.duplicatesIgnored?'; '+r.duplicatesIgnored+' tekrar eden numara yok sayıldı':'')+'.',{class:'ok'}));
  if(r.inactive.length){res.append(el('p','Pasif veya uygun olmayan ('+r.inactive.length+'), eklenmedi:',{class:'error'}));const ul=el('ul');for(const x of r.inactive)ul.append(el('li',x.registryNo+' — '+x.name));res.append(ul)}
  if(r.notFound.length){res.append(el('p','Bulunamayan ('+r.notFound.length+'):',{class:'error'}));const ul=el('ul');for(const x of r.notFound)ul.append(el('li',x.registryNo+' — '+x.reason));res.append(ul)}
  if(!r.matched.length&&!r.inactive.length&&!r.notFound.length)res.replaceChildren(el('p','Yapıştırılan metinde sicil numarası bulunamadı.',{class:'error'}));
  if(r.matched.length)paste.value=''}),res);
 tools.append(t1,t2,t3);
 // --- katılımcı listesi ---
 const bar=el('div',null,{class:'row'});const cnt=el('p',null,{class:'muted',role:'status'});
 bar.append(btn('Tümü Katıldı',()=>bulk('attended')),btn('Tümü Katılmadı',()=>bulk('absent')),btn('Listeyi temizle',async()=>{if(!S.participants.length||!await AidexaUI.confirm({title:'Katılımcı listesi temizlensin mi?',confirmText:'Temizle',danger:true}))return;S.participants=[];drawParts()}),cnt);
 f.append(bar);
 const holder=el('div');f.append(holder);
 const previewBox=el('div');f.append(previewBox);
 const actions=el('div',null,{class:'actions'});const submit=el('button',editing?'Güncelle ve dosyalara yansıt':'Kaydet ve dosyalara aktar',{type:'submit'});actions.append(submit);
 if(editing)actions.append(btn('Yeni giriş',()=>{S=blank();return renderEntry()}));
 f.append(actions);
 // --- yardımcılar ---
 const personName=p=>(p.first_name+' '+p.last_name).trim();
 const personRow=p=>({subject:p.subject,name:personName(p),registryNo:p.registry_no,unit:p.unit});
 function addPeople(list){let added=0,skipped=0;for(const p of list){if(S.participants.some(x=>x.subject===p.subject)){skipped++;continue}S.participants.push({...p,attendance:'attended',hours:'',certNo:'',score:''});added++}if(added)previewBox.replaceChildren();drawParts();return {added,skipped}}
 function bulk(att){for(const p of S.participants){p.attendance=att;if(att==='absent'){p.hours='';p.certNo='';p.score=''}}previewBox.replaceChildren();drawParts()}
 function drawParts(){
  holder.replaceChildren();
  const total=Number(hours.value)||null;
  const t=el('table'),h=el('thead'),hr=el('tr');
  hr.append(el('th','Personel'));colHead(hr,'Katılım','colAttendance');colHead(hr,'Katıldığı süre (saat)','colHours');colHead(hr,'Sertifika no','colCert');colHead(hr,'Puan (0–100)','colScore');hr.append(el('th','İşlem'));h.append(hr);t.append(h);
  const tb=el('tbody');
  for(const p of S.participants){
   const r=el('tr'),n=el('td'),b=el('b',p.name);n.append(b,el('small',(p.registryNo||'sicil yok')+' · '+(p.unit||'birim yok')));r.append(n);
   const a=el('td'),as=el('select',null,{'aria-label':p.name+' katılım durumu'});for(const [k,x] of Object.entries(ATT))as.append(el('option',x,{value:k}));as.value=p.attendance;a.append(as);r.append(a);
   const hd=el('td',null,{class:'num'}),hi=el('input',null,{type:'number',min:'0.25',step:'0.25','aria-label':p.name+' katıldığı süre (saat)'});if(total)hi.max=String(total);hi.placeholder=total?String(total):'';hi.value=p.hours;hd.append(hi);r.append(hd);
   const cd=el('td'),ci=el('input',null,{type:'text',maxlength:'180','aria-label':p.name+' sertifika numarası'});ci.value=p.certNo;cd.append(ci);r.append(cd);
   const sd=el('td',null,{class:'num'}),si=el('input',null,{type:'number',min:'0',max:'100',step:'1','aria-label':p.name+' puan'});si.value=p.score;sd.append(si);r.append(sd);
   const x=el('td');x.append(btn('Çıkar',()=>{S.participants=S.participants.filter(q=>q!==p);previewBox.replaceChildren();drawParts()},'danger'));r.append(x);
   const state=()=>{const att=as.value;hi.disabled=att==='absent';hi.required=att==='partial';ci.disabled=att==='absent'||!cert.checked;si.disabled=att==='absent';if(att==='absent'){hi.value='';ci.value='';si.value=''}p.attendance=att;p.hours=hi.value;p.certNo=ci.value;p.score=si.value;count()};
   as.onchange=()=>{previewBox.replaceChildren();state()};hi.oninput=ci.oninput=si.oninput=()=>{p.hours=hi.value;p.certNo=ci.value;p.score=si.value};
   state();tb.append(r)}
  t.append(tb);const w=el('div',null,{class:'scroll'});w.append(t);holder.append(w);
  if(!S.participants.length)holder.append(el('p','Henüz katılımcı eklenmedi. Yukarıdaki üç yoldan biriyle ekleyin.',{class:'muted'}));
  count()}
 function count(){const n=S.participants.length,a=S.participants.filter(p=>p.attendance!=='absent').length;cnt.textContent=n?n+' katılımcı · '+a+' katıldı/kısmen · '+(n-a)+' katılmadı':''}
 function collect(){
  if(!tr.value)throw Error('Eğitim seçiniz.');
  if(tk.value==='ic'&&!tp.value)throw Error('Kurum içi eğitmeni listeden seçin.');
  if(!S.participants.length)throw Error('En az bir katılımcı ekleyin.');
  const total=Number(hours.value);
  const parts=S.participants.map(p=>{
   const o={subject:p.subject,attendance:p.attendance};
   if(p.attendance==='partial'){if(p.hours===''||!(Number(p.hours)>0))throw Error(p.name+': kısmen katılım için katıldığı süreyi girin.');if(Number(p.hours)>total)throw Error(p.name+': katıldığı süre eğitim süresinden fazla olamaz.')}
   else if(p.attendance==='attended'&&p.hours!==''){if(!(Number(p.hours)>0)||Number(p.hours)>total)throw Error(p.name+': katıldığı süre geçersiz.')}
   if(p.attendance!=='absent'){if(p.hours!=='')o.hours=Number(p.hours);if(p.certNo.trim())o.certNo=p.certNo.trim();if(p.score!==''){const s=Number(p.score);if(!Number.isInteger(s)||s<0||s>100)throw Error(p.name+': puan 0–100 arasında tam sayı olmalı.');o.score=s}}
   return o});
  return {trainingId:tr.value,started:started.value,ended:ended.value,hours:total,trainer:tk.value==='ic'?'':trainer.value,trainerSubject:tk.value==='ic'?tp.value:null,venueType:vt.value,venue:venue.value,certificateGiven:cert.checked,validityMonths:cert.checked&&validity.value!==''?Number(validity.value):null,description:desc.value,participants:parts,version:S.version}}
 f.onsubmit=async ev=>{
  ev.preventDefault();previewBox.replaceChildren();
  try{
   const data=collect(),transfer=data.participants.filter(p=>p.attendance!=='absent').length,absent=data.participants.length-transfer;
   const noCert=cert.checked?data.participants.filter(p=>p.attendance!=='absent'&&!p.certNo).length:0;
   const box=el('div',null,{class:'preview',role:'group','aria-label':'Aktarım özeti'});
   box.append(el('p',transfer+' kişiye aktarılacak, '+absent+' kişi katılmadı.'));
   box.append(el('p',editing?'Bu oturuma bağlı mevcut kayıtlar güncellenecek; listeden çıkarılan veya katılmadı yapılan kişilerin kaydı pasif olacak.':'Katılan ve kısmen katılan her kişi için “tamamlandı” eğitim kaydı açılacak (bitiş tarihi tamamlanma tarihi olur).',{class:'muted'}));
   if(noCert)box.append(el('p',noCert+' kişi için sertifika numarası girilmedi; bu kişilerde sertifika ve geçerlilik tarihi kaydedilmez.',{class:'muted'}));
   const go=el('button','Onayla ve dosyalara aktar',{type:'button',class:'primary'}),no=el('button','Vazgeç',{type:'button'});
   go.onclick=async()=>{go.disabled=no.disabled=true;try{
     const r=await api('/admin/training-sessions/'+encodeURIComponent(S.id||crypto.randomUUID()),'PUT',data);
     tell('Oturum '+r.ref+' kaydedildi: '+(r.created+r.updated)+' kişinin dosyası işlendi'+(r.created?' ('+r.created+' yeni kayıt)':'')+(r.absent?', '+r.absent+' kişi katılmadı':'')+(r.removed?', '+r.removed+' kişi listeden çıkarıldı':'')+'.');
     S=null;await renderEntry(r.id);
    }catch(e){tell(e.message,true);go.disabled=no.disabled=false}};
   no.onclick=()=>previewBox.replaceChildren();
   box.append(el('div',null,{class:'actions'}));box.lastChild.append(go,no);previewBox.append(box);go.focus()
  }catch(e){tell(e.message,true)}};
 sync();drawParts()}

/* ================= Oturumlar ve rapor ================= */
let filt={from:'',to:'',training:'',unit:''},sessPage=1,report=null;
async function renderSessions(){
 const my=++epoch;const cat=await api('/admin/trainings?all=1');if(my!==epoch)return;
 view.replaceChildren();
 const c=card('Eğitim oturumları ve rapor');c.classList.add('noprint');
 const f=el('form');f.dataset.helpForm='training';c.append(f);
 const g=el('div',null,{class:'grid'});f.append(g);
 const from=field(g,'filterFrom','Başlangıç (tarih aralığı)',{type:'date',value:filt.from}),to=field(g,'filterTo','Bitiş (tarih aralığı)',{type:'date',value:filt.to});
 const ts=catalogSelect(g,'filterTraining','Eğitim','trainings',cat,filt.training,{required:false});ts.options[0].textContent='Tüm eğitimler';delete ts.dataset.ssAddable;
 const us=field(g,'filterUnit','Birim / konum (alt birimler dahil)',{options:unitOptions()});us.options[0].textContent='Tüm birimler';us.value=filt.unit;us.dataset.searchable='1';
 f.append(el('div',null,{class:'actions'}));f.lastChild.append(el('button','Listele',{type:'submit'}));
 const out=el('div');c.append(out);const rep=card('Rapor');const repOut=el('div');
 const read=()=>{filt={from:from.value,to:to.value,training:ts.value,unit:us.value}};
 const qs=()=>{const q=new URLSearchParams();if(filt.from)q.set('from',filt.from);if(filt.to)q.set('to',filt.to);if(filt.training)q.set('training_id',filt.training);if(filt.unit)q.set('unit_id',filt.unit);return q};
 async function list(){const q=qs();q.set('page',sessPage);const d=await api('/admin/training-sessions?'+q);out.replaceChildren();
  table(out,['Referans','Eğitim','Tarih','Süre (saat)','Eğitmen','Katıldı','Kısmen','Katılmadı','İşlem'],d.items.map(s=>[s.ref,s.training_name+' ('+s.group_name+')',s.started===s.ended?s.started:s.started+' – '+s.ended,num(s.hours),s.trainer,s.attended,s.partial,s.absent,
   btn('Düzenle',async()=>{page='entry';S=null;mark();await renderEntry(s.id)})]),{empty:'Bu süzgece uyan oturum yok.'});
  out.append(AidexaUI.pager({page:sessPage,hasMore:d.hasMore,onChange:async p=>{sessPage=p;await list()}}))}
 f.onsubmit=async ev=>{ev.preventDefault();read();sessPage=1;report=null;repOut.replaceChildren();try{await list();tell('')}catch(e){tell(e.message,true)}};
 // --- rapor ---
 rep.append(el('p','Seçili süzgece göre: kim hangi eğitime katıldı, kişi ve birim başına toplam saat (yalnız katıldı/kısmen katıldı sayılır). Süzgeci yukarıda belirleyip “Önizle”ye basın.',{class:'muted'}));
 const ra=el('div',null,{class:'actions noprint'});
 const load=async()=>{read();report=await api('/admin/training-report?'+qs());drawReport(repOut,report)};
 ra.append(btn('Önizle',load),btn('Yazdır',async()=>{if(!report)await load();window.print()}),btn('Excel',async()=>{if(!report)await load();exportReport(report)}));
 rep.append(ra,repOut);
 try{await list()}catch(e){tell(e.message,true)}}
function drawReport(parent,r){
 parent.replaceChildren();
 if(r.truncated)parent.append(el('p','Sonuç çok büyük: ilk 5000 satır gösteriliyor; süzgeci daraltın.',{class:'error'}));
 parent.append(el('h3','Kim hangi eğitime katıldı'));
 table(parent,['Personel','Sicil No','Birim','Eğitim','Tarih','Katılım','Süre (saat)','Sertifika no','Puan'],r.items.map(x=>[x.name,x.registry_no,x.unit,x.training_name,x.started===x.ended?x.started:x.started+' – '+x.ended,ATT[x.attendance],num(x.hours),x.cert_no||'—',x.score??'—']));
 parent.append(el('h3','Kişi başına toplam saat'));
 table(parent,['Personel','Sicil No','Birim','Toplam saat','Katıldığı oturum','Katılmadığı oturum'],r.personTotals.map(x=>[x.name,x.registryNo,x.unit,num(x.hours),x.sessions,x.absent]));
 parent.append(el('h3','Birim başına toplam saat'));
 table(parent,['Birim','Toplam saat','Kişi sayısı','Katılım (oturum×kişi)'],r.unitTotals.map(x=>[x.unit,num(x.hours),x.people,x.sessions]))}
function exportReport(r){
 const rows=[['Kim hangi eğitime katıldı'],['Personel','Sicil No','Birim','Eğitim','Grup','Başlangıç','Bitiş','Oturum','Katılım','Süre (saat)','Sertifika no','Puan'],
  ...r.items.map(x=>[x.name,x.registry_no,x.unit,x.training_name,x.group_name,x.started,x.ended,x.ref,ATT[x.attendance],num(x.hours),x.cert_no,x.score]),[],
  ['Kişi başına toplam saat'],['Personel','Sicil No','Birim','Toplam saat','Katıldığı oturum','Katılmadığı oturum'],...r.personTotals.map(x=>[x.name,x.registryNo,x.unit,num(x.hours),x.sessions,x.absent]),[],
  ['Birim başına toplam saat'],['Birim','Toplam saat','Kişi sayısı','Katılım (oturum×kişi)'],...r.unitTotals.map(x=>[x.unit,num(x.hours),x.people,x.sessions])];
 download('egitim-raporu.csv',csv(rows))}

/* ================= A-30: Ayarlar ve Tanımlar › Eğitimler / Yetkinlikler ================= */
let catQuery={trainings:'',competencies:''},catGroup={trainings:'',competencies:''};
async function renderCatalog(kind){
 const my=++epoch,c=CAT[kind];const data=await api('/admin/'+kind+'?all=1');if(my!==epoch)return;
 view.replaceChildren();
 const head=card('Ayarlar ve Tanımlar › '+c.plural);
 head.append(el('p',c.Word+' adları katalogdan seçilir. Kullanılan '+c.word+' silinmez; pasifleştirilebilir veya başka bir '+c.word+' ile birleştirilebilir (kayıtlar hedefe taşınır). Girişlerde listede olmayan bir ad yazılıp grup seçilerek eklenebilir; ekleyen herkes için listeye girer.',{class:'muted'}));
 head.append(addBtn('Yeni '+c.word,()=>editor(null)));
 const gm=new Map(data.groups.map(g=>[g.id,g]));
 const qrow=el('div',null,{class:'row'});head.append(qrow);
 const q=field(qrow,'catQuery','Ara ('+c.word+', grup)',{type:'search',value:catQuery[kind]});
 const gf=field(qrow,'catGroupFilter','Gruba göre süz',{options:[['','Tüm gruplar'],...data.groups.map(g=>[g.id,g.name])],value:catGroup[kind]});
 const holder=el('div');head.append(holder);
 const ed=card('');ed.hidden=true;
 const draw=()=>{holder.replaceChildren();const s=q.value.trim().toLocaleLowerCase('tr');
  const rows=data.items.filter(i=>(!s||(i.name+' '+(i.group_name||'')).toLocaleLowerCase('tr').includes(s))&&(!gf.value||i.group_id===gf.value));
  table(holder,[c.Word,'Grup','Kullanım','Durum','İşlem'],rows.map(i=>{const a=el('div',null,{class:'actions'});
   if(!i.merged_into){a.append(btn('Düzenle',()=>editor(i)));if(i.active)a.append(btn('Birleştir',()=>merge(i)));if(!Number(i.used_count))a.append(btn('Sil',async()=>{if(!confirm('“'+i.name+'” silinsin mi?'))return;await api('/admin/'+kind+'/'+i.id,'DELETE',{version:i.version});tell(c.Word+' silindi.');await renderCatalog(kind)},'danger'))}
   return [i.name,i.group_name,i.used_count+' kayıt',i.merged_into?'Birleştirildi':i.active?'Aktif':'Pasif',a]}),{empty:'Eşleşen '+c.word+' yok.'});
  head.querySelector('.count')?.remove();head.append(el('p',rows.length+' / '+data.items.length+' '+c.word,{class:'muted count'}))};
 q.oninput=()=>{catQuery[kind]=q.value;draw()};gf.onchange=()=>{catGroup[kind]=gf.value;draw()};draw();
 function open(title){ed.replaceChildren(el('h2',title));ed.hidden=false;return ed}
 function editor(i){
  const e=open(i?c.Word+' düzenle':'Yeni '+c.word),f=el('form');f.dataset.helpForm='training-catalog';e.append(f);
  const n=field(f,'name',c.Word+' adı',{value:i?.name,required:true,attrs:{maxlength:'180'}});
  field(f,'group','Grup',{options:[['','Grup seçiniz'],...data.groups.filter(g=>g.active||g.id===i?.group_id).map(g=>[g.id,g.name])],value:i?.group_id||'',required:true}).dataset.searchable='1';
  const act=i?field(f,'active','Aktif',{type:'checkbox',value:i.active}):null;
  const sb=el('button','Kaydet',{type:'submit'});f.append(sb);
  f.onsubmit=async ev=>{ev.preventDefault();sb.disabled=true;try{
    const d={name:n.value,groupId:f.elements.namedItem('group').value};
    if(i){await api('/admin/'+kind+'/'+i.id,'PUT',{...d,active:act.checked,version:i.version});tell(c.Word+' güncellendi.')}
    else{const r=await api('/admin/'+kind,'POST',d);if(!r.created)throw Error('Bu '+c.word+' zaten var: “'+r.name+'”. Aynı ad ikinci kez eklenmez.');tell('“'+r.name+'” eklendi.')}
    await renderCatalog(kind)}catch(x){tell(x.message,true);sb.disabled=false}};
  e.scrollIntoView?.({block:'nearest'});n.focus()}
 function merge(i){
  const e=open(c.Word+' birleştir — '+i.name);e.append(el('p','Seçilen hedef '+c.word+' korunur; “'+i.name+'” '+c.word+'na bağlı '+i.used_count+' kayıt hedefe taşınır. “'+i.name+'” pasif ve birleştirilmiş olur; geri alınamaz.',{class:'muted'}));
  const f=el('form');f.dataset.helpForm='training-catalog';e.append(f);
  const t=field(f,'target','Hedef '+c.word,{options:[['','Hedef '+c.word+' seçiniz'],...data.items.filter(x=>x.id!==i.id&&x.active&&!x.merged_into).map(x=>[x.id,x.name+' · '+x.group_name])],required:true});t.dataset.searchable='1';
  const sb=el('button','Birleştir',{type:'submit',class:'danger'});f.append(sb);
  f.onsubmit=async ev=>{ev.preventDefault();if(!confirm('“'+i.name+'” '+c.word+' birleştirilsin mi?'))return;sb.disabled=true;try{
    const r=await api('/admin/'+kind+'/'+i.id+'/merge','POST',{targetId:t.value,version:i.version});
    tell(r.moved+' kayıt hedefe taşındı'+(r.deactivatedDuplicates?'; '+r.deactivatedDuplicates+' çift kayıt pasifleştirildi':'')+'.');await renderCatalog(kind)}catch(x){tell(x.message,true);sb.disabled=false}};
  t.focus()}
}

/* ================= iskelet ================= */
const SECTIONS=[['entry','Eğitim girişi','#giris'],['sessions','Oturumlar ve rapor','#oturumlar'],['trainings','Eğitimler','#egitimler'],['competencies','Yetkinlikler','#yetkinlikler']];
function mark(){for(const b of tabs.querySelectorAll('button'))b.setAttribute('aria-current',String(b.dataset.page===page))}
async function show(){mark();tell('');try{
 if(page==='entry')await renderEntry();else if(page==='sessions')await renderSessions();else await renderCatalog(page)}catch(e){tell(e.message,true)}}
(async()=>{try{
 csrf=(await api('/admin/context')).csrf;
 const [pp,uu]=await Promise.all([api('/admin/people'),api('/admin/units')]);
 people=pp.items.filter(p=>p.active&&p.account_type==='staff');units=uu.items;unitMap=new Map(units.map(u=>[u.id,u]));
 const byHash=Object.fromEntries(SECTIONS.map(s=>[s[2],s[0]]));if(byHash[location.hash])page=byHash[location.hash];
 for(const [id,t,h] of SECTIONS){
  if(id==='trainings')tabs.append(el('span','Ayarlar ve Tanımlar ›',{class:'sep'}));
  const b=el('button',t,{type:'button'});b.dataset.page=id;b.onclick=()=>{if(page===id)return;page=id;history.replaceState(null,'',h);show()};tabs.append(b)}
 await show()}catch(e){tell(e.message,true)}})();
})();
