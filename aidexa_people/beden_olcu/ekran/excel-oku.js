/* Aile listesini tarayıcıda okur (.xlsx ve .csv). Dosya sunucuya gitmez; yalnız personelin onayladığı satırlar gönderilir. */
'use strict';
(() => {
const XL_AD = { no: ['dosyano', 'dosyanumarasi', 'dosya'], ad: ['adsoyad', 'adisoyadi', 'adivesoyadi', 'advesoyad', 'isimsoyisim', 'anakisiadsoyad', 'anakisiadsoyadi', 'dosyasahibi'], isim: ['ad', 'adi', 'isim'], soy: ['soyad', 'soyadi', 'soyisim'], tel: ['telefon', 'telefonno', 'telefonnumarasi', 'ceptelefonu', 'ceptel', 'cep', 'tel', 'gsm'], il: ['il', 'sehir'], ilce: ['ilce'], mah: ['mahalle', 'mahallesi'], nokta: ['teslimnoktasi', 'teslimatnoktasi', 'teslimyeri', 'teslimalmanoktasi'] };
const XL_ETIKET = Object.fromEntries(BO.AKTAR.sutun.map(x => [x.k, x.ad]));
const sade = x => String(x ?? '').toLocaleLowerCase('tr-TR').replace(/[ışğüöçâî]/g, c => ({ ı: 'i', ş: 's', ğ: 'g', ü: 'u', ö: 'o', ç: 'c', â: 'a', î: 'i' }[c])).replace(/[^a-z0-9]/g, '');
const telDuz = x => { const l = [...String(x || '').matchAll(/(?:\+?90|0090|0)?[\s.-]*\(?(5\d{2})\)?[\s.-]*(\d{3})[\s.-]*(\d{2})[\s.-]*(\d{2})(?!\d)/g)]; return l.length && !/^\D*\d{11,}/.test(String(x).replace(/^\D*(?:0090|90|0)/, '')) ? { t: '0' + l[0].slice(1, 5).join(' '), n: l.length } : null; };
const csvOku = t => { const ilk = t.split('\n')[0], a = [';', '\t', ','].sort((x, y) => ilk.split(y).length - ilk.split(x).length)[0], o = []; let s = [], h = '', q = false; for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (c === '"') { if (t[i + 1] === '"') { h += '"'; i++; } else q = false; } else h += c; } else if (c === '"' && !h) q = true; else if (c === a) { s.push(h); h = ''; } else if (c === '\n') { s.push(h.replace(/\r$/, '')); o.push(s); s = []; h = ''; } else h += c; } if (h || s.length) { s.push(h.replace(/\r$/, '')); o.push(s); } return o; };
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
    for (const w of hep(d, 'row')) { sira = +w.getAttribute('r') || sira + 1; const sat = []; let su = -1; for (const c of hep(w, 'c')) { const ref = (c.getAttribute('r') || '').replace(/\d/g, ''); su = ref ? [...ref].reduce((t, x) => t * 26 + x.charCodeAt(0) - 64, 0) - 1 : su + 1; const t = c.getAttribute('t'), dg = hep(c, 'v')[0], hm = dg ? dg.textContent : ''; sat[su] = t === 's' ? ort[+hm] || '' : t === 'inlineStr' ? metin(c) : t === 'e' ? '' : !t && /e/i.test(hm) && Number.isInteger(+hm) ? BigInt(+hm).toString() : hm; } l[sira - 1] = sat; }
    sonuc.push({ ad: sh.getAttribute('name'), l: Array.from(l, x => x || []) });
  }
  return sonuc;
}
// Başlık satırını bulur, satırları alan adlarına çevirir
const xlSec = sayfalar => {
  let enIyi = null;
  for (const sy of sayfalar) for (let i = 0; i < Math.min(20, sy.l.length); i++) {
    const h = {}; Array.from(sy.l[i], sade).forEach((x, k) => { for (const a in XL_AD) if (h[a] === undefined && XL_AD[a].includes(x)) h[a] = k; });
    const n = Object.keys(h).length; if (n >= 2 && (!enIyi || n > enIyi.n)) enIyi = { n, h, i, sy };
  }
  if (!enIyi) return { hata: 'Dosyada sütun başlıkları bulunamadı. İlk satırda Dosya No, Ad Soyad ve Telefon başlıkları olmalı.' };
  const { h, i, sy } = enIyi, adVar = h.ad !== undefined || h.isim !== undefined && h.soy !== undefined, yok = [h.no === undefined && 'Dosya No', !adVar && 'Ad Soyad', h.tel === undefined && 'Telefon'].filter(Boolean);
  if (yok.length) return { hata: 'Dosyada şu sütun bulunamadı: ' + yok.join(', ') + '. Başlığı düzeltip yeniden yükleyin.' };
  const al = (x, k) => h[k] === undefined ? '' : String(x[h[k]] ?? '').replace(/\s+/g, ' ').trim();
  const satir = sy.l.slice(i + 1).map((x, k) => ({ s: i + k + 2, no: al(x, 'no'), ad: al(x, 'ad') || (al(x, 'isim') + ' ' + al(x, 'soy')).trim(), tel: al(x, 'tel'), il: al(x, 'il'), ilce: al(x, 'ilce'), mah: al(x, 'mah'), nokta: al(x, 'nokta') })).filter(x => x.no || x.ad || x.tel);
  if (!satir.length) return { hata: 'Başlıklar bulundu ama altında aile satırı yok.' };
  if (satir.length > 3000) return { hata: 'Dosyada ' + satir.length + ' satır var. Bir seferde en çok 3000 aile yüklenir.' };
  return { sayfa: sy.ad, satir, yokS: ['il', 'ilce', 'mah'].filter(k => h[k] === undefined).map(k => XL_ETIKET[k]), noktaS: h.nokta !== undefined };
};
/** Seçilen dosyayı okur: {satir, sayfa, yokS, noktaS} ya da {hata}. */
const oku = async f => {
  if (f.size > 1e7) return { hata: 'Dosya 10 MB sınırını aşıyor.' };
  const b = new Uint8Array(await f.arrayBuffer());
  if (b[0] === 0xD0 && b[1] === 0xCF) return { hata: "Bu dosya eski .xls biçiminde veya parolalı. Excel'de parolasız olarak .xlsx biçiminde kaydedip yeniden seçin." };
  if (b[0] === 0x50 && b[1] === 0x4B) return xlSec(await xlsxOku(b));
  if (!/\.(csv|txt)$/i.test(f.name)) return { hata: 'Bu dosya okunamadı. .xlsx veya .csv dosyası seçin.' };
  let t; try { t = new TextDecoder('utf-8', { fatal: true }).decode(b); } catch { t = new TextDecoder('windows-1254').decode(b); }
  return xlSec([{ ad: '', l: csvOku(t.replace(/^\uFEFF/, '')) }]);
};
/** "Örnek listeyle dene": şablondaki örnek satırları okunmuş dosya gibi verir; kayıt yazılmaz. */
const ornek = nokta => xlSec([{ ad: '', l: [BO.AKTAR.sutun.map(x => x.ad), ...BO.AKTAR.ornek.map(r => r.map((v, i) => BO.AKTAR.sutun[i].k === 'nokta' ? nokta || '' : v))] }]);
BO.EXCEL = { oku, ornek, telDuz, sade, ETIKET: XL_ETIKET };
})();
