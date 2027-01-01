/* EXA-151, EXA-114: .xlsx yazma ve okuma; Arşiv ve Belge Koçan ekranları ortak kullanır. */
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
  ['xl/workbook.xml',`${bas}<workbook xmlns="${S}" xmlns:r="${O}"><sheets><sheet name="${xmlM(xlsx.sayfa)}" sheetId="1" r:id="rId1"/></sheets></workbook>`],
  ['xl/_rels/workbook.xml.rels',`${bas}<Relationships xmlns="${A}relationships"><Relationship Id="rId1" Type="${O}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="${O}/styles" Target="styles.xml"/></Relationships>`],
  ['xl/styles.xml',`${bas}<styleSheet xmlns="${S}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="2"><xf fontId="0"/><xf fontId="1" applyFont="1"/></cellXfs></styleSheet>`],
  ['xl/worksheets/sheet1.xml',`${bas}<worksheet xmlns="${S}">${gen.length?`<cols>${Array.from(gen,(g,i)=>`<col min="${i+1}" max="${i+1}" width="${g||8}" customWidth="1"/>`).join('')}</cols>`:''}<sheetData>${r}</sheetData></worksheet>`]]);}
const dosyaAd=t=>String(t).replace(/[^A-Za-z0-9ÇĞİÖŞÜçğıöşü \-_.]/g,'').replace(/\s+/g,' ').trim()||'cikti';
function indir(b,ad){const u=URL.createObjectURL(b),a=document.createElement('a');a.href=u;a.download=ad;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),5000);toast(ad+' indiriliyor.');}
xlsx.sayfa='Arşiv';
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

function xCsv(t){t=t.replace(/^\uFEFF/,'');const ay=t.split('\n')[0].includes(';')?';':',',o=[];let r=[],h='',q=0;for(let i=0;i<t.length;i++){const c=t[i];if(q){if(c==='"'){if(t[i+1]==='"'){h+=c;i++;}else q=0;}else h+=c;}else if(c==='"')q=1;else if(c===ay){r.push(h);h='';}else if(c==='\n'){r.push(h);o.push(r);r=[];h='';}else if(c!=='\r')h+=c;}if(h||r.length){r.push(h);o.push(r);}return o.filter(x=>x.some(y=>y.trim()));}
/* Excel tarih hücresini gün sayısı olarak verir */
const xTarih=v=>typeof v==='number'?new Date(Date.UTC(1899,11,30)+v*864e5).toISOString().slice(0,10).split('-').reverse().join('.'):v;
/* Seçilen dosyanın satırları; okunamazsa nedeni hata olarak fırlatılır */
async function dosyaOku(f){const hata=m=>{throw Object.assign(new Error(m),{acik:1});};if(f.size>1e7)hata('Dosya 10 MB sınırını aşıyor.');
 try{const b=new Uint8Array(await f.arrayBuffer());if(b[0]===0xD0&&b[1]===0xCF)hata("Bu dosya eski .xls biçiminde veya parolalı. Excel'de parolasız .xlsx olarak kaydedip yeniden seç.");return b[0]===0x50&&b[1]===0x4B?((await xlsxOku(b))[0]||{l:[]}).l:xCsv(new TextDecoder().decode(b));}catch(e){if(e.acik)throw e;return hata("Dosya açılamadı. Excel'de yeniden kaydedip dene.");}}
