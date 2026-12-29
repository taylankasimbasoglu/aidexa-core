// Biçimli not düzenleyicisi. Not HTML olarak saklanmaz: izinli etiketlerin düğüm listesine çevrilir, ekranda düğüm düğüm kurulur; sunucu da aynı listeyi denetler.
import { bildir, h, simgeDugme } from './dom.js';

const SINIR = 1000, BAG = /^(https?:\/\/|mailto:)[^\s<>"\\]{1,480}$/i;
const ETIKET = { B: 'b', STRONG: 'b', I: 'i', EM: 'i', U: 'u', S: 's', STRIKE: 's', DEL: 's', MARK: 'mark', UL: 'ul', OL: 'ol', LI: 'li', P: 'p', DIV: 'p', A: 'a' }, IZIN = new Set([...Object.values(ETIKET), 'br']);
const ATLA = new Set(['SCRIPT', 'STYLE', 'TEMPLATE', 'IFRAME', 'OBJECT', 'SVG', 'MATH', 'HEAD', 'TITLE', 'NOSCRIPT', 'TEXTAREA', 'SELECT']);
const temiz = s => [...s.replace(/[\s\u00a0]+/g, ' ')].filter(c => c >= ' ' && (c.length > 1 || c < '\ud800' || c > '\udfff')).join('');

/** Sayfadaki düğümler → saklanan liste. Tanınmayan etiketin yalnız yazısı kalır. */
export function agac(kok, derin = 0) {
  const r = [];
  for (const n of kok.childNodes) {
    if (n.nodeType === 3) { const m = temiz(n.data); if (m) r.push(m); continue; }
    const ad = n.nodeType === 1 ? n.tagName.toUpperCase() : ''; if (!ad || ATLA.has(ad)) continue;
    if (ad === 'BR') { r.push({ e: 'br' }); continue; }
    const c = derin < 10 ? agac(n, derin + 1) : [temiz(n.textContent)].filter(Boolean), e = ETIKET[ad], u = ad === 'A' && (n.getAttribute('href') || '').trim();
    if (e && (ad !== 'A' || BAG.test(u))) { if (c.length) r.push(ad === 'A' ? { e, c, h: u } : { e, c }); } else r.push(...c);
  }
  return r;
}
/** Saklanan liste → düğümler. */
export const dugumler = l => l.flatMap(x => (typeof x === 'string' ? [document.createTextNode(x)] : !IZIN.has(x.e) ? [] : [x.e === 'a' ? (BAG.test(x.h) ? h('a', { href: x.h, target: '_blank', rel: 'noopener noreferrer' }, dugumler(x.c || [])) : h('span', {}, dugumler(x.c || []))) : h(x.e, {}, dugumler(x.c || []))]));
const duz = l => l.map(x => (typeof x === 'string' ? x : x.e === 'br' ? '\n' : duz(x.c || []) + (x.e === 'p' || x.e === 'li' ? '\n' : ''))).join('');
const kayitli = g => g.notlar || (g.aciklama ? g.aciklama.split('\n').flatMap((s, i) => [...(i ? [{ e: 'br' }] : []), ...(s ? [s] : [])]) : []);
export const notGoster = g => (duz(kayitli(g)).trim() ? h('div', { class: 'ned-alan oku' }, dugumler(kayitli(g))) : h('p', { class: 'soluk' }, 'Not yok.'));

/** Bir görevin düzenleyicisi: {el, id, yaz(), kirli()}. kaydet(liste) başarılıysa true döner. */
export function notDuzenle(g, kaydet) {
  const alan = h('div', { class: 'ned-alan', contenteditable: 'true', role: 'textbox', 'aria-multiline': 'true', 'aria-label': 'Notlar', 'data-ph': 'Buraya açıklama yazın veya not ekleyin', 'data-odak': 'd-not' }, dugumler(kayitli(g))), sayac = h('small', { class: 'soluk', hidden: true });
  let son = JSON.stringify(agac(alan)), kilit = false, giden = null;
  const kirli = () => JSON.stringify(agac(alan)) !== son, uzun = () => duz(agac(alan)).trim().length;
  const say = () => { const n = uzun(); sayac.hidden = n < 900; sayac.textContent = `${n}/${SINIR} karakter`; sayac.className = n > SINIR ? 'hata-yazi' : 'soluk'; if (!alan.textContent && !alan.querySelector('li')) alan.replaceChildren(); };
  /** Dönüş: kaydedilecek bir sorun kalmadıysa true. */
  async function yaz() {
    if (kilit || !kirli()) return true; if (giden) { await giden; return yaz(); }
    if (uzun() > SINIR) { bildir(`Not en çok ${SINIR} karakter olabilir; kısaltınca kaydedilir`, true); return false; }
    const l = agac(alan), s = JSON.stringify(l); giden = kaydet(duz(l).trim() ? l : null); const oldu = await giden; giden = null; if (oldu) son = s; return oldu;
  }
  const aralik = () => { const s = getSelection(); return s.rangeCount && alan.contains(s.getRangeAt(0).commonAncestorContainer) ? s.getRangeAt(0) : null; };
  const sec = r => { alan.focus(); const s = getSelection(); s.removeAllRanges(); s.addRange(r); };
  const komut = ad => { alan.focus(); document.execCommand(ad, false, null); say(); };
  const isaretKaldir = r => { let n = 0; for (const m of alan.querySelectorAll('mark')) if (r.intersectsNode(m)) { m.replaceWith(...m.childNodes); n++; } return n; };
  const vurgula = () => { const r = aralik(); if (!r || r.collapsed) return bildir('Önce vurgulanacak yazıyı seçin', true); if (isaretKaldir(r)) return; // ikinci basış vurguyu kaldırır
    const m = h('mark', {}, r.extractContents()); for (const b of m.querySelectorAll('p,div,ul,ol,li')) b.replaceWith(...b.childNodes, ' '); r.insertNode(m); r.selectNodeContents(m); sec(r); };
  async function bagla() {
    const r = aralik()?.cloneRange(); if (!r) { alan.focus(); return bildir('Önce bağlantı verilecek yazıyı seçin', true); } kilit = true;
    const i = h('input', { type: 'url', maxlength: '490', placeholder: 'https://', 'aria-label': 'Bağlantı adresi' }); setTimeout(() => i.focus(), 0); let u = ''; i.addEventListener('input', () => { u = i.value.trim(); });
    const evet = await window.AidexaUI.dialog({ title: 'Bağlantı adresi (https:// ile başlamalı)', body: i, actions: [{ kind: 'cancel', label: 'Vazgeç', value: false }, { kind: 'approve', label: 'Ekle', value: true }] }); kilit = false; if (!alan.isConnected) return; sec(r);
    if (!evet || !u) return; if (!BAG.test(u)) return bildir('Bağlantı https:// ile başlamalı', true);
    if (r.collapsed) { const a = h('a', { href: u, target: '_blank', rel: 'noopener noreferrer' }, u); r.insertNode(a); r.setStartAfter(a); r.collapse(true); sec(r); } else document.execCommand('createLink', false, u); say();
  }
  // Yapıştırılan içerik önce temizlenir; resim, stil ve betik alınmaz.
  alan.addEventListener('paste', e => {
    e.preventDefault(); const html = e.clipboardData.getData('text/html'), yazi = e.clipboardData.getData('text/plain'), r = aralik(); if (!r) return;
    const l = html ? agac(new DOMParser().parseFromString(html, 'text/html').body) : yazi.split(/\r?\n/).flatMap((s, i) => [...(i ? [{ e: 'br' }] : []), ...(s ? [temiz(s)] : [])]), f = document.createDocumentFragment(); f.append(...dugumler(l)); const u = f.lastChild; if (!u) return;
    r.deleteContents(); r.insertNode(f); r.setStartAfter(u); r.collapse(true); sec(r); say();
  });
  alan.addEventListener('drop', e => e.preventDefault()); alan.addEventListener('input', say); alan.addEventListener('blur', () => { if (alan.isConnected) yaz(); });
  alan.addEventListener('click', e => { const a = e.target.closest('a'); if (a && (e.ctrlKey || e.metaKey)) window.open(a.href, '_blank', 'noopener,noreferrer'); });
  const d = (ad, ico, f) => simgeDugme(ad, ico, f, '', { onmousedown: e => e.preventDefault() }), cizgi = () => h('span', { class: 'ned-sep' });
  const el = h('div', { class: 'ned' }, h('div', { class: 'ned-bar', role: 'toolbar', 'aria-label': 'Not biçimlendirme' }, d('Kalın', 'kalin', () => komut('bold')), d('İtalik', 'italik', () => komut('italic')), d('Altı çizili', 'alti-cizili', () => komut('underline')), d('Üstü çizili', 'ustu-cizili', () => komut('strikeThrough')), cizgi(),
    d('Madde işaretli liste', 'madde', () => komut('insertUnorderedList')), d('Numaralı liste', 'numara', () => komut('insertOrderedList')), cizgi(), d('Vurgula', 'vurgula', vurgula), d('Bağlantı ekle', 'baglanti', bagla), d('Biçimi temizle', 'bicim-sil', () => { const r = aralik(); if (r) isaretKaldir(r); komut('removeFormat'); komut('unlink'); })), alan, sayac);
  say(); return { el, alan, id: g.id, yaz, kirli, mesgul: () => kilit || !!giden };
}
