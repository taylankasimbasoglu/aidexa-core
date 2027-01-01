/* EXA-151: ekran durumu ve ekranda gösterilen hesaplar. D sunucudan gelen son durumdur; M tüm birimlerin, S seçili birimin kayıtlarını tutar.
   Kurallar sunucuda (aidexa_people/arsiv) uygulanır; buradaki karşılıkları yalnız düğmeleri açıp kapatmak ve önizleme göstermek içindir. */
'use strict';
let D=null,TODAYI='',TODAY='',BUYIL=0,UNITS=[];
const M={gelen:[],paket:[],koli:[],sandik:[],raf:[]};
const S={page:'durum',open:null,role:'',mini:false,unit:'',period:'',bell:false,filt:{},sort:{},gq:{},pop:null,sorgu:'',rF:'',rTo:'',exP:{},exK:{},selK:null,kTab:'paket',selS:null,sTab:'koli',selR:null,selT:null,sc:null,res:null,oTab:'koli',newIds:[],pF:'hazir',mTur:'',newTur:false,dP:'yil',uF:'Tümü',gY:'Tümü',pv:null,ldT:'paket',ldSel:null,newArch:false,
 tur:[],kapT:[],depo:[],oda:[],kisi:[],talep:[],imhaL:[],sayimL:[],nos:{},kur:{},kurL:[],perm:{},bil:{},ld:{},dd:{},ent:{log:[]}};
const R=()=>ROLES[S.role]||{n:'Rol verilmedi',lv:'',w:false,ap:'',hide:[]};
const birimId=ad=>(UNITS.find(x=>x[0]===ad)||[])[2]||null;
/* Yazma isteğine birim: tek birim gören hesapta sunucu kendi birimini kullanır */
const bir=()=>birimId(curUnit());
function yukle(d){
 const ilk=!D;D=d;TODAYI=d.bugun;TODAY=trD(TODAYI);BUYIL=+TODAYI.slice(0,4);S.role=(d.ben&&d.ben.rol)||'';
 if(!S.role){UNITS=[];return;}
 UNITS=d.birimler.map(b=>[b.ad,b.tip,b.id,b.kod]);
 for(const r in ROLES)if(r!=='admin'&&d.yetki[r])ROLES[r].hide=Object.keys(d.yetki[r]).filter(e=>d.yetki[r][e]==='-');
 Object.assign(S,{tur:d.turler,kapT:d.klasorler,depo:d.depo,oda:d.oda,kisi:d.kisiler,talep:d.talep,imhaL:d.imha,sayimL:d.sayim,kur:d.kural,perm:kopya(d.yetki),donem:d.donem.donem,sandikKap:d.donem.sandik,iadeG:d.donem.iade,kurL:d.kuralGecmis.map(k=>{const x=KURAL.find(q=>q.k===k.k),a=v=>(x&&x.o.find(o=>o[0]===v)||[])[1]||v;return {t:k.t,l:x?x.l:k.k,e:a(k.e),y:a(k.y),n:k.n,k:k.kim};})});
 S.ent.log=d.aktarim;S.nos=kopya(d.numara);if(ilk||!TASLAKLI.includes(S.page))taslakKur();
 for(const k in M)M[k]=d[k];
 if(ilk||!unitsFor(R().lv).includes(S.unit)){const l=unitsFor(R().lv);S.unit=l.includes(d.ben.birim)&&R().lv!=='G'?d.ben.birim:l[0]||'';S.period=String(BUYIL);S.sorgu='';}
 hrkTemizle();arsivKur();scUygula();sync();
}
/* Kaydet düğmesi olan tasarım ekranları: sunucudaki kayıtlı hâl, ekran değişince ya da kaydedince yeniden alınır */
const TASLAKLI=['t-etiket','t-form'];
function taslakKur(){['belge','paket','koli','sandik','raf'].forEach(k=>S.ld[k]=D.etiket[k]?kopya(D.etiket[k]):defLay(k));DOCS.forEach(([k])=>S.dd[k]=D.form[k]?kopya(D.form[k]):defDoc(k));}
function sync(){for(const k in M)S[k]=M[k].filter(x=>!x.gone&&(allScope()||x.birim===S.unit));}

/* ---- hareket kayıtları: istendikçe okunur, her değişiklikte önbellek boşalır */
let HRK={};const hrkTemizle=()=>{HRK={};};
function hrkAl(q){const a=new URLSearchParams(Object.entries(q).filter(x=>x[1])).toString(),o=HRK[a]||(HRK[a]={l:null});if(!o.l&&!o.h&&!o.is){o.is=1;iste(UC+'/hareket?'+a).then(d=>{o.l=d.satirlar;o.kes=d.kesildi;},e=>{o.h=e.message;}).finally(()=>{o.is=0;if(HRK[a]===o)render();});}return o;}
function hrkTbl(id){const o=hrkAl({kayit:id});return o.h?`<div class="empty">${esc(o.h)}</div>`:!o.l?'<div class="empty">Hareketler yükleniyor…</div>':o.l.length?`<table><thead><tr><th>Zaman</th><th>Kayıt</th><th>İşlem</th><th>Yapan</th></tr></thead><tbody>${o.l.map(h=>`<tr><td data-s="white-space:nowrap">${esc(h.t)}</td><td class="mono">${esc(h.id)}</td><td>${esc(h.o)}</td><td>${esc(h.k)}</td></tr>`).join('')}</tbody></table>`:'<div class="empty">Hareket kaydı yok</div>';}

const RO=['olustur','t-rol'];
const ROLES={
 ay_t:{n:'Arşiv Yöneticisi',lv:'T',k:'AY',w:true,ap:'',hide:['t-rol']},
 ay_s:{n:'Arşiv Yöneticisi',lv:'Ş',k:'AY',w:true,ap:'',hide:['t-rol']},
 ay_g:{n:'Arşiv Yöneticisi',lv:'G',k:'AY',w:true,ap:'',hide:['t-rol'],un:'Arşiv İşlemleri Uzmanı · Arşiv Birimi'},
 temsilci:{n:'Temsilci',lv:'T',k:'TM',w:false,ap:'Temsilci',hide:RO},
 subeidari:{n:'İdari İşler Müdürü',lv:'Ş',k:'İİ',w:false,ap:'İdari İşler Müdürü',hide:RO,un:'Şube'},
 subemud:{n:'Şube Müdürü',lv:'Ş',k:'ŞM',w:false,ap:'Şube Müdürü',hide:RO,un:'İdari İşler Müdürü tanımlı değilse'},
 subebsk:{n:'Şube Başkanı',lv:'Ş',k:'ŞB',w:false,ap:'Şube Başkanı',hide:RO},
 idari:{n:'İdari İşler Müdürü',lv:'G',k:'İİ',w:false,ap:'İdari İşler Müdürü',hide:RO,un:'Arşiv Müdürü olarak'},
 yhd:{n:'Yönetim Hizmetleri Direktörü',lv:'G',k:'YH',w:false,ap:'Yönetim Hizmetleri Direktörü',hide:RO},
 gm:{n:'Genel Müdür',lv:'G',k:'GM',w:false,ap:'Genel Müdür',hide:RO},
 denetmen:{n:'Denetmen',lv:'G',k:'DN',w:false,ap:'',hide:['olustur']},
 birimsor:{n:'Birim Sorumlusu',lv:'*',k:'BS',w:false,ap:'',hide:['olustur','t-rol','entegre','mpaket','gelen','t-tur','t-etiket','t-donem','t-depo','t-numara','t-form'],un:'Belge talep eder'},
 birimmud:{n:'İlgili Birim Müdürü',lv:'*',k:'BM',w:false,ap:'',hide:['olustur','t-rol'],un:'Genel merkezde talep onayı'},
 admin:{n:'Admin',lv:'G',k:'AD',w:true,ap:'*',hide:[]}
};
const LVN={T:'Temsilcilik','Ş':'Şube',G:'Genel Merkez'};
const CHAIN={Temsilcilik:['Temsilci'],'Şube':['İdari İşler Müdürü / Şube Müdürü','Şube Başkanı'],'Genel Merkez':['İdari İşler Müdürü','Yönetim Hizmetleri Direktörü','Genel Müdür']};
const GROUPS=[
 {id:'durum',l:'Genel Durum',i:'home',items:[['durum','Genel Durum']]},
 {id:'gorev',l:'Görevlerim',i:'chk',items:[['gorev','Görevlerim']]},
 {id:'sorgu',l:'Belge Sorgulama',i:'search',items:[['sorgu','Belge Sorgulama']]},
 {id:'hazir',l:'Paket Hazırlık',i:'inbox',items:[['entegre','Belge entegrasyonu','sync'],['mpaket','Manuel paket oluştur','edit'],['gelen','Paketi hazır belgeler','inbox'],['paket','Paketler ve klasörler','pkg']]},
 {id:'arsiv',l:'Arşiv Yönetimi',i:'archive',items:[['koli','Koli listesi','box'],['sandik','Sandık listesi','archive'],['raf','Raf listesi','shelf'],['olustur','Arşiv oluşturma','scan'],['sayim','Raf sayımı','shelf'],['imha','Saklama ve imha','clock']]},
 {id:'talep',l:'Belge Talepleri',i:'doc',items:[['ytalep','Yeni talep','plus'],['talep','Talepler','doc']]},
 {id:'onay',l:'Onaylar',i:'shield',items:[['onay','Onaylar']]},
 {id:'rapor',l:'Raporlar',i:'chart',items:[['gecmis','Yıllara göre arşiv','cal'],['r-birim','Birimlere göre arşiv','warehouse'],['r-paket','Paket raporu','pkg'],['r-koli','Koli raporu','box'],['r-sandik','Sandık raporu','archive'],['r-raf','Raf raporu','shelf'],['r-onay','Onay süreci raporu','shield'],['r-talep','Belge talep raporu','doc'],['r-iade','İade takip raporu','clock'],['r-ent','Entegrasyon aktarım raporu','sync'],['r-hrk','Arşiv hareket raporu','clock']]},
 {id:'ayar',l:'Ayarlar ve Tanımlar',i:'gear',sec:'Yönetim',items:[['-','Tanımlar'],['t-tur','Belge türleri ve kapasite','layers'],['t-donem','Dönem ve saklama','cal'],['t-depo','Depo, oda ve raf tanımları','warehouse'],['t-numara','Numara tanımları','hash'],['t-durum','Durum tanımları','tag'],['t-bildirim','Bildirim ayarları','bell'],['t-kural','İşlem kuralları','shield'],['-','Tasarım'],['t-etiket','Etiket tasarımı','tag'],['t-form','Formlar','doc'],['-','Kullanıcı ve yetki'],['t-kul','Kullanıcılar ve birimler','users'],['t-vek','Vekâlet','cal'],['t-yetki','Rol ve yetkiler','shield'],['t-rol','Rol tanımları ve onay akışları','users']]}
];
const groupOf=p=>GROUPS.find(g=>g.items.some(x=>x[0]===p));
const titleOf=p=>{for(const g of GROUPS)for(const x of g.items)if(x[0]===p)return x[1];return '';};
const ARSP=['sayim','entegre','mpaket','gelen','paket','koli','sandik','raf','olustur','gecmis'];
const W=()=>{if(D&&D.neden)return 'disabled';if(ARSP.includes(S.page)&&!R().w)return 'disabled';const v=S.perm&&S.perm[S.role]&&S.perm[S.role][S.page];return (v?v==='İ':R().w)?'':'disabled';};
const coz=(b,a)=>a.map(x=>x.includes(' / ')?(idariVar(b)?'İdari İşler Müdürü':'Şube Müdürü'):x);
const KURAL=[
 {k:'geri',l:'Geri gönderilen kayıt yeniden gönderilince',o:[['bas','Onay ilk adımdan başlar','Önceki onaylar silinir, bütün onay sahipleri kaydı yeniden görür.'],['kal','Geri gönderen adımdan sürer','Önceki adımların onayı geçerli kalır, kayıt doğrudan geri gönderen onay sahibine gider.']]},
 {k:'koli',l:'Onayda veya arşivlenmiş paketi olan koli',o:[['yok','Yeniden açılamaz','Önce paketler onaydan geri çekilir. Arşivlenmiş paketi olan koli hiç açılamaz.'],['onay','Yalnız onaydaysa açılabilir','Onaydaki paketler onaydan çekilir ve koli açılır. Arşivlenmiş paketi olan koli açılamaz.'],['hep','Her durumda açılabilir','Onaydaki paketler onaydan çekilir. Arşivlenmiş paketler arşivlenmiş kalır ve koliden çıkarılamaz.']]},
 {k:'uz',l:'İade süresi uzatma isteğine karar veren',o:[['ay','Arşiv Yöneticisi','Arşiv Yöneticisi isteği onaylar veya reddeder.'],['ilk','Arşiv onayının ilk sahibi','Temsilcilikte Temsilci, şubede İdari İşler Müdürü (yoksa Şube Müdürü), genel merkezde İdari İşler Müdürü karar verir.'],['yok','Onay gerekmez','Talep edenin yazdığı yeni tarih hemen geçerli olur.']]},
 {k:'imha',l:'İmha listesinin onayı',o:[['sira','Arşiv onayıyla aynı sıra','Liste, birimin arşiv onay sırasındaki herkesten geçer.'],['son','Yalnız son onay sahibi','Listeyi yalnız birimin son onay sahibi onaylar: Temsilci, Şube Başkanı veya Genel Müdür.']]},
 {k:'eksik',l:'Yaprağı eksik koçan',o:[['ack','Açıklamayla paketlenir','Eksiğin nedeni yazılmadan paket oluşmaz.'],['yok','Paketlenemez','Eksik yaprak tamamlanmadan paket oluşmaz.'],['serbest','Açıklamasız da paketlenir','Eksik sayısı kaydedilir, açıklama isteğe bağlıdır.']]}];
const kapHam=t=>t.kap?S.kapT.find(k=>k.id===t.kap):null,kapOf=t=>{const k=kapHam(t);return k&&k.on&&k.n&&k.n>=(t.birim==='koçan'?t.yaprak:1)?k:null;};
const pB=t=>{const k=kapOf(t);return k?(t.birim==='koçan'?Math.floor(k.n/t.yaprak):k.n):t.paket;},kapS=t=>kapOf(t)?'klasör':'paket';
const KW=p=>p&&p.kapAd?'Klasör':'Paket';
const pkS=l=>{const k=l.filter(p=>p.kapAd).length,n=l.length-k;return [n||!k?n+' paket':'',k?k+' klasör':''].filter(Boolean).join(', ');};
/* Belge yılı: yb = [{y:yıl, son:o yılın son numarası}]; yoksa kaydın tarihi */
const ybOf=x=>x.yb||[{y:+(x.tarih||TODAYI).slice(0,4),son:x.son}];
const ybKes=(x,a,b)=>{const l=ybOf(x).filter((q,i,d)=>q.son>=a&&(i?d[i-1].son+1:x.ilk)<=b).map(q=>({y:q.y,son:Math.min(q.son,b)}));return l;};
const yilL=x=>x.sonT?[...new Set([+x.ilkT.slice(0,4),+x.sonT.slice(0,4)])]:[...new Set(ybOf(x).map(q=>q.y))];
const yilS=x=>yilL(x).join('–'),yilSon=x=>Math.max(...yilL(x));
const yilK=(g,t)=>{const l=ybOf(g);let b=g.ilk;const p=l.map(q=>{const n=q.son-b+1;b=q.son+1;return `${q.y}: ${fmt(n)}`;});return {yilT:l.length>1?p.join(' · '):String(l[0].y),yilN:ayri(t)?(yilBitti(g,t)?`${l[0].y} ayrı paket olur`:''):l.length>1?'Aynı pakete girer':''};};
const ayri=t=>t.yil==='ayri';
/* Koçan bölünmez: yıl koçanın ortasında değişirse koçan başladığı yılın paketinde kalır */
const yilUc=(g,t)=>{const u=t.birim==='koçan'?t.yaprak:1,e=ybOf(g)[0].son;return Math.min(g.son,g.ilk-1+Math.ceil((e-g.ilk+1)/u)*u);};
const yilBitti=(g,t)=>ayri(t)&&(ybOf(g)[0].y<BUYIL||yilUc(g,t)<g.son);
const kurO=(k,v)=>KURAL.find(x=>x.k===k).o.find(o=>o[0]===v);
const uzN=t=>coz(t.birim,CHAIN[unitType(t.birim)]||CHAIN.Temsilcilik)[0];
const uzAd=(t,z)=>(z||S.kur.uz)==='ilk'?uzN(t):'Arşiv Yöneticisi';
const canUz=(t,z)=>{if((z||S.kur.uz)!=='ilk')return !!R().w;const n=uzN(t),a=R().ap;return a==='*'||!!vekOf(n,t.birim)||(a===n&&LVN[R().lv]===unitType(t.birim));};
const chainOf=p=>{const c=coz(p.birim,CHAIN[unitType(p.birim)]||CHAIN.Temsilcilik);return p.kz==='son'?c.slice(-1):c;};
const done=p=>p.on>chainOf(p).length;
const pend=p=>p.on>=1&&!done(p);
const nextAp=p=>pend(p)?chainOf(p)[p.on-1]:null;
const canAp=p=>{const a=R().ap,nx=nextAp(p);if(!nx)return false;if(vekOf(nx,p.birim))return true;if(S.perm&&S.perm[S.role]['a-onay']!=='İ')return false;return a==='*'||(!!a&&LVN[R().lv]===unitType(p.birim)&&a===nextAp(p));};
const nextId=k=>numF(k,Math.max(S.nos[k].bas-1,(D.sonNo||{})[k]||0)+1);
const B=(t,k)=>`<span class="badge b-${k}">${esc(t)}</span>`;
const durB=d=>B(d,{'Birikiyor':'n','Paketlenebilir':'i','Paketlemeye hazır':'w','Açık':'w','Tamamlandı':'ok','Koliye hazır':'i','Kolide':'ok','Rafta':'ok','Rafa konmadı':'w','Onay bekliyor':'w','Teslime hazır':'i','Teslim edildi':'i','İade edildi':'ok','İade gecikti':'r','Reddedildi':'r','Geri çekildi':'n','Geri gönderildi':'r','Arşivlendi':'ok','Hazırlanıyor':'n','Etkin':'ok','Planlandı':'i','Bitti':'n','Sonlandırıldı':'n','İmha edildi':'n','İmhaya hazır':'i','Çalışıyor':'ok','İzinde':'w','Ayrıldı':'r','Tam':'ok','Eksik':'r','Fazla':'w','Hasarlı':'r'}[d]||'n');
const T=ad=>S.tur.find(t=>t.ad===ad)||{};
const sno=id=>String(id).replace(/^\D+/,'');
const PAL=[1,4,5,7,3,2,6,8].map(n=>`var(--c${n})`);

const unitType=u=>(UNITS.find(x=>x[0]===u)||[])[1]||'Genel Merkez';
const allScope=()=>S.unit==='Tüm kurum';
const curUnit=()=>allScope()?'Genel Merkez':S.unit;
const unitsFor=lv=>lv==='G'?['Tüm kurum',...UNITS.map(u=>u[0])]:lv==='*'?UNITS.map(u=>u[0]):UNITS.filter(u=>u[1]===LVN[lv]).map(u=>u[0]);
const ayrik=k=>k.durum==='Ayrıldı';
const kisiN=(n,b)=>S.kisi.find(k=>!ayrik(k)&&k.rol&&ROLES[k.rol].n===n&&k.birim===b);
const adOf=(n,b)=>(kisiN(n,b)||{}).ad||'';
const kimR=(n,b)=>n+(adOf(n,b)?' · '+adOf(n,b):'');
const ben=()=>D&&D.ben&&D.ben.rol?D.ben:null;
const idariVar=b=>S.kisi.some(k=>!ayrik(k)&&k.rol==='subeidari'&&k.birim===b);
const vekOf=(n,b)=>((ben()||{}).vekil||[]).find(v=>v.rolN===n&&v.birim===b)||null;
const kimim=()=>{const m=ben();return R().n+(m?' · '+m.ad:'');};
const TCHAIN={Temsilcilik:['Arşiv Yöneticisi','Temsilci'],'Şube':['Arşiv Yöneticisi','İdari İşler Müdürü / Şube Müdürü','Şube Başkanı'],'Genel Merkez':['İlgili Birim Müdürü','Arşiv Yöneticisi','İdari İşler Müdürü','Yönetim Hizmetleri Direktörü','Genel Müdür']};
const rafOf=id=>M.raf.find(x=>x.id===id);
const kodAd=x=>x?(x.kod?x.kod+' · ':'')+x.ad:'—',depS=a=>kodAd(S.depo.find(d=>d.ad===a)||{ad:a}),odaS=r=>kodAd(S.oda.find(o=>o.depo===r.depo&&o.ad===r.oda)||{ad:r.oda||'—'}),rafS=r=>r.id+(r.ad?' · '+r.ad:'');
const konumS=p=>{if(!p)return '—';const k=M.koli.find(x=>x.id===p.koli),s=k&&M.sandik.find(x=>x.id===k.sandik),r=s&&rafOf(s.raf);return [...(r?[depS(r.depo),odaS(r),'Raf '+rafS(r)]:['Rafa konmadı']),s?'Sandık No '+sno(s.id):'Sandığa alınmadı',k?'Koli '+k.id:'Koliye alınmadı',KW(p)+' '+p.id].join(' › ');};
const disari=p=>S.talep.filter(t=>t.paket===p.id&&t.teslim&&!t.iade);
const tChain=t=>coz(t.birim,TCHAIN[unitType(t.birim)]||TCHAIN.Temsilcilik);
const tScope=()=>S.talep.filter(t=>allScope()||t.birim===S.unit);
const tDone=t=>!t.red&&!t.geri&&t.on>=tChain(t).length;
const tNext=t=>t.red||t.geri||tDone(t)?null:tChain(t)[t.on];
const canT=t=>{const s=tNext(t);if(s&&vekOf(s,t.birim)&&!(t.acanS&&ben()&&t.acanS===ben().s))return true;if(!s||(S.perm&&S.perm[S.role]['a-tonay']!=='İ'))return false;if(R().ap==='*')return true;if(R().lv!=='*'&&LVN[R().lv]!==unitType(t.birim))return false;return s.split(' / ').includes(R().n);};
const tDurum=t=>t.geri?'Geri çekildi':t.red?'Reddedildi':t.iade?'İade edildi':t.teslim?(t.iadePlan<TODAYI?'İade gecikti':'Teslim edildi'):tDone(t)?'Teslime hazır':'Onay bekliyor';
const ucode=u=>(UNITS.find(x=>x[0]===u)||[])[3]||'';
const numF=(k,n,u)=>{const t=S.nos[k],p=[t.pre];if(t.yil)p.push(BUYIL);if(t.birim)p.push(ucode(u||curUnit()));p.push(pad(n,t.hane));return p.join(t.sep);};
const NP=k=>S.nos[k].pre+S.nos[k].sep;
const fmtNo=(n,u)=>numF('talep',n,u);
const nextT=()=>{const t=S.nos.talep,b=curUnit(),l=Object.entries(D.talepSay||{}).filter(([k])=>{const [x,y]=k.split('|');return (!t.birim||x===b)&&(!(t.yil&&t.sifirla)||+y===BUYIL);});return fmtNo(t.bas+l.reduce((a,x)=>a+x[1],0),curUnit());};
const selTalep=id=>{S.selT=id;S.redT=null;render();};
function tSteps(t){const c=tChain(t),n=c.length,ch=['Talep eden',...c,'Teslim','İade'];return `<div class="steps" data-s="flex-wrap:wrap;row-gap:8px">${ch.map((x,i)=>{let ok,w,no=false;if(i===0){ok=t.on>=0;w=false}else if(i<=n){ok=t.on>=i;no=!!t.red&&t.on===i-1;w=!t.red&&!t.geri&&t.on===i-1}else if(i===n+1){ok=!!t.teslim;w=tDone(t)&&!t.teslim}else{ok=!!t.iade;w=!!t.teslim&&!t.iade}return `${i?'<span class="sl"></span>':''}<span class="st ${no?'no':ok?'ok':w?'wait':''}"><i>${no?ic('x',12):ok?ic('check',12):i+1}</i>${esc(x)}</span>`;}).join('')}</div>`;}
function talepBelge(t){const p=M.paket.find(x=>x.id===t.paket),k=p&&M.koli.find(x=>x.id===p.koli),s=k&&M.sandik.find(x=>x.id===k.sandik);const row=(a,b)=>`<tr><td data-s="width:32%"><b>${a}</b></td><td>${b}</td></tr>`;
 return `<div class="sheet">${sheetHead('Arşivden Belge Talep Tutanağı',t.id,`<div>${esc(t.birim)}</div>`)}<table><tbody>${row('Birim',esc(t.birim))}${row('Belge türü',esc(t.tur))}${row('Belge',`<span class="mono">${esc(t.belge)}</span>`)}${row('Arşiv konumu',esc(konumS(p)))}${row('Nüsha',esc(t.nusha||(p||{}).nusha||'—'))}${row('Talep sahibi',esc(kimR(t.sahip||'Birim Sorumlusu',t.birim)))}${row('Kaydı açan',esc(kimR(t.acan||'Birim Sorumlusu',t.birim)))}${row('Talep nedeni',esc(t.neden))}${row('Talep tarihi',trD(t.tarih))}${row('Durum',tDurum(t))}${t.red?row('Ret',`${esc(t.red.adim)} · ${trD(t.red.tarih)} · ${esc(t.red.neden)}`):''}${row('Teslim alan',t.teslim?esc(t.teslim.alan):'—')}${row('Teslim tarihi',t.teslim?trD(t.teslim.tarih):'—')}${row('Planlanan iade tarihi',trD(t.iadePlan))}${row('İade tarihi',t.iade?trD(t.iade):'—')}${t.iade?row('İade durumu',esc(t.iadeDr||'Tam')+(t.iadeAc?' · '+esc(t.iadeAc):'')):''}</tbody></table>
 <h3 data-s="margin:16px 0 8px;font-size:13px">Onay süreci</h3><table><thead><tr><th>Sıra</th><th>Onay adımı</th><th>Onaylayan</th><th>Durum</th></tr></thead><tbody>${tChain(t).map((n,i)=>`<tr><td>${i+1}</td><td>${n}</td><td>${esc(((t.im||[]).find(m=>m.i===i)||{}).k||(t.on>i||(t.red&&t.on===i)?adOf(n,t.birim):'')||'—')}</td><td>${t.on>i?'Onaylandı':t.red&&t.on===i?'Reddetti':'—'}</td></tr>`).join('')}</tbody></table>
 ${sigT(t)}</div>`;}
const UST={Temsilcilik:['Temsilci'],'Şube':['İdari İşler Müdürü','Şube Müdürü','Şube Başkanı'],'Genel Merkez':['İdari İşler Müdürü','Yönetim Hizmetleri Direktörü','Genel Müdür']};
function sahipSel(can){const r=R();let o;if(S.role==='birimsor')o=['Birim Sorumlusu'];else if(r.ap&&r.ap!=='*')o=[r.n];else o=['Birim Sorumlusu',...(UST[unitType(curUnit())]||[])];return `<select id="tt-sah" class="inp" ${can&&o.length>1?'':'disabled'}>${o.map(x=>`<option value="${x}">${x}${x==='Birim Sorumlusu'?' (birim talebi)':' (üst amir talebi)'}</option>`).join('')}</select>`;}
const nusO=t=>t.nusha==='Asıl + suret'?['Asıl','Suret']:[t.nusha];
function est(t,adet){const koc=t.birim==='koçan'?Math.round(adet/t.yaprak):0;let paket;
 if(t.birim==='koçan')paket=Math.ceil(koc/pB(t));else if(t.nusha==='Asıl + suret')paket=Math.ceil(adet/pB(t))*2;else paket=Math.ceil(adet/pB(t));
 return {koc,paket,koli:Math.ceil(paket/(t.koli||1))};}
function scopeUnits(){if(!allScope())return [S.unit];return UNITS.filter(u=>S.uF==='Tümü'||u[1]===S.uF).map(u=>u[0]);}
function agg(rows,key){const m={};rows.forEach(r=>{const t=T(r.tur);if(!t.ad)return;const a=r[key];const e=est(t,a);const o=m[r.tur]||(m[r.tur]={tur:r.tur,adet:0,koc:0,paket:0,koli:0});o.adet+=a;o.koc+=e.koc;o.paket+=e.paket;o.koli+=e.koli;});return Object.values(m);}
const sandikOf=koli=>Math.ceil(koli/S.sandikKap);

/* ---------- paket hesapları ---------- */
const pIlk=p=>p.kaynak==='Manuel'?trD(p.ilkT):p.pre+pad(p.ilk);
const pSon=p=>p.kaynak==='Manuel'?trD(p.sonT):p.pre+pad(p.son);
function pAdet(p){if(p.kaynak==='Manuel')return p.adetN+' belge';const t=T(p.tur),n=p.son-p.ilk+1;if(p.nusha!=='Koçan seti')return `${n} sayfa`;const g=p.yk?p.yk.reduce((a,b)=>a+b,0):n;return `${Math.ceil(n/t.yaprak)} koçan · ${g} yaprak${g<n?` (${n-g} eksik)`:''}`;}
function pIcerik(p){const t=T(p.tur);
 if(p.kaynak==='Manuel')return [{ad:p.acik||p.tur,ilk:p.seriIlk||trD(p.ilkT),son:p.seriSon||trD(p.sonT),ek:p.seriIlk?`${trD(p.ilkT)} – ${trD(p.sonT)}`:'',adet:p.adetN+' belge'}];
 if(p.nusha==='Koçan seti'){const out=[];for(let a=p.ilk,i=1;a<=p.son;a+=t.yaprak,i++)out.push({ad:`Koçan ${i} · asıl yaprak + koçan dibi + koçan`,ilk:p.pre+pad(a),son:p.pre+pad(Math.min(p.son,a+t.yaprak-1)),adet:(()=>{const bek=Math.min(p.son,a+t.yaprak-1)-a+1,kab=p.yk&&p.yk[i-1]!==undefined?p.yk[i-1]:bek;return kab<bek?`${kab} / ${bek} yaprak · ${bek-kab} eksik`:kab+' yaprak';})()});return out;}
 return [{ad:p.nusha+' nüsha föyü',ilk:pIlk(p),son:pSon(p),adet:(p.son-p.ilk+1)+' sayfa'}];}
const gSize=t=>pB(t)*(t.birim==='koçan'?t.yaprak:1);
function gAdet(g){const t=T(g.tur),n=g.son-g.ilk+1;if(t.birim==='koçan')return {txt:`${n/t.yaprak} koçan · ${n} yaprak`,cur:n/t.yaprak,max:pB(t)};return {txt:`${n} belge${t.nusha==='Asıl + suret'?' · '+(n*2)+' sayfa':''}`,cur:n,max:pB(t)};}
const kPaket=id=>S.paket.filter(p=>p.koli===id);
const sKoli=id=>S.koli.filter(k=>k.sandik===id);
const rSandik=id=>S.sandik.filter(s=>s.raf===id);
