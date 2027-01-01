// Görevler ekranının girişi: açılış, yönlendirme ve çizim.
import * as V from './veri.js';
import { dsDugme, h, koru, kutuKapat, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import { ekran } from './kopru.js';
import { menuCiz } from './menu.js';
import { listeCiz } from './liste.js';
import { bildirimCiz, onayCiz } from './onay.js';
import { takvimCiz } from './takvim.js';
import { matrisCiz } from './matris.js';
import { panelCiz } from './panel.js';
import { davetCiz, etkinlikAc } from './etkinlik.js';
import { ekipCiz } from './ekip.js';
import { hedefCiz } from './hedef.js';
import { odakCiz } from './odak.js';
import { raporCiz } from './rapor.js';
import { tanimCiz } from './tanim.js';
import { kilavuzAc, kilavuzCiz, kilavuzDugme } from './kilavuz.js';
import { altCiz } from './altcubuk.js';
import { detayAc, detayCiz, detayKapat } from './detay.js';
import { formAc } from './form.js';
import { hatirlat, tazele } from './islem.js';

const { S } = V, $ = id => document.getElementById(id), ana = $('ana'), menu = $('menu-ic'), alt = $('alt-cubuk');
let hazir = false;

function ciz(zorla = false) {
  if (!hazir) return;
  menuCiz(menu);
  koru(ana, () => { ({ panel: panelCiz, onay: onayCiz, bildirim: bildirimCiz, takvim: takvimCiz, matris: matrisCiz, ekip: ekipCiz, hedef: hedefCiz, davet: davetCiz, odak: odakCiz, rapor: raporCiz, tanim: tanimCiz, kilavuz: kilavuzCiz }[S.ekran] || listeCiz)(ana); kilavuzDugme(ana); }); altCiz(alt);
  detayCiz(zorla);
  document.title = `${ana.querySelector('h1')?.firstChild?.textContent.trim() || 'Görevler'} | Görevler | AIDEXA CORE`;
}
const durum = (...ic) => { ana.replaceChildren(h('div', { class: 'kart bos', role: 'status' }, ic)); };
const yukleniyor = () => durum(h('span', { class: 'doner', 'aria-hidden': 'true' }), h('h3', {}, 'Görevler yükleniyor…'));
const hataEkran = (e, tekrar) => e.ad === 'hazir_degil' ? durum(simge('saat', 'buyuk'), h('h3', {}, 'Görevler henüz hazır değil'), h('p', {}, 'Bu bölümün sunucu kurulumu tamamlanmadı. Görevleriniz duruyor; kurulum bitince burada görünecek. Sürerse sistem yöneticinize haber verin.'),
  h('div', { class: 'dugmeler orta' }, dsDugme('ana', 'Tekrar dene', 'yenile', tekrar), h('a', { class: 'ui-btn btn-secondary dg', href: '/benim-sayfam' }, 'Benim Sayfam'))) : durum(simge(e.kod === 403 ? 'kilit' : 'uyari', 'buyuk'), h('h3', {}, e.kod === 403 ? 'Görevler açılamadı' : 'Görevler yüklenemedi'), h('p', {}, e.kod === 403 ? `${e.message}. Gerekliyse sistem yöneticinize başvurun.`.replace('..', '.') : e.message),
  e.kod === 401 ? h('a', { class: 'ui-btn btn-primary dg', href: '/giris' }, 'Giriş yap') : e.kod === 403 ? h('a', { class: 'ui-btn btn-secondary dg', href: '/benim-sayfam' }, 'Benim Sayfam') : dsDugme('ana', 'Tekrar dene', 'yenile', tekrar));

async function git(hedef) {
  Object.assign(S, { ekran: 'gorev', fil: 'hepsi', tur: '', birim: '', modul: '', lsek: '', donem: '', takGun: '', takSec: '' }, hedef); S.toplu.clear(); menuKapat(false); kutuKapat();
  const ek = S.ekran === 'gorev' && ['arsiv', 'cop'].includes(S.fil) ? S.fil : '';
  if ((ek && !S.yuklu[ek]) || V.ekranVerisi()) { yukleniyor(); try { if (ek) await V.yukle(ek); else await V.ekranYukle(); } catch (e) { return hataEkran(e, () => git(hedef)); } }
  ciz(); scrollTo(0, 0); ana.focus({ preventScroll: true });
}
Object.assign(ekran, { ciz, git, detayAc, detayKapat, formAc, etkinlikAc });

/* Dar ekranda menü soldan açılır */
const perde = h('div', { class: 'perde', hidden: true, onclick: () => menuKapat() }), acar = simgeDugme('Menüyü aç', 'menu', () => { document.body.classList.add('menu-acik'); perde.hidden = false; acar.setAttribute('aria-expanded', 'true'); menu.querySelector('button')?.focus(); }, 'menu-ac', { 'aria-controls': 'menu-ic', 'aria-expanded': 'false' });
function menuKapat(odak = true) { if (!document.body.classList.contains('menu-acik')) return; document.body.classList.remove('menu-acik'); perde.hidden = true; acar.setAttribute('aria-expanded', 'false'); if (odak) acar.focus(); }
document.body.append(perde); $('ust').prepend(acar);
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !document.querySelector('dialog:modal')) menuKapat(); });

// Üst şeritteki ortak "Görev ekle" (ust.js) bu ekranda sayfayı yenilemeden pencereyi açar; ortak "Kullanım kılavuzu" açık ekranın bölümüne gider.
$('ust').addEventListener('click', e => { if (hazir && e.target.closest('[data-us=gorev]')) { e.preventDefault(); formAc(); } else if (hazir && e.target.closest('[data-us=kilavuz]')) { e.preventDefault(); e.stopPropagation(); kilavuzAc(); } });

// GRV-K29: ana menüdeki bölüm bağlantıları (#bolum-…); bölüm açılınca adresten silinir ki sayfa yenilenince geri dönülmesin.
const BOLUM = { bugun: { fil: 'bugun' }, hepsi: { fil: 'hepsi' }, gelen: { fil: 'gelen' }, takvim: { ekran: 'takvim' }, ekip: { ekran: 'ekip' }, onay: { ekran: 'onay' }, rapor: { ekran: 'rapor' } };
async function bolumAc() {
  const b = /^#bolum-([a-z]+)$/.exec(location.hash); if (!b) return;
  history.replaceState(null, '', location.pathname + location.search); if (Object.hasOwn(BOLUM, b[1])) await git(BOLUM[b[1]]);
}

async function basla() {
  yukleniyor();
  try { await V.baslat(); } catch (e) { return hataEkran(e, basla); }
  hazir = true; ciz(); await bolumAc();
  const g = /^#gorev-([0-9a-f-]{36})$/.exec(location.hash); if (g) await detayAc(g[1]);
  const q = new URLSearchParams(location.search); if (q.get('yeni') === '1') { q.delete('yeni'); history.replaceState(null, '', location.pathname + '?' + q + location.hash); formAc(); }
}
// Kurulan hatırlatıcının zamanı gelince ekran açıkken de haber verilir; pencere açıkken ve sürüklerken beklenir.
setInterval(() => { if (hazir && !document.hidden && !document.querySelector('dialog:modal,.acilir,.golge')) hatirlat(); }, 15000);
addEventListener('hashchange', () => { if (hazir) bolumAc(); const g = /^#gorev-([0-9a-f-]{36})$/.exec(location.hash); if (hazir && g && g[1] !== S.detay) detayAc(g[1]); });
// Ortak zilde okunan ya da yeni gelen görev bildirimi bu ekrandaki sayıya da yansır.
let zilSayi = null;
addEventListener('aidexa:bildirim', e => { const n = e.detail.gruplar.find(g => g.id === 'gorevler')?.okunmamis, once = zilSayi; zilSayi = n; if (hazir && once !== null && n !== once) V.bildirimYukle().then(() => ciz(), () => {}); });
// Sekmeye dönünce liste tazelenir; açık pencere varken yazılan bozulmasın diye beklenir.
let en = Date.now();
document.addEventListener('visibilitychange', () => { if (!document.hidden && hazir && Date.now() - en > 60000 && !document.querySelector('dialog[open],.acilir')) { en = Date.now(); tazele(false); } });
basla();
