/* EXA-151: küçük arayüz yardımcıları ve kayıt servisi. Ekran metni şablonlarla hazırlanır, tarayıcının ayrıştırıcısıyla düğüme çevrilir; kullanıcı metni her zaman esc() ile geçer.
   Şablondaki H('click', f) tıklama işlevini, data-s="…" biçimi taşır: satır içi betik ve stil yoktur (CSP). */
'use strict';
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pad = (n, l = 4) => String(n).padStart(l, '0');
const fmt = n => Number(n).toLocaleString('tr-TR');
const fold = v => String(v ?? '').toLocaleLowerCase('tr').replace(/ı/g, 'i').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
const kopya = x => JSON.parse(JSON.stringify(x));
const now = () => new Date().toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
/* Tarih: kayıtta YYYY-AA-GG, ekranda GG.AA.YYYY. isoD iki yazımı da okur, geçersizse null döner. */
const trD = iso => iso ? iso.slice(0, 10).split('-').reverse().join('.') : '—';
const isoD = s => { const t = String(s || '').trim(), m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(t) || (/^(\d\d)\.(\d\d)\.(\d{4})$/.exec(t) || []).reverse().slice(0, 3); const [y, a, g] = m[0] === t ? m.slice(1) : m; if (!y) return null; const d = new Date(+y, a - 1, +g); return d.getDate() === +g && d.getMonth() === a - 1 ? `${y}-${a}-${g}` : null; };

/* ---- şablon → düğüm */
const ISLEV = new Map(); let islevNo = 0;
const H = (olay, f) => { ISLEV.set(String(++islevNo), f); return `data-h-${olay}="${islevNo}"`; };
function parca(html) {
  const k = document.importNode(new DOMParser().parseFromString('<template>' + html + '</template>', 'text/html').querySelector('template').content, true);
  k.querySelectorAll('script,style,link,meta,base,iframe,object,embed').forEach(e => e.remove());
  k.querySelectorAll('*').forEach(e => {
    for (const { name: n, value: v } of [...e.attributes]) {
      if (n === 'data-s') { e.style.cssText = v; e.removeAttribute(n); }
      else if (n.startsWith('data-h-')) { const f = ISLEV.get(v); ISLEV.delete(v); e.removeAttribute(n); if (f) e.addEventListener(n.slice(7), function (ev) { if (f.call(this, ev) === false) ev.preventDefault(); }); }
      else if (n.startsWith('on') || (/^(href|src|action|formaction|xlink:href)$/.test(n) && !/^(#|\/(?!\/)|blob:|data:image\/(png|jpeg|webp|gif);)/.test(v))) e.removeAttribute(n);
    }
  });
  const ok = [], t = document.createTreeWalker(k, NodeFilter.SHOW_TEXT); while (t.nextNode()) if (t.currentNode.data.includes(' › ') && !t.currentNode.parentNode.closest('option,textarea,title,svg')) ok.push(t.currentNode);
  ok.forEach(n => { const s = document.createElement('span'); s.className = 'yol'; n.data.split(' › ').forEach((m, i) => s.append(...(i ? [parca(ic('right', 12))] : []), m)); n.replaceWith(s); });  // konum zincirindeki ok da simgedir
  return k;
}
const koy = (e, html) => e.replaceChildren(parca(html));
/* Düğümü yeniden şablona çevirir (sayfalara bölünen belgeler için) */
const yazi = e => { const k = e.cloneNode(true); [k, ...k.querySelectorAll('*')].forEach(x => { if (x.hasAttribute('style')) { x.setAttribute('data-s', x.style.cssText); x.removeAttribute('style'); } }); return new XMLSerializer().serializeToString(k); };
const icYazi = e => [...e.childNodes].map(n => n.nodeType === 1 ? yazi(n) : n.nodeType === 3 ? esc(n.data) : '').join('');
function toast(m, bad) { const t = $('toast'); koy(t, `<div class="toast ${bad ? 'bad' : ''}">${esc(m)}</div>`); clearTimeout(toast.h); toast.h = setTimeout(() => t.replaceChildren(), bad ? 7000 : 4200); }
/* Yazdırma kâğıdı: satır içi <style> yerine kurallar açık stil dosyasına eklenir */
function kagit(boy) { const s = [...document.styleSheets].find(x => x.href && x.href.endsWith('/ekran.css')); if (!s) return; if (kagit.var) s.deleteRule(s.cssRules.length - 1); s.insertRule(`@page{size:${boy};margin:0}`, s.cssRules.length); kagit.var = 1; }

/* ---- kayıt servisi */
const UC = document.body.dataset.uc || '/panel/people-v1/arsiv';  // ortak dosya: modül kendi ucunu sayfasında yazar
let UC_EK = '';
let csrf = '', mesgul = false;
async function iste(yol, govde) {
  if (govde && !csrf) csrf = (await iste('/portal-v127/context')).csrf;
  let r, d = null;
  try { r = await fetch(yol, { method: govde ? 'POST' : 'GET', credentials: 'same-origin', cache: 'no-store', headers: govde ? { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf } : {}, body: govde && JSON.stringify(govde) }); }
  catch { throw Object.assign(new Error('Bağlantı kurulamadı. İnternet bağlantını denetleyip yeniden dene.'), { kod: 0 }); }
  try { d = await r.json(); } catch { /* gövdesiz yanıt */ }
  if (!r.ok || !d) throw Object.assign(new Error(r.status === 401 ? 'Oturumun kapandı. Sayfayı yenileyip yeniden giriş yap.' : (d && d.error) || (r.status === 403 ? 'Bu işlem için yetkin yok.' : 'Kayıt servisi yanıt vermedi. Biraz sonra yeniden dene.')), { kod: r.status });
  return d;
}
async function yenile() { yukle(await iste(UC + UC_EK)); }
/* Bütün yazmalar buradan geçer. Başarılıysa ekran sunucunun son hâliyle çizilir ve '' döner; olmazsa nedeni döner.
   İşlem kimliği bağlantı koparsa yapılan tekrar denemede aynı kalır, kayıt iki kez yazılmaz. o.ok(yeni, yanıt): çizimden önce; o.m: bildirim metni; o.sessiz: hatayı çağıran gösterir. */
async function yap(tur, veri, o = {}) {
  if (mesgul) return 'Önceki işlem sürüyor, biraz bekle.';
  mesgul = true; document.body.classList.add('mesgul');
  const g = { islem: crypto.randomUUID(), tur, ...veri };
  try {
    let d;
    for (let n = 0; ; n++) { try { d = await iste(UC + '/islem', g); break; } catch (e) { if (e.kod || n) throw e; } }
    yukle(d.durum); S.temiz = 1;
    if (o.ok) o.ok(d.yeni || [], d);
    const m = typeof o.m === 'function' ? o.m(d.yeni || [], d) : o.m || d.mesaj; if (m) toast(m);
    render(); return '';
  } catch (e) {
    if (e.kod === undefined) throw e;
    if ([403, 404, 409].includes(e.kod)) { try { await yenile(); } catch { /* eldeki veri kalır */ } if (!S.dlg) render(); }
    if (!o.sessiz) { toast(e.message, 1); if (!S.dlg) render(); }
    return e.message;
  } finally { mesgul = false; document.body.classList.remove('mesgul'); }
}
/* Form altındaki hata satırı */
const hataYaz = (id, m) => { const e = $(id); if (e) { e.textContent = m; if (m) e.scrollIntoView({ block: 'nearest' }); } return !!m; };
const sakla = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch { /* tercih yalnız bu sayfada kalır */ } return null; };
