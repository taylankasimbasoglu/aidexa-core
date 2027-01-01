// Raporlar: dönemin sayıları, hazır raporlar, modül ve kişi tabloları. Hesap sunucuda, silinmeyen görev geçmişinden ve yalnız kişinin görebildiği görevlerden yapılır.
import * as V from './veri.js';
import { bildir, dsDugme, h, sekmeler } from './dom.js';
import { simge } from './simge.js';
import { hataGoster } from './islem.js';
import { basHarf, svg, tarihAlan } from './liste.js';
import { bantSinif, lejant } from './grafik.js';
import { ekran } from './kopru.js';

const { S } = V, DONEM = [['hafta', 'Bu hafta'], ['ay', 'Bu ay'], ['3ay', 'Son 3 ay'], ['ozel', 'Özel aralık']];
const HAZIR = [['faaliyet', 'Aylık faaliyet raporu', 'liste'], ['geciken', 'Geciken işler', 'uyari'], ['kisi', 'Kişi başına iş yükü', 'kisi'], ['onay', 'Kabul ve onay süreleri', 'tik'], ['kaynak', 'Gelen görevler (kaynağa göre)', 'gelen']];
const ADIM = { kabul: 'Kabul', amir: 'Amir onayı', tamamlama: 'Tamamlama onayı' }, tam = t => (t ? V.tr(t) : '—'), yaz = n => String(n).replace('.', ',');
const sure = s => (s < 1 ? '1 saatten az' : s < 24 ? `${Math.round(s)} saat` : `${yaz(Math.round(s / 2.4) / 10)} gün`);

/* CSV: Türkçe tablo programları için BOM ve noktalı virgül. Formül gibi başlayan metin düz yazı kalsın diye başına ' konur. */
const hucre = x => { const m = String(x ?? ''); return '"' + (typeof x === 'string' && /^[=+\-@\t\r]/.test(m) ? "'" : '') + m.replace(/"/g, '""') + '"'; };
function csv(ad, baslik, satirlar) {
  const a = h('a', { href: URL.createObjectURL(new Blob(['\ufeff' + [baslik, ...satirlar].map(r => r.map(hucre).join(';')).join('\r\n')], { type: 'text/csv;charset=utf-8' })), download: `${ad}_${S.rapor.bas}_${S.rapor.son}.csv`, hidden: true });
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 10000); bildir(a.download + ' indirildi');
}
function indir(t) {
  const r = S.rapor, sutun = ['Görev', 'Birim', 'Modül', 'Sorumlu', 'Durum', 'Öncelik', 'Oluşturma', 'Son tarih', 'Tamamlanma'], d = x => (x ? V.tr(x) : '');
  if (t === 'modul') return csv('modül_raporu', ['Birim', 'Modül', 'Görev', 'Biten', 'Geciken', 'Tamamlanma %'], r.moduller.map(x => [V.birimAd(x.birim), V.modulAd(x.modul), x.gorev, x.biten, x.geciken, x.p]));
  if (t === 'kisi') return csv('kişi_is_yuku', ['Kişi', 'Atanan', 'Biten', 'Açık', 'Geciken', 'Zamanında %'], r.yuk.map(x => [x.kim.ad, x.atanan, x.biten, x.acik, x.geciken, x.zamaninda]));
  if (t === 'onay') return csv('kabul_ve_onay', ['Görev', 'Bekleyen adım', 'Kimde', 'Veren', 'Bekleme (saat)'], r.bekleyen.map(x => [x.baslik, ADIM[x.adim], x.kimde, x.veren, yaz(x.saat)]));
  if (t === 'kaynak') return csv('gelen_gorevler', ['Kaynak', 'Açık', 'Toplam'], r.kaynaklar.map(x => [V.birimAd(x.kaynak), x.acik, x.toplam]));
  return csv(t === 'geciken' ? 'geciken_isler' : 'faaliyet_raporu', sutun, r.gorevler.filter(g => (t === 'geciken' ? g.gecikme : g.faaliyet)).map(g => [g.baslik, V.birimAd(g.birim), V.modulAd(g.modul), g.sorumlu, V.durumAd(g.durum), V.oncelikAd(V.oncelik(g)), d(g.acildi), d(g.son), d(g.bitti)]));
}

async function sec(k, v) {
  S.rp = { ...S.rp, [k]: v }; if (k !== 'hazir') { try { await V.ekranYukle(); } catch (e) { return hataGoster(e); } } ekran.ciz();
}
const secKutu = (id, ad, l, k) => h('label', { class: 'rp-sec' }, h('span', { class: 'soluk' }, ad), h('select', { id, value: S.rp[k], 'data-searchable': k === 'kutu' || k === 'kisi' ? '' : null, onchange: e => sec(k, e.target.value) }, l.map(([d, m]) => h('option', { value: d }, m))));
function suzgec(r) {
  const kutular = [...r.kutular].map(x => [`${x.birim || ''}/${x.modul}`, V.kutuAd(x)]).sort((a, b) => a[1].localeCompare(b[1], 'tr'));
  return h('div', { class: 'kart rp-suz' }, secKutu('rp-donem', 'Dönem', DONEM, 'donem'), S.rp.donem === 'ozel' && [tarihAlan('Başlangıç', S.rp.bas, v => sec('bas', v), { id: 'rp-bas' }), tarihAlan('Bitiş', S.rp.son, v => sec('son', v), { id: 'rp-son' })],
    secKutu('rp-kutu', 'Birim', [['', 'Tümü'], ...kutular], 'kutu'), secKutu('rp-kisi', 'Kişi', [['', 'Tümü'], ...r.kisiler.map(x => [x.key, x.ad])], 'kisi'), h('span', { class: 'soluk esne', id: 'rp-aralik' }, `${V.tr(r.bas)} – ${V.tr(r.son)}`, h('span', { class: 'rp-basim' }, [S.rp.kutu && kutular.find(x => x[0] === S.rp.kutu)?.[1], S.rp.kisi && r.kisiler.find(x => x.key === S.rp.kisi)?.ad].filter(Boolean).map(x => ' · ' + x))),
    h('span', { class: 'dugmeler' }, dsDugme('ikinci', 'CSV indir', 'indir', () => indir(S.rp.hazir), { class: 'kucuk', 'data-odak': 'rp-csv' }), dsDugme('ikinci', 'Yazdır / PDF', 'yazdir', () => window.print(), { class: 'kucuk', 'data-odak': 'rp-yazdir' })));
}
function fark(x, y, bir = '') {
  if (x == null || y == null) return h('span', { class: 'soluk' }, 'önceki dönemle kıyas yok');
  const d = Math.round((x - y) * 10) / 10; if (!d) return h('span', { class: 'soluk' }, 'önceki dönemle aynı');
  return h('span', { class: 'soluk' }, h('b', { class: d > 0 ? 'yesil-yazi' : 'kirmizi' }, simge(d > 0 ? 'yukari-ok' : 'asagi-ok'), ` ${yaz(Math.abs(d))}${bir}`), ' önceki döneme göre');
}
function kartlar({ olcum: o, onceki: p }) {
  const kart = (ad, deger, alt, ico, renk = '') => h('div', { class: 'rp-kart' }, h('span', {}, simge(ico), ad), h('b', { class: renk }, deger), typeof alt === 'string' ? h('span', { class: 'soluk' }, alt) : alt);
  return h('div', { class: 'pn-ust' }, kart('Açılan', String(o.acilan), fark(o.acilan, p.acilan), 'arti'), kart('Tamamlanan', String(o.tamam), fark(o.tamam, p.tamam), 'tik', 'yesil-yazi'), kart('Zamanında', o.zamaninda == null ? '—' : '%' + o.zamaninda, fark(o.zamaninda, p.zamaninda, ' puan'), 'saat'),
    kart('Ortalama süre', o.sure == null ? '—' : yaz(o.sure) + ' gün', 'oluşturmadan bitene', 'takvim'), kart('Geciken (şu an)', String(o.geciken), o.geciken ? `ortalama ${o.gecikme} gün gecikmiş` : 'geciken yok', 'uyari', o.geciken ? 'kirmizi' : ''));
}
function haftalik(l) {
  const enCok = Math.max(1, ...l.flatMap(x => [x.acilan, x.tamam])), W = Math.max(220, l.length * 56), H = 150, g = l.flatMap((x, i) => {
    const cx = i * 56 + 12, cubuk = (n, dx, c) => { const b = n / enCok * (H - 16), r = svg('rect', { x: cx + dx, y: H - b, width: 16, height: b, rx: 3, class: c }); return n ? [r, svg('text', { x: cx + dx + 8, y: H - b - 3, class: 'rp-n' }, String(n))] : [r]; };
    return [...cubuk(x.acilan, 0, 'rp-a'), ...cubuk(x.tamam, 18, 'rp-t'), svg('text', { x: cx + 17, y: H + 15, class: 'rp-g' }, V.tr(x.bas).slice(0, 5))];
  });
  return h('section', { class: 'kart', 'aria-label': 'Haftalık açılan / tamamlanan' }, h('h2', {}, 'Haftalık açılan / tamamlanan'), h('div', { class: 'rp-kay', 'data-kay': 'rp-h', tabindex: '0', role: 'group', 'aria-label': 'Haftalık grafik' }, svg('svg', { viewBox: `0 0 ${W} ${H + 22}`, width: W, height: H + 22, role: 'img', 'aria-label': 'Haftalık açılan ve tamamlanan görevler: ' + l.map(x => `${V.tr(x.bas).slice(0, 5)} açılan ${x.acilan} tamamlanan ${x.tamam}`).join(', ') }, svg('line', { x1: 0, x2: W, y1: H, y2: H, class: 'rp-c' }), ...g)),
    lejant([['Açılan', '#9aa6b5'], ['Tamamlanan', '#2e9e5b']]));
}
const modulGrafik = l => h('section', { class: 'kart', 'aria-label': 'Modüle göre tamamlanma' }, h('h2', {}, 'Modüle göre tamamlanma'), l.length ? h('ul', { class: 'gr-c rp-mod' }, l.map(x => h('li', {}, h('span', {}, V.kutuAd(x)), h('div', { class: 'cubuk ' + bantSinif(x.p), '--p': x.p + '%', 'aria-hidden': 'true' }, h('i', {})), h('b', {}, '%' + x.p)))) : h('p', { class: 'soluk' }, 'Bu dönemde görev yok.'));

const tablo = (ad, sutun, satir, bos, id) => h('div', { class: 'tablo-kap', 'data-kay': id, tabindex: '0', role: 'region', 'aria-label': ad + ' tablosu' }, h('table', { class: 'tablo rp-tablo' }, h('thead', {}, h('tr', {}, sutun.map(x => h('th', { scope: 'col' }, x)))), h('tbody', {}, satir.length ? satir.map(r => h('tr', {}, r.map(x => (x?.nodeName === 'TD' || x?.nodeName === 'TH' ? x : h('td', {}, x))))) : h('tr', {}, h('td', { colspan: String(sutun.length), class: 'soluk' }, bos)))));
const kirmizi = (n, metin = String(n)) => h('td', { class: n ? 'kirmizi' : '' }, metin), gorevDug = x => h('button', { type: 'button', class: 'gorev-ad', 'data-odak': 'rg-' + x.id, onclick: () => ekran.detayAc(x.id) }, x.baslik);
function hazirRapor(r) {
  if (S.rp.hazir === 'geciken') return tablo('Geciken işler', ['Görev', 'Modül', 'Sorumlu', 'Son tarih', 'Gecikme'], r.gorevler.filter(x => x.gecikme).sort((a, b) => b.gecikme - a.gecikme).map(x => [gorevDug(x), V.modulAd(x.modul), x.sorumlu, V.tr(x.son), kirmizi(x.gecikme, x.gecikme + ' gün')]), 'Geciken görev yok.', 'rp-z');
  if (S.rp.hazir === 'kisi') return h('p', { class: 'soluk' }, 'Kişi başına iş yükü tablosu aşağıda.');
  if (S.rp.hazir === 'onay') return [tablo('Bekleyen kabul ve onaylar', ['Görev', 'Bekleyen adım', 'Kimde', 'Veren', 'Bekleme'], r.bekleyen.map(x => [gorevDug(x), ADIM[x.adim], x.kimde, x.veren, sure(x.saat)]), 'Bekleyen kabul ya da onay yok.', 'rp-z'),
    h('h3', { class: 'rp-ara' }, 'Bu dönemde sonuçlananlar'), tablo('Sonuçlanan kabul ve onaylar', ['Adım', 'Sonuçlanan', 'Olumsuz', 'Ortalama süre', 'En uzun'], r.onaylar.map(x => [ADIM[x.adim], String(x.sayi), String(x.red), sure(x.ort), sure(x.enuzun)]), 'Bu dönemde sonuçlanan kabul ya da onay yok.', 'rp-z2')];
  if (S.rp.hazir === 'kaynak') return r.kaynaklar.length ? tablo('Gelen görevler', ['Kaynak', 'Açık', 'Toplam'], r.kaynaklar.map(x => [V.birimAd(x.kaynak) + (V.kaynakTur(x.kaynak) ? ` (${V.kaynakTur(x.kaynak)})` : ''), String(x.acik), String(x.toplam)]), '', 'rp-z') : h('p', { class: 'soluk' }, 'Başka birimden gelen görev yok. Gelen görevler Genel Merkez, Şube ya da Temsilcilikten geldikçe burada görünür.');
  const l = r.gorevler.filter(x => x.faaliyet);
  return [h('p', { class: 'soluk rp-not' }, `${V.tr(r.bas)} – ${V.tr(r.son)} arasında oluşturulan, son tarihi gelen ya da tamamlanan ${r.faaliyet} görev. Yazdır / PDF ile rapor olarak alınır.${r.faaliyet > l.length ? ` İlk ${l.length} görev gösteriliyor; dönemi ya da birimi daraltın.` : ''}`),
    tablo('Aylık faaliyet raporu', ['Görev', 'Modül', 'Sorumlu', 'Durum', 'Son tarih', 'Tamamlanma'], l.map(x => [gorevDug(x), V.modulAd(x.modul), x.sorumlu, V.durumAd(x.durum), tam(x.son), tam(x.bitti)]), 'Bu dönemde görev yok.', 'rp-z')];
}
const bolum = (ad, not_, t, ...ic) => h('section', { class: 'kart', 'aria-label': ad }, h('div', { class: 'pn-kb' }, h('h2', {}, ad), not_ && h('span', { class: 'soluk esne' }, not_), dsDugme('ikinci', 'CSV', 'indir', () => indir(t), { class: 'kucuk', 'aria-label': ad + ': CSV indir', 'data-odak': 'rp-csv-' + t })), ic);

export function raporCiz(kok) {
  const r = S.rapor;
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Raporlar'), h('p', { class: 'alt-yazi' }, 'Seçilen dönemde ne yapıldığını ve önceki döneme göre farkı gösterir. Yalnız görebildiğiniz görevler sayılır.'))), suzgec(r), r.devami ? h('p', { class: 'not-serit' }, simge('bilgi'), 'Görev sayısı çok fazla olduğu için yalnız en yeni 20.000 görev sayıldı.') : '', kartlar(r),
    h('div', { class: 'gr-izgara rp-graf' }, haftalik(r.haftalar), modulGrafik(r.moduller)),
    h('section', { class: 'kart', 'aria-label': 'Hazır raporlar' }, h('h2', {}, 'Hazır raporlar'), sekmeler('Hazır raporlar', HAZIR.map(([k, ad, s]) => [k, ad, { simge: s }]), S.rp.hazir, v => sec('hazir', v), 'rh'), h('div', { class: 'rp-govde' }, h('h3', { class: 'rp-basim' }, HAZIR.find(x => x[0] === S.rp.hazir)[1]), hazirRapor(r))),
    bolum('Modül tablosu', '', 'modul', tablo('Modül', ['Modül', 'Görev', 'Biten', 'Geciken', 'Tamamlanma'], r.moduller.map(x => [V.kutuAd(x), String(x.gorev), String(x.biten), kirmizi(x.geciken), '%' + x.p]), 'Bu dönemde görev yok.', 'rp-m')),
    bolum('Kişi başına iş yükü', (r.amir ? 'Ekip amiri olarak ekibinizi görüyorsunuz' : 'Yalnız kendi satırınızı görüyorsunuz') + ' (KVKK)', 'kisi', tablo('Kişi başına iş yükü', ['Kişi', 'Atanan', 'Biten', 'Açık', 'Geciken', 'Zamanında'], r.yuk.map(x => [h('th', { scope: 'row' }, h('span', { class: 'ek-kisi' }, h('span', { class: 'avatar', 'aria-hidden': 'true' }, basHarf(x.kim.ad)), x.kim.ad)), String(x.atanan), String(x.biten), String(x.acik), kirmizi(x.geciken), x.zamaninda == null ? '—' : '%' + x.zamaninda]), '', 'rp-k')));
}
