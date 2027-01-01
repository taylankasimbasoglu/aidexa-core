/* EXA-151: Excel. Şablon ve çıktılar gerçek .xlsx dosyasıdır; doldurulan şablon tarayıcıda okunur, satırlar sunucuda denetlenir. */
'use strict';
/* ---- .xlsx yazma: sıkıştırmasız zip */
const CRC=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c;}return b=>{let c=-1;for(const x of b)c=t[(c^x)&255]^(c>>>8);return (c^-1)>>>0;};})();
function zip(l){const e=new TextEncoder(),p=[],m=[];let o=0;const y=(...d)=>{const b=new Uint8Array(d.reduce((t,x)=>t+x[0],0)),v=new DataView(b.buffer);let i=0;d.forEach(([n,x])=>{n===2?v.setUint16(i,x,true):v.setUint32(i,x,true);i+=n;});return b;};
 l.forEach(([ad,s])=>{const a=e.encode(ad),d=e.encode(s),c=CRC(d),or=[[2,20],[2,2048],[2,0],[2,0],[2,33],[4,c],[4,d.length],[4,d.length],[2,a.length],[2,0]];p.push(y([4,0x04034b50],...or),a,d);m.push(y([4,0x02014b50],[2,20],...or,[2,0],[2,0],[2,0],[4,0],[4,o]),a);o+=30+a.length+d.length;});
 const u=m.reduce((t,x)=>t+x.length,0);return new Blob([...p,...m,y([4,0x06054b50],[2,0],[2,0],[2,l.length],[2,l.length],[4,u],[4,o],[2,0])],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'});}
const xmlM=s=>esc(String(s).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g,''));
/* satırlar: [[hücre,…],…]; kalin: kalın yazılacak satır sıraları. Ekrandaki 1.234 yazımı sayıya çevrilir, baştaki sıfırı olan kodlar yazı kalır. */
function xlsx(satirlar,kalin=[]){const M='http://schemas.openxmlformats.org/',A=M+'package/2006/',O=M+'officeDocument/2006/relationships',S=M+'spreadsheetml/2006/main',bas='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',ct='application/vnd.openxmlformats-officedocument.spreadsheetml.',gen=[];
 const sutun=i=>{let s='';for(i++;i;i=Math.floor((i-1)/26))s=String.fromCharCode(65+(i-1)%26)+s;return s;};
 const r=satirlar.map((x,i)=>`<row r="${i+1}">${x.map((v,j)=>{v=String(v??'');if(i>1)gen[j]=Math.min(60,Math.max(gen[j]||8,v.length+2));if(v==='')return '';const a=`r="${sutun(j)}${i+1}" s="${kalin.includes(i)?1:0}"`;return /^(0|[1-9]\d{0,2}(\.\d{3})+|[1-9]\d{0,14})$/.test(v)?`<c ${a}><v>${v.replace(/\./g,'')}</v></c>`:`<c ${a} t="inlineStr"><is><t xml:space="preserve">${xmlM(v)}</t></is></c>`;}).join('')}</row>`).join('');
 return zip([['[Content_Types].xml',`${bas}<Types xmlns="${A}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="${ct}sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="${ct}worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="${ct}styles+xml"/></Types>`],
  ['_rels/.rels',`${bas}<Relationships xmlns="${A}relationships"><Relationship Id="rId1" Type="${O}/officeDocument" Target="xl/workbook.xml"/></Relationships>`],
  ['xl/workbook.xml',`${bas}<workbook xmlns="${S}" xmlns:r="${O}"><sheets><sheet name="Arşiv" sheetId="1" r:id="rId1"/></sheets></workbook>`],
  ['xl/_rels/workbook.xml.rels',`${bas}<Relationships xmlns="${A}relationships"><Relationship Id="rId1" Type="${O}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="${O}/styles" Target="styles.xml"/></Relationships>`],
  ['xl/styles.xml',`${bas}<styleSheet xmlns="${S}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="2"><xf fontId="0"/><xf fontId="1" applyFont="1"/></cellXfs></styleSheet>`],
  ['xl/worksheets/sheet1.xml',`${bas}<worksheet xmlns="${S}">${gen.length?`<cols>${Array.from(gen,(g,i)=>`<col min="${i+1}" max="${i+1}" width="${g||8}" customWidth="1"/>`).join('')}</cols>`:''}<sheetData>${r}</sheetData></worksheet>`]]);}
const dosyaAd=t=>String(t).replace(/[^A-Za-z0-9ÇĞİÖŞÜçğıöşü \-_.]/g,'').replace(/\s+/g,' ').trim()||'cikti';
function indir(b,ad){const u=URL.createObjectURL(b),a=document.createElement('a');a.href=u;a.download=ad;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),5000);toast(ad+' indiriliyor.');}
/* Önizlemedeki tabloları dosyaya yazar */
function xlsCur(){if(!S.pv||!S.pv.raw)return;const q=v=>String(v).replace(/\s+/g,' ').trim(),l=[[S.pv.title],[S.unit+' · '+TODAY],[]],k=[0];
 parca(S.pv.raw).querySelectorAll('table').forEach(t=>{spanFix(t,true);t.querySelectorAll('tr').forEach(r=>{if(r.querySelector('th'))k.push(l.length);l.push([...r.children].flatMap(c=>[q(c.textContent),...Array(c.colSpan-1).fill('')]));});l.push([]);});
 indir(xlsx(l,k),dosyaAd(S.pv.title)+'.xlsx');}

/* ---- .xlsx okuma: zip içeriği, ortak metinler, sonra sayfalar */
async function xlsxOku(b) {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), coz8 = new TextDecoder(); let e = b.length - 22;
  while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw new Error('bozuk');
  const kayit = {}; let p = v.getUint32(e + 16, true);
  for (let n = v.getUint16(e + 10, true); n > 0; n--) { if (v.getUint32(p, true) !== 0x02014b50) throw new Error('bozuk'); const u = v.getUint16(p + 28, true), ad = coz8.decode(b.subarray(p + 46, p + 46 + u)); kayit[ad.replace(/^\//, '')] = { y: v.getUint16(p + 10, true), b: v.getUint32(p + 20, true), o: v.getUint32(p + 42, true) }; p += 46 + u + v.getUint16(p + 30, true) + v.getUint16(p + 32, true); }
  const xml = async ad => { const k = kayit[ad]; if (!k) return null; const bas = k.o + 30 + v.getUint16(k.o + 26, true) + v.getUint16(k.o + 28, true), ham = b.subarray(bas, bas + k.b); const m = k.y ? await new Response(new Blob([ham]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text() : coz8.decode(ham); return new DOMParser().parseFromString(m, 'application/xml'); };
  const hep = (d, t) => [...d.getElementsByTagNameNS('*', t)], metin = d => hep(d, 't').filter(t => t.parentNode.localName !== 'rPh').map(t => t.textContent).join('');
  const wb = await xml('xl/workbook.xml'), il = await xml('xl/_rels/workbook.xml.rels'); if (!wb || !il) throw new Error('bozuk');
  const ss = await xml('xl/sharedStrings.xml'), ort = ss ? hep(ss, 'si').map(metin) : [], yer = Object.fromEntries(hep(il, 'Relationship').map(x => [x.getAttribute('Id'), x.getAttribute('Target')])), sonuc = [];
  for (const sh of hep(wb, 'sheet')) {
    if (/hidden/i.test(sh.getAttribute('state') || '')) continue;
    const h = yer[sh.getAttribute('r:id') || sh.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships', 'id')] || '', d = await xml(h[0] === '/' ? h.slice(1) : 'xl/' + h); if (!d) continue;
    const l = []; let sira = 0;
    for (const w of hep(d, 'row')) { sira = +w.getAttribute('r') || sira + 1; const sat = []; let su = -1; for (const c of hep(w, 'c')) { const ref = (c.getAttribute('r') || '').replace(/\d/g, ''); su = ref ? [...ref].reduce((t, x) => t * 26 + x.charCodeAt(0) - 64, 0) - 1 : su + 1; const t = c.getAttribute('t'), dg = hep(c, 'v')[0], hm = dg ? dg.textContent : ''; sat[su] = t === 's' ? ort[+hm] || '' : t === 'inlineStr' ? metin(c) : t === 'e' ? '' : (!t || t === 'n') && /e/i.test(hm) && Number.isInteger(+hm) ? BigInt(+hm).toString() : (!t || t === 'n') && hm !== '' ? Number(hm) : hm; } l[sira - 1] = sat; }
    sonuc.push({ ad: sh.getAttribute('name'), l: Array.from(l, x => x || []) });
  }
  return sonuc;
}

/* ---- Excel'den aktar (KAR-058): şablon, ekrandaki tablo ve denetim aynı tanımdan */
const XS=[{k:'tur',l:'Belge türü',z:1,o:()=>(S.tur.find(t=>t.on&&t.seri)||{}).ad||''},{k:'birim',l:'Birim',z:1,o:()=>curUnit()},{k:'on_ek',l:'Seri ön eki',o:'A'},{k:'ilk',l:'İlk numara',z:1,o:'9001'},{k:'son',l:'Son numara',z:1,o:'9500'},{k:'tarih',l:'Kullanım tarihi',z:1,o:()=>TODAY},{k:'not',l:'Açıklama',o:''}];
const xOrn=()=>XS.map(c=>typeof c.o==='function'?c.o():c.o);
/* "Örnek listeyle dene": yalnız gösterir; sunucuya gitmez, kayıt yazmaz */
function xOrnek(){const s=(n,ilk,son,h)=>({n,v:{...Object.fromEntries(XS.map((c,i)=>[c.k,xOrn()[i]])),ilk,son},h:h||''});S.ent.den={ad:'Örnek liste',ornek:1,r:[s(2,'9001','9500'),s(3,'9501','10000'),s(4,'9400','9900','Numara aralığı dosyada iki kez var')]};render();const e=$('x-sonuc');if(e)e.focus();}
function excelPanel(){const d=S.ent.den;return `<div class="card" data-s="margin-bottom:16px;padding:20px"><div class="ax-aktar">
 <h3 class="ax-aktar-baslik">${ic('xls')} Excel'den aktar<button class="btn sm" data-s="margin-left:auto" ${H('click',function(event){S.ent.excel=false;S.ent.den=null;render()})}>${ic('x')} Kapat</button></h3>
 <h4 class="ax-aktar-sutun">${ic('cols')} Şablondaki sütunlar</h4>
 <p class="ax-aktar-not">Şablonu indir, doldur, sonra buradan seç. Her satıra bir numara aralığı yazılır. Seri ön eki olmayan belgede o sütun boş kalır. Belge türü ve birim, tanımlardaki adla aynı olmalı.</p>
 <div class="ax-aktar-tablo" tabindex="0" role="group" aria-label="Şablondaki sütunlar"><table><thead><tr>${XS.map(c=>`<th scope="col">${c.l}</th>`).join('')}</tr></thead><tbody><tr>${xOrn().map(v=>`<td>${esc(v)}</td>`).join('')}</tr></tbody></table></div>
 <div class="ax-aktar-dugmeler"><button class="ana" type="button" ${H('click',function(event){xSablon()})}>${ic('dl')} Şablonu indir</button><label>${ic('up')} Doldurulan şablonu seç<input type="file" accept=".xlsx,.csv" aria-label="Doldurulan şablonu seç" ${W()} ${H('change',function(event){xSec(this)})}></label><button class="yazi" type="button" ${H('click',function(event){xOrnek()})}>${ic('tablo')} Örnek listeyle dene</button></div>
 ${d?xSonuc(d):''}</div></div>`;}
function xSonuc(d){const u=d.r.filter(x=>!x.h).length,h=d.r.length-u;return `<section class="ax-sonuc" id="x-sonuc" tabindex="-1" aria-label="Denetim sonucu"><h4 class="ax-aktar-sutun">${ic('chk')} Denetim sonucu</h4><p class="ax-aktar-not">${d.ornek?'Bu satırlar örnektir, hiçbiri kaydedilmez.':esc(d.ad)+' denetlendi. Henüz kayıt yazılmadı.'} ${B(u+' uygun','ok')} ${B(h+' hatalı',h?'r':'n')}</p>
 <div class="ax-aktar-tablo" tabindex="0" role="group" aria-label="Denetlenen satırlar"><table><thead><tr><th scope="col">Satır</th>${XS.map(c=>`<th scope="col">${c.l}</th>`).join('')}<th scope="col">Sonuç</th></tr></thead><tbody>${[...d.r].sort((a,b)=>!a.h-!b.h||a.n-b.n).slice(0,300).map(x=>`<tr><td>${x.n}</td>${XS.map(c=>`<td>${esc(x.v[c.k])}</td>`).join('')}<td>${x.h?B(x.h,'r'):B('Uygun','ok')}</td></tr>`).join('')}</tbody></table></div>${d.r.length>300?`<p class="ax-aktar-not">İlk 300 satır gösteriliyor; hatalı satırlar üsttedir.</p>`:''}
 <div class="acts"><button class="btn" ${H('click',function(event){S.ent.den=null;render()})}>${d.ornek?ic('x')+' Örneği kapat':ic('x')+' Vazgeç'}</button>${d.ornek?'':`<button class="btn p" ${u?W():'disabled'} ${H('click',function(event){xAktar()})}>${ic('check')} Uygun ${u} satırı aktar</button>`}</div></section>`;}
const xSablon=()=>indir(xlsx([XS.map(c=>c.l),xOrn()],[0]),'arsiv-aktarim-sablonu.xlsx');
function xCsv(t){t=t.replace(/^\uFEFF/,'');const ay=t.split('\n')[0].includes(';')?';':',',o=[];let r=[],h='',q=0;for(let i=0;i<t.length;i++){const c=t[i];if(q){if(c==='"'){if(t[i+1]==='"'){h+=c;i++;}else q=0;}else h+=c;}else if(c==='"')q=1;else if(c===ay){r.push(h);h='';}else if(c==='\n'){r.push(h);o.push(r);r=[];h='';}else if(c!=='\r')h+=c;}if(h||r.length){r.push(h);o.push(r);}return o.filter(x=>x.some(y=>y.trim()));}
/* Excel tarih hücresini gün sayısı olarak verir */
const xTarih=v=>typeof v==='number'?new Date(Date.UTC(1899,11,30)+v*864e5).toISOString().slice(0,10).split('-').reverse().join('.'):v;
async function xSec(g){const f=g.files[0],hata=m=>{toast(m,1);g.value='';};if(!f)return;if(f.size>1e7)return hata('Dosya 10 MB sınırını aşıyor.');let l;
 try{const b=new Uint8Array(await f.arrayBuffer());if(b[0]===0xD0&&b[1]===0xCF)return hata("Bu dosya eski .xls biçiminde veya parolalı. Excel'de parolasız .xlsx olarak kaydedip yeniden seç.");l=b[0]===0x50&&b[1]===0x4B?((await xlsxOku(b))[0]||{l:[]}).l:xCsv(new TextDecoder().decode(b));}catch{return hata("Dosya açılamadı. Excel'de yeniden kaydedip dene.");}
 const bas=Array.from(l[0]||[],x=>fold(x).trim()),yer=XS.map(c=>bas.indexOf(fold(c.l)));if(yer.includes(-1))return hata('Dosyanın başlıkları şablonla aynı değil. Eksik sütun: '+XS.filter((c,i)=>yer[i]<0).map(c=>c.l).join(', '));
 const s=l.slice(1).map((r,i)=>({n:i+2,v:Object.fromEntries(XS.map((c,j)=>{const x=r[yer[j]];return [c.k,String((c.k==='tarih'?xTarih(x):x)??'').trim()];}))})).filter(x=>Object.values(x.v).some(Boolean));
 if(!s.length)return hata('Dosyada doldurulmuş satır yok.');if(s.length>2000)return hata(`Dosyada ${fmt(s.length)} satır var. Bir seferde en çok 2.000 satır aktarılır.`);
 try{const d=await iste(UC+'/denetle',{satirlar:s.map(x=>x.v)});S.ent.den={ad:f.name,r:s.map((x,i)=>({...x,h:d.hatalar[i]||''}))};render();const e=$('x-sonuc');if(e)e.focus();}catch(e){hata(e.message);}}
/* Sunucu satırları yeniden denetler; arada geçersizleşen satır yazılmaz */
function xAktar(){const d=S.ent.den;if(!d)return;const u=d.r.filter(x=>!x.h);return yap('aktar',{satirlar:u.map(x=>x.v),hatali:d.r.length-u.length},{ok:()=>{S.ent.excel=false;S.ent.den=null;S.page='gelen';}});}
/* Elle seri: aynı denetim ve aynı işlem, tek satır */
function seriEkle(){const t=S.tur.filter(x=>x.on&&x.seri),b=allScope()?UNITS.map(u=>u[0]):[S.unit];if(!t.length)return toast('Numaralı belge türü tanımlı değil.',1);
 sor({t:'Seri ekle',p:'Kullanımı biten seri aralığını yaz. Kayıt, Paketi hazır belgeler listesine eklenir.',b:'Ekle',f:[{id:'tur',l:'Belge türü',tip:'sec',o:t.map(x=>x.ad)},{id:'birim',l:'Birim',tip:'sec',o:b},{id:'on_ek',l:'Seri ön eki'},{id:'ilk',l:'İlk numara',tip:'sayi',req:1},{id:'son',l:'Son numara',tip:'sayi',req:1},{id:'tarih',l:'Kullanım tarihi',tip:'tarih',v:TODAYI,req:1},{id:'not',l:'Açıklama'}],
 fn:async v=>{const r={...v,tarih:trD(v.tarih)};try{const d=await iste(UC+'/denetle',{satirlar:[r]});if(d.hatalar[0])return d.hatalar[0];}catch(e){return e.message;}return yap('aktar',{satirlar:[r],hatali:0},{sessiz:1,ok:()=>{S.page='gelen';}});}});}
