/* EXA-16: sol menü, adres ve çizim. En son yüklenir ve modülü başlatır. */
'use strict';
/* KAR-068: sol menü simgeleri tek renktir; adlar simge.js'tedir. */
function menu() {
  const t = D.talepci.length || D.talepler.some(x => x.benim) ? [['taleplerim', 'Dolap ve Oda Talebi', 'file-text']] : [];
  const y = [...(D.yetki ? [['yetki', 'Birim Yetkileri', 'shield-check']] : []), ...(D.talepGorur ? [['talep', 'Dolap Talepleri', 'file-text']] : [])];
  const o = ['onay', 'Onay Bekleyenler', 'clock'];
  if (!D.kalite) { const L = [...(bekler().length ? [o] : []), ...t, ...y]; return L.length ? [['Benim Sayfam', L]] : []; }
  return [['Dokümanlar', [['genel', 'Genel Durum', 'dashboard'], ['kutuphane', 'Kütüphane', 'book']]], ['İşlerim', [['elimde', 'Üzerimdekiler', 'pencil'], o, ...t]], ...(y.length || D.yapi ? [['Yönetim', y]] : [])];
}
const ilkEkran = () => menu().flatMap(g => g[1])[0]?.[0] || '';
const izinli = e => e === 'ayar' ? !!D.yapi : e === 'dokuman' ? !!S.dok : e === 'onay' || menu().some(g => g[1].some(x => x[0] === e));
/* #ekran, #dolap-NO ya da #dok-NO */
function adresYaz(y) { const h = '#' + (S.ekran === 'dokuman' ? 'dok-' + S.dok : S.ekran === 'kutuphane' && S.dolap ? 'dolap-' + S.dolap : S.ekran); if (location.hash !== h) history[y ? 'replaceState' : 'pushState'](null, '', h); }
function adresOku() { const h = location.hash.slice(1), m = /^dolap-(\d+)$/.exec(h), b = /^dok-(\d{1,12})$/.exec(h); S.klasor = 0; S.dok = b ? +b[1] : 0; if (b) { S.dolap = 0; S.ekran = 'dokuman'; S.sek = 'genel'; return; } if (m) { S.ekran = 'kutuphane'; S.dolap = +m[1]; } else { S.dolap = 0; S.ekran = h === 'ayar' || E[h] ? h : ''; } if (!izinli(S.ekran)) { S.dolap = 0; S.ekran = ilkEkran(); } }
function git(v) { Object.assign(S, { ekran: v, dolap: 0, klasor: 0, dok: 0, ayar: null }); adresYaz(); ciz(1); }
function belgeYerles(id) { Object.assign(S, { ekran: 'dokuman', dok: id, dolap: 0, klasor: 0, sek: 'genel' }); adresYaz(); ciz(1); }
/* Doküman sayfasının ayrıntısı ayrıca istenir. */
async function belgeAc(id) { Object.assign(S, { ekran: 'dokuman', dok: id, sek: 'genel' }); try { await yenile(); belgeYerles(id); } catch (e) { tost(e.message, 'arsiv-geciken'); } }
function ciz(bastan) {
  const s = $('suzac'); if (s && bastan) s.remove();
  const b = D.bekleyen.length, say = { talep: b, onay: bekler().length, elimde: elimde().length }, bu = S.ekran === 'dokuman' ? D.dokuman && D.dokuman.dolapAcik && D.kalite ? 'kutuphane' : 'onay' : S.ekran, mi = (k, a, s, n) => `<button type="button" class="sh-mi ${bu === k ? 'sel' : ''}" ${bu === k ? 'aria-current="page"' : ''} data-a="git" data-v="${k}">${s}<span>${a}</span>${n ? `<i class="sayi">${n}</i>` : ''}</button>`;
  if (S.ekran && !izinli(S.ekran)) { S.ekran = ilkEkran(); S.dolap = 0; adresYaz(1); }
  koy($('menu'), menu().map(([g, L]) => `<div class="sh-gh">${g}</div>` + L.map(([k, a, s]) => mi(k, a, C(s, ''), say[k])).join('')).join('') + (D.yapi ? mi('ayar', 'Ayarlar ve Tanımlar', C('gear', '')) : ''));
  const yer = D.kalite ? ['Kalite', 'Dokümantasyon Yönetimi'] : ['AIDEXA CORE', 'Benim Sayfam']; $('yer').textContent = yer[0]; $('modul').textContent = $('marka-alt').textContent = yer[1]; document.title = yer[1] + ' · AIDEXA CORE';
  koy($('kim'), `<span class="ax-avatar">${esc(harf(D.ben.ad))}</span><div>${esc(D.ben.ad)}<br><small>${esc(D.ben.unvan)}</small></div>`);
  const m = $('icerik'); m.removeAttribute('aria-busy'); koy(m, (D.salt ? `<div class="uy">${R('arsiv-kilit')}<div>${esc(D.salt)}</div></div>` : '') + (E[S.ekran] || yetkisiz)());
  if (bastan) { document.querySelector('.sh-side').classList.remove('acik'); $('menu-ac').setAttribute('aria-expanded', 'false'); scrollTo(0, 0); m.focus({ preventScroll: true }); }
}
async function basla() {
  try { const b = /^#dok-(\d{1,12})$/.exec(location.hash); if (b) Object.assign(S, { ekran: 'dokuman', dok: +b[1] }); await yenile(); csrf = ''; adresOku(); if (S.ekran) adresYaz(1); ciz(); }
  catch (e) { if (e.kod === undefined) throw e; const m = $('icerik'); m.removeAttribute('aria-busy'); koy(m, bos(e.kod === 403 ? 'arsiv-kilit' : 'arsiv-geciken', e.kod === 401 ? 'Oturumunuz kapandı' : e.kod === 403 ? 'Bu sayfayı görme yetkiniz yok' : 'Kayıtlar yüklenemedi', esc(e.message), e.kod === 403 ? '' : dug('Tekrar dene', 'refresh-cw', 'tekrar', '', 'ana'))); }
}
document.addEventListener('click', e => { const b = e.target.closest && e.target.closest('[data-a]'); if (b && I[b.dataset.a]) I[b.dataset.a](b.dataset.v); });
document.addEventListener('input', e => { if (e.target.closest('dialog')) hata(''); });
document.addEventListener('change', e => { if (D && !e.target.closest('dialog')) secimKaydet(e.target); });
document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches('dialog input[type=text]')) { e.preventDefault(); P().querySelector('.alt .ana').click(); } });
$('menu-ac').addEventListener('click', () => $('menu-ac').setAttribute('aria-expanded', String(document.querySelector('.sh-side').classList.toggle('acik'))));
addEventListener('popstate', () => { if (D) { kapat(); adresOku(); if (S.dok && !(D.dokuman && D.dokuman.id === S.dok)) belgeAc(S.dok); else ciz(1); } });
/* Sekmeye geri dönünce kayıtlar tazelenir; açık pencere varsa dokunulmaz. */
let sonAl = Date.now();
document.addEventListener('visibilitychange', async () => { if (document.hidden || !D || mesgul || P() || Date.now() - sonAl < 60000) return; sonAl = Date.now(); try { await yenile(); ciz(); } catch { /* sonraki işlemde yeniden denenir */ } });
basla();
