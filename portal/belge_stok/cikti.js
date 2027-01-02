/* EXA-114: önizleme, yazdırma, PDF ve Excel (K-73…K-77, K-88). Belgeler Formlar ekranındaki tasarımla çizilir; alınan her çıktı denetim izine yazılır. */
'use strict';
const PXMM=3.7795;
const ISLEM_FORM={'stok-giris':'Stok giriş zimmet belgesi',zimmet:'Zimmet verme','ic-transfer':'İç transfer','dis-transfer':'Dış transfer',teslim:'Teslim alma','ic-iade':'İç transfer iadesi',iade:'Yaprak / koçan iadesi','donem-iade':'Dönemlik iade'};
const RAPOR_FORM=Object.fromEntries(SAYFALAR.filter(x=>x[0].startsWith('rapor-')).map(x=>[x[0],x[1]]));
const FORM_AD={...ISLEM_FORM,sirtlik:'Klasör sırtlığı',rapor:'Rapor üst ve alt bilgisi',...RAPOR_FORM};
const ALAN={baslik:'Başlık',no:'Belge no',tarih:'Tarih',cikti:'Çıktı tarihi',birim:'Birim',depo:'Depo',gonderen:'Gönderen',aliciad:'Alıcı',tur:'İşlem türü',durum:'Durum',aciklama:'Açıklama',karar:'Yön.Kur. kararı',yaprak:'1 · Belge / koçan yaprakları',kocan:'2 · Koçanlar',tablo:'Rapor tablosu',onay:'Onay zinciri',eden:'Teslim eden',alan:'Teslim alan',suzgec:'Süzgeç özeti',kisi:'Raporu alan',klasor:'Klasör adı',sirtlik:'Sırtlık adı',aralik:'Belge aralıkları',belge:'Belge türü',toplam:'Toplam',metin:'Sabit metin',logo:'Kurum logosu',cizgi:'Çizgi',kutu:'Kutu'};
const TABLO=['yaprak','kocan','tablo','onay'],ETIKETSIZ=['baslik','suzgec','klasor','sirtlik','aralik','belge','toplam','metin'];
const ZOR=f=>ISLEM_FORM[f]?['no','tarih','yaprak','kocan','onay','eden','alan']:f==='sirtlik'?['klasor','aralik']:['baslik','tablo'];
const sayfaMm=t=>{const [w,h]=t.kagit==='A5'?[148,210]:[210,297];return t.yon==='Yatay'?[h,w]:[w,h];};
const al=(k,x,y,w,h,b=9,o={})=>({k,x,y,w,h,b,kalin:!!o.k,italik:false,hiza:o.h||'sol',gizli:false,metin:o.m||''});
function varsayilanForm(f){
 if(ISLEM_FORM[f])return {kagit:'A4',yon:'Dikey',alanlar:[al('logo',15,11,18,18),al('baslik',37,12,105,9,15,{k:1}),al('birim',37,22,105,6),al('no',145,12,50,5,9,{h:'sag',k:1}),al('tarih',145,18,50,5,9,{h:'sag'}),al('durum',145,24,50,5,9,{h:'sag'}),al('cizgi',15,33,180,1),al('tur',15,37,88,5),al('karar',107,37,88,5),al('gonderen',15,43,88,10),al('aliciad',107,43,88,10),al('aciklama',15,54,180,8),al('yaprak',15,64,180,22),al('kocan',15,90,180,22),al('onay',15,116,180,26),al('eden',15,148,80,26),al('alan',115,148,80,26)]};
 if(f==='sirtlik')return {kagit:'A4',yon:'Dikey',alanlar:[al('kutu',15,15,64,200),al('logo',36,20,22,22),al('klasor',18,50,58,18,34,{k:1,h:'orta'}),al('sirtlik',18,74,58,20,15,{k:1,h:'orta'}),al('belge',18,100,58,14,12,{h:'orta'}),al('aralik',18,120,58,64,12,{h:'orta'}),al('birim',18,192,58,16,10,{h:'orta'})]};
 return {kagit:'A4',yon:'Yatay',alanlar:[al('logo',12,9,15,15),al('baslik',31,9,150,8,15,{k:1}),al('suzgec',31,17,168,9,8),al('cikti',203,10,82,5,8,{h:'sag'}),al('kisi',203,15,82,9,8,{h:'sag'}),al('tablo',12,29,273,40,8),al('toplam',12,73,273,6,9,{k:1})]};}
/* Belge, tamamlandığı gün geçerli olan sürümle açılır; raporda kendi tasarımı yoksa ortak rapor tasarımı kullanılır */
function formTasarim(f,at){const son=k=>D.formlar.filter(x=>x.form===k&&(!at||x.at<=at)).sort((a,b)=>b.surum-a.surum)[0],x=son(f);if(x&&x.tasarim.alanlar)return x.tasarim;if(RAPOR_FORM[f]&&!x){const r=son('rapor');if(r&&r.tasarim.alanlar)return r.tasarim;}return varsayilanForm(f);}

/* ---------- çizim ---------- */
const hucreler=(r,sag,e)=>r.map((h,i)=>`<${e}${sag.includes(i)?' class="n"':''}>${esc(h??'')}</${e}>`).join('');
const ilkBaslik=T=>`${T.ad?`<h3>${esc(T.ad)}</h3>`:''}`;
const tabloH=(T,sat,ilk,son)=>`<div class="fbody">${ilk?ilkBaslik(T):''}<table><thead><tr>${hucreler(T.bas,T.sag||[],'th')}</tr></thead><tbody>${sat.map(r=>`<tr>${hucreler(r,T.sag||[],'td')}</tr>`).join('')||`<tr><td colspan="${T.bas.length}">Kayıt yok</td></tr>`}</tbody></table>${son&&T.alt?`<p>${esc(T.alt)}</p>`:''}</div>`;
function alanH(e,v,ic_,o={}){const w=o.w??e.w,f=`left:${e.x*PXMM}px;top:${(o.y??e.y)*PXMM}px;width:${w*PXMM}px;${o.h==null?'':`height:${o.h*PXMM}px;`}font-size:${e.b*1.3333}px;text-align:${{sol:'left',orta:'center',sag:'right'}[e.hiza]};${e.kalin?'font-weight:700;':''}${e.italik?'font-style:italic;':''}`;
 return `<div class="fe ${o.c||''}" ${o.i==null?'':`data-i="${o.i}" tabindex="0" aria-label="${esc(ALAN[e.k])}"`} data-s="${f}">${ic_}${o.ek||''}</div>`;}
/* Tablo dışındaki alanın içi; değeri yoksa boş döner */
function alanIc(e,v){const x=v[e.k];
 if(e.k==='logo')return `<img class="stk-logo" alt="Kurum logosu" src="${D.logo?`${UC}/logo?gorev=${D.gorev}`:'/portal-v127/marka/logo.png'}">`;
 if(e.k==='cizgi')return '<div class="stk-cizgi"></div>';if(e.k==='kutu')return '<div class="stk-kutu"></div>';if(e.k==='metin')return esc(e.metin).replace(/\n/g,'<br>');
 if(e.k==='eden'||e.k==='alan'){const i=x||{};return `<div class="stk-imza"><b>${ALAN[e.k]}</b><span>${esc(i.ad||'')}</span><span>${esc(i.unvan||'')}</span><em>İmza</em></div>`;}
 if(!x)return '';const y=Array.isArray(x)?x.map(esc).join('<br>'):esc(x);return ETIKETSIZ.includes(e.k)?y:`<span>${ALAN[e.k]}: </span>${y}`;}
function olcum(h){const e=document.createElement('div');e.className='stk-olc';document.body.append(e);koy(e,h);return e;}
const SATIR_SINIR=3000;
/* Alanlar yukarıdan aşağı yerleşir; uzayan tablo altındakileri iter, sayfaya sığmayan satır başlığıyla sonraki sayfaya geçer */
function sayfalar(t,v,o={}){const [W_,H_]=sayfaMm(t),UST=12,ALT_=H_-13,S_=[[]];let kay=0,y=0;const yeni=e=>{S_.push([]);kay=UST-e.y;};

 /* Birden çok tablosu olan raporda tablolar art arda gelir, altındaki alanlar aşağı kayar */
 const TL=v.tablolar,te=TL&&t.alanlar.find(e=>e.k==='tablo'),L=t.alanlar.filter(e=>!e.gizli).flatMap(e=>!te?[e]:e===te?TL.map((T,i)=>({...e,y:e.y+i*(e.h+1),T})):[e.y>te.y?{...e,y:e.y+(TL.length-1)*(te.h+1)}:e]).sort((a,b)=>a.y-b.y||a.x-b.x);
 for(const e of L){if(!TABLO.includes(e.k)){const ic_=alanIc(e,v);if(!ic_){continue;}let h=e.h;
   if(!['logo','cizgi','kutu','eden','alan'].includes(e.k)){const m=olcum(alanH({...e,x:0,y:0},v,ic_));h=Math.max(e.h,m.firstElementChild.offsetHeight/PXMM);m.remove();}
   y=e.y+kay;if(e.k!=='kutu'&&y+h>ALT_&&y>UST+1){yeni(e);y=UST;}S_[S_.length-1].push(alanH(e,v,ic_,{y,h:['logo','cizgi','kutu'].includes(e.k)?e.h:null}));if(h>e.h+.5&&!TABLO.includes(e.k)&&e.w>W_*.5)kay+=h-e.h;continue;}
  const T=e.T||v[e.k];if(!T||!T.sat.length&&e.k!=='tablo'){if(e.k!=='tablo')kay-=e.h;continue;}
  const sat=T.sat.slice(0,SATIR_SINIR),m=olcum(alanH({...e,x:0,y:0},v,tabloH(T,sat,1,1))),q=s=>m.querySelector(s),hb=q('h3')?(q('tbody').getBoundingClientRect().top-m.firstElementChild.getBoundingClientRect().top)/PXMM:0,hh=q('thead').getBoundingClientRect().height/PXMM,hs=[...m.querySelectorAll('tbody tr')].map(r=>r.getBoundingClientRect().height/PXMM),ha=q('p')?q('p').getBoundingClientRect().height/PXMM+3:0;m.remove();
  let i=0,ilk=1;y=e.y+kay;if(y+(hb||hh)+(hs[0]||0)>ALT_){yeni(e);y=UST;}
  for(;;){let n=i,yy=y+(ilk&&hb?hb:hh);while(n<sat.length&&yy+hs[n]+(n===sat.length-1?ha:0)<=ALT_){yy+=hs[n];n++;}if(n===i&&n<sat.length)n++,yy=ALT_;const son=n>=sat.length;S_[S_.length-1].push(alanH(e,v,tabloH(T,sat.slice(i,n),ilk,son),{y}));if(son){kay=yy+ha+2-(e.y+e.h);break;}i=n;ilk=0;yeni(e);y=UST;}}
 const n=S_.length,alt=`${v.baslik||''}${v.no?' · '+v.no:''}`;
 return S_.map((p,i)=>`<div class="fpage" data-s="width:${W_*PXMM}px;height:${H_*PXMM}px">${o.taslak?'<div class="stk-filigran">TASLAK – onaylanmadı</div>':''}${p.join('')}${o.altsiz?'':`<div class="stk-sayfa"><span>${esc(alt)}</span><span>Sayfa ${i+1} / ${n} · ${esc(v.cikti||'')}</span></div>`}</div>`).join('');}

/* ---------- önizleme penceresi ---------- */
/* c: {form, v, taslak, at, tasarim, ad}; at: belgenin tamamlandığı an */
function pvAc(c){const v={baslik:FORM_AD[c.form],cikti:simdiY(),birim:gorevim().birimAd||'Genel Merkez',...c.v},t=c.tasarim||formTasarim(c.form,c.at),b=sayfaMm(t);S.pv={...c,v,t,html:sayfalar(t,v,c),size:`${b[0]}mm ${b[1]}mm`};}
const simdiY=()=>new Date().toLocaleString('tr-TR',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'}).replace(',','');
const pvAd=()=>S.pv.ad||S.pv.v.baslik+(S.pv.v.no?' · '+S.pv.v.no:'');
function pvHtml(){const p=S.pv;kagit(p.size);return `<div class="ov" ${H('click',function(e){if(e.target===this){S.pv=null;renderOv();}})}><div class="modal" role="dialog" aria-modal="true" aria-label="${esc(pvAd())} önizlemesi"><div class="mbar"><div><b>${esc(pvAd())}</b> <span class="soluk">· Önizleme</span></div><div class="acts">${p.taslak?B('Taslak: onay tamamlanınca yazdırılır','w'):p.yalniz?'':`<button class="btn sm" ${H('click',()=>cikar('Excel'))}>${ic('xls')} Excel</button><button class="btn sm" ${H('click',()=>cikar('PDF'))}>${ic('file')} PDF</button><button class="btn sm p" ${H('click',()=>cikar('Yazdır'))}>${ic('print')} Yazdır</button>`}<button class="ib" aria-label="Kapat" ${H('click',()=>{S.pv=null;renderOv();})}>${ic('x',18)}</button></div></div><div class="mbody"><div class="paper stk-kagit">${p.html}</div></div></div></div>`;}
/* Denetim izi yazılamadıysa çıktı da alınmaz */
async function cikar(b){const p=S.pv;if(!p)return;try{await iste(UC+'/cikti',{gorev:D.gorev,ad:pvAd().slice(0,200),bicim:b});}catch(e){return toast(e.message,1);}if(S.pv!==p)return;
 if(b!=='Excel')return printCur(b==='PDF');const v=p.v,l=[[v.baslik],[v.suzgec||[v.no,v.tarih].filter(Boolean).join(' · ')],[]],k=[0];
 TABLO.map(x=>v[x]).concat(v.tablolar||[]).forEach(T=>{if(!T||!T.sat.length)return;if(T.ad){k.push(l.length);l.push([T.ad]);}k.push(l.length);l.push(T.bas,...T.sat.map(r=>r.map(h=>h??'')));if(T.alt)l.push([T.alt]);l.push([]);});indir(xlsx(l,k),dosyaAd(pvAd())+'.xlsx');}
/* Önizle · Yazdır · PDF · Excel. Onayı bitmemiş işlemde yalnız Önizle vardır (K-75). */
function cikB(f,taslak){const d=(l,i,b)=>`<button class="btn sm" ${H('click',e=>{e.stopPropagation();const c=f();if(!c)return;pvAc(c);if(b==='Excel')return cikar(b).finally(()=>{S.pv=null;});renderOv();if(b)cikar(b);})}>${ic(i)} ${l}</button>`;return `<span class="stk-cikti">${d('Önizle','eye')}${taslak?'':d('Yazdır','print','Yazdır')+d('PDF','file','PDF')+d('Excel','xls','Excel')}</span>`;}
/* Ekrandaki tablo, süzgeci ve sıralamasıyla rapor tablosuna çevrilir. c.t: çıktıdaki yazı */
function tabloCik(id,ad=''){const {cols}=TB[id],cs=cols.filter(c=>c.l&&!c.nof||c.cik),r=view(id);return {ad,bas:cs.map(c=>c.l),sag:cs.flatMap((c,i)=>c.n?[i]:[]),sat:r.map(x=>cs.map(c=>c.t?c.t(x):c.n?fmt(x[c.k]??0):x[c.k])),alt:r.length>SATIR_SINIR?`İlk ${fmt(SATIR_SINIR)} satır basıldı; tamamı Excel çıktısındadır.`:''};}
const alan_kisi=()=>`${D.ben.ad} · ${gorevim().ad}`;
const raporC=(form,id,suz,o={})=>()=>{const T=tabloCik(id);return {form,v:{baslik:o.baslik||titleOf(S.page),suzgec:suz,kisi:alan_kisi(),tablo:T,toplam:o.toplam??`Toplam ${fmt(T.sat.length)} kayıt`}};};

/* ---------- işlem belgeleri ---------- */
const kisiBir=(ad,b)=>ad?{ad,unvan:b||''}:null;
const onayT=(A,ek=[])=>({ad:ALAN.onay,bas:['Unvan','Birim','Ad soyad','Tarih','Durum'],sat:[...ek,...A.map(a=>[a.ad,tamAd(a.birim),a.kim||'—',a.at?saatli(a.at):'—',a.karar==='onay'?'Onayladı':a.karar==='red'?'Reddetti':'Bekliyor'])]});
const kocanT=L=>{const A=aralikTopla(L);return {ad:'Koçanlar',bas:['Belge türü','Koçan / paket aralığı','Adet','Yaprak / belge'],sag:[2,3],sat:A.map(x=>[tAd(x.tur),arY(x),fmt(x.adet),fmt(x.son-x.ilk+1)]),alt:'Toplam '+belgeler(L)};};
function girisBelge(no){const g=D.girisler[no],K_=S.koc.filter(r=>r.no===no).map(r=>({tur:r.turId,seri:r.seri,ilk:r.ilk,son:r.son,hane:r.hane}));return {form:'stok-giris',at:g[0]+'T23:59:59',ad:'Stok giriş zimmet belgesi · '+no,v:{no,tarih:trD(g[0]),tur:g[5]?'Devir (ilk kullanım)':'Stok girişi',karar:g[1]?`${g[1]}${g[2]?' · '+trD(g[2]):''}`:'',aliciad:depAd(g[3]),birim:bAd((DEPO.get(g[3])||{}).birim),durum:g[6]?'İptal edildi':'Stoğa alındı',aciklama:g[6]||'',kocan:kocanT(K_),eden:null,alan:kisiBir(g[4],depAd(g[3]))}};}
const TUR_AD={ic:'İç transfer (zimmet)',dis:'Dış transfer'};
function transferBelge(r){const bit=r.durum==='tamam',L=r.kocan.filter(k=>!bit||k[6]!==false).map(k=>({tur:k[1],seri:k[2],ilk:k[3],son:k[4],hane:k[5]})),a=r.adimlar.filter(x=>x.karar==='onay'),alan=r.tur==='ic'?kisiBir(r.kisi,bAd(r.alan)):kisiBir((a.filter(x=>x.birim!==r.veren)[0]||{}).kim,tamAd(r.alan));
 return {form:bit?r.tur==='ic'?'zimmet':'teslim':r.tur+'-transfer',taslak:!bit,at:bit?r.at:null,ad:(bit?'Belge Koçan Zimmet Transfer Tutanağı':TUR_AD[r.tur])+' · '+(r.tutanak||r.no),v:{birim:tamAd(r.veren),baslik:bit?'Belge Koçan Zimmet Transfer Tutanağı':TUR_AD[r.tur],no:r.tutanak||r.no,tarih:trD(r.teslim||r.gonderim||r.tarih),tur:TUR_AD[r.tur]+(r.talepId?'':' · Talepsiz (GM)'),gonderen:`${depAd(r.depo)} · ${tamAd(r.veren)}`,aliciad:r.tur==='ic'?`${r.kisi||'—'} · ${tamAd(r.alan)}`:tamAd(r.alan),durum:transferDurum(r)[0],aciklama:[r.talep?'Talep '+r.talep:'',r.no!==r.tutanak?'Transfer '+r.no:'',r.sebep,r.eksik?'Eksik: '+r.eksik:''].filter(Boolean).join(' · '),kocan:kocanT(L),onay:onayT([...r.adimlar,...(r.tur==='ic'?[{ad:'Teslim alan',birim:r.alan,kim:r.kisi,karar:bit?'onay':null,at:bit?r.at:null}]:[])],[['Hazırlayan',tamAd(r.veren),r.kim,trD(r.tarih),'Hazırladı']]),eden:kisiBir(r.kim,tamAd(r.veren)),alan}};}
function iadeBelge(r){const bit=r.durum==='tamam',K_=r.kalemler.filter(x=>!bit||x[10]!==false),y=K_.filter(x=>x[1]==='yaprak').map(x=>({tur:x[2],seri:x[3],ilk:x[7],son:x[7],hane:x[6],ek:{'Kullanım':'Kullanıldı','İptal':'İptal edildi',Zayi:'Zayi edildi'}[x[8]]||x[8]})),k=K_.filter(x=>x[1]!=='yaprak').map(x=>({tur:x[2],seri:x[3],ilk:x[4],son:x[5],hane:x[6],ek:x[1]==='bos'?'Kullanılmamış':'Kullanılmış'})),a=r.adimlar.filter(x=>x.karar==='onay'),al_=a.filter(x=>x.birim===(DEPO.get(r.alan)||{}).birim)[0];
 const yA=aralikTopla(y),kA=aralikTopla(k);return {form:!r.dis?'ic-iade':y.length&&(BIR.get((DEPO.get(r.alan)||{}).birim)||{}).yapi==='gm'?'donem-iade':'iade',taslak:!bit,at:bit?r.at:null,ad:(bit?'Belge Koçan Zimmet İade Tutanağı':'İade')+' · '+(r.tutanak||r.no),v:{birim:tamAd(r.birim),baslik:bit?'Belge Koçan Zimmet İade Tutanağı':FORM_AD[r.dis?'iade':'ic-iade'],no:r.tutanak||r.no,tarih:trD(r.teslim||r.gonderim||r.tarih),tur:r.dis?'Birim dışına iade':'Birim içi zimmet iadesi',gonderen:tamAd(r.birim),aliciad:depAd(r.alan),durum:iadeDurum(r)[0],aciklama:[r.no!==r.tutanak?'İade '+r.no:'',r.eksik?'Eksik: '+r.eksik:''].filter(Boolean).join(' · '),
  yaprak:{ad:k.length?ALAN.yaprak:'Belge / koçan yaprakları',bas:['Belge türü','Aralık','Adet','Tür'],sag:[2],sat:yA.map(x=>[tAd(x.tur),arY(x),fmt(x.adet),x.ek]),alt:`Toplam ${fmt(y.length)} yaprak`},kocan:{ad:y.length?ALAN.kocan:'Koçanlar',bas:['Belge türü','Koçan / paket aralığı','Adet','Durum'],sag:[2],sat:kA.map(x=>[tAd(x.tur),arY(x),fmt(x.adet),x.ek]),alt:'Toplam '+belgeler(k)},
  onay:onayT(r.adimlar,[['İade eden',tamAd(r.birim),r.kim,trD(r.tarih),'Hazırladı']]),eden:kisiBir(r.kim,tamAd(r.birim)),alan:kisiBir((al_||{}).kim,depAd(r.alan))}};}
