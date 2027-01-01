/* EXA-114: ekran durumu. D sunucudan gelen son durumdur; yetki, kapsam ve numara kuralları sunucuda (aidexa_people/belge_kocan) uygulanır, buradaki karşılıkları yalnız göstermek içindir. */
'use strict';
let D=null,TODAYI='',TODAY='';
const BIR=new Map(),TUR=new Map(),DEPO=new Map();
const S={page:'',role:null,filt:{},sort:{},gq:{},pop:null,hid:{},nav:false,dlg:null,pv:null,acik:[],yp:0,ls:{yer:'Tümü',tur:'',depo:'',q:''},kimde:{},ac:{},tn:'tur',ay:'stok',bt:{},ys:null,asgB:'',asg:{},num:{},den:null,excel:false,gr:null,koc:[]};
const W=()=>D.neden?'disabled':'';
const B=(t,r)=>`<span class="badge b-${r}">${esc(t)}</span>`;
const YAPI={gm:'Genel Merkez',sube:'Şube',tem:'Temsilcilik'},GMR=['gm.by','gm.mud','gm.den','gm.adm'];
/* sıra ve adlar sunucudakiyle aynıdır (kurallar.py) */
const ROLES={'gm.by':'Belge Yöneticisi','gm.mud':'İlgili müdürlük müdürü','gm.alt':'Alt birim personeli','gm.den':'Denetmen','gm.adm':'Admin','sube.sby':'Şube Belge Yöneticisi','sube.bm':'Şube birim müdürü','sube.sm':'Şube Müdürü','sube.alt':'Alt birim personeli','tem.bs':'Belge Sorumlusu','tem.tm':'Temsilci','tem.alt':'Alt birim personeli'};
const GROUPS=[{l:'Belge Stoğu',i:'box',items:[['kocan-belge-listesi','Koçan Belge Listesi','pano'],['zimmetli','Zimmetli','archive'],['zimmetsiz','Zimmetsiz','archive']]},
 {l:'İşlemler',i:'box',items:[['stok-girisi','Stok girişi','box']]},
 {l:'Ayarlar ve Tanımlar',i:'gear',items:[['-','Tanımlar'],['tanimlar','Tanımlar','liste'],['rol-yetkileri','Rol yetkileri','kalkan'],['-','Ayarlar'],['ayarlar','Ayarlar','gear']]}];
const SAYFALAR=GROUPS.flatMap(g=>g.items.filter(x=>x[0]!=='-'));
const titleOf=p=>(SAYFALAR.find(x=>x[0]===p)||[])[1]||'',groupOf=p=>GROUPS.find(g=>g.items.some(x=>x[0]===p));
const duz=p=>S.role?D.yetki[p]||'':'',adm=()=>S.role==='gm.adm',kurum=()=>GMR.includes(S.role);
const bAd=b=>(BIR.get(b)||{}).ad||'—';
const yerAd=b=>{const x=BIR.get(b);return !x?'—':x.yapi==='gm'?YAPI.gm:bAd(x.yer);};
/* Yer › üst birim › birim; yerin kendisi ve genel müdürlük yinelenmez */
const yol=b=>{const x=BIR.get(b);if(!x)return '—';const u=BIR.get(x.ust),l=[yerAd(b)];if(u&&!u.merkez&&u.id!==x.yer)l.push(u.ad);if(x.id!==x.yer&&!x.merkez)l.push(x.ad);return l.join(' › ');};
const sayim=t=>t.bicim==='Cilt'?'koçan':'paket',bas=s=>s.charAt(0).toLocaleUpperCase('tr')+s.slice(1);
const sno=(seri,n,h)=>seri+pad(n,h);
const aralikY=r=>`${sno(r.seri,r.ilk,r.hane)} - ${sno(r.seri,r.son,r.hane)}`;
function yukle(d){D=d;TODAYI=d.bugun||'';TODAY=trD(TODAYI);const g=(d.gorevler||[]).find(x=>x.id===d.gorev);S.role=g?g.rol:null;BIR.clear();TUR.clear();DEPO.clear();S.koc=[];if(!S.role)return;
 UC_EK='?gorev='+d.gorev;sakla('aidexa-belge-kocan-gorev',d.gorev);
 d.birimler.forEach(b=>BIR.set(b.id,b));d.turler.forEach(t=>TUR.set(t.id,t));d.depolar.forEach(p=>DEPO.set(p.id,p));
 S.koc=d.kocan.map(([tur,seri,ilk,son,hane,depo,durum,kalan,zb,zk,zt,tarih,no],i)=>{const t=TUR.get(tur),p=DEPO.get(depo),r={i,turId:tur,t,seri,ilk,son,hane,depoId:depo,p,durum,kalan,zb,zk,zt,tarihI:tarih,no};
  return Object.assign(r,{ad:`${bas(sayim(t))} ${aralikY(r)}`,tur:t.ad,tarih:trD(tarih),depo:p.ad,zim:zb?'Zimmetlendi':'Zimmetlenmedi',yer:yerAd(zb||p.birim),birim:zb?bAd(zb):'—',yapi:(BIR.get(zb||p.birim)||{}).yapi});})
  .sort((a,b)=>b.tarihI.localeCompare(a.tarihI)||b.no.localeCompare(a.no)||a.turId-b.turId||b.seri.localeCompare(a.seri)||b.ilk-a.ilk);}
/* Her istek, ekranda seçili görevle gider (K-100); sunucu görevin kişiye ait olduğunu denetler */
const yapB=(tur,v,o)=>yap(tur,{...v,gorev:D.gorev},o);
