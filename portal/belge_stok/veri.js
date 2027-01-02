/* EXA-114: ekran durumu. D sunucudan gelen son durumdur; yetki, kapsam ve numara kuralları sunucuda (aidexa_people/belge_kocan) uygulanır, buradaki karşılıkları yalnız göstermek içindir. */
'use strict';
let D=null,TODAYI='',TODAY='';
const BIR=new Map(),TUR=new Map(),DEPO=new Map();
const S={page:'',role:null,filt:{},sort:{},gq:{},pop:null,hid:{},nav:false,dlg:null,pv:null,acik:[],yp:0,ls:{yer:'Tümü',tur:'',depo:'',q:''},kimde:{},ac:{},tn:'tur',ay:'stok',bt:{},ys:null,asgB:'',asg:{},num:{},den:null,excel:false,gr:null,z:{},akis:null,surum:0,koc:[]};
const W=()=>D.neden?'disabled':'';
const B=(t,r)=>`<span class="badge b-${r}">${esc(t)}</span>`;
const YAPI={gm:'Genel Merkez',sube:'Şube',tem:'Temsilcilik'},GMR=['gm.by','gm.mud','gm.den','gm.adm'];
/* sıra ve adlar sunucudakiyle aynıdır (kurallar.py) */
const ROLES={'gm.by':'Belge Yöneticisi','gm.mud':'İlgili müdürlük müdürü','gm.alt':'Alt birim personeli','gm.den':'Denetmen','gm.adm':'Admin','sube.sby':'Şube Belge Yöneticisi','sube.bm':'Şube birim müdürü','sube.sm':'Şube Müdürü','sube.alt':'Alt birim personeli','tem.bs':'Belge Sorumlusu','tem.tm':'Temsilci','tem.alt':'Alt birim personeli'};
const GROUPS=[{l:'Genel Durum',i:'gosterge',tek:1,items:[['genel-durum','Genel Durum','gosterge']]},{l:'Görevlerim',i:'gorev',tek:1,items:[['gorevlerim','Görevlerim','gorev']]},
 {l:'Talep',i:'pano',items:[['yeni-talep','Yeni talep','ekle'],['taleplerim','Taleplerim','doc'],['gelen-talepler','Gelen talepler','gelen']]},
 {l:'Belge Stoğu',i:'box',items:[['kocan-belge-listesi','Koçan Belge Listesi','pano'],['zimmetli','Zimmetli','archive'],['zimmetsiz','Zimmetsiz','archive']]},
 {l:'İşlemler',i:'edit',items:[['stok-girisi','Stok girişi','stokgir'],['kullanimlar','Kullanımlar','chk'],['iade-islemleri','İade işlemleri','iade']]},
 {l:'Transferler',i:'transfer',items:[['-','Genel Merkez ve şube'],['gelen-transferler','Gelen transferler','dl'],['giden-transferler','Giden transferler','gonder'],['-','Temsilcilik'],['gelen-transferler-temsilcilik','Gelen transferler','dl'],['giden-transferler-temsilcilik','Giden transferler','gonder']]},
 {l:'Klasör İşlemleri',i:'klasor',tek:1,items:[['klasor-islemleri','Klasör İşlemleri','klasor']]},
 {l:'Raporlar',i:'grafik',items:[['-','Stok'],['rapor-birim-bazli-stok','Birim bazlı stok','katman'],['rapor-kocan-takip-listesi','Koçan Takip Listesi','izgara'],['rapor-stok-girisleri','Stok girişleri','stokgir'],['rapor-stok-cikislari','Stok çıkışları','kamyon'],['-','Kullanım'],['rapor-belge-kocan-kullanimi','Belge koçan kullanımı','cizgi'],['rapor-iptal-ve-zayi','İptal ve zayi raporu','yasak'],
  ['-','Zimmet ve iade'],['rapor-alinan-zimmetler','Alınan zimmetler','teslim'],['rapor-iade-edilen-zimmetler','İade edilen zimmetler','degis'],['rapor-zimmet-tutanaklari','Zimmet tutanakları','imza'],['-','Transfer'],['rapor-transfer','Transfer raporu','transfer'],['-','Klasör'],['rapor-klasor','Klasör raporu','klasor'],['-','Denetim'],['rapor-celiski','Çelişki raporu','uyari']]},
 {l:'Ayarlar ve Tanımlar',i:'gear',items:[['-','Tanımlar'],['tanimlar','Tanımlar','liste'],['rol-yetkileri','Rol yetkileri','kalkan'],['-','Ayarlar'],['ayarlar','Ayarlar','gear'],['-','Tasarım'],['formlar','Formlar','form']]}];
const SAYFALAR=GROUPS.flatMap(g=>g.items.filter(x=>x[0]!=='-'));
/* Talep açabilen rolde "Taleplerim", ötekinde "Talepler" yazar (K-55) */
const titleOf=p=>p==='taleplerim'&&D&&!duz('yeni-talep')?'Talepler':(SAYFALAR.find(x=>x[0]===p)||[])[1]||'',groupOf=p=>GROUPS.find(g=>g.items.some(x=>x[0]===p));
const duz=p=>S.role?D.yetki[p]||'':'',adm=()=>S.role==='gm.adm',kurum=()=>GMR.includes(S.role);
const bAd=b=>(BIR.get(b)||{}).ad||'—';
const yerAd=b=>{const x=BIR.get(b);return !x?'—':x.yapi==='gm'?YAPI.gm:bAd(x.yer);};
/* Yer › üst birim › birim; yerin kendisi ve genel müdürlük yinelenmez */
const yol=b=>{const x=BIR.get(b);if(!x)return '—';const u=BIR.get(x.ust),l=[yerAd(b)];if(u&&!u.merkez&&u.id!==x.yer)l.push(u.ad);if(x.id!==x.yer&&!x.merkez)l.push(x.ad);return l.join(' › ');};
const sayim=t=>t.bicim==='Cilt'?'koçan':'paket',bas=s=>s.charAt(0).toLocaleUpperCase('tr')+s.slice(1);
const sno=(seri,n,h)=>seri+pad(n,h);
const aralikY=r=>`${sno(r.seri,r.ilk,r.hane)} - ${sno(r.seri,r.son,r.hane)}`;
function yukle(d){D=d;S.surum++;TODAYI=d.bugun||'';TODAY=trD(TODAYI);const g=(d.gorevler||[]).find(x=>x.id===d.gorev);S.role=g?g.rol:null;BIR.clear();TUR.clear();DEPO.clear();S.koc=[];if(!S.role)return;
 UC_EK='?gorev='+d.gorev;sakla('aidexa-belge-kocan-gorev',d.gorev);
 d.birimler.forEach(b=>BIR.set(b.id,b));d.turler.forEach(t=>TUR.set(t.id,t));d.depolar.forEach(p=>DEPO.set(p.id,p));
 S.koc=d.kocan.map(([tur,seri,ilk,son,hane,depo,durum,kalan,zb,zk,zt,tarih,no,id,yolda,iade,dip,say,ben,gir],i)=>{const t=TUR.get(tur),p=DEPO.get(depo),r={i,turId:tur,t,seri,ilk,son,hane,depoId:depo,p,durum,kalan,zb,zk,zt,tarihI:tarih,no,id,yolda,iade,dip,say,ben,gir};
  return Object.assign(r,{ad:`${bas(sayim(t))} ${aralikY(r)}`,tur:t.ad,tarih:trD(tarih),depo:p.ad,zim:zb?'Zimmetlendi':'Zimmetlenmedi',yer:yerAd(zb||p.birim),birim:zb?bAd(zb):'—',yapi:(BIR.get(zb||p.birim)||{}).yapi});})
  .sort((a,b)=>b.tarihI.localeCompare(a.tarihI)||b.no.localeCompare(a.no)||a.turId-b.turId||b.seri.localeCompare(a.seri)||b.ilk-a.ilk);}
/* Her istek, ekranda seçili görevle gider (K-100); sunucu görevin kişiye ait olduğunu denetler */
const yapB=(tur,v,o)=>yap(tur,{...v,gorev:D.gorev},o);
