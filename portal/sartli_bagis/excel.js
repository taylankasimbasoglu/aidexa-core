// EXA-137: doldurulan şablonu tarayıcıda okur (.xlsx). Dosyanın kendisi sunucuya gitmez; satırlar sıkıştırılıp denetime gönderilir.
import { K, nf } from './temel.js';

// .xlsx dosyasını tarayıcıda açar: zip içeriği, ortak metinler, sonra sayfalar
async function xlsxOku(b) {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), yazi = new TextDecoder(); let e = b.length - 22;
  while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw new Error('bozuk');
  const kayit = {}; let p = v.getUint32(e + 16, true);
  for (let n = v.getUint16(e + 10, true); n > 0; n--) { if (v.getUint32(p, true) !== 0x02014b50) throw new Error('bozuk'); const u = v.getUint16(p + 28, true), ad = yazi.decode(b.subarray(p + 46, p + 46 + u)); kayit[ad.replace(/^\//, '')] = { y: v.getUint16(p + 10, true), b: v.getUint32(p + 20, true), o: v.getUint32(p + 42, true) }; p += 46 + u + v.getUint16(p + 30, true) + v.getUint16(p + 32, true); }
  const xml = async ad => { const k = kayit[ad]; if (!k) return null; const bas = k.o + 30 + v.getUint16(k.o + 26, true) + v.getUint16(k.o + 28, true), ham = b.subarray(bas, bas + k.b); const m = k.y ? await new Response(new Blob([ham]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text() : yazi.decode(ham); return new DOMParser().parseFromString(m, 'application/xml'); };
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
const sade = x => String(x ?? '').toLocaleLowerCase('tr-TR').replace(/[ışğüöçâî]/g, c => ({ ı: 'i', ş: 's', ğ: 'g', ü: 'u', ö: 'o', ç: 'c', â: 'a', î: 'i' }[c])).replace(/\(.*?\)/g, '').replace(/[^a-z0-9]/g, '');
/* Başlık satırını bulur; satırları şablondaki sütun sırasına getirir */
function sec(sayfalar, tur, ic) {
  const kol = K.sutun[tur]; let en = null;
  for (const sy of sayfalar) for (let i = 0; i < Math.min(20, sy.l.length); i++) {
    const h = {}; Array.from(sy.l[i], sade).forEach((x, k) => { const c = kol.find(c => h[c[0]] === undefined && sade(c[1]) === x); if (c) h[c[0]] = k; });
    const n = Object.keys(h).length; if (n >= 2 && (!en || n > en.n)) en = { n, h, i, l: sy.l };
  }
  const yok = en ? kol.filter(c => en.h[c[0]] === undefined).map(c => c[1]) : kol;
  if (yok.length) {
    const diger = tur === 'bagis' ? 'cikis' : 'bagis', o = !ic && sec(sayfalar, diger, true);
    if (o && !o.uymaz) return { hata: `Bu, ${diger === 'bagis' ? 'Bağışlar' : 'Ailelere verilenler'} şablonu. Önce yukarıdan o listeyi seç.` };
    return { uymaz: true, hata: 'Bu dosya şablona uymuyor.' + (en ? ` Eksik sütun: ${yok.join(', ')}.` : '') + ' Şablonu indirip bilgileri ona yaz.' };
  }
  const satir = en.l.slice(en.i + 1).map((x, k) => [en.i + k + 2, ...kol.map(([a]) => { const v = x[en.h[a]]; return typeof v === 'number' ? v : String(v ?? '').replace(/\s+/g, ' ').trim(); })]).filter(r => r.slice(1).some(v => v !== ''));
  if (!satir.length) return { hata: 'Şablonda doldurulmuş satır yok.' };
  if (satir.length > 5000) return { hata: `Dosyada ${nf(satir.length)} satır var. Bir seferde en çok 5.000 satır aktarılır.` };
  return { satir };
}
/* Seçilen dosya: {satir} ya da {hata} */
export async function oku(f, tur) {
  if (f.size > 1e7) return { hata: 'Dosya 10 MB sınırını aşıyor.' };
  try {
    const b = new Uint8Array(await f.arrayBuffer());
    if (b[0] === 0xD0 && b[1] === 0xCF) return { hata: "Bu dosya eski .xls biçiminde veya parolalı. Excel'de parolasız .xlsx olarak kaydedip yeniden seç." };
    if (b[0] === 0x50 && b[1] === 0x4B) return sec(await xlsxOku(b), tur);
  } catch { return { hata: "Dosya açılamadı. Bozuk olabilir, Excel'de yeniden kaydedip dene." }; }
  return { hata: 'Bu dosya bir Excel dosyası değil. Doldurduğun şablonu seç.' };
}
/* Satırlar gzip ile sıkıştırılır: 5.000 satır da sunucunun istek sınırına sığar */
export async function paketle(satir) {
  const b = new Uint8Array(await new Response(new Blob([JSON.stringify(satir)]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer());
  let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768));
  return btoa(s);
}
