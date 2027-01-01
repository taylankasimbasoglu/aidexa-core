// EXA-137: Şartlı Bağış ekranının başlangıcı, menü ve geçişler. Adres: #ekran ya da #ekran/kayıt.
import { $, h, ik, bag, dugme, K, yukle, geriAl } from './temel.js';
import { EKRAN, SAYFA } from './ekranlar.js';

const YOL = { 'bagis-amaci': 'bagislar', tahsis: 'ver', kontrol: 'belge' };  // katalogdaki alt menü adresleri
const YAZAN = new Set(['giris', 'ver', 'verilen', 'aktar']), UST = { rapor: 'bagislar', verilen: 'ver' };
const icerik = $('#icerik'); let hazir = false;
const suan = () => { const [k, ...x] = location.hash.slice(1).split('/'); return EKRAN[k] ? [k, x.join('/')] : [YOL[location.pathname.split('/')[2]] || 'genel', '']; };

function ciz() {
  let [k, x] = suan(); if (YAZAN.has(k) && !K.yaz) [k, x] = ['genel', ''];
  document.querySelectorAll('#menu .sh-mi').forEach(b => { const sec = b.dataset.sayfa === (k === 'giris' && x ? 'bagislar' : UST[k] || k); b.classList.toggle('sel', sec); sec ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'); });
  icerik.replaceChildren(...[EKRAN[k](x, is)].flat(4).filter(Boolean)); icerik.setAttribute('aria-busy', 'false');
}
/* İşlem sonucu. Geri al yalnız az önceki işlem için görünür, başka ekrana geçince kalkar. */
function ileti(m, islem) {
  $('#ileti').replaceChildren(m ? h('div', { class: 'ileti' }, h('span', null, ik('tam'), m), islem && bag('geriAl', 'Geri al', async e => {
    e.currentTarget.disabled = true;
    try { await geriAl(islem); is.git(suan()[0] === 'tanim' ? 'tanim' : 'bagislar', '', 'İşlem geri alındı.'); } catch (h_) { hata(h_.message); ciz(); }
  })) : '');
}
function hata(m) { $('#ileti').replaceChildren(h('div', { class: 'ileti kotu', role: 'alert' }, h('span', null, ik('hata'), m))); scrollTo(0, 0); }
const is = {
  ciz, hata,
  git(k, x = '', m = '', islem) { const a = '#' + k + (x ? '/' + x : ''); if (location.hash !== a) history.pushState(null, '', a); ileti(m, islem); ciz(); scrollTo(0, 0); },
};
addEventListener('popstate', () => { if (hazir) { ileti(''); ciz(); } });

async function basla() {
  icerik.setAttribute('aria-busy', 'true'); icerik.replaceChildren(h('div', { class: 'iskelet' }), h('div', { class: 'iskelet' }));
  try { await yukle(); } catch (e) {
    icerik.setAttribute('aria-busy', 'false');
    icerik.replaceChildren(h('div', { class: 'ax-kart durum', role: 'alert' }, h('p', null, ik('hata'), 'Kayıtlar açılamadı. ' + e.message), e.kod === 401 ? h('a', { class: 'ax-dugme ana', href: '/giris' }, ik('kisi'), 'Giriş yap') : e.kod !== 403 && dugme('ana', 'geriAl', 'Tekrar dene', basla)));
    return;
  }
  $('#salt').hidden = K.yaz; $('#salt').textContent = K.neden || 'Bu ekranı yalnız görüntüleyebilirsin.';
  $('#menu').replaceChildren(...Object.entries(SAYFA).filter(([k]) => K.yaz || !YAZAN.has(k)).map(([k, [ad, simge]]) => h('button', { type: 'button', class: 'sh-mi', 'data-sayfa': k, onclick: () => is.git(k) }, ik(simge), h('span', null, ad))));
  hazir = true; ciz();
}
basla();
