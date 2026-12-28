// Görev takvimi: Yıl, Ay, Hafta, Gün, Gündem, Çok günlü, Çok haftalık. Görev, son tarihinin gününde durur; başlangıcı da varsa günlere yayılır.
import * as V from './veri.js';
import { bildir, bosDurum, dsDugme, dugme, h, kutuAc, kutuKapat, menuAc, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import * as I from './islem.js';
import { rozet } from './onay.js';
import { aramaKutu, durumSec, gorevAd, halka, kisiRozet, oncelikEt, suzgecDugme, suzgecSerit, svg, tamKutu, ucNokta, yildiz } from './liste.js';
import { secimKutu, topluSerit } from './toplu.js';
import { tutamak } from './surukle.js';
import { olusturDugme } from './etkinlik.js';
import { ekran } from './kopru.js';

const { S, T } = V;
const GUNLER = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'], SAAT = 44, BAS = 7, SON = 21; // saat çizelgesi 07:00–21:00, bir saat 44 piksel
const DURUM_RENK = { new: '#e4d9ff', doing: '#cde3fb', blocked: '#fbd3d3', review: '#fdebc0', done: '#c3ecd8' }, ONCELIK_RENK = { critical: '#fde3e0', urgent: '#fff1d6', normal: '#e6f0ff', low: '#eef1f5' }, HALKA = { new: '#a78bfa', doing: '#3c6da8', blocked: '#e8302b', review: '#e0a100', done: '#0cb387' };
const RENK = [['gorev', 'Göreve göre'], ['birim', 'Birime göre'], ['durum', 'Duruma göre'], ['oncelik', 'Önceliğe göre']];
const ddaa = t => V.tr(t).slice(0, 5), haftaBas = t => V.gunEkle(t, -((new Date(Date.parse(t)).getUTCDay() + 6) % 7)), dizi = (t, n) => Array.from({ length: n }, (_, i) => V.gunEkle(t, i));
const ayKaydir = (t, n) => { const [y, m] = t.split('-').map(Number); return new Date(Date.UTC(y, m - 1 + n, 1)).toISOString().slice(0, 10); };
const dk = s => +s.slice(0, 2) * 60 + +s.slice(3, 5), sure = g => (g.bitis ? dk(g.bitis) - dk(g.saat) : 60), yayilan = g => !!g.baslangic && !!g.son && g.baslangic < g.son;
const saatli = g => !!g.saat && dk(g.saat) >= BAS * 60 && dk(g.saat) < SON * 60, aralik = g => g.saat + '–' + (g.bitis || I.saatEkle(g.saat, 60));
const ONCE = V.ONCELIK.map(x => x[0]), SIRALA = { son: (a, b) => (a.saat || '').localeCompare(b.saat || ''), oncelik: (a, b) => ONCE.indexOf(V.oncelik(a)) - ONCE.indexOf(V.oncelik(b)), baslik: (a, b) => a.baslik.localeCompare(b.baslik, 'tr'), ekleme: () => 0 };
const sirala = (a, b) => SIRALA[T.sort](a, b) || a.olusturma.localeCompare(b.olusturma);
const gun = () => S.takGun || V.bugun(), mod = () => T.takvim;
/** Görünümün ilk günü ve gün sayısı. */
function pencere() {
  const g = gun(), ay = g.slice(0, 7);
  return { yil: [g.slice(0, 4) + '-01-01', 366], ay: [ay + '-01', +V.aySonu(g).slice(8)], gundem: [ay + '-01', +V.aySonu(g).slice(8)], hafta: [haftaBas(g), 7], gun: [g, 1], cokgun: [g, 4], cokhafta: [haftaBas(g), 14] }[mod()];
}
function etiket() {
  const g = gun(), [b, n] = pencere(), ay = `${V.ayAd(g)} ${g.slice(0, 4)}`;
  return { yil: g.slice(0, 4), ay, gundem: 'Gündem · ' + ay, gun: V.tr(g) }[mod()] || `${ddaa(b)} – ${V.tr(V.gunEkle(b, n - 1))}`;
}
const ADIM = { gun: 1, cokgun: 4, hafta: 7, cokhafta: 14 };
const git = n => { S.takGun = ADIM[mod()] ? V.gunEkle(gun(), n * ADIM[mod()]) : ayKaydir(gun(), n * (mod() === 'yil' ? 12 : 1)); S.takSec = ''; ekran.ciz(); };
const gunAc = t => { S.takGun = t; S.takSec = t; V.tercih({ takvim: mod() === 'hafta' ? 'ay' : 'hafta' }); ekran.ciz(); };

const renk = g => (T.takvimRenk === 'durum' ? DURUM_RENK[g.durum] : T.takvimRenk === 'oncelik' ? ONCELIK_RENK[V.oncelik(g)] : T.takvimRenk === 'birim' ? V.birimRenk(g.birim) : V.gorevRenk(g));

/* Seçme ve taşıma. Seçili görevlerden biri taşınınca hepsi birlikte taşınır. */
let liste = [], sonSec = null;
function tikla(e, g) {
  if (e.ctrlKey || e.metaKey) { if (!S.toplu.delete(g.id)) S.toplu.add(g.id); sonSec = g.id; return ekran.ciz(); }
  if (e.shiftKey && sonSec) { const s = liste.map(x => x.id), a = s.indexOf(sonSec), b = s.indexOf(g.id); if (a >= 0 && b >= 0) { S.toplu.clear(); s.slice(Math.min(a, b), Math.max(a, b) + 1).forEach(x => S.toplu.add(x)); return ekran.ciz(); } }
  sonSec = g.id; ekran.detayAc(g.id);
}
const idler = g => (S.toplu.has(g.id) ? [...S.toplu] : [g.id]);
/** hedef: 'yok' ya da 'YYYY-AA-GG' ya da 'YYYY-AA-GGTSS:00'. */
async function tasi(l, hedef) {
  kutuKapat();
  const [t, saat] = hedef === 'yok' ? [null] : hedef.split('T'), is = l.map(id => S.gorevler.get(id)).filter(Boolean).map(g => [g, t ? I.gunAlan(g, t, saat) : g.son ? { son: null } : {}]).filter(x => Object.keys(x[1]).length); if (!is.length) return;
  const [n, neden] = await I.ayriDuzenle(is); S.toplu.clear(); ekran.ciz(); if (!n) return bildir(neden, true);
  const kalan = is.length - n; bildir((l.length > 1 ? `${n} görev ${t ? V.tr(t) + ' olarak değişti' : 'tarihi kaldırıldı'}` : t ? `Son tarih ${V.tr(t)} olarak değişti` : 'Tarih kaldırıldı') + (kalan ? ` · ${kalan} görev değişmedi (${neden})` : ''), !!kalan);
}
function tut(g, odak) {
  if (!V.yapar(g, 'duzenle')) return null; const b = V.bugun(), bas = g.son && g.son > b ? g.son : b;
  return tutamak(g.baslik, odak + g.id, { sinif: 'tv-tut', ad: () => (idler(g).length > 1 ? idler(g).length + ' görev' : g.baslik), birak: y => tasi(idler(g), y.dataset.birak),
    menu: d => menuAc(d, () => [{ baslik: 'Son tarihi değiştir' }, ...[['Bugüne al', b], ['1 gün geri al', V.gunEkle(bas, -1)], ['1 gün ileri al', V.gunEkle(bas, 1)], ['1 hafta ileri al', V.gunEkle(bas, 7)]].map(([ad, t]) => ({ ad, not: V.tr(t), kapali: t < b || t === g.son, islem: () => tasi(idler(g), t) })), '-', { ad: 'Tarihi kaldır', kapali: !g.son, islem: () => tasi(idler(g), 'yok') }], 'Taşı') });
}
const ozellik = (g, ek = '') => ({ class: `tv-t ${ek}${T.takvimRenk === 'birim' ? ' kar' : ''}${V.bitti(g) ? ' bitti' : ''}${g.son && g.son < V.bugun() ? ' gecti' : ''}${S.toplu.has(g.id) ? ' secili' : ''}`, '--c': renk(g), onclick: e => { if (!e.target.closest('.tk,.tv-tut')) tikla(e, g); } });
const adDugme = (g, metin = g.baslik, oz = {}) => h('button', { type: 'button', class: 'tv-ad', 'data-odak': 'tv-' + g.id, ...oz }, metin);
const cip = g => h('div', { ...ozellik(g), title: `${g.baslik} · ${V.birimAd(g.birim)}` }, tut(g, 'tt-'), tamKutu(g), adDugme(g), halka(g, true), g.saat && h('span', { class: 'tv-saat' }, g.saat));
function serit(g, t) {
  const bas = t === g.baslangic, son = t === g.son, yaz = bas || t.endsWith('-01') || haftaBas(t) === t || t === pencere()[0], ad = `${g.baslik}, ${V.tr(g.baslangic)} – ${V.tr(g.son)}`;
  return h('div', { ...ozellik(g, `tv-s${bas ? ' bas' : ''}${son ? ' son' : ''}`), title: ad }, yaz ? [tut(g, 'tt-'), adDugme(g, g.baslik, { 'aria-label': ad })] : '\u00a0');
}

/* Etkinlikler görevlerle birlikte görünür; sürüklenmez, basınca ayrıntısı açılır. */
let olaylar = [];
const gunOlay = t => olaylar.filter(o => o.gun === t), olaySaat = o => (o.saat ? aralik(o) : 'Tüm gün');
const olayOz = (o, ek = '') => ({ class: `tv-t tv-e ${ek}${o.gun < V.bugun() ? ' gecti' : ''}`, title: `Etkinlik: ${o.baslik} · ${olaySaat(o)}${o.yer ? ' · ' + o.yer : ''}`, onclick: () => ekran.etkinlikAc(o.id) });
const olayAd = o => h('button', { type: 'button', class: 'tv-ad', 'data-odak': 'te-' + o.id, 'aria-label': `Etkinlik: ${o.baslik}` }, o.baslik);
const olayCip = o => h('div', olayOz(o), olayAd(o), o.saat && h('span', { class: 'tv-saat' }, o.saat), o.yanitim === 'bekliyor' && h('span', { class: 'rozet bekler' }, 'Yanıt bekleniyor'));

/* Ay ve çok haftalık */
function hucre(t, ad) {
  const b = V.bugun(), sp = liste.filter(g => yayilan(g) && t >= g.baslangic && t <= g.son).sort((x, y) => x.baslangic.localeCompare(y.baslangic) || y.son.localeCompare(x.son) || x.id.localeCompare(y.id)), l = liste.filter(g => g.son === t && !yayilan(g)).sort(sirala);
  return h('div', { class: `tv-c${t === b ? ' bu-gun' : ''}${S.takSec === t ? ' secili' : ''}${t < b && b <= V.gunEkle(pencere()[0], pencere()[1] - 1) && !sp.length && !l.length && !gunOlay(t).length ? ' bos-gecen' : ''}`, 'data-birak': t }, h('div', { class: 'tv-g' }, h('button', { type: 'button', class: 'tv-no', 'aria-label': V.tr(t) + ' gününe git', 'aria-current': t === b ? 'date' : null, 'data-odak': 'gn-' + t, onclick: () => gunAc(t) }, h('span', { class: 'tv-ga' }, V.gunKisa(t)), ad), t >= b && simgeDugme('Görev ekle', 'arti', () => ekran.formAc({ son: t }), 'mini', { 'aria-label': V.tr(t) + ' için görev ekle', 'data-odak': 'ge-' + t })), sp.map(g => serit(g, t)), gunOlay(t).map(olayCip), l.map(cip));
}
const ay = () => { const [b, n] = pencere(), on = mod() === 'ay' ? (new Date(Date.parse(b)).getUTCDay() + 6) % 7 : 0; return h('div', { class: 'tv-ay' }, GUNLER.map(x => h('div', { class: 'tv-h' }, x)), Array.from({ length: on }, () => h('div', { class: 'tv-c tv-on' })), dizi(b, n).map(t => hucre(t, mod() === 'ay' ? String(+t.slice(8)) : ddaa(t)))); };

/* Saat çizelgesi: Hafta, Gün, Çok günlü. Yayılan görev son gününde görünür. */
function saatlik() {
  const [b, n] = pencere(), gunler = dizi(b, n), bg = V.bugun(), iki = s => String(s).padStart(2, '0') + ':00', saatler = Array.from({ length: SON - BAS }, (_, i) => BAS + i), px = m => (m - BAS * 60) / 60 * SAAT + 'px';
  const simdi = dk(new Date().toLocaleTimeString('tr-TR', { timeZone: 'Europe/Istanbul', hour: '2-digit', minute: '2-digit' })), gunun = t => liste.filter(g => g.son === t).sort(sirala);
  const blok = t => {
    const l = [...gunOlay(t), ...gunun(t)].filter(saatli).map(g => ({ g, a: dk(g.saat), b: dk(g.saat) + sure(g) })).sort((x, y) => x.a - y.a || y.b - x.b), kol = [];
    l.forEach(x => { let i = kol.findIndex(e => e <= x.a); if (i < 0) i = kol.push(0) - 1; kol[i] = x.b; x.s = i; });
    return l.map(x => h('div', { ...(x.g.gun ? olayOz(x.g, 'tv-b') : { ...ozellik(x.g, 'tv-b'), title: `${x.g.baslik} · ${aralik(x.g)}` }), '--ust': px(x.a), '--boy': Math.max(24, (Math.min(x.b, SON * 60) - x.a) / 60 * SAAT) + 'px', '--sol': x.s * 100 / kol.length + '%', '--en': 100 / kol.length + '%' }, h('div', { class: 'tv-bs' }, x.g.gun ? olayAd(x.g) : [tut(x.g, 'tt-'), tamKutu(x.g), adDugme(x.g)]), h('span', { class: 'tv-saat' }, aralik(x.g))));
  };
  return [h('div', { class: 'tv-kay', 'data-kay': 'saat', tabindex: '0', role: 'region', 'aria-label': 'Saat çizelgesi' }, h('div', { class: 'tv-saatlik', '--n': n },
    h('div', { class: 'tv-sh' }), gunler.map(t => h('div', { class: 'tv-sh' + (t === bg ? ' bu-gun' : '') }, h('button', { type: 'button', class: 'tv-no', 'aria-label': V.tr(t) + ' gününe git', 'aria-current': t === bg ? 'date' : null, 'data-odak': 'gn-' + t, onclick: () => gunAc(t) }, `${V.gunKisa(t)} ${n === 1 ? V.tr(t) : ddaa(t)}`))),
    h('div', { class: 'tv-sl' }, 'Tüm gün'), gunler.map(t => h('div', { class: 'tv-tum', 'data-birak': t }, gunOlay(t).filter(o => !saatli(o)).map(olayCip), gunun(t).filter(g => !saatli(g)).map(cip))),
    h('div', {}, saatler.map(s => h('div', { class: 'tv-sl' }, iki(s)))), gunler.map(t => h('div', { class: 'tv-gun' }, saatler.map(s => h('div', { class: 'tv-dilim', 'data-birak': `${t}T${iki(s)}` })), blok(t), t === bg && simdi >= BAS * 60 && simdi < SON * 60 && h('i', { class: 'tv-simdi', '--ust': px(simdi) }))))),
  h('p', { class: 'soluk tv-not' }, 'Bloğun boyu görevin süresini gösterir. Bir görevi başka bir saate sürükleyince tarihi ve saati değişir, süresi korunur.')];
}

/* Yıl ve Gündem */
const yil = () => h('div', { class: 'tv-yil' }, Array.from({ length: 12 }, (_, i) => {
  const t = `${gun().slice(0, 4)}-${String(i + 1).padStart(2, '0')}-01`, l = liste.filter(g => g.son.startsWith(t.slice(0, 7))), ol = olaylar.filter(o => o.gun.startsWith(t.slice(0, 7)));
  return h('button', { type: 'button', class: 'kart', 'data-odak': 'yl-' + i, onclick: () => { S.takGun = t; V.tercih({ takvim: 'ay' }); ekran.ciz(); } }, h('b', {}, `${V.ayAd(t)} ${t.slice(0, 4)}`), h('span', { class: 'soluk' }, `${l.length} görev${ol.length ? ` · ${ol.length} etkinlik` : ''}`), ol.slice(0, 2).map(o => h('span', { class: 'tv-t tv-e' }, h('span', { class: 'tv-ad' }, o.baslik))), l.slice(0, 4).map(g => { const { onclick: _, ...o } = ozellik(g); return h('span', o, h('span', { class: 'tv-ad' }, g.baslik)); }), l.length > 4 && h('span', { class: 'soluk' }, `+${l.length - 4} görev daha`));
}));
const gundem = () => {
  const b = V.bugun(), gunler = [...new Set([...liste.map(g => g.son), ...olaylar.map(o => o.gun)])].sort();
  return gunler.length ? gunler.map(t => h('section', { class: 'kart tv-gundem', 'aria-label': V.tr(t) }, h('h2', {}, V.tr(t) + (t === b ? ' · Bugün' : '')), gunOlay(t).map(o => h('div', { class: 'onay-satir tv-ge' }, h('span', { class: 'esne' }, h('button', { type: 'button', class: 'gorev-ad', 'data-odak': 'te-' + o.id, onclick: () => ekran.etkinlikAc(o.id) }, o.baslik), h('span', { class: 'soluk tv-alt' }, `${olaySaat(o)} · ${o.yer || 'Konum yok'}`)), h('span', { class: 'rozet mor' }, 'Etkinlik'))), liste.filter(g => g.son === t).map(g => h('div', { class: 'onay-satir' + (V.bitti(g) ? ' bitti' : '') }, tamKutu(g), secimKutu(g), h('span', { class: 'esne' }, gorevAd(g), ' ', rozet(g), halka(g), h('span', { class: 'soluk tv-alt' }, (g.saat ? (g.bitis ? aralik(g) : g.saat) + ' · ' : '') + V.kutuAd(g))), oncelikEt(g), kisiRozet(g.sorumlu), durumSec(g), yildiz(g), ucNokta(g))))) : bosDurum('Gösterilecek görev yok.', 'Bu ayda son tarihi olan görev yok. Oklarla başka bir aya geçebilirsiniz.');
};

/* Birim ve kategori doluluğu */
function doluluk(l) {
  const C = 2 * Math.PI * 40, tablo = V.modulGrup(l).map(x => {
    let ofs = 0; const n = x.gs.length, o = { cx: 50, cy: 50, r: 40, fill: 'none', 'stroke-width': 12 }, dag = V.DURUM.map(([k, ad]) => [k, ad, x.gs.filter(g => g.durum === k).length]).filter(y => y[2]);
    const s = svg('svg', { viewBox: '0 0 100 100', width: 96, height: 96, role: 'img', 'aria-label': dag.map(y => `${y[1]}: ${y[2]}`).join(', ') }, svg('circle', { ...o, stroke: '#e9eef5' }), ...dag.map(([k, , a]) => { const u = a / n * C, e = svg('circle', { ...o, stroke: HALKA[k], 'stroke-dasharray': `${u.toFixed(2)} ${C.toFixed(2)}`, 'stroke-dashoffset': (-ofs).toFixed(2), transform: 'rotate(-90 50 50)' }); ofs += u; return e; }), svg('text', { x: 50, y: 56, 'text-anchor': 'middle' }, String(n)));
    return h('div', { class: 'tv-dn' }, s, h('b', {}, x.kisa), h('span', { class: 'soluk' }, V.birimAd(x.birim)));
  });
  return h('section', { class: 'kart tv-dol', 'aria-label': 'Birim ve kategori doluluğu' }, h('h2', {}, 'Birim ve kategori doluluğu'), tablo.length ? h('div', { class: 'tv-dg' }, tablo) : h('p', { class: 'soluk' }, 'Bu filtrede görev yok.'), h('div', { class: 'tv-ac', 'aria-hidden': 'true' }, V.DURUM.map(([k, ad]) => h('span', {}, h('i', { class: 'benek', '--c': HALKA[k] }), ad))));
}

/* Üst satır ve sağdaki Görevler bölümü */
function tarihsizAc(b, l) {
  const satir = g => h('div', { class: 'tv-ts' }, tut(g, 'ty-'), h('button', { type: 'button', onclick: () => { kutuKapat(); ekran.detayAc(g.id); } }, g.baslik)), k = kutuAc(b, h('div', {}, h('p', { class: 'mb' }, l.length ? 'Tarihi olmayan görevler. Takvimde bir güne sürükleyerek tarih verin.' : 'Tarihsiz görev yok.'), l.map(satir)), { sinif: 'zil-kutu tv-tsk', ad: 'Tarihi olmayan görevler' }); k?.querySelector('button')?.focus();
}
function ust(l) {
  const ts = l.filter(g => !g.son && V.acikMi(g)), tb = dugme('arac', `Tarihsiz (${ts.length})`, 'takvim', () => tarihsizAc(tb, ts), { title: 'Tarihi olmayan görevler', 'aria-haspopup': 'dialog', 'aria-expanded': 'false', 'data-odak': 'tv-ts' });
  const nokta = simgeDugme('Diğer seçenekler', 'uc-nokta', () => menuAc(nokta, () => [{ baslik: 'Renk' }, ...RENK.map(([k, ad]) => ({ ad, secili: T.takvimRenk === k, islem: () => { V.tercih({ takvimRenk: k }); ekran.ciz(); } })), '-', { baslik: 'Sıralama' }, ...V.SIRA.map(([k, ad]) => ({ ad, secili: T.sort === k, islem: () => { V.tercih({ sort: k }); ekran.ciz(); } })), '-', { ad: 'Yazdır', simge: 'yazdir', islem: () => window.print() }], 'Diğer seçenekler'), 'uc', { 'aria-haspopup': 'menu', 'aria-expanded': 'false', 'data-odak': 'tv-uc' });
  return h('div', { class: 'tv-ust' }, h('h1', { 'aria-live': 'polite' }, etiket()), h('div', { class: 'dugmeler' }, tb, aramaKutu('ara-takvim'), suzgecDugme('tv-sz'), simgeDugme('Görev ekle', 'arti', () => ekran.formAc(), 'cerceve', { 'data-odak': 'tv-ekle' }),
    h('select', { class: 'tv-mod', 'aria-label': 'Takvim görünümü', 'data-odak': 'tv-mod', value: mod(), onchange: e => { V.tercih({ takvim: e.target.value }); ekran.ciz(); } }, V.TAKVIM.map(([k, ad]) => h('option', { value: k }, ad))),
    h('div', { class: 'seg', role: 'group', 'aria-label': 'Tarihte gezin' }, simgeDugme('Önceki', 'sol', () => git(-1), '', { 'data-odak': 'tv-on' }), h('button', { type: 'button', 'data-odak': 'tv-bg', onclick: () => { S.takGun = ''; S.takSec = ''; ekran.ciz(); } }, 'Bugün'), simgeDugme('Sonraki', 'sag', () => git(1), '', { 'data-odak': 'tv-so' })), nokta));
}
const yan = l => h('aside', { class: 'kart tv-yan', 'data-birak': 'yok', 'aria-label': 'Görevler' }, h('h2', {}, 'Görevler'), dsDugme('ana', 'Görev ekle', 'arti', () => ekran.formAc(), { 'data-odak': 'tv-yeni' }), h('div', { class: 'tv-kartlar', 'data-kay': 'yan', tabindex: l.length ? '0' : null, role: 'group', 'aria-label': 'Açık görevler' }, l.length ? l.map(g => h('div', { class: 'tv-kart' }, tut(g, 'tk-y-'), h('div', { class: 'esne' }, h('button', { type: 'button', class: 'gorev-ad', 'data-odak': 'ty-a-' + g.id, onclick: () => ekran.detayAc(g.id) }, g.baslik), h('span', { class: 'soluk tv-alt' }, V.kutuAd(g))))) : h('p', { class: 'soluk' }, 'Açık görev yok. Takvimden bir görevi buraya sürükleyerek tarihini kaldırabilirsiniz.')));

export function takvimCiz(kok) {
  const l = V.suzulen(), [b, n] = pencere(), son = V.gunEkle(b, n - 1), ayli = ['ay', 'cokhafta'].includes(mod());
  liste = l.filter(g => g.son && (mod() === 'yil' ? g.son.slice(0, 4) === b.slice(0, 4) : ayli && yayilan(g) ? g.son >= b && g.baslangic <= son : g.son >= b && g.son <= son)).sort((x, y) => x.son.localeCompare(y.son) || sirala(x, y));
  const ara = S.ara.trim().toLocaleLowerCase('tr'); olaylar = V.suzgecSayi() ? [] : S.etkinlikler.filter(o => o.gun <= son && (mod() === 'yil' ? o.gun.slice(0, 4) === b.slice(0, 4) : o.gun >= b) && (!ara || o.baslik.toLocaleLowerCase('tr').includes(ara))); // görev süzgeci etkinliğe uymaz
  const secim = topluSerit(liste), govde = { yil, gundem, ay, cokhafta: ay }[mod()] || saatlik;
  kok.replaceChildren(h('div', { class: 'tv-ol' }, olusturDugme('tv-olustur', S.takSec >= V.bugun() ? S.takSec : null)), h('div', { class: 'tv' }, h('div', { class: 'tv-ana' }, S.toplu.size ? h('div', { class: 'not-serit tv-sec', role: 'status' }, simge('tik'), h('b', {}, `${S.toplu.size} görev seçili`), h('span', { class: 'esne' }, 'Birinden tutup sürükleyerek hepsini birlikte taşıyabilirsiniz')) : '', ust(l), suzgecSerit() || '', govde(), doluluk(l)), yan(l.filter(V.acikMi).sort((x, y) => (x.son || '9').localeCompare(y.son || '9') || sirala(x, y)))), secim);
}
