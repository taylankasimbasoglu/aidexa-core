/* EXA-151: sayfa kabuğu: sol menü, üst şerit, arama çubuğu, klavye, adres ve ekran çizimi. En son yüklenir ve modülü başlatır. */
'use strict';
const dar=()=>matchMedia('(max-width:760px)').matches,mini=()=>document.documentElement.classList.contains('menu-dar')&&!dar();
const kbA=()=>dar()&&!S.kb?'inputmode="none"':'',kbB=()=>dar()?`<label class="fchk" data-s="padding:8px 0 0"><input type="checkbox" class="cb" ${S.kb?'checked':''} ${H('change',function(event){S.kb=this.checked;render()})}> Ekran klavyesiyle yaz</label>`:'';

/* ---------- sol menü ---------- */
const ALT='aidexa-arsiv-alt-menu';S.alt={};(sakla(ALT)||'').split(',').forEach(k=>{if(k)S.alt[k]=true;});
function altKoy(id,o){S.alt[id]=o;sakla(ALT,Object.keys(S.alt).filter(k=>S.alt[k]).join(','));}
/* KAR-040: ada basınca sayfa açılır, oka basınca yalnız alt menü açılıp kapanır */
function gAc(id){const g=GROUPS.find(x=>x.id===id),it=g.items.filter(x=>x[0]!=='-'&&!R().hide.includes(x[0]));if(it.some(x=>x[0]===S.page)){altKoy(id,true);renderSide();}else go(it[0][0]);}
function flyY(e){if(!mini())return;const b=e.querySelector('.gb');if(!b)return;const t=e.getBoundingClientRect().top,h=Math.min(innerHeight-16,b.querySelector('.gb-in').children.length*38+50);e.style.setProperty('--ft',Math.max(8,Math.min(t,innerHeight-h-8))+'px');}
function renderSide(){const r=R(),cnt={gelen:S.gelen.filter(g=>g.durum!=='Birikiyor').length,paket:S.paket.filter(p=>!p.koli).length,koli:S.koli.filter(k=>k.durum==='Açık').length,onay:S.paket.filter(p=>pend(p)&&(canAp(p)||r.w)).length,talep:tScope().filter(canT).length,imha:imhaS().filter(canIm).length};let h='';
 for(const g of GROUPS){const items=g.items.filter(x=>!r.hide.includes(x[0]));if(!items.some(x=>x[0]!=='-'))continue;if(g.sec)h+=`<div class="sb-sec">${g.sec}</div>`;
  const cur=items.some(x=>x[0]===S.page);
  if(g.items.length===1){const c=cnt[items[0][0]];h+=`<div class="ghr"><button class="gh single ${cur?'on':''}" ${cur?'aria-current="page"':''} ${H('click',()=>go(items[0][0]))} title="${g.l}">${ic(g.i)}<span>${items[0][1]}</span>${c?`<em>${c}</em>`:''}</button></div>`;continue;}
  const open=!!S.alt[g.id];
  h+=`<div class="grp" ${H('mouseenter',function(){flyY(this);})} ${H('focusin',function(){flyY(this);})}><div class="ghr"><button class="gh ${cur?'cur':''}" ${H('click',()=>gAc(g.id))} ${mini()?`aria-label="${g.l}"`:''}>${ic(g.i)}<span>${g.l}</span></button><button type="button" class="ui-toggle" aria-expanded="${open}" aria-label="${g.l}: ${open?'alt listeyi kapat':'alt listeyi aç'}" title="${open?'Alt listeyi kapat':'Alt listeyi aç'}" ${H('click',function(){tg(g.id,this);})}>${ic('chev')}</button></div><div class="gb ${open?'open':''}"><div><div class="gb-in"${open||mini()?'':' inert'}><div class="fl-ad">${g.l}</div>${items.filter((x,i,a)=>x[0]!=='-'||(a[i+1]&&a[i+1][0]!=='-')).map(x=>x[0]==='-'?`<div class="gsub">${esc(x[1])}</div>`:`<button class="it ${S.page===x[0]?'on':''}" ${S.page===x[0]?'aria-current="page"':''} ${H('click',()=>go(x[0]))}><span>${ic(x[2]||'right')}${x[1]}</span>${cnt[x[0]]?`<em>${cnt[x[0]]}</em>`:''}</button>`).join('')}</div></div></div></div>`;}
 const n=$('menu'),y=n.scrollTop;koy(n,h);n.scrollTop=y;}

/* ---------- üst şerit ve bildirimler ---------- */
function qGo(){if(S.page!=='sorgu')go('sorgu');const q=$('sq');if(q){q.focus();q.select();araP('sq',1);}}
function kK(){const e=[...document.querySelectorAll('#view [data-ara]')].find(x=>x.offsetParent);if(e)araAc(e.dataset.ara,1);else qGo();}
const bTal=()=>tScope().filter(t=>canT(t)||(R().w&&tDurum(t)==='İade gecikti')),bIm=()=>imhaS().filter(canIm),inb=()=>D.kutu.filter(x=>!x.ok);
async function okundu(x){const l=x?[x]:inb();l.forEach(y=>{y.ok=true;});try{await iste(UC+'/islem',{islem:crypto.randomUUID(),tur:'okundu',bildirim:x?x.id:null});}catch{l.forEach(y=>{y.ok=false;});}}
function inbGo(x){okundu(x);if(x.kayit){if(x.p==='talep')S.selT=x.kayit;if(x.p==='imha')S.imSel=x.kayit;}go(titleOf(x.p)&&!R().hide.includes(x.p)?x.p:'gorev');}
function renderTop(){const gl=R().w?S.gelen.filter(g=>g.durum!=='Birikiyor'):[],ib=inb(),on=S.paket.filter(p=>pend(p)&&(canAp(p)||R().w)),im=bIm(),tl=bTal(),n=gl.length+ib.length+on.length+tl.length+im.length,us=unitsFor(R().lv),one=us.length<2;
 const li=(t,s,f)=>`<button class="li" ${H('click',()=>{S.bell=false;f();})}><span><span class="t">${esc(t)}</span><span class="s">${esc(s)}</span></span></button>`;
 $('ekran-adi').textContent=titleOf(S.page);$('kim').textContent=D.ben.ad+' · '+R().n;
 koy($('suz'),`<label class="pill"><span>Birim:</span><select id="u-birim" aria-label="Birim" ${H('change',function(){scGeri();Object.assign(S,{unit:this.value,uF:'Tümü',sec:{},sy:null,yk:null,res:null});render();})} ${one?'disabled':''}>${us.map(u=>`<option ${u===S.unit?'selected':''}>${esc(u)}</option>`).join('')}</select>${one?'':ic('chev',14)}</label>
 <label class="pill"><span>Dönem:</span><select id="u-donem" aria-label="Dönem" ${H('change',function(){S.period=this.value;render();})}>${[[BUYIL,BUYIL],['all','Tüm yıllar'],...YEARS.filter(y=>y!==BUYIL).sort((a,b)=>b-a).map(y=>[y,y])].map(([v,l])=>`<option value="${v}" ${String(v)===S.period?'selected':''}>${l}</option>`).join('')}</select>${ic('chev',14)}</label>`);
 const z=$('zil');z.setAttribute('aria-expanded',String(!!S.bell));koy(z,ic('bell')+(n?`<span class="dot">${n>99?'99+':n}</span>`:''));
 koy($('zil-p'),S.bell?`<div class="panel card" role="region" aria-label="Bildirimler" ${H('click',e=>e.stopPropagation())}><div class="ch"><h2>Bildirimler</h2>${ib.length?`<button class="btn sm" ${H('click',()=>{okundu();render();})}>Hepsini okundu say</button>`:''}</div><div class="list">${n?'':'<div class="empty">Bildirim yok</div>'}${ib.map(x=>li(x.t,x.s+' · '+x.zaman,()=>inbGo(x))).join('')}${on.slice(0,20).map(p=>li('Onay bekliyor: '+p.id,p.tur,()=>go('onay'))).join('')}${im.map(x=>li('İmha onayını bekliyor: '+x.id,x.pk.length+' paket',()=>{S.imSel=x.id;go('imha');})).join('')}${tl.slice(0,20).map(t=>li((canT(t)?'Talep onayını bekliyor: ':'İade gecikti: ')+t.id,t.tur+' · '+t.belge,()=>{S.selT=t.id;go('talep');})).join('')}${gl.slice(0,20).map(g=>li('Paketlenebilir: '+g.tur,g.pre+pad(g.ilk)+' – '+g.pre+pad(g.son),()=>go('gelen'))).join('')}</div><div class="zil-alt"><a href="/bildirim">Bütün modüllerin bildirimleri</a></div></div>`:'');}

/* ---------- KAR-035: arama çubuğu ---------- */
const ARA={},ARS={};S.arO={};
function araH(id,o){ARA[id]=o;const a=o.hep||S.arO[id]||!!o.v();return `<div class="ara ${a?'acik':''}" data-ara="${esc(id)}"><div class="ara-s"><button class="ara-b" type="button" aria-label="Ara" title="Ara · Ctrl + K" aria-expanded="${a}" ${H('click',function(event){araAc(id)})}>${ic('search')}</button><input ${o.id?`id="${o.id}"`:''} class="inp" ${a?'':'hidden'} autocomplete="off" aria-label="${esc(o.ad)}" placeholder="${esc(o.ph||'Ara veya komut yaz...')}" value="${esc(o.v())}" ${H('input',function(event){ARA[(id)].yaz(this.value);araP(id,1)})} ${H('keydown',function(event){araK(event,id)})}><span class="ara-k" ${a?'':'hidden'}>Ctrl + K</span></div><div class="ara-p" hidden></div></div>`;}
const araE=id=>document.querySelector(`[data-ara="${id}"]`);
function araAc(id,z){const o=ARA[id],e=araE(id),i=e.querySelector('input'),p=e.querySelector('.ara-p');if(!z&&(o.hep?!p.hidden:S.arO[id]||!i.hidden))return araKp(id,1);S.arO[id]=1;e.classList.add('acik');i.hidden=e.querySelector('.ara-k').hidden=false;e.querySelector('.ara-b').setAttribute('aria-expanded','true');i.focus();i.select();araP(id,1);}
function araKp(id,o){const A=ARA[id],e=araE(id);if(!e)return;e.querySelector('.ara-p').hidden=true;if(!A.hep){S.arO[id]=0;const i=e.querySelector('input');i.value='';A.yaz('');i.hidden=e.querySelector('.ara-k').hidden=true;e.classList.remove('acik');e.querySelector('.ara-b').setAttribute('aria-expanded','false');}if(o)e.querySelector('.ara-b').focus();}
function araP(id,a){const o=ARA[id],e=araE(id),p=e.querySelector('.ara-p'),q=e.querySelector('input').value.trim(),s=ARS[id]||(ARS[id]=[]),l=o.bul(q);if(a)p.hidden=false;
 const row=(t,i,x)=>`<div class="ara-r"><button type="button" class="ara-o" data-v="${esc(t[1])}">${ic(x?'clock':'search')}<span>${esc(t[0])}</span></button>${x?`<button type="button" class="ara-x" aria-label="${esc(t[0])}: kaldır" data-i="${i}">${ic('x')}</button>`:''}</div>`;
 koy(p,(s.length?`<div class="ara-h"><span>Son aramalar</span><button type="button" class="ara-tm">Tümünü sil</button></div>${s.map((t,i)=>row([t,t],i,1)).join('')}`:'')+`<div class="ara-h"><span>Eşleşen sonuçlar</span><small>${l.length} kayıt</small></div>${l.length?l.slice(0,6).map(t=>row(t)).join(''):'<div class="ara-e">Eşleşen sonuç bulunamadı</div>'}<div class="ara-a"><span>Gezinme ${ic('yukari',14)}${ic('asagi',14)} · Seçim Enter · Kapat Esc</span><b>Durum: Açık</b></div>`);}
function araU(id,v){const o=ARA[id],e=araE(id),s=ARS[id]||(ARS[id]=[]);v=v.trim();if(v)ARS[id]=[v,...s.filter(x=>x!==v)].slice(0,5);e.querySelector('input').value=v;e.querySelector('.ara-p').hidden=true;o.yaz(v);if(o.sec)o.sec(v);}
function araK(ev,id){if(ev.key==='Enter'){ev.preventDefault();araU(id,ev.target.value);}else if(ev.key==='Escape'){ev.preventDefault();ev.stopPropagation();araKp(id,1);}else if(ev.key==='ArrowDown'){ev.preventDefault();araP(id,1);araE(id).querySelector('.ara-o')?.focus();}}
document.addEventListener('click',e=>{const k=e.target.closest&&e.target.closest('[data-ara]');document.querySelectorAll('.ara-p:not([hidden])').forEach(p=>{if(p.parentElement!==k)p.hidden=true;});if(!k||!e.target.closest('.ara-p'))return;e.stopPropagation();const id=k.dataset.ara,o=e.target.closest('.ara-o'),x=e.target.closest('.ara-x');if(o)araU(id,o.dataset.v);else if(x){ARS[id].splice(+x.dataset.i,1);araP(id);}else if(e.target.closest('.ara-tm')){ARS[id]=[];araP(id);}},true);
document.addEventListener('keydown',e=>{const p=e.target.closest&&e.target.closest('.ara-p');if(!p)return;const b=[...p.querySelectorAll('button')],i=b.indexOf(e.target);if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();b[(i+(e.key==='ArrowDown'?1:-1)+b.length)%b.length].focus();}else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();araKp(p.parentElement.dataset.ara,1);}},true);
const tblBul=id=>{const t=TB[id];if(!t)return [];const c=t.cols.filter(x=>x.l&&!x.nof),f=x=>[x.id||x[t.opt.key],...c.map(k=>x[k.k])].filter(v=>(typeof v==='string'&&v)||typeof v==='number');return view(id).map(x=>{const l=[...new Set(f(x).map(String))];return l.length?[l.slice(0,3).join(' · '),l[0]]:null;}).filter(Boolean);};
const sqBul=q=>{const g=fold(q),l=[],n=/^([a-zçğıöşü]*)\s*-?\s*(\d+)$/i.exec(q.trim());if(n)S.paket.filter(p=>!p.gone&&p.pre&&fold(p.pre)===fold(n[1])&&p.ilk<=+n[2]&&p.son>=+n[2]).slice(0,1).forEach(p=>l.push([`${q.trim().toLocaleUpperCase('tr')} · ${p.tur} · ${p.id} içinde`,q.trim().toLocaleUpperCase('tr')]));S.paket.filter(p=>!p.gone).forEach(p=>l.push([`${p.id} · ${p.tur} · ${pIlk(p)} – ${pSon(p)}`,p.id]));S.koli.forEach(k=>l.push([`${k.id} · Koli · ${k.tur}`,k.id]));S.sandik.forEach(s=>l.push([`${s.id} · Arşiv sandığı`,s.id]));S.raf.forEach(r=>l.push([`${r.id} · Raf`,r.id]));return l.filter(x=>!g||fold(x[0]).includes(g));};

/* ---------- çizim ---------- */
/* Yeniden çizimde, yazılmakta olan form alanları korunur (kayıttan sonra S.temiz ile boşalır) */
const KORU=/^(tt-|mp-|nt-|dp-|ea-|s-no$|s-ad$|r-dp$|r-kod$|r-ad$|k-tur$|red-n$|ts-alan$|yk-n$|sci$|sy-i$|yk-s$)/;
function render(){if(!D)return;ISLEV.clear();
 if(!S.role)return bosEkran('lock','Arşiv rolün henüz verilmedi',(D.neden||'')+' Rolü, Arşiv Yönetimi modülünde Kullanıcılar ve birimler ekranından Admin verir.');
 $('app').hidden=false;$('bos').hidden=true;$('app').classList.toggle('nav',!!S.nav&&dar());$('menu-ac').setAttribute('aria-expanded',String(!!S.nav));
 sync();if(!PG[S.page]||R().hide.includes(S.page)){S.page='durum';adresYaz(1);}
 const v=$('view'),yer=S.page+S.role+S.unit,kr={},ak=document.activeElement,od=ak&&ak.id&&v.contains(ak)?[ak.id,ak.selectionStart,ak.selectionEnd]:null;
 if(S.sonS===yer&&!S.temiz)v.querySelectorAll('input,select,textarea').forEach(e=>{if(KORU.test(e.id)&&!(e.id==='sci'||e.id==='sy-i'||e.id==='yk-s'))kr[e.id]=e.value;});S.temiz=0;
 renderSide();renderTop();koy(v,(D.neden?`<div class="card pad uyari" role="note">${ic('lock')} ${esc(D.neden)}</div>`:'')+PG[S.page]());
 for(const k in kr){const e=$(k);if(e&&!e.disabled&&(e.tagName!=='SELECT'||[...e.options].some(o=>o.value===kr[k])))e.value=kr[k];}
 if($('nt-nus'))$('nt-yp').disabled=$('nt-nus').value!=='Koçan seti';
 if(od&&S.sonS===yer){const e=$(od[0]);if(e&&e!==document.activeElement){e.focus({preventScroll:true});try{if(od[1]!=null)e.setSelectionRange(od[1],od[2]);}catch{/* sayı ve tarih kutusunda imleç yoktur */}}}
 S.sonS=yer;const c=v.querySelector('.ax-cubuklar .cur');if(c)c.parentElement.scrollTop=c.offsetTop-c.parentElement.offsetTop;placePop();if(!S.dlg)renderOv();}
/* Yükleniyor, hata ve yetkisiz hâlleri */
function bosEkran(i,b,m,tekrar){$('app').hidden=true;const e=$('bos');e.hidden=false;koy(e,`<div class="card bos-k" role="${tekrar?'alert':'status'}">${ic(i,28)}<h1>${esc(b)}</h1><p>${esc(m)}</p><div class="acts">${tekrar?`<button class="btn p" ${H('click',basla)}>${ic('reset')} Yeniden dene</button>`:''}<a class="btn" href="/panel">Ana sayfaya dön</a></div></div>`);}

/* ---------- adres: #ekran ya da #sorgu=KOD ---------- */
function adresYaz(y){const h='#'+S.page;if(location.hash!==h)history[y?'replaceState':'pushState'](null,'',h);document.title=(titleOf(S.page)||'Arşiv')+' · Arşiv Yönetimi · AIDEXA CORE';}
function adresOku(){const [p,q]=decodeURI(location.hash.slice(1)).split('=');if(titleOf(p)&&p!=='-'){S.page=p;if(p==='sorgu'&&q)S.sorgu=q;const g=groupOf(p);if(g.items.length>1)S.alt[g.id]=true;}}
addEventListener('popstate',()=>{const e=S.page;adresOku();if(D&&S.page!==e){scGeri();S.res=null;S.sec={};taslakKur();render();$('view').scrollTop=0;}});

/* ---------- klavye ---------- */
document.addEventListener('keydown',e=>{
 if(!D||!S.role)return;
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();kK();return;}
 if(e.key==='Escape'){if(S.dlg){dlgKapat();return;}if(S.lpv){S.lpv=null;renderOv();return;}if(S.pv){S.pv=null;renderOv();return;}if(S.nav||S.pop||S.bell||S.pPop){S.nav=false;S.pop=S.pPop=null;S.bell=false;render();}return;}
 const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key],st=e.shiftKey?5:.5;if(!d||W()||/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName))return;
 if(S.page==='t-form'&&S.fSel!=null){const f=getEls(S.dk||'koli')[S.fSel];if(!f)return;e.preventDefault();f.x=Math.max(0,f.x+d[0]*st);f.y=Math.max(0,f.y+d[1]*st);render();}
 else if(S.page==='t-etiket'&&S.ldSel!=null){const L=S.ld[S.ldT],f=L.el[S.ldSel];if(!f)return;e.preventDefault();f.x=Math.max(0,Math.min(L.w-2,f.x+d[0]*st));f.y=Math.max(0,Math.min(L.h-2,f.y+d[1]*st));render();}});
$('zil').addEventListener('click',e=>{e.stopPropagation();if(!D||!S.role)return;S.pop=null;S.bell=!S.bell;render();});
$('ara-ac').addEventListener('click',()=>{if(D&&S.role)qGo();});
$('menu-ac').addEventListener('click',()=>{S.nav=!S.nav;render();});
$('perde').addEventListener('click',()=>{S.nav=false;render();});
new MutationObserver(()=>{if(D&&S.role)renderSide();}).observe(document.documentElement,{attributes:true,attributeFilter:['class']});
matchMedia('(max-width:760px)').addEventListener('change',()=>{S.nav=false;render();});
/* Sekmeye geri dönünce veri tazelenir; yarım kalan okutma, sayım ya da form varsa dokunulmaz */
let sonAl=0;
document.addEventListener('visibilitychange',async()=>{if(document.hidden){sonAl=Date.now();return;}if(!D||!S.role||Date.now()-sonAl<60000||mesgul||S.dlg||S.pv||S.sc||S.sy||S.yk||TASLAKLI.includes(S.page)||S.pEd)return;try{await yenile();render();}catch{/* sonraki işlemde yeniden denenir */}});
async function basla(){try{await yenile();adresOku();adresYaz(1);render();}catch(e){if(e.kod===undefined)throw e;
 bosEkran(e.kod===403?'lock':'x',e.kod===403?'Bu sayfayı görme yetkin yok':e.kod===401?'Oturumun kapandı':e.kod===404?'Arşiv Yönetimi kapalı':'Arşiv kayıtları alınamadı',e.message,![403,404].includes(e.kod));}}
basla();
