// Odak ve alışkanlık: Pomodoro, alışkanlıklar ve geri sayımlar. Kayıtlar yalnız kişinin kendisine açıktır.
import * as V from './veri.js';
import { bildir, dsDugme, h, sekmeler, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import { svg, tarihAlan } from './liste.js';
import { ekran } from './kopru.js';

const { S } = V, R = 90, CEVRE = 2 * Math.PI * R, MOLA = 5;
// Sayaç bitiş anına göre ilerler: başka bir Görevler ekranına geçilince ya da sekme arkada kalınca şaşmaz, sayfa yenilenince sıfırlanır.
const P = { mod: 'odak', sure: 25, gorev: '', bitis: 0, kalan: 25 * 60 };
let sekme = 'pomo', bekleyen = [], yeniAl = '', geri = { ad: '', tarih: null };
const toplam = () => (P.mod === 'odak' ? P.sure : MOLA) * 60, kalan = () => (P.bitis ? Math.max(0, Math.ceil((P.bitis - Date.now()) / 1000)) : P.kalan), bicim = s => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
const ciz = () => { if (S.ekran === 'odak') ekran.ciz(); };
async function tazele() { if (S.ekran === 'odak') { await V.ekranYukle(); ciz(); } }
/** Yazma işlemi: başarılıysa ekran sunucudaki hâliyle yenilenir. */
async function gonder(yontem, yol, d, haber) { try { await V.api(yontem, '/gorevler/' + yol, d); await tazele(); if (haber) bildir(haber); return true; } catch (e) { bildir(e.message, true); await tazele().catch(() => {}); return false; } }

/* Pomodoro */
async function kaydet() {
  while (bekleyen.length) {
    const x = bekleyen[0];
    try { await V.api('PUT', '/gorevler/odak/' + x.id, { dk: x.dk, gorev: x.gorev || null }); }
    catch (e) { if (e.kod === 400 && x.gorev) { x.gorev = ''; continue; } if (e.kod === 409) { bekleyen.shift(); continue; } bildir('Odak kaydı yazılamadı. ' + e.message, true); return ciz(); } // görev artık görünmüyorsa süre görevsiz kaydedilir
    bekleyen.shift();
  }
  await tazele().catch(() => {});
}
setInterval(() => {
  if (!P.bitis) return; const k = kalan();
  if (k) { const s = document.getElementById('od-sure'); if (s) { s.textContent = bicim(k); document.getElementById('od-halka').setAttribute('stroke-dashoffset', (CEVRE * (1 - k / toplam())).toFixed(1)); } return; }
  if (P.mod === 'odak') { bekleyen.push({ id: crypto.randomUUID(), dk: P.sure, gorev: P.gorev }); P.mod = 'mola'; P.bitis = Date.now() + MOLA * 6e4; ciz(); bildir(`Odak süresi tamamlandı. ${MOLA} dakika mola.`); kaydet(); }
  else { sifirla(); bildir('Mola bitti'); }
}, 500);
function sifirla() { P.mod = 'odak'; P.bitis = 0; P.kalan = P.sure * 60; ciz(); }
function baslat() { if (P.bitis) { P.kalan = kalan(); P.bitis = 0; } else P.bitis = Date.now() + P.kalan * 1000; ciz(); }
function pomodoro(d) {
  const k = kalan(), calisiyor = !!P.bitis, cember = { cx: 100, cy: 100, r: R, fill: 'none', 'stroke-width': 10 }, gorevler = V.liste(V.acikMi).sort((a, b) => a.baslik.localeCompare(b.baslik, 'tr')); if (P.gorev && !gorevler.some(g => g.id === P.gorev)) P.gorev = '';
  return h('div', { class: 'od-iki' }, h('section', { class: 'kart od-pomo', 'aria-label': 'Pomodoro' }, h('h2', {}, P.mod === 'odak' ? 'Odaklanma' : 'Mola'),
    h('div', { class: 'od-saat' }, svg('svg', { viewBox: '0 0 200 200', 'aria-hidden': 'true' }, svg('circle', { ...cember, stroke: '#e9eef5' }), svg('circle', { ...cember, id: 'od-halka', stroke: P.mod === 'odak' ? '#315f97' : '#2e9e5b', 'stroke-linecap': 'round', 'stroke-dasharray': CEVRE.toFixed(1), 'stroke-dashoffset': (CEVRE * (1 - k / toplam())).toFixed(1), transform: 'rotate(-90 100 100)' })), h('div', { id: 'od-sure', role: 'timer', 'aria-label': 'Kalan süre' }, bicim(k))),
    h('div', { class: 'dugmeler orta' }, dsDugme('ana', calisiyor ? 'Duraklat' : 'Başlat', calisiyor ? 'duraklat' : 'oynat', baslat, { 'data-odak': 'od-bas' }), dsDugme('ikinci', 'Sıfırla', 'yenile', sifirla, { 'data-odak': 'od-sif' })),
    h('div', { class: 'fg' }, h('label', { class: 'alan' }, h('span', {}, 'Odak süresi'), h('select', { 'data-odak': 'od-dk', value: String(P.sure), disabled: calisiyor || P.mod === 'mola', onchange: e => { P.sure = +e.target.value; sifirla(); } }, [15, 25, 45, 50].map(n => h('option', { value: String(n) }, n + ' dakika')))),
      h('label', { class: 'alan' }, h('span', {}, 'Odaklanılan görev'), h('select', { 'data-odak': 'od-gorev', value: P.gorev, onchange: e => { P.gorev = e.target.value; } }, h('option', { value: '' }, 'Görev seçilmedi'), gorevler.map(g => h('option', { value: g.id }, g.baslik))))),
    h('p', { class: 'soluk' }, 'Sayaç Görevler’in öteki ekranlarında da sürer; sayfa kapanır ya da yenilenirse süren sayaç sıfırlanır.')),
  h('section', { class: 'kart', 'aria-label': 'Genel bakış' }, h('h2', {}, 'Genel bakış'), h('div', { class: 'od-ozet' }, [['Bugünkü odak', String(d.bugun)], ['Toplam süre', d.toplam + ' dk']].map(([ad, v]) => h('div', { class: 'od-stat' }, h('span', { class: 'soluk' }, ad), h('b', {}, v)))),
    bekleyen.length ? h('p', { class: 'not-serit' }, simge('uyari'), h('span', { class: 'esne' }, `${bekleyen.length} odak kaydı henüz yazılamadı.`), dsDugme('ikinci', 'Tekrar dene', 'yenile', kaydet, { class: 'kucuk', 'data-odak': 'od-tekrar' })) : '',
    h('h3', { class: 'pn-ara' }, 'Odak kaydı'), d.kayit.length ? d.kayit.map(x => h('div', { class: 'onay-satir' }, h('span', { class: 'esne' }, x.gorev ? h('button', { type: 'button', class: 'gorev-ad', 'data-odak': 'ok-' + x.id, onclick: () => ekran.detayAc(x.gorev) }, x.baslik) : h('b', {}, 'Görev seçilmedi'), h('div', { class: 'soluk' }, V.zaman(x.at))), h('b', {}, x.dk + ' dk'))) : h('p', { class: 'soluk' }, 'Henüz odak kaydınız yok. Süre tamamlanınca burada görünür; yalnız siz görürsünüz.')));
}

/* Alışkanlık */
async function sil(baslik, ad, yol) { if (await window.AidexaUI.confirm({ title: baslik, message: `“${ad}” ve kayıtları kalıcı olarak kalkar.`, confirmText: 'Sil', danger: true })) await gonder('DELETE', yol, {}, 'Silindi'); }
function aliskanlik(d) {
  const gunler = [6, 5, 4, 3, 2, 1, 0].map(i => V.gunEkle(V.bugun(), -i)), ekle = async () => { if (!yeniAl.trim()) { bildir('Alışkanlık adı girin', true); return document.getElementById('al-ad')?.focus(); } const ad = yeniAl; yeniAl = ''; if (!await gonder('PUT', 'aliskanlik/' + crypto.randomUUID(), { ad }, 'Alışkanlık eklendi')) { yeniAl = ad; ciz(); } document.getElementById('al-ad')?.focus(); };
  return h('section', { class: 'kart', 'aria-label': 'Alışkanlıklar' }, h('h2', {}, 'Alışkanlıklar'), h('div', { class: 'od-kay', 'data-kay': 'al', tabindex: '0', role: 'region', 'aria-label': 'Son yedi gün' }, h('table', { class: 'od-al' }, h('thead', {}, h('tr', {}, h('th', { scope: 'col' }, 'Alışkanlık'), gunler.map(t => h('th', { scope: 'col' }, V.gunKisa(t), h('br'), t.slice(8))), h('th', { scope: 'col' }, 'Seri'), h('td', {}))),
    h('tbody', {}, d.aliskanlik.map(a => h('tr', {}, h('th', { scope: 'row' }, a.ad), gunler.map(t => { const on = a.gunler.includes(t); return h('td', {}, h('button', { type: 'button', class: 'od-k' + (on ? ' on' : ''), role: 'checkbox', 'aria-checked': String(on), 'aria-label': `${a.ad}, ${V.tr(t)}`, 'data-odak': `al-${a.id}-${t}`, onclick: () => gonder('PATCH', 'aliskanlik/' + a.id, { gun: t, yapildi: !on }) }, on && simge('tik'))); }), h('td', { class: 'od-seri' }, a.seri + ' gün'), h('td', {}, simgeDugme(a.ad + ' alışkanlığını sil', 'cop', () => sil('Alışkanlık silinsin mi?', a.ad, 'aliskanlik/' + a.id)))))))),
    d.aliskanlik.length ? '' : h('p', { class: 'soluk' }, 'Alışkanlık yok.'),
    h('div', { class: 'satir-ekle' }, h('input', { type: 'text', id: 'al-ad', maxlength: '100', placeholder: 'Yeni alışkanlık', 'aria-label': 'Yeni alışkanlık adı', value: yeniAl, oninput: e => { yeniAl = e.target.value; }, onkeydown: e => { if (e.key === 'Enter') ekle(); } }), dsDugme('ana', 'Ekle', 'arti', ekle, { 'data-odak': 'al-ekle' })));
}

/* Geri sayım */
function geriSayim(d) {
  const ekle = async () => { if (!geri.ad.trim()) { bildir('Etkinlik adı girin', true); return document.getElementById('gs-ad')?.focus(); } if (!geri.tarih) { bildir('Tarih seçin', true); return document.getElementById('gs-tarih-0')?.focus(); } const x = geri; geri = { ad: '', tarih: null }; if (!await gonder('PUT', 'geri-sayim/' + crypto.randomUUID(), x, 'Geri sayım eklendi')) { geri = x; ciz(); } };
  return [d.geri.length ? h('ul', { class: 'od-gs' }, d.geri.map(x => { const n = Math.round((Date.parse(x.tarih) - Date.parse(V.bugun())) / 864e5); return h('li', { class: 'kart' }, h('div', { class: 'hd-b' }, h('b', { class: 'esne' }, x.ad), simgeDugme(x.ad + ' geri sayımını sil', 'cop', () => sil('Geri sayım silinsin mi?', x.ad, 'geri-sayim/' + x.id))), h('b', { class: 'od-gun' + (n < 0 ? ' kirmizi' : '') }, n ? Math.abs(n) + ' gün' : 'Bugün'), h('span', { class: 'soluk' }, `${n > 0 ? 'kaldı · ' : n < 0 ? 'geçti · ' : ''}${V.tr(x.tarih)}`)); })) : h('p', { class: 'kart soluk' }, 'Geri sayım yok.'),
    h('section', { class: 'kart', 'aria-label': 'Yeni geri sayım' }, h('h2', {}, 'Yeni geri sayım'), h('div', { class: 'fg' }, h('label', { class: 'alan' }, h('span', {}, 'Etkinlik adı'), h('input', { type: 'text', id: 'gs-ad', maxlength: '100', value: geri.ad, oninput: e => { geri.ad = e.target.value; } })), tarihAlan('Tarih', geri.tarih, v => { geri.tarih = v; }, { id: 'gs-tarih' })), h('div', { class: 'dugmeler hd-e' }, dsDugme('ana', 'Ekle', 'arti', ekle, { 'data-odak': 'gs-ekle' })))];
}
export function odakCiz(kok) {
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Odak ve alışkanlık'), h('p', { class: 'alt-yazi' }, 'Pomodoro ile odaklanın, alışkanlıklarınızı izleyin ve önemli tarihlere kalan süreyi görün.'))),
    h('p', { class: 'not-serit' }, simge('kilit'), h('span', {}, h('b', {}, 'Yalnız size özel.'), ' Odak kayıtlarınız, alışkanlıklarınız ve geri sayımlarınızı yöneticiniz ve ekip arkadaşlarınız göremez; raporlara ve görev geçmişine yazılmaz (KVKK).')),
    sekmeler('Odak araçları', [['pomo', 'Pomodoro', { simge: 'odak' }], ['alis', 'Alışkanlık', { simge: 'tik' }], ['geri', 'Geri sayım', { simge: 'takvim' }]], sekme, v => { sekme = v; ekran.ciz(); }, 'odsek'),
    ...[{ pomo: pomodoro, alis: aliskanlik, geri: geriSayim }[sekme](S.odak)].flat());
}
