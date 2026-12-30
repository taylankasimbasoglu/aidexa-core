// Görev listesi ekranı: başlık, seçim sekmeleri, süzgeç, tablo (Liste görünümü). Pano görünümü pano.js içindedir.
import * as V from './veri.js';
import { bildir, bosDurum, dsDugme, dugme, h, kutuAc, kutuKapat, menuAc, sekmeler, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import * as I from './islem.js';
import { rozet } from './onay.js';
import { listeAnahtar } from './menu.js';
import { panoCiz } from './pano.js';
import { grafikCiz } from './grafik.js';
import { cizelgeCiz } from './cizelge.js';
import { bugunKutu, hizliKutu } from './hizli.js';
import { grupSil, satirEkle, yeniGrup } from './gruplar.js';
import { secimKutu, topluSerit } from './toplu.js';
import { olusturDugme } from './etkinlik.js';
import { ekran } from './kopru.js';

const { S, T } = V;
const sec = (alan, v) => { S[alan] = v; ekran.ciz(); };

/* Ortak parçalar */
export const tamKutu = g => {
  const b = V.bitti(g), ad = b ? 'Tamamlandı işaretini kaldır' : 'Görevi tamamla';
  return h('button', { type: 'button', class: 'tk', role: 'checkbox', 'aria-checked': String(b), 'aria-label': `${g.baslik}: ${ad}`, title: ad, 'data-odak': 'tk-' + g.id, onclick: () => I.tamamla(g) }, b && simge('tik'));
};
export const gorevAd = g => h('button', { type: 'button', class: 'gorev-ad', 'data-odak': 'ga-' + g.id, onclick: () => ekran.detayAc(g.id) }, h('span', {}, g.baslik));
export const yildiz = g => simgeDugme(`Acil İşler'${g.acil ? 'den çıkar' : 'e ekle'}`, 'yildiz', () => I.acilTikle(g), 'yildiz' + (g.acil ? ' on' : ''), { 'aria-pressed': String(g.acil), disabled: !V.yapar(g, 'acil'), 'data-odak': 'yi-' + g.id });
export const ucNokta = g => { const b = simgeDugme('Görev seçenekleri', 'uc-nokta', () => I.gorevMenu(b, g.id), 'uc', { 'aria-haspopup': 'menu', 'aria-expanded': 'false', 'aria-label': `${g.baslik}: görev seçenekleri`, 'data-odak': 'un-' + g.id }); return b; };
export const oncelikEt = g => { const k = V.oncelik(g); return h('span', { class: 'rozet o-' + k }, simge(V.ONCELIK.find(x => x[0] === k)[2]), V.oncelikAd(k)); };
/** K11 ilerleme halkası: yalnız aşaması olan görevde. */
export function halka(g, kisa = false) {
  const n = g.asamalar.length; if (!n) return null;
  const t = V.biten(g), p = Math.round(t / n * 100), tam = p === 100 && V.acikMi(g) && g.durum !== 'review' && !V.bekliyor(g) && V.yapar(g, 'durum');
  return h('span', { class: 'ilr' + (p === 100 ? ' tam' : ''), title: `Kontrol listesi: ${t}/${n} tamamlandı` }, cember(p, 16, 3), kisa ? '%' + p : `%${p} · ${t}/${n}`, tam && !kisa && h('button', { type: 'button', class: 'ilr-b', title: 'Tüm aşamalar bitti, görevi tamamla', 'data-odak': 'ib-' + g.id, onclick: () => I.tamamla(g) }, 'Tamamla'));
}
export function svg(ad, oz, ...ic) { const e = document.createElementNS('http://www.w3.org/2000/svg', ad); for (const [k, v] of Object.entries(oz)) e.setAttribute(k, v); e.append(...ic); return e; }
export function cember(p, boy, kalin, yazi = '') {
  const r = (boy - kalin) / 2, C = 2 * Math.PI * r, o = { cx: boy / 2, cy: boy / 2, r, 'stroke-width': kalin };
  const s = svg('svg', { viewBox: `0 0 ${boy} ${boy}`, width: boy, height: boy, class: 'cember' + (p === 100 ? ' tam' : ''), 'aria-hidden': 'true' }, svg('circle', { ...o, class: 'c0' }));
  if (p) s.append(svg('circle', { ...o, class: 'c1', 'stroke-dasharray': `${(p / 100 * C).toFixed(1)} ${C.toFixed(1)}`, transform: `rotate(-90 ${boy / 2} ${boy / 2})` }));
  if (yazi) s.append(svg('text', { x: boy / 2, y: boy / 2 + 4, 'text-anchor': 'middle' }, yazi));
  return s;
}
export const basHarf = ad => ad.split(' ').filter(Boolean).slice(0, 2).map(x => x[0]).join('').toLocaleUpperCase('tr') || '?';
export const kisiRozet = k => h('span', { class: 'avatar', title: V.ad(k), 'aria-hidden': 'true' }, basHarf(V.ad(k)));

/* Süzgeç */
export function suzgecDugme(odak, kucuk = false) {
  const n = V.suzgecSayi(), oz = { 'aria-haspopup': 'dialog', 'aria-expanded': 'false', 'data-odak': odak }, b = kucuk ? simgeDugme('Filtrele', 'suzgec', () => suzgecAc(b), 'mini' + (n ? ' on' : ''), oz) : dugme('cip' + (n ? ' on' : ''), 'Filtrele' + (n ? ' · ' + n : ''), 'suzgec', () => suzgecAc(b), oz); return b;
}
const suzgecKutular = (k, degisti) => {
  const l = V.suzgecSecenek(k);
  return l.length ? l.map(([v, ad]) => h('label', { class: 'secim' }, h('input', { type: 'checkbox', checked: S.flt[k].includes(v), onchange: e => { S.flt[k] = e.target.checked ? [...S.flt[k], v] : S.flt[k].filter(x => x !== v); ekran.ciz(); degisti?.(); } }), ad)) : h('p', { class: 'soluk bosluk' }, 'Seçenek yok.');
};
function suzgecAc(b) {
  const govde = h('div', {}), k = kutuAc(b, govde, { sinif: 'suzgec', ad: 'Filtreleme ölçütü' }); if (!k) return; let acik = '';
  const ciz = () => {
    const od = document.activeElement?.dataset?.sz;
    govde.replaceChildren(h('div', { class: 'zil-ust' }, h('b', {}, 'Filtreleme ölçütü'), h('button', { type: 'button', class: 'yazi-dugme', onclick: () => { V.suzgecSil(); kutuKapat(true); ekran.ciz(); } }, 'Tümünü temizle')),
      ...V.SUZGEC.map(([a, ad, ico]) => { const on = acik === a, n = S.flt[a].length, say = h('b', { class: 'say-dolu', hidden: !n }, String(n)); return [h('button', { type: 'button', class: 'sz-satir', 'data-sz': a, 'aria-expanded': String(on), onclick: () => { acik = on ? '' : a; ciz(); k.yerles(); } }, simge(ico), h('span', { class: 'esne' }, ad), say, simge(on ? 'asagi' : 'sag')),
        on && h('div', { class: 'sz-alt' }, suzgecKutular(a, () => { say.textContent = S.flt[a].length; say.hidden = !S.flt[a].length; }))]; }).flat().filter(Boolean));
    (od && govde.querySelector(`[data-sz="${od}"]`) || govde.querySelector('button')).focus();
  };
  ciz(); k.yerles();
}
export const suzgecSerit = () => (V.suzgecSayi() ? h('div', { class: 'cipler' }, V.SUZGEC.flatMap(([k]) => S.flt[k].map(v => { const ad = V.suzgecAd(k, v); return h('span', { class: 'cip etiketli' }, ad, simgeDugme(ad + ' ölçütünü kaldır', 'kapat', () => { S.flt[k] = S.flt[k].filter(x => x !== v); ekran.ciz(); }, 'mini')); }))) : null);
export function aramaKutu(id) {
  const g = h('input', { type: 'search', id, value: S.ara, placeholder: 'Görev ara', 'aria-label': 'Görev ara', autocomplete: 'off', oninput: e => { S.ara = e.target.value; ekran.ciz(); } });
  return h('label', { class: 'arama' }, simge('ara'), g);
}

/* Bugün (K04) */
const SELAM = () => { const s = new Date().getHours(); return s < 12 ? 'Günaydın' : s < 18 ? 'İyi günler' : 'İyi akşamlar'; };
const cubuk = (p, ad) => h('div', { class: 'cubuk', role: 'img', 'aria-label': ad, '--p': p + '%' }, h('i', {}));
function bugunUst(l) {
  const t = l.filter(V.bitti).length, b = V.bugun(), metin = `${t}/${l.length} görev tamamlandı`;
  return h('section', { class: 'kart bugun', 'aria-label': 'Bugün özeti' }, h('div', { class: 'takvim-yaprak' }, h('span', {}, V.gunKisa(b)), h('b', {}, String(+b.slice(8))), h('span', {}, V.ayAd(b).slice(0, 3))),
    h('div', { class: 'esne' }, h('h2', {}, SELAM()), h('p', { class: 'soluk' }, "Bugün: son tarihi bugün olan görevler ve Bugün'e eklediğiniz görevler.")), h('div', { class: 'bugun-c' }, h('p', { class: 'soluk' }, metin), cubuk(V.yuzde(l), metin)));
}
function bugunAlt() {
  const on = V.liste(x => V.acikMi(x) && !V.bugunde(x) && (V.gec(x) || x.kisisel.plan === 'bugun') && V.suzgecUygun(x)).sort((a, b) => (a.son || '9').localeCompare(b.son || '9'));
  return [bugunKutu(),
    h('section', { class: 'kart', 'aria-label': 'Öneriler' }, h('h2', {}, 'Öneriler: geciken ve Bugün yap planındakiler'), on.length ? on.map(x => h('div', { class: 'onay-satir' }, h('div', { class: 'esne' }, gorevAd(x), h('div', { class: 'soluk' }, h('span', { class: V.gec(x) ? 'kirmizi' : '' }, V.tr(x.son)), ' · ' + V.modulAd(x.modul))), dsDugme('ikinci', "Bugün'e ekle", 'gunes', () => I.bugunTikle(x), { class: 'kucuk', 'data-odak': 'be-' + x.id }))) : h('p', { class: 'soluk' }, 'Öneri yok.'))];
}

/* Tablo */
const KOL = [['baslik', 'Görev adı', ''], ['sorumlu', 'Sorumlu', 'atama'], ['durum', 'Durum', 'durum'], ['son', 'Son tarih', 'son'], ['oncelik', 'Öncelik', 'oncelik'], ['kutu', 'Birim / modül', 'kutu'], ['etiket', 'Etiketler', 'etiket']];
const EK = [['baslangic', 'Başlangıç', g => (g.baslangic ? V.tr(g.baslangic) : '—')], ['saat', 'Saat', g => (g.saat ? g.saat + (g.bitis ? '–' + g.bitis : '') : '—')], ['kaynak', 'Kaynak', g => (g.kaynak ? V.birimAd(g.kaynak) : 'Kendi birimimiz')], ['kayit', 'Bağlı kayıt', g => g.kayit || '—'], ['atayan', 'Atayan', g => V.ad(g.veren)],
  ['yineleme', 'Yineleme', g => V.yinelemeAd(g.yineleme)], ['kontrol', 'Kontrol listesi', g => (g.asamalar.length ? `${V.biten(g)}/${g.asamalar.length}` : '—')], ['izleyen', 'İzleyenler', g => (g.izleyenler.length ? h('span', { class: 'avatarlar' }, g.izleyenler.map(kisiRozet)) : '—')], ['plan', 'Planım', g => V.PLAN.find(x => x[0] === g.kisisel.plan)[1]]];
const sonTarih = g => (!g.son ? h('span', { class: 'soluk' }, '—') : V.bitti(g) ? h('span', { class: 'td-son bitti', title: 'Tamamlandı' }, simge('tik'), h('s', {}, V.tr(g.son))) : V.gec(g) ? h('span', { class: 'td-son gec', title: 'Süresi geçti' }, simge('uyari'), V.tr(g.son)) : h('span', { class: 'td-son', title: 'Zamanı var' }, h('i', { class: 'benek gri' }), V.tr(g.son)));
export function durumSec(g, ek = {}) {
  const s = h('select', { class: 'durum-sec d-' + g.durum, 'aria-label': `${g.baslik}: durum`, 'data-odak': 'ds-' + g.id, disabled: !V.yapar(g, 'durum') && !V.yapar(g, 'onayla'), onchange: e => I.durumYap(V.S.gorevler.get(g.id), e.target.value), ...ek }, V.DURUM.filter(x => x[0] !== 'review' || g.durum === 'review').map(([k, ad]) => h('option', { value: k }, ad)));
  if (V.cop(g)) s.append(h('option', { value: 'cancelled' }, V.durumAd(g.durum))); s.value = g.durum; return s;
}
/** Hücreye tıklanınca açılan küçük düzenleme kutusu. */
function hucre(g, ad, odak, icerik, alan) {
  if (!V.yapar(g, 'duzenle')) return h('div', { class: 'hc' }, icerik);
  const b = h('button', { type: 'button', class: 'hc', title: ad + ': düzenlemek için tıklayın', 'aria-haspopup': 'dialog', 'aria-expanded': 'false', 'data-odak': `${odak}-${g.id}`, onclick: () => { const k = kutuAc(b, h('div', { class: 'hc-kutu' }), { ad: `${g.baslik}: ${ad}` }); if (k) { alan(k.firstChild); window.AidexaSelect?.sweep(); k.yerles(); (k.querySelector('button.ss-trigger,input,select'))?.focus(); } } }, icerik); return b;
}
export function kisiSec(secili, degisti, { bos = '', ad = 'Sorumlu', haric = [], uyeler = null } = {}) {
  const s = h('select', { 'aria-label': ad, 'data-searchable': '', onchange: e => degisti(e.target.value) }, bos && h('option', { value: '' }, bos)), m = new Map();
  for (const k of S.sec.kisiler) if (!haric.includes(k.key) && (!uyeler || uyeler.includes(k.key))) { const b = k.birim_ad || 'Birimi yok'; if (!m.has(b)) m.set(b, []); m.get(b).push(k); }
  if (secili && ![...m.values()].flat().some(k => k.key === secili.key)) s.append(h('option', { value: secili.key }, V.ad(secili)));
  for (const [b, l] of m) s.append(h('optgroup', { label: b }, l.map(k => h('option', { value: k.key }, k.izinli ? k.ad + ' · bugün izinli' : k.ad)))); s.value = secili?.key || ''; return s;
}
let tarihNo = 0;
export function tarihAlan(ad, deger, degisti, oz = {}) {
  const k = h('div', { class: 'tarih', id: oz.id || 'g-tarih-' + (++tarihNo) }), t = window.aidexaTarih(k, { etiketler: [ad], enAz: oz.enAz, degisince: v => { if (hazir) degisti(v || null); } }); let hazir = false;
  if (deger) t.yaz(deger); hazir = true; k.deger = () => t.deger() || null; if (oz.kapali) k.querySelectorAll('input,button').forEach(x => { x.disabled = true; }); return k;
}
const HUCRE = {
  baslik: g => h('div', { class: 'td-ad' }, tamKutu(g), secimKutu(g), gorevAd(g), g.gorunurluk === 'ozel' && h('span', { class: 'ufak', title: 'Yalnız ben, sorumlu ve izleyenler' }, simge('kilit')), g.kisisel.sabit && h('span', { class: 'ufak mavi', title: 'Sabitlendi' }, simge('igne')), rozet(g), halka(g), yildiz(g), ucNokta(g)),
  sorumlu: g => hucre(g, 'Sorumlu', 'hs', [kisiRozet(g.sorumlu), h('span', { class: 'soluk' }, V.ad(g.sorumlu))], k => k.append(kisiSec(g.sorumlu, v => { kutuKapat(true); if (v) I.yap(g.id, 'ata', { kime: v }, 'Sorumlu değiştirildi'); }))),
  durum: g => durumSec(g),
  son: g => hucre(g, 'Son tarih', 'ht', sonTarih(g), k => k.append(tarihAlan('Son tarih', g.son, v => { kutuKapat(true); I.duzenle(g.id, { son: v }, 'Son tarih güncellendi'); }, { enAz: V.bugun() }))),
  oncelik: oncelikEt, kutu: g => V.kutuAd(g),
  etiket: g => hucre(g, 'Etiketler', 'he', g.etiketler.length ? g.etiketler.map(e => h('span', { class: 'etiket' }, e)) : h('span', { class: 'soluk' }, '—'), k => { const i = h('input', { type: 'text', value: g.etiketler.join(', '), placeholder: 'Virgülle ayırın', 'aria-label': 'Etiketler, virgülle ayırın' }); i.addEventListener('keydown', e => { if (e.key === 'Enter') { kutuKapat(true); I.duzenle(g.id, { etiketler: etiketOku(i.value) }, 'Etiketler güncellendi'); } }); k.append(i); }),
};
export const etiketOku = v => v.split(',').map(x => x.trim()).filter(Boolean);
const kolDegis = (alan, k) => { V.tercih({ [alan]: T[alan].includes(k) ? T[alan].filter(x => x !== k) : [...T[alan], k] }); ekran.ciz(); };
const kolMenu = b => menuAc(b, () => [{ baslik: 'Ana sütunlar (işaretsiz olan gizlenir)' }, ...KOL.map(([k, ad]) => ({ ad, secili: !T.gizliKol.includes(k), kapali: k === 'baslik', kal: true, islem: () => kolDegis('gizliKol', k) })), '-', { baslik: 'Ek sütunlar' }, ...EK.map(([k, ad]) => ({ ad, secili: T.ekKol.includes(k), kal: true, islem: () => kolDegis('ekKol', k) }))], 'Sütunlar');
function kolBas([k, ad, fk]) {
  const s = S.kolSira?.k === k ? S.kolSira.yon : '', sonra = { '': 'artan', artan: 'azalan', azalan: '' }[s];
  const f = fk && simgeDugme(`${ad}: filtrele`, 'suzgec', () => { const kutu = kutuAc(f, h('div', { class: 'sz-alt' }, suzgecKutular(fk)), { ad: `${ad}: filtrele` }); kutu?.querySelector('input')?.focus(); }, 'mini' + (S.flt[fk].length ? ' on' : ''), { 'aria-haspopup': 'dialog', 'aria-expanded': 'false', 'data-odak': 'kf-' + k });
  return h('th', { scope: 'col', class: 'k-' + k, 'aria-sort': { artan: 'ascending', azalan: 'descending' }[s] || 'none' }, h('span', { class: 'kb' }, ad, simgeDugme(`${ad}: ${sonra === 'artan' ? 'artan sırala' : sonra === 'azalan' ? 'azalan sırala' : 'sıralamayı kaldır'}`, s === 'artan' ? 'yukari' : s === 'azalan' ? 'asagi' : 'sirala', () => sec('kolSira', sonra ? { k, yon: sonra } : null), 'mini' + (s ? ' on' : ''), { 'data-odak': 'ks-' + k }),
    fk ? f : simgeDugme('Görev ara', 'suzgec', () => document.getElementById('ara-tablo')?.focus(), 'mini')));
}
const ddaa = t => V.tr(t).slice(0, 5);
function tablo(l) {
  const kol = KOL.filter(x => !T.gizliKol.includes(x[0])), ek = EK.filter(x => T.ekKol.includes(x[0])), N = kol.length + ek.length + 1;
  const satir = g => h('tr', { class: V.bitti(g) ? 'bitti' : '' }, kol.map(([k]) => h('td', { class: 'k-' + k }, HUCRE[k](g))), ek.map(x => h('td', {}, x[2](g))), h('td', {}));
  const ozet = gs => {
    const d = gs.map(g => g.son).filter(Boolean).sort(), a = d.length ? (d[0] === d.at(-1) ? ddaa(d[0]) : `${ddaa(d[0])} – ${ddaa(d.at(-1))}`) : '—', dag = V.DURUM.map(([k, ad, c]) => [ad, c, gs.filter(g => g.durum === k).length]).filter(x => x[2]);
    return h('tr', { class: 'ozet' }, kol.map(([k], i) => h('td', {}, !i ? 'Özet' : k === 'durum' ? h('span', { class: 'dagilim', role: 'img', 'aria-label': dag.map(x => `${x[0]}: ${x[2]}`).join(', ') }, dag.map(([ad, c, n]) => h('i', { title: `${ad}: ${n}`, '--c': c, '--n': n }))) : k === 'son' ? h('span', { class: 'aralik' + (d.length ? '' : ' yok') }, a) : null)), h('td', { colspan: ek.length + 1 }));
  };
  const grup = ({ k, ad, c, gs, grup: o }) => {
    const ekle = !T.kapaliGrup.includes(k) && satirEkle(k, ad), on = !T.kapaliGrup.includes(k), gc = gs.filter(V.gec).length;
    return h('tbody', {}, h('tr', { class: 'grup', '--c': c }, h('th', { colspan: N, scope: 'rowgroup' }, h('div', { class: 'grup-ic' }, h('button', { type: 'button', 'aria-expanded': String(on), 'data-odak': 'gr-' + k, onclick: () => grupTikle(k) }, h('i', { class: 'g-renk' }), h('b', {}, ad), h('span', { class: 'soluk' }, `${gs.length} görev`), h('span', { class: 'soluk' }, `${gc} gecikmiş`), h('span', { class: 'cubuk', '--p': (l.length ? Math.round(gs.length / l.length * 100) : 0) + '%' }, h('i', {})), simge(on ? 'yukari' : 'asagi')), o && simgeDugme(o.ad + ' grubunu sil', 'cop', () => grupSil(o), '', { title: 'Grubu sil', 'data-odak': 'gs-' + o.id })))),
      on && [gs.length ? gs.map(satir) : h('tr', {}, h('td', { colspan: N, class: 'soluk' }, 'Görev yok')), ekle && h('tr', { class: 'ekle' }, h('td', { colspan: N }, ekle)), !!gs.length && ozet(gs)]);
  };
  let govde;
  if (V.ayirAcik()) { // K08: birim başlığı altında modül grupları
    const m = V.modulGrup(l), birimler = [...new Set(m.map(x => x.birim))];
    govde = birimler.flatMap(b => {
      const ic = m.filter(x => x.birim === b), gs = ic.flatMap(x => x.gs), k = 'B:' + (b || ''), on = !T.kapaliGrup.includes(k);
      return [h('tbody', {}, h('tr', { class: 'birim-bas' }, h('th', { colspan: N, scope: 'rowgroup' }, h('button', { type: 'button', 'aria-expanded': String(on), 'data-odak': 'gr-' + k, onclick: () => grupTikle(k) }, simge('birim'), h('b', {}, V.birimAd(b)), h('span', { class: 'soluk' }, `${gs.length} görev · ${gs.filter(V.acikMi).length} açık · ${gs.filter(V.gec).length} gecikmiş · %${V.yuzde(gs)} tamamlandı`), simge(on ? 'yukari' : 'asagi'))))), ...(on ? ic.map(x => grup({ ...x, ad: x.kisa })) : [])];
    });
  } else govde = V.gruplar(l).map(grup);
  const arti = simgeDugme('Sütun ekle veya gizle', 'arti', () => kolMenu(arti), 'mini', { 'aria-haspopup': 'menu', 'aria-expanded': 'false', 'data-odak': 'kol-arti' });
  return h('div', { class: 'tablo-kap', 'data-kay': 'tablo', tabindex: '0', role: 'region', 'aria-label': 'Görev tablosu' }, h('table', { class: 'tablo' }, h('thead', {}, h('tr', {}, kol.map(kolBas), ek.map(x => h('th', { scope: 'col' }, x[1])), h('th', { class: 'k-arti' }, arti))), govde));
}
export function grupTikle(k) { V.tercih({ kapaliGrup: T.kapaliGrup.includes(k) ? T.kapaliGrup.filter(x => x !== k) : [...T.kapaliGrup, k] }); ekran.ciz(); }

function listeKart(l) {
  const kisiler = V.suzgecSecenek('atama'), tek = S.flt.atama.length === 1 ? S.flt.atama[0] : '', siralaAd = V.SIRA.find(x => x[0] === T.sort)[1];
  const siraMenu = b => menuAc(b, () => [{ baslik: 'Sıralama ölçütü' }, ...V.SIRA.map(([k, ad]) => ({ ad, secili: T.sort === k, islem: () => { V.tercih({ sort: k }); S.kolSira = null; ekran.ciz(); bildir('Sıralama: ' + ad); } }))], 'Sıralama ölçütü');
  const gizle = () => sec('gizle', !S.gizle), gizleAd = S.gizle ? 'Tamamlananları göster' : 'Tamamlananları gizle';
  const nokta = simgeDugme('Liste seçenekleri', 'uc-nokta', () => menuAc(nokta, () => [{ baslik: 'Sıralama ölçütü' }, ...V.SIRA.map(([k, ad]) => ({ ad, secili: T.sort === k, islem: () => { V.tercih({ sort: k }); S.kolSira = null; ekran.ciz(); } })), '-', { ad: gizleAd, simge: 'goz', islem: gizle }, { ad: 'Listeyi yazdır', simge: 'yazdir', islem: () => window.print() }], 'Liste seçenekleri'), 'uc', { 'aria-haspopup': 'menu', 'aria-expanded': 'false', 'data-odak': 'ln' });
  const sirala = dugme('arac', 'Sırala: ' + siralaAd, 'sirala', () => siraMenu(sirala), { 'aria-haspopup': 'menu', 'aria-expanded': 'false', 'data-odak': 'sr' });
  const sutun = dugme('arac', 'Sütunlar', 'liste', () => kolMenu(sutun), { 'aria-haspopup': 'menu', 'aria-expanded': 'false', 'data-odak': 'st' });
  const kisi = h('span', { class: 'arac-sec' }, h('select', { 'aria-label': 'Kişiye göre filtrele', 'data-odak': 'ks', value: tek, onchange: e => { S.flt.atama = e.target.value ? [e.target.value] : []; ekran.ciz(); } }, h('option', { value: '' }, 'Kişi: Hepsi'), kisiler.map(([k, ad]) => h('option', { value: k }, ad))));
  const grupla = h('span', { class: 'arac-sec' }, h('select', { 'aria-label': 'Grupla', 'data-odak': 'gp', value: T.grupla, disabled: V.ayirAcik(), onchange: e => { V.tercih({ grupla: e.target.value }); ekran.ciz(); } }, V.GRUPLA.map(([k, ad]) => h('option', { value: k }, 'Grupla: ' + ad))));
  return h('div', { class: 'kart sifir' }, h('div', { class: 'l-bas' }, h('span', { class: 'soluk' }, `${l.length} görev`), nokta), S.fil !== 'arsiv' && h('button', { type: 'button', class: 'l-ekle', 'data-odak': 'l-ekle', onclick: () => ekran.formAc() }, simge('gorev-ekle'), 'Görev ekle'),
    h('div', { class: 'araclar' }, aramaKutu('ara-tablo'), kisi, suzgecDugme('sz2'), sirala, dugme('arac', gizleAd, S.gizle ? 'goz' : 'kapat', gizle, { 'data-odak': 'gz' }), grupla, sutun),
    l.length || (T.grupla === 'ozel' && !V.ayirAcik()) ? tablo(l) : bosDurum('Bu listede görev yok', S.fil === 'arsiv' ? '' : 'Yeni bir görev ekleyin ya da başka bir birim veya kategori seçin.'), T.grupla === 'ozel' && !V.ayirAcik() && yeniGrup());
}

/* Çöp kutusu: yalnız geri alma */
function copEkran(kok, l) {
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Çöp kutusu'), h('p', { class: 'alt-yazi' }, `${l.length} görev. Geri alabilirsiniz.`))), uyari('cop'),
    h('div', { class: 'kart sifir' }, l.length ? l.map(g => h('div', { class: 'onay-satir ic' }, h('div', { class: 'esne' }, gorevAd(g), h('div', { class: 'soluk' }, V.kutuAd(g))), V.yapar(g, 'geri_al') && dsDugme('ikinci', 'Geri al', 'geri-al', () => I.yap(g.id, 'geri_al', {}, 'Görev geri alındı'), { class: 'kucuk', 'data-odak': 'cg-' + g.id, 'aria-label': `${g.baslik}: geri al` }))) : bosDurum('Çöp kutusu boş')));
}
export const uyari = (...k) => (k.some(x => S.yuklu[x] === 'devami') ? h('p', { class: 'not-serit' }, simge('bilgi'), 'Görev sayısı çok fazla olduğu için yalnız ilk 1000 kayıt gösteriliyor.') : '');

export function listeCiz(kok) {
  const { kaynak, liste } = V.gorunen(); if (S.fil === 'cop') return copEkran(kok, liste);
  const baslik = S.modul ? V.modulAd(S.modul) : S.birim ? V.birimAd(S.birim) : V.LISTE[S.fil][0] + (S.tur ? ' · ' + S.tur : ''), alt = S.modul ? V.birimAd(S.birim) : S.birim ? 'Birime ait tüm kategoriler' : 'Tüm birim ve kategoriler';
  const a = listeAnahtar(), sabit = T.sabitListe.some(x => x.k === a), duz = !S.birim, sekme = T.sekme[S.fil] || '', mg = duz ? V.modulGrup(kaynak) : [];
  const sabitle = () => { if (!sabit && T.sabitListe.length >= V.SABIT_LISTE_SINIR) return bildir(`En çok ${V.SABIT_LISTE_SINIR} liste sabitlenebilir`, true); V.tercih({ sabitListe: sabit ? T.sabitListe.filter(x => x.k !== a) : [...T.sabitListe, { k: a, ad: baslik, fil: S.fil, tur: S.tur, birim: S.birim, modul: S.modul, gorunum: T.gorunum }] }); ekran.ciz(); bildir(sabit ? 'Liste sabitlenenlerden çıkarıldı' : 'Liste sabitlendi'); };
  const ayir = V.ayirVar() && h('label', { class: 'ayir' }, simge('birim'), 'Birime göre ayır', window.AidexaUI.switchToggle({ label: 'Birime göre ayır', checked: V.ayirAcik(), onChange: v => { V.tercih({ ayir: { ...T.ayir, [S.fil]: v } }); ekran.ciz(); bildir(v ? 'Görevler birime göre ayrıldı' : 'Birime göre ayırma kapatıldı'); } }));
  if (ayir) ayir.querySelector('button').dataset.odak = 'ayir';
  const sekSec = v => { V.tercih({ sekme: { ...T.sekme, [S.fil]: v } }); ekran.ciz(); };
  kok.replaceChildren(
    h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, baslik, ' ', h('button', { type: 'button', class: 'arac sabitle' + (sabit ? ' on' : ''), 'aria-pressed': String(sabit), title: sabit ? 'Bu listeyi Sabitlenenlerden çıkar' : 'Bu listeyi sol menüdeki Sabitlenenlere ekle', 'data-odak': 'sabitle', onclick: sabitle }, simge('igne'), sabit ? 'Sabitlendi' : 'Listeyi sabitle')),
      h('p', { class: 'alt-yazi' }, `${alt} · ${liste.filter(V.acikMi).length} açık görev`))),
    h('div', { class: 'ust-arac' }, sekmeler('Görünüm', [['pano', 'Pano', { simge: 'pano' }], ['liste', 'Liste', { simge: 'liste' }], ['grafik', 'Grafikler', { simge: 'grafik' }], ['cizelge', 'Zaman çizelgesi', { simge: 'cizelge' }]], T.gorunum, v => { V.tercih({ gorunum: v }); ekran.ciz(); }, 'gorunum'), aramaKutu('ara-ust'), suzgecDugme('sz1'), dsDugme('ikinci', 'Yenile', 'yenile', () => I.tazele(), { 'data-odak': 'yenile' }), olusturDugme('olustur')),
    sekmeler('Liste sekmeleri', [['', 'Tüm görevler'], ['son', 'Son kullanılanlar'], ['paylasilan', 'Benimle paylaşılan'], ['kisisel', 'Kişisel']], S.lsek, v => sec('lsek', v), 'lsek'), ayir || '',
    duz && (mg.length || sekme) ? sekmeler('Birim sekmeleri', [['', 'Tümü', { sayi: kaynak.length }], ...mg.map(x => [x.kutu, x.ad, { renk: x.c, sayi: x.gs.length }]), ...(sekme && !mg.some(x => x.kutu === sekme) ? [[sekme, V.modulAd(sekme.split('/')[1]), { sayi: 0 }]] : [])], sekme, sekSec, 'bsek') : '',
    hizliKutu(), h('div', { class: 'cipler' }, [['hepsi', 'Tümü'], ['bugun', 'Bugün'], ['acik', 'Tamamlanmamış'], ['acil', 'Acil İşler'], ['gecikmis', 'Süresi geçmiş'], ['bana', 'Bana atanan']].map(([k, ad]) => { const on = S.fil === k && duz; return h('button', { type: 'button', class: 'cip' + (on ? ' on' : ''), 'aria-pressed': String(on), 'data-odak': 'cf-' + k, onclick: () => ekran.git({ fil: k }) }, ad); })),
    suzgecSerit() || '', uyari('acik', 'biten', ...(S.fil === 'arsiv' ? ['arsiv'] : [])), S.fil === 'bugun' ? bugunUst(liste) : '', S.fil === 'hepsi' && duz ? sekmeler('Dönem', V.DONEM, S.donem, v => sec('donem', v), 'donem') : '',
    ({ pano: panoCiz, grafik: grafikCiz, cizelge: cizelgeCiz }[T.gorunum] || listeKart)(liste), ...(S.fil === 'bugun' ? bugunAlt() : []), topluSerit(liste));
}
