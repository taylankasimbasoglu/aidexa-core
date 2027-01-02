/* EXA-114: talep, transfer, kullanım, iade ve rapor ekranlarının ortak parçaları. */
'use strict';
/* Ekranın kendi küçük durumu; görev değişince hepsi sıfırlanır */
const Z=(k,b)=>S.z[k]||(S.z[k]=b());
const KUL=['#1d63ed','#f59e0b','#10b981','#8b5cf6','#f4511e','#0ea5e9','#ec4899','#64748b'],PAL=KUL;
const gorevim=()=>D.gorevler.find(x=>x.id===D.gorev)||{};
const ustler=b=>{const l=[];for(let x=BIR.get(b);x&&!l.includes(x.id);x=BIR.get(x.ust))l.push(x.id);return l;};
/* Birim adı, karışmasın diye yapısıyla: "Ankara Şube · Muhasebe" */
const tamAd=b=>{const x=BIR.get(b);return !x?'—':x.yapi==='gm'||x.yer===x.id?x.ad:bAd(x.yer)+' · '+x.ad;};
const ustBirim=b=>{const x=BIR.get(b);return !x?'—':x.yapi==='gm'?YAPI.gm:bAd(x.yer);};
const altBirim=b=>{const x=BIR.get(b);return !x||x.yer===x.id?'—':x.ad;};
const tAd=t=>(TUR.get(t)||{}).ad||'—',depAd=p=>(DEPO.get(p)||{}).ad||'—';
const saatli=s=>s?new Date(s).toLocaleString('tr-TR',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'}).replace(',',''):'—';
const gunEk=(iso,n)=>{const d=new Date(iso+'T12:00:00');d.setDate(d.getDate()+n);return `${d.getFullYear()}-${pad(d.getMonth()+1,2)}-${pad(d.getDate(),2)}`;};
const gecikti=at=>!!at&&Date.now()-new Date(at).getTime()>D.genel.gecikme_saat*36e5;
const topla=(L,f)=>L.reduce((n,x)=>n+f(x),0),grupla=(L,f)=>{const m=new Map();L.forEach(x=>{const k=f(x);m.has(k)?m.get(k).push(x):m.set(k,[x]);});return m;};
const miktarY=(t,n)=>`${fmt(n)} ${sayim(TUR.get(t))}`;
/* [tür, seri, ilk, son, hane] satırlarını tek tek koçandan art arda aralıklara çevirir */
function aralikTopla(L){const o=[];[...L].sort((a,b)=>a.tur-b.tur||a.seri.localeCompare(b.seri)||a.ilk-b.ilk).forEach(x=>{const s=o[o.length-1];if(s&&s.tur===x.tur&&s.seri===x.seri&&s.hane===x.hane&&s.son+1===x.ilk&&(s.ek||'')===(x.ek||'')){s.son=x.son;s.adet++;}else o.push({...x,adet:1});});return o;}
const arY=x=>x.ilk===x.son?sno(x.seri,x.ilk,x.hane):`${sno(x.seri,x.ilk,x.hane)} – ${sno(x.seri,x.son,x.hane)}`;
const belgeler=L=>[...grupla(L,x=>x.tur)].map(([t,l])=>`${tAd(t)}: ${miktarY(t,l.length)}`).join(' · ');
const BY=c=>!!c&&BIR.get(c);
/* Kayıt yapının tarafında mı: Genel Merkez rolleri Genel Merkez depolarını, şube ve temsilcilik kendi yerini görür */
const yapim=b=>{const x=BIR.get(b);return !!x&&(S.role.startsWith('gm.')?kurum()&&['gm.den','gm.adm'].includes(S.role)||x.yapi==='gm':x.yer===D.yer);};

/* ---------- süzgeçler ---------- */
const chipler=(L,sec,f,ad)=>`<div class="chips" role="group" aria-label="${esc(ad)}">${L.map(([k,l,n])=>`<button class="chip ${k===sec?'on':''}" aria-pressed="${k===sec}" ${H('click',()=>f(k))}>${esc(l)}${n==null?'':` (${fmt(n)})`}</button>`).join('')}</div>`;
const fSec=(id,l,L,v,f,bos)=>`<div class="f"><label for="${id}">${esc(l)}</label><select class="inp" id="${id}" ${H('change',function(){f(this.value);})}>${[...(bos===undefined?[]:[['',bos]]),...L].map(([k,a])=>`<option value="${esc(k)}" ${String(k)===String(v??'')?'selected':''}>${esc(a)}</option>`).join('')}</select></div>`;
const ayBas=s=>s.slice(0,8)+'01';
const DONEM=[['ay','Bu ay'],['gecen','Geçen ay'],['uc','Son 3 ay'],['yil','Bu yıl'],['hep','Son 12 ay'],['ozel','Tarih aralığı']];
function donemAr(o){const t=TODAYI;switch(o.don){case 'gecen':{const s=gunEk(ayBas(t),-1);return [ayBas(s),s];}case 'uc':return [ayBas(gunEk(ayBas(gunEk(ayBas(t),-1)),-1)),t];case 'yil':return [t.slice(0,4)+'-01-01',t];case 'hep':return [gunEk(t,-365),t];case 'ozel':return [isoD(o.bas)||gunEk(t,-30),isoD(o.son)||t];default:return [ayBas(t),t];}}
const donemY=o=>donemAr(o).map(trD).join(' – ');
const donemSuz=(id,o)=>fSec(id+'-don','Dönem',DONEM,o.don,v=>{const [a,b]=donemAr(o);o.don=v;if(v==='ozel'){o.bas=a;o.son=b;}render();})+(o.don==='ozel'?[['bas','Başlangıç'],['son','Bitiş']].map(([k,l])=>`<div class="f"><label for="${id}-${k}">${l}</label><input class="inp" type="date" id="${id}-${k}" max="${TODAYI}" value="${esc(o[k]||'')}" ${H('change',function(){const v=isoD(this.value);if(v&&v!==o[k]){o[k]=v;render();}})}></div>`).join(''):'');
const arada=(t,o)=>{const [a,b]=donemAr(o);return !!t&&t>=a&&t<=b;};
const turSec=()=>D.turler.map(t=>[t.id,t.ad]);
const birlestir=L=>[...new Set(L.filter(Boolean))].map(b=>[b,tamAd(b)]).sort((a,b)=>a[1].localeCompare(b[1],'tr'));

/* ---------- onay adımları ---------- */
const sirasi=A=>A.find(x=>!x.karar);
const adimlar=(A,ek='')=>`<ol class="stk-onay">${A.map((a,i)=>{const s=a===sirasi(A)&&!A.some(x=>x.karar==='red');return `<li class="${a.karar==='onay'?'ok':a.karar==='red'?'red':s?'sira':''}"><i>${a.karar==='onay'?ic('check',14):a.karar==='red'?ic('x',14):i+1}</i><div><b>${esc(a.ad)}</b><span>${esc(tamAd(a.birim))}</span><small>${a.karar?esc(a.kim||'')+' · '+saatli(a.at)+(a.karar==='red'?' · Reddetti':''):s?'Onay sırası burada':'Bekliyor'}</small></div></li>`;}).join('')}${ek}</ol>`;
const bilgi=L=>`<dl class="dl">${L.filter(x=>x&&x[1]!==''&&x[1]!=null).map(([k,v])=>`<dt>${esc(k)}</dt><dd>${typeof v==='object'?v.h:esc(v)}</dd>`).join('')}</dl>`;
const geri=(ad,f)=>`<button class="btn sm" ${H('click',f)}>${ic('geri')} ${esc(ad)}</button>`;
const sebepSor=(t,p,l,b,f,sil=1)=>sor({t,p,b,sil,f:[{id:'s',l,tip:'uzun',req:1}],fn:v=>f(v.s.trim())});
const saltMi=()=>duz(S.page)!=='i'||!!D.neden;
const bosY=(m,a='')=>`<div class="card"><div class="empty">${m}${a}</div></div>`;

/* ---------- dönemin onaylı kullanım kayıtları: büyük liste olduğu için ayrı istenir ---------- */
const KAY={k:'',r:null,is:''};
const kayit=r=>{const t=TUR.get(r[11]);return {id:r[0],koc:r[1],n:r[2],no:sno(r[12],r[2],r[13]),kayit:r[3],durum:r[18]||{'Kullanım':'Kullanıldı','İptal':'İptal edildi',Zayi:'Zayi edildi'}[r[3]],tarihI:r[4],tarih:trD(r[4]),birim:r[5],ust:ustBirim(r[5]),alt:altBirim(r[5]),zim:r[6]||'—',kaynak:r[7],yazim:r[8],kim:r[9],aciklama:r[10],tur:r[11],belge:t?t.ad:'—',seri:r[12],hane:r[13],ilk:r[14],son:r[15],kocan:`${sno(r[12],r[14],r[13])} – ${sno(r[12],r[15],r[13])}`,depo:r[16],dogru:r[17],onay:r[19],red:r[20],iade:r[21],adim:r[22],sira:r[23],at:r[24]};};
/* null: yükleniyor. Aynı aralık istenmişse yeniden gidilmez; kayıt değişince yenilenir */
function kayitlar(bas,son){const y=[D.gorev,bas,son].join(),k=y+','+S.surum;if(KAY.k!==k&&KAY.is!==k){KAY.is=k;iste(`${UC}/kullanim?gorev=${D.gorev}&bas=${bas}&son=${son}`).then(d=>{if(KAY.is!==k)return;Object.assign(KAY,{k,y,is:'',r:d.satirlar.map(kayit)});render();},e=>{if(KAY.is===k){Object.assign(KAY,{k,y,is:'',r:KAY.y===y?KAY.r:[]});toast(e.message,1);render();}});}
 return KAY.y===y?KAY.r:null;}
const yukleniyor='<div class="card"><div class="empty" role="status">Kayıtlar yükleniyor…</div></div>';
/* Belgenin takıldığı klasör */
const klasorAd=k=>{const s=D.sirtliklar.find(x=>x.id===k.sirtlik);return s?`${s.kisa}-${k.no}`:'—';};
function klasorBul(r){for(const k of D.klasorler)if(k.tur===r.tur&&k.aralik.some(a=>a[1]===r.seri&&a[2]<=r.n&&a[3]>=r.n))return k;return null;}
const klasorDurum=r=>r.klasor?r.dogru?'Klasörde doğrulandı':'Klasörde':'Klasör bekliyor';
const klasorle=r=>{const k=klasorBul(r),s=k&&D.sirtliklar.find(x=>x.id===k.sirtlik);return Object.assign(r,{klasor:k?klasorAd(k):'',sirtlik:s?s.ad:'',kdur:''},{kdur:klasorDurum({klasor:k,dogru:r.dogru})});};
const KB={'Klasörde doğrulandı':'ok','Klasörde':'i','Klasör bekliyor':'n'},KD={'Kullanım':'ok','İptal':'r',Zayi:'w'};

/* ---------- seçmeli tablo: başlıktaki kutu süzülen bütün satırları seçer ---------- */
const secSut=(id,sec,uygun=()=>true)=>({k:'_s',l:'',nof:1,w:'36px',h:()=>{const V=view(id).filter(uygun);return `<input type="checkbox" aria-label="Listelenenlerin hepsini seç" ${V.length&&V.every(x=>sec.has(x.id))?'checked':''} ${H('change',function(){view(id).filter(uygun).forEach(x=>{this.checked?sec.add(x.id):sec.delete(x.id);});render();})}>`;},r:x=>uygun(x)?`<input type="checkbox" aria-label="${esc(x.no||x.ad||'Satır')} seç" ${sec.has(x.id)?'checked':''} ${H('click',e=>e.stopPropagation())} ${H('change',function(){this.checked?sec.add(x.id):sec.delete(x.id);render();})}>`:''});

/* ---------- menüdeki sayılar: bu görevin sırada bekleyen işi ---------- */
const gelenIs=(r,tem)=>(r.say||r.onay2)&&((BIR.get(r.alan)||{}).yapi==='tem')===!!tem,gidenIs=(b,tem)=>((BIR.get(b)||{}).yapi==='tem')===!!tem;
const SAY={'gelen-talepler':()=>D.talepler.filter(x=>x.onay).length,'kullanimlar':()=>D.bekleyen.filter(r=>r[23]).length,'iade-islemleri':()=>D.iadeler.filter(x=>x.onay||x.say).length,
 'gelen-transferler':()=>D.transferler.filter(r=>gelenIs(r)).length,'gelen-transferler-temsilcilik':()=>D.transferler.filter(r=>gelenIs(r,1)).length,
 'giden-transferler':()=>D.transferler.filter(r=>r.onay&&gidenIs(r.veren)).length+D.talepler.filter(x=>x.hazirla&&gidenIs(x.veren)).length,'giden-transferler-temsilcilik':()=>D.transferler.filter(r=>r.onay&&gidenIs(r.veren,1)).length+D.talepler.filter(x=>x.hazirla&&gidenIs(x.veren,1)).length,
 gorevlerim:()=>topla(gorevKart(),k=>k.L.length)};
