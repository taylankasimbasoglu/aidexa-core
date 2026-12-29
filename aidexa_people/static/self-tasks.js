'use strict';
/* EXA-109: Görevler. Herkes kendine ve başka personele görev verebilir; görevi yalnız sahibi ilerletir, yalnız veren geri alır. */
const base='/panel/people-v1',$=id=>document.getElementById(id);
let csrf=null,busy=false,stopped=false,data={mine:[],given:[]};
const STATUS={new:'Yeni',doing:'Devam ediyor',blocked:'Takılı',review:'Onay bekliyor',done:'Tamamlandı'},PRIORITY={low:'Düşük',normal:'Normal',high:'Yüksek öncelik',urgent:'Acil',critical:'Kritik'};
const el=(t,x)=>{const n=document.createElement(t);if(x!=null)n.textContent=x;return n};
const fmt=v=>v.slice(0,10).split('-').reverse().join('.');
function say(text,error=false){$('notice').textContent=text;$('notice').classList.toggle('error',error)}
async function api(path,method='GET',body){const o={method,credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json'},signal:AbortSignal.timeout(10000)};if(body!==undefined){o.headers['Content-Type']='application/json';o.headers['X-CSRF-Token']=csrf;o.body=JSON.stringify(body)}const r=await fetch(base+path,o);if(!r.ok){let m;try{m=(await r.json()).error}catch{}const e=new Error(m||'İşlem tamamlanamadı ('+r.status+')');e.status=r.status;throw e}return r.json()}
const late=t=>t.status!=='done'&&t.daysLeft!==null&&t.daysLeft<0;
function dueText(t){if(!t.due)return 'Son tarih yok';const d='Son tarih: '+fmt(t.due);if(t.status==='done')return d;return d+(t.daysLeft<0?' · '+-t.daysLeft+' gün gecikti':t.daysLeft===0?' · bugün':' · '+t.daysLeft+' gün kaldı')}
function action(label,ui,fn,title){const b=el('button',label);b.type='button';if(ui)b.dataset.ui=ui;b.setAttribute('aria-label',label+': '+title);b.disabled=busy;b.onclick=fn;return b}
function item(t,given){const a=el('article');a.className='card';a.dataset.id=t.id;const row=el('div');row.className='row';row.append(el('h2',t.title),el('strong',STATUS[t.status]||'Bilinmiyor'));a.append(row);
 for(const line of t.description?t.description.split('\n'):[])a.append(el('p',line));
 a.append(el('p',[given?'Verilen kişi: '+(t.person||'Kayıt yok'):t.own?'Kendi görevim':'Veren: '+(t.person||'Kayıt yok'),dueText(t),PRIORITY[t.priority]].join(' · ')));if(t.note)a.append(el('p','Not: '+t.note));
 const bar=el('div');bar.className='row';
 if(!given){if(t.status==='new')bar.append(action('Başla','next',()=>act(t,'start'),t.title));if(t.status==='blocked'||t.status==='review')bar.append(action('Devam et','next',()=>act(t,'start'),t.title));if(t.status!=='done')bar.append(action('Tamamla','approve',()=>finish(t),t.title));else bar.append(action('Yeniden aç','refresh',()=>act(t,'reopen'),t.title))}
 if((given||t.own)&&t.status!=='done')bar.append(action('Listeden çıkar','cancel',()=>remove(t),t.title));
 if(bar.children.length)a.append(bar);return a}
function render(){const f=$('filter').value,mine=data.mine.filter(t=>f==='all'||(f==='done'?t.status==='done':f==='late'?late(t):t.status!=='done'));
 $('mine').replaceChildren(...(mine.length?mine.map(t=>item(t,false)):[el('p','Bu listede görev yok.')]));$('given').replaceChildren(...(data.given.length?data.given.map(t=>item(t,true)):[el('p','Başkasına verdiğiniz görev yok.')]));$('send').disabled=busy||!csrf||stopped}
function fail(e){if([401,403].includes(e.status)){stopped=true;data={mine:[],given:[]}}say(e.message,true)}
async function refresh(quiet=false){if(busy||stopped)return;busy=true;try{data=await api('/me/tasks');const open=data.mine.filter(t=>t.status!=='done').length,l=data.mine.filter(late).length;if(!quiet)say(open?open+' açık göreviniz var'+(l?', '+l+' tanesi gecikti.':'.'):'Açık göreviniz yok.')}catch(e){fail(e)}finally{busy=false;render()}}
async function send(path,method,body,done){if(busy||stopped)return false;busy=true;render();let error=null,r=null;try{r=await api(path,method,body)}catch(e){error=e}busy=false;await refresh(true);if(error){fail(error);render();return false}say(r&&r.status==='review'?'Görev onaya gönderildi.':done);return true}
const act=(t,name,note=null)=>send('/me/tasks/'+encodeURIComponent(t.id),'PATCH',{version:t.version,action:name,note},{start:'Göreve başlandı.',finish:'Görev tamamlandı.',reopen:'Görev yeniden açıldı.',cancel:'Görev listeden çıkarıldı.'}[name]);
async function remove(t){if(await AidexaUI.confirm({title:'Görev listeden çıkarılsın mı?',message:t.title,confirmText:'Listeden çıkar',danger:true}))act(t,'cancel')}
async function finish(t){const l=el('label','Not (isteğe bağlı)'),n=el('input');n.maxLength=500;l.className='ui-field';l.append(n);const box=el('div');box.append(el('p',t.title),l);if(await AidexaUI.dialog({title:'Görev tamamlansın mı?',body:box,actions:[{kind:'cancel',label:'Vazgeç',value:false},{kind:'approve',label:'Tamamla',value:true,focus:true}]}))act(t,'finish',n.value.trim()||null)}
$('taskForm').addEventListener('submit',async e=>{e.preventDefault();if(await send('/me/tasks/'+crypto.randomUUID(),'PUT',{to:$('to').value||null,title:$('title').value,description:$('description').value,due:$('due').value||null,priority:$('priority').value},'Görev eklendi.')){$('taskForm').reset();$('to').dispatchEvent(new Event('change',{bubbles:true}))}});
$('filter').onchange=render;$('refresh').onclick=()=>refresh();document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh(true)});
(async()=>{try{csrf=(await api('/context')).csrf;const p=await api('/me/task-people');for(const x of p.items){const o=el('option',x.name+(x.unit?' · '+x.unit:''));o.value=x.key;$('to').append(o)}await refresh();if(new URLSearchParams(location.search).get('yeni')==='1')$('title').focus()}catch(e){fail(e);render()}})();
