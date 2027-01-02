/* EXA-114: sayfa kabuğu: sol menü, üst şerit, açık ekran sekmeleri, adres ve çizim. En son yüklenir ve modülü başlatır. */
'use strict';
const TABAN='/belge-kocan',dar=()=>matchMedia('(max-width:760px)').matches,mini=()=>document.documentElement.classList.contains('menu-dar')&&!dar();
const outBar=()=>'';
function renderOv(){if(S.dlg)koy($('ovl'),dlgHtml());else if(S.pv)koy($('ovl'),pvHtml());else $('ovl').replaceChildren();}
const gorunen=()=>SAYFALAR.filter(x=>duz(x[0])).map(x=>x[0]);

/* ---------- sol menü (KAR-040: ada basınca sayfa açılır, oka basınca yalnız alt menü açılıp kapanır) ---------- */
const ALT='aidexa-belge-kocan-alt-menu';S.alt={};(sakla(ALT)||'').split(',').forEach(k=>{if(k)S.alt[k]=true;});
function altKoy(l,o){S.alt[l]=o;sakla(ALT,Object.keys(S.alt).filter(k=>S.alt[k]).join(','));}
function gAc(g){const it=g.items.filter(x=>x[0]!=='-'&&duz(x[0]));if(it.some(x=>x[0]===S.page)){altKoy(g.l,true);renderSide();}else go(it[0][0]);}
function tg(l,b){const o=!S.alt[l];altKoy(l,o);renderSide();const y=[...document.querySelectorAll('#menu .ui-toggle')].find(x=>x.getAttribute('aria-label').startsWith(l+':'));if(y)y.focus();}
function flyY(e){if(!mini())return;const b=e.querySelector('.gb'),t=e.getBoundingClientRect().top,h=Math.min(innerHeight-16,b.querySelector('.gb-in').children.length*38+50);e.style.setProperty('--ft',Math.max(8,Math.min(t,innerHeight-h-8))+'px');}
const rozet=p=>{const n=SAY[p]?SAY[p]():0;return n?`<em title="İşlem bekleyen ${n} kayıt">${n>99?'99+':n}</em>`:'';};
function renderSide(){let h='';for(const g of GROUPS){const items=g.items.filter(x=>x[0]==='-'||duz(x[0])).filter((x,i,a)=>x[0]!=='-'||(a[i+1]&&a[i+1][0]!=='-'));if(!items.length)continue;if(g.tek){const p=items[0][0],n=rozet(p);h+=`<div class="grp"><div class="ghr"><button class="gh single ${S.page===p?'on':''}" ${S.page===p?'aria-current="page"':''} ${mini()?`aria-label="${g.l}" title="${g.l}"`:''} ${H('click',()=>go(p))}>${ic(g.i)}<span>${g.l}</span>${n}</button></div></div>`;continue;}
  const cur=items.some(x=>x[0]===S.page),open=!!S.alt[g.l];
  h+=`<div class="grp" ${H('mouseenter',function(){flyY(this);})} ${H('focusin',function(){flyY(this);})}><div class="ghr"><button class="gh ${cur?'cur':''}" ${H('click',()=>gAc(g))} ${mini()?`aria-label="${g.l}"`:''}>${ic(g.i)}<span>${g.l}</span></button><button type="button" class="ui-toggle" aria-expanded="${open}" aria-label="${g.l}: ${open?'alt listeyi kapat':'alt listeyi aç'}" title="${open?'Alt listeyi kapat':'Alt listeyi aç'}" ${H('click',function(){tg(g.l,this);})}>${ic('chev')}</button></div><div class="gb ${open?'open':''}"><div><div class="gb-in"${open||mini()?'':' inert'}><div class="fl-ad">${g.l}</div>${items.map(x=>x[0]==='-'?`<div class="gsub">${x[1]}</div>`:`<button class="it ${S.page===x[0]?'on':''}" ${S.page===x[0]?'aria-current="page"':''} ${H('click',()=>go(x[0]))}><span>${ic(x[2])}${titleOf(x[0])}</span>${rozet(x[0])}</button>`).join('')}</div></div></div></div>`;}
 const n=$('menu'),y=n.scrollTop;koy(n,h);n.scrollTop=y;}

/* ---------- üst şerit: konum, kişinin kendi görevleri (K-100), açık ekranlar ---------- */
function renderTop(){const g=D.gorevler.find(x=>x.id===D.gorev),n=D.gorevler.length;koy($('ekran-adi'),`<span class="stk-konum"><span>Belge Koçan Yönetimi</span><i>/</i>${groupOf(S.page).tek?'':`<span>${groupOf(S.page).l}</span><i>/</i>`}<b>${titleOf(S.page)}</b></span>`);$('kim').textContent='';
 koy($('suz'),`<label class="pill"><span>Rol:</span><select id="u-rol" aria-label="Rol" ${n<2?'disabled':''} ${H('change',function(){gorevSec(this.value);})}>${D.gorevler.map(x=>`<option value="${x.id}" ${x===g?'selected':''}>${esc(x.ad)}${n>1&&D.gorevler.filter(y=>y.ad===x.ad).length>1?' · '+esc(x.birimAd):''}</option>`).join('')}</select>${n<2?'':ic('chev',14)}</label><span class="pill stk-birim"><span>Aktif birim:</span><b>${esc(['gm.adm','gm.den'].includes(g.rol)?'Genel Merkez':g.birimAd)}</b></span>`);
 koy($('sekme'),S.acik.map(p=>`<span class="${p===S.page?'on':''}"><button type="button" ${p===S.page?'aria-current="page"':''} ${H('click',()=>go(p))}>${titleOf(p)}</button>${S.acik.length>1?`<button type="button" class="kpt" aria-label="${titleOf(p)} sekmesini kapat" ${H('click',()=>sekmeKapat(p))}>${ic('x',14)}</button>`:''}</span>`).join(''));const on=$('sekme').querySelector('.on');if(on)on.scrollIntoView({block:'nearest',inline:'nearest'});}
function sekmeKapat(p){const i=S.acik.indexOf(p);S.acik.splice(i,1);if(p===S.page)go(S.acik[Math.max(0,i-1)]);else renderTop();}
async function gorevSec(v){if(mesgul)return;try{UC_EK='?gorev='+v;await yenile();Object.assign(S,{gr:null,ys:null,bt:{},num:{},asg:{},den:null,excel:false,filt:{},fsel:{},gq:{},ac:{},kimde:{},syf:{},z:{},akis:null,pv:null});S.ls={yer:'Tümü',tur:'',depo:'',q:''};S.acik=S.acik.filter(duz);if(!duz(S.page))S.page=S.acik[0]||gorunen()[0];adresYaz(1);render();}catch(e){if(e.kod===undefined)throw e;UC_EK='?gorev='+D.gorev;toast(e.message,1);renderTop();}}

/* ---------- çizim ---------- */
function render(){if(!D)return;ISLEV.clear();if(!S.role)return bosEkran('lock','Belge Koçan rolün henüz verilmedi',D.neden||'');
 const g=gorunen();if(!g.length)return bosEkran('lock','Bu rolün görebileceği ekran yok','Ekran yetkilerini Admin, Rol yetkileri bölümünden verir.');
 if(!g.includes(S.page)){S.page=g[0];adresYaz(1);}if(!S.acik.includes(S.page))S.acik.push(S.page);
 $('app').hidden=false;$('bos').hidden=true;$('app').classList.toggle('nav',!!S.nav&&dar());$('menu-ac').setAttribute('aria-expanded',String(!!S.nav));
 const v=$('view'),yer=S.page+D.gorev,ak=document.activeElement,od=ak&&ak.id&&v.contains(ak)?[ak.id,ak.selectionStart,ak.selectionEnd]:null,y=v.scrollTop;
 renderSide();renderTop();koy(v,(D.neden?`<div class="card pad uyari" role="note">${ic('lock')} ${esc(D.neden)}</div>`:'')+PG[S.page]());v.scrollTop=S.sonS===yer?y:0;
 if(od&&S.sonS===yer){const e=$(od[0]);if(e&&e!==document.activeElement){e.focus({preventScroll:true});try{if(od[1]!=null)e.setSelectionRange(od[1],od[2]);}catch{/* sayı ve tarih kutusunda imleç yoktur */}}}
 S.sonS=yer;placePop();if(!S.dlg&&!S.pv)renderOv();}
function bosEkran(i,b,m,tekrar){$('app').hidden=true;const e=$('bos');e.hidden=false;koy(e,`<div class="card bos-k" role="${tekrar?'alert':'status'}">${ic(i,28)}<h1>${esc(b)}</h1><p>${esc(m)}</p><div class="acts">${tekrar?`<button class="btn p" ${H('click',basla)}>${ic('undo')} Yeniden dene</button>`:''}<a class="btn" href="/panel">Ana sayfaya dön</a></div></div>`);}

/* ---------- adres: /belge-kocan/<ekran> ---------- */
function go(p){if(!duz(p))return;if(p!==S.page){S.excel=false;S.den=null;}S.page=p;S.pop=null;S.nav=false;const g=groupOf(p);if(!g.tek&&!S.alt[g.l])altKoy(g.l,true);adresYaz();render();}
function adresYaz(y){const a=TABAN+'/'+S.page;if(location.pathname!==a)history[y?'replaceState':'pushState'](null,'',a);document.title=titleOf(S.page)+' · Belge Koçan Yönetimi · AIDEXA CORE';}
function adresOku(){const p=location.pathname.slice(TABAN.length+1);if(titleOf(p)&&duz(p))S.page=p;else S.page=adm()&&!D.depolar.length?'tanimlar':duz('genel-durum')?'genel-durum':gorunen()[0]||'';if(S.page&&!groupOf(S.page).tek)S.alt[groupOf(S.page).l]=true;}
addEventListener('popstate',()=>{if(!D||!S.role)return;adresOku();render();});

document.addEventListener('keydown',e=>{if(!D||!S.role)return;
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();const a=[...document.querySelectorAll('#view [data-ara]')].find(x=>x.offsetParent);if(a)araAc(a.dataset.ara,1);else kocAra();return;}
 if(e.key==='Escape'){if(S.dlg)dlgKapat();else if(S.pv){S.pv=null;renderOv();}else if(S.nav||S.pop){S.nav=false;S.pop=null;render();}}});
function kocAra(){if(duz('kocan-belge-listesi')){go('kocan-belge-listesi');$('ls-q').focus();}}
$('ara-ac').addEventListener('click',()=>{if(D&&S.role)kocAra();});
$('menu-ac').addEventListener('click',()=>{S.nav=!S.nav;render();});
$('perde').addEventListener('click',()=>{S.nav=false;render();});
new MutationObserver(()=>{if(D&&S.role)renderSide();}).observe(document.documentElement,{attributes:true,attributeFilter:['class']});
matchMedia('(max-width:760px)').addEventListener('change',()=>{S.nav=false;render();});
/* Sekmeye geri dönünce veri tazelenir; yarım kalan form varken dokunulmaz */
const yarim=()=>S.dlg||S.pv||S.akis||Object.values(S.z).some(x=>x&&x.kirli)||S.ys||S.den||S.gr&&(S.gr.karar||S.gr.l||Object.keys(S.gr.r).some(k=>Object.values(S.gr.r[k]).some(Boolean)))||[S.bt,S.num,S.asg].some(x=>Object.keys(x).length);
let sonAl=0;
document.addEventListener('visibilitychange',async()=>{if(document.hidden){sonAl=Date.now();return;}if(!D||!S.role||Date.now()-sonAl<60000||mesgul||yarim())return;try{await yenile();render();}catch{/* sonraki işlemde yeniden denenir */}});
addEventListener('beforeunload',e=>{if(D&&S.role&&yarim())e.preventDefault();});
async function basla(){try{const g=sakla('aidexa-belge-kocan-gorev');if(/^\d{1,9}$/.test(g||''))UC_EK='?gorev='+g;await yenile();if(S.role){adresOku();if(S.page)adresYaz(1);}render();}catch(e){if(e.kod===undefined)throw e;
 bosEkran(e.kod===403?'lock':'x',e.kod===403?'Bu sayfayı görme yetkin yok':e.kod===401?'Oturumun kapandı':e.kod===404?'Belge Koçan Yönetimi kapalı':'Belge koçan kayıtları alınamadı',e.message,![403,404].includes(e.kod));}}
basla();
