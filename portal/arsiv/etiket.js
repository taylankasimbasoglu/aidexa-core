/* EXA-151: paket, koli, sandık, raf ve belge etiketleri; gerçek Code128 barkod ve QR kod üretimi */
'use strict';
/* Code128: yalnız ASCII kod basılır; Türkçe harf varsa yerinde not çıkar, kod QR ile okutulur */
const C128='212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 113222 123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 212123 212321 232121 111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 113123 113321 133121 313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 314111 221411 431111 111224 111422 121124 121421 141122 141221 112214 112412 122114 122411 142112 142211 241211 221114 413111 241112 134111 111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 214121 412121 111143 111341 131141 114113 114311 411113 411311 113141 114131 311141 411131 211412 211214 211232 2331112'.split(' ');
function barcode(s){s=String(s);if(!/^[\x20-\x7e]+$/.test(s))return '<div class="bct">Barkod basılamaz, QR kodu okut</div>';
 const k=[104,...[...s].map(c=>c.charCodeAt(0)-32)];k.push(k.reduce((t,x,i)=>t+x*(i||1),0)%103,106);let x=10,r='';
 k.forEach(n=>[...C128[n]].forEach((w,i)=>{if(!(i%2))r+=`<rect x="${x}" y="0" width="${w}" height="40"/>`;x+=+w;}));
 return `<svg class="bc" viewBox="0 0 ${x+10} 40" preserveAspectRatio="none" shape-rendering="crispEdges" role="img" aria-label="Barkod ${esc(s)}"><rect width="${x+10}" height="40" fill="#fff"/><g fill="#000">${r}</g></svg>`;}
/* Etiketteki QR yalnız kodu, belgedeki QR sorgu adresini taşır */
qrcode.stringToBytes=s=>[...new TextEncoder().encode(s)];
const QRC=new Map();
function qr(s){s=String(s);if(!QRC.has(s)){if(QRC.size>2000)QRC.clear();const q=qrcode(0,'M');q.addData(s);q.make();const n=q.getModuleCount();let d='';for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(q.isDark(y,x))d+=`M${x+4} ${y+4}h1v1h-1z`;QRC.set(s,`<svg class="qr" viewBox="0 0 ${n+8} ${n+8}" shape-rendering="crispEdges" role="img" aria-label="QR kod ${esc(s)}"><rect width="${n+8}" height="${n+8}" fill="#fff"/><path d="${d}" fill="#000"/></svg>`);}return QRC.get(s);}
const EL_NAMES={baslik:'Başlık',birim:'Birim',kod:'Kod / numara',tur:'Belge türü / özet',aralik:'Aralık',adet:'Nüsha ve adet',yuz:'Koli yüzü',tarih:'Tarih',qr:'QR kod',barkod:'Barkod',donem:'Dönem',btip:'Birim türü',mud:'Müdürlük',kaynak:'Kaynak',nusha:'Nüsha',konum:'Konum',onay:'Onay durumu',depo:'Depo',paketsay:'Paket sayısı',kolisay:'Koli sayısı',serbest:'Serbest metin'};
const EL_DESC={donem:'Dönem: belge yılı',btip:'Temsilcilik, Şube, Genel Merkez',mud:'Belge türünün müdürlüğü',kaynak:'Otomatik / Manuel',nusha:'Asıl, Suret, Koçan seti',konum:'Oda › Raf › Sandık › Koli',onay:'Arşivlendi / Onay bekliyor',depo:'Arşiv deposu adı',paketsay:'İçindeki paket sayısı',kolisay:'İçindeki koli sayısı',serbest:'Kendi yazacağınız metin',baslik:'Etiket başlığı',birim:'Birim adı',kod:'Etiket kodu',tur:'Belge türü veya özet',aralik:'Seri veya tarih aralığı',adet:'Nüsha ve adet',tarih:'Oluşturma tarihi',yuz:'Ön, arka, yan, üst',qr:'QR kod',barkod:'Barkod'};
const EL_AV={paket:['baslik','birim','kod','tur','aralik','adet','tarih','donem','btip','mud','kaynak','nusha','konum','onay','qr','barkod','serbest'],koli:['baslik','birim','kod','tur','aralik','adet','yuz','tarih','donem','btip','mud','paketsay','konum','qr','barkod','serbest'],sandik:['baslik','birim','kod','tur','adet','tarih','donem','btip','kolisay','paketsay','depo','konum','qr','barkod','serbest'],raf:['baslik','birim','kod','tur','aralik','tarih','donem','btip','depo','kolisay','qr','barkod','serbest']};
EL_AV.belge=['baslik','birim','kod','tur','nusha','donem','btip','mud','konum','qr','barkod','serbest'];
const LT_NAMES={belge:'Belge etiketi',paket:'Paket etiketi',koli:'Koli etiketi',sandik:'Arşiv sandığı etiketi',raf:'Raf etiketi'};
function defLay(t){const tx=(k,x,y,fs,b,show=true)=>({k,x,y,fs,b,show});
 if(t==='belge')return {w:50,h:30,el:[tx('birim',3,3,5,0),tx('kod',3,6,12,1),tx('tur',3,12,5,0),{k:'qr',x:34,y:3,s:13,show:true},{k:'barkod',x:3,y:18,w:44,h:10,show:true}]};
 if(t==='sandik')return {w:150,h:100,el:[tx('baslik',6,6,12,1),tx('kod',6,13,54,1),tx('birim',6,40,10,1),tx('tur',6,46,10,0),tx('adet',6,52,10,0),tx('tarih',6,58,8,0,false),{k:'qr',x:104,y:8,s:40,show:true},{k:'barkod',x:6,y:72,w:138,h:22,show:true}]};
 if(t==='raf')return {w:100,h:60,el:[tx('baslik',4,4,7,1),tx('birim',58,4,7,0),tx('kod',4,10,22,1),tx('tur',4,22,8,0),tx('aralik',4,27,8,0),{k:'qr',x:72,y:10,s:24,show:true},{k:'barkod',x:4,y:42,w:92,h:14,show:true}]};
 const L={w:100,h:60,el:[tx('baslik',4,4,7,1),tx('birim',58,4,7,0),tx('kod',4,10,16,1),tx('tur',4,18,8,1),tx('aralik',4,23,8,0),tx('adet',4,28,8,0),tx('tarih',4,33,7,0,false),{k:'qr',x:72,y:10,s:24,show:true},{k:'barkod',x:4,y:42,w:92,h:14,show:true}]};
 if(t==='koli')L.el.push(tx('yuz',72,36,7,1));return L;}
S.ld={belge:defLay('belge'),paket:defLay('paket'),koli:defLay('koli'),sandik:defLay('sandik'),raf:defLay('raf')};
function fv(type,k,o){
 if(k==='donem')return 'Dönem: '+((type==='paket'||type==='belge')&&(o.sonT||o.yb)?yilS(o):(o.tarih||'').slice(0,4)||S.period);
 if(k==='btip')return unitType(o.birim||curUnit());
 if(k==='mud')return o.tur?(T(o.tur).mud||''):'';
 if(k==='kaynak')return o.kaynak||'';
 if(k==='nusha')return o.nusha||'';
 if(k==='onay')return o.on===undefined?'':done(o)?'Arşivlendi':o.on?'Onay bekliyor':'Hazırlanıyor';
 if(k==='paketsay')return type==='koli'?kPaket(o.id).length+' paket':type==='sandik'?sKoli(o.id).reduce((t,x)=>t+kPaket(x.id).length,0)+' paket':'';
 if(k==='kolisay')return type==='sandik'?sKoli(o.id).length+' koli':type==='raf'?rSandik(o.id).reduce((t,s)=>t+sKoli(s.id).length,0)+' koli':'';
 if(k==='depo'){if(type==='raf')return o.depo;const r=type==='sandik'&&o.raf?M.raf.find(x=>x.id===o.raf):null;return r?r.depo:'Depo: —';}
 if(k==='konum'){let kk=null,s=null;if(type==='paket'||type==='belge'){kk=M.koli.find(x=>x.id===o.koli);s=kk&&M.sandik.find(x=>x.id===kk.sandik);}else if(type==='koli'){kk=o;s=M.sandik.find(x=>x.id===o.sandik);}else if(type==='sandik')s=o;const rr=s&&rafOf(s.raf);return `${rr?rr.oda+' › ':''}Raf ${s&&s.raf?s.raf:'—'} › Sandık ${s?sno(s.id):'—'}${type!=='sandik'?' › Koli '+(kk?kk.id:'—'):''}`;}
 if(k==='baslik')return {belge:'BELGE ETİKETİ',paket:o&&o.kapAd?'KLASÖR ETİKETİ':'PAKET ETİKETİ',koli:'KOLİ ETİKETİ',sandik:'ARŞİV SANDIĞI',raf:'RAF ETİKETİ'}[type];
 if(k==='birim')return o.birim||curUnit();
 if(k==='kod')return type==='sandik'?'No '+sno(o.id):o.id;
 if(k==='tarih')return 'Tarih: '+trD(o.tarih||TODAYI);
 if(type==='belge'&&k==='tur')return o.tur;
 if(type==='paket'){if(k==='tur')return o.tur;if(k==='aralik')return (o.kaynak==='Manuel'?'Tarih: ':'Seri: ')+pIlk(o)+' – '+pSon(o);if(k==='adet')return o.nusha+' · '+pAdet(o);}
 if(type==='koli'){const ps=kPaket(o.id);if(k==='tur')return o.tur;if(k==='aralik')return ps.length?pIlk(ps[0])+' – '+pSon(ps[ps.length-1]):'—';if(k==='adet')return ps.length+' paket';if(k==='yuz')return (o.pos||'Ön yüz').toUpperCase();}
 if(type==='sandik'){const ks=sKoli(o.id);if(k==='tur')return ks.length+' koli · '+ks.reduce((t,x)=>t+kPaket(x.id).length,0)+' paket';if(k==='adet')return o.raf?'Raf '+o.raf:'Rafa konmadı';if(k==='aralik')return ks.map(x=>x.id).join(', ');}
 if(type==='raf'){if(k==='tur')return o.depo+(o.oda?' · '+o.oda:'');if(k==='aralik')return rSandik(o.id).length+' sandık';}
 return '';}
function renderLabel(type,o,maxW,design){const L=S.ld[type],sc=maxW/L.w;
 const els=L.el.map((e,i)=>{if(!e.show)return '';const st=`left:${e.x*sc}px;top:${e.y*sc}px;`;const cls=`le${design&&S.ldSel===i?' sel':''}`;
  if(e.k==='qr')return `<div class="${cls}" data-i="${i}" data-s="${st}width:${e.s*sc}px;height:${e.s*sc}px">${qr(o.id)}</div>`;
  if(e.k==='barkod')return `<div class="${cls}" data-i="${i}" data-s="${st}width:${e.w*sc}px;height:${e.h*sc}px"><div class="bcw">${barcode(o.id)}<div class="bct" data-s="font-size:${Math.max(7,2.6*sc)}px">${esc(o.id)}</div></div></div>`;
  return `<div class="${cls}" data-i="${i}" data-s="${st}font-size:${e.fs*0.3528*sc}px;font-weight:${e.b?700:500};max-width:${(L.w-e.x)*sc}px">${esc(e.k==='serbest'?(e.txt||'Metin'):fv(type,e.k,o))}</div>`;}).join('');
 return `<div class="lab${design?' des':''}" ${design?`id="lcanvas" ${H('pointerdown',function(event){ldDown(event)})}`:''} data-s="width:${L.w*sc}px;height:${L.h*sc}px;${design?`background-size:${5*sc}px ${5*sc}px`:''}">${els}</div>`;}
const belO=(p,n)=>({id:p.pre+pad(n),tur:p.tur,nusha:p.nusha,koli:p.koli,birim:p.birim,tarih:p.tarih,yb:p.yb?ybKes(p,n,n):undefined});
function belEt(id,a,b){const p=M.paket.concat(S.paket).find(x=>x.id===id);if(!p.pre)return toast('Numarasız belgelerde belge etiketi basılmaz; paket etiketi kullanılır',1);a=Math.min(p.son,Math.max(p.ilk,+a||p.ilk));b=Math.max(a,Math.min(p.son,+b||p.son));S.lpv=null;S.pv={bel:{id,a,b}};renderOv();}
function belYaz(id,a,b){const p=M.paket.find(x=>x.id===id),l=[];for(let i=a;i<=b;i++)l.push(belO(p,i));S.pv={et:{t:'belge',l,n:l.length}};renderOv();printCur();}
function belHtml(){const {id,a,b}=S.pv.bel,p=M.paket.find(x=>x.id===id),n=b-a+1,l=[];for(let i=a;i<=b&&l.length<12;i++)l.push(renderLabel('belge',belO(p,i),240));
 return `<div class="ov" ${H('click',function(event){if(event.target===this){S.pv=null;renderOv()}})}><div class="modal" role="dialog" aria-label="Belge etiketleri"><div class="mbar"><div><b>Belge etiketleri · ${id}</b> <span data-s="color:var(--muted);font-size:12px">· ${esc(p.tur)}</span></div><div class="acts"><label class="flab" for="be-a">İlk no</label><input id="be-a" type="number" class="inp" data-s="width:90px" min="${p.ilk}" max="${p.son}" value="${a}" ${H('change',function(event){belEt(id,this.value,b)})}><label class="flab" for="be-b">Son no</label><input id="be-b" type="number" class="inp" data-s="width:90px" min="${p.ilk}" max="${p.son}" value="${b}" ${H('change',function(event){belEt(id,a,this.value)})}><button class="btn sm p" ${H('click',function(event){belYaz(id,a,b)})}>${ic('print')} ${fmt(n)} etiketi yazdır</button><button class="ib" aria-label="Kapat" ${H('click',function(event){S.pv=null;renderOv()})}>${ic('x',18)}</button></div></div><div class="mbody"><p data-s="margin:0 0 14px;font-size:13px;color:var(--muted)">Etikette belgenin mevcut numarası bulunur; sistem yeni numara üretmez. QR ve barkod yalnız bu numarayı içerir.</p><div data-s="display:flex;gap:12px;flex-wrap:wrap">${l.join('')}</div>${n>l.length?`<p data-s="font-size:13px;color:var(--muted)">… ve ${fmt(n-l.length)} etiket daha</p>`:''}</div></div></div>`;}
function pakDet(p){const t=T(p.tur),bn=disari(p);return `<div class="inner"><div data-s="display:grid;gap:12px">${p.eksikNe?`<div>${B('Eksik yaprak','r')} ${esc(p.eksikNe)}</div>`:''}${bn.length?`<div>${B('Dışarıda','r')} ${bn.map(x=>`${esc(x.belge)} (${esc(x.id)}, iade ${trD(x.iadePlan)})`).join(', ')}</div>`:''}<div>${icerikTbl(p)}</div><div data-s="font-size:12px;color:var(--muted)">Saklama: ${saklaS(p)}${p.kapAd?' · Kap: '+esc(p.kapAd):''}</div><div><div class="flab" data-s="margin-bottom:6px">Hareket kaydı</div>${hrkTbl(p.id)}</div></div><div data-s="display:grid;gap:10px">${paketLbl(p)}${p.pre?`<button class="btn sm" ${H('click',function(event){belEt(p.id)})}>${ic('tag')} Belge etiketleri</button>`:''}${dzl()&&!p.on?`<button class="btn sm r" ${H('click',function(event){kIptal('paket',p.id)})}>${ic('trash')} Kaydı iptal et</button>`:''}</div></div>`;}
const saklaS=p=>{const y=T(p.tur).sak,b=yilSon(p);return y?`${y} yıl · ${b+y} sonunda dolar`:'Süre belirlenmedi';};
const paketLbl=p=>renderLabel('paket',p,340);
const koliLbl=(k,pos)=>`<div><div class="lpos">${ic('tag',12)} ${pos}</div>${renderLabel('koli',{...k,pos},300)}</div>`;
const sandikLbl=s=>renderLabel('sandik',s,520);
const rafLbl=r=>renderLabel('raf',r,340);
function ldDown(ev){const el=ev.target.closest('.le');if(!el||!R().w)return;ev.preventDefault();const i=+el.dataset.i,L=S.ld[S.ldT],e=L.el[i],sc=S.ldSc,sx=ev.clientX,sy=ev.clientY,ox=e.x,oy=e.y;
 S.ldSel=i;document.querySelectorAll('#lcanvas .le').forEach(x=>x.classList.toggle('sel',x===el));el.setPointerCapture(ev.pointerId);
 const mv=m=>{const r5=v=>Math.round(v*2)/2;e.x=Math.max(0,Math.min(L.w-2,r5(ox+(m.clientX-sx)/sc)));e.y=Math.max(0,Math.min(L.h-2,r5(oy+(m.clientY-sy)/sc)));el.style.left=e.x*sc+'px';el.style.top=e.y*sc+'px';const p=$('ld-pos');if(p)p.textContent=`X ${e.x} mm · Y ${e.y} mm`;};
 const up=()=>{el.removeEventListener('pointermove',mv);el.removeEventListener('pointerup',up);render();};
 el.addEventListener('pointermove',mv);el.addEventListener('pointerup',up);}
function ldAdd(k){const L=S.ld[S.ldT];let e;if(k==='qr')e={k,x:L.w-30,y:6,s:22,show:true};else if(k==='barkod')e={k,x:4,y:Math.max(0,L.h-18),w:Math.min(92,L.w-8),h:14,show:true};else e={k,x:4,y:Math.round(L.h/2),fs:8,b:0,show:true,txt:k==='serbest'?'Metin':undefined};L.el.push(e);S.ldSel=L.el.length-1;S.ldAdd=false;toast(EL_NAMES[k]+' etikete eklendi; tuvalde sürükleyerek yerleştirin');render();}
function ldDel(i){const L=S.ld[S.ldT],n=EL_NAMES[L.el[i].k];L.el.splice(i,1);S.ldSel=null;toast(n+' etiketten kaldırıldı');render();}
function ldSize(k,v){const L=S.ld[S.ldT];v=Math.max(20,Math.min(300,+v||0));L[k]=v;L.el.forEach(e=>{e.x=Math.min(e.x,L.w-2);e.y=Math.min(e.y,L.h-2);});render();}
function ldSet(k,v){const e=S.ld[S.ldT].el[S.ldSel];if(!e)return;e[k]=k==='b'?!!+v:Math.max(0,+v||0);render();}
