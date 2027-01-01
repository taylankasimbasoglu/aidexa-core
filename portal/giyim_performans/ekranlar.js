// EXA-130: altı ekranın çizimi. Her işlev düğüm döndürür; davranış (kaydetme, geçiş) `is` nesnesinden gelir (ana.js).
import { AY, GUN, BAYRAM, haftaGunu, tatilListesi } from './motor.js';
import { h, s as svg, ik, dugme, say, isaret, tam, aralik, K, G, Y, H, yilNo } from './temel.js';
import { tablo } from './tablo.js';

export const SAYFA = { panel: 'Yönetim Paneli', giris: 'Bilgi Girişi', hafta: 'Haftalık Hareketler', tatil: 'Tatiller', yillar: 'Takip Yılları', ayarlar: 'Ayarlar ve Tanımlar' };
/* Grafik renkleri tasarım sistemindendir (KAR-044, KAR-054); aidexa_people/giyim_performans.py içindeki RENKLER ile aynıdır. */
export const RENK = { '#1d63ed': 'Mavi', '#6d28d9': 'Mor', '#be185d': 'Pembe', '#b91c1c': 'Kırmızı', '#c2410c': 'Turuncu', '#15803d': 'Yeşil', '#0e7490': 'Turkuaz', '#475569': 'Gri' }, ILK_RENK = { hedef: '#1d63ed', verilen: '#c2410c' };
const DURUM = { bekliyor: ['', 'Giriş bekliyor', 'liste'], suruyor: ['yeni', 'Ay sürüyor', 'saat'], tuttu: ['tamam', 'Hedef tuttu', 'onay'], aytuttu: ['bekleyen', 'Ay tuttu, genel açık var', 'onay'], acik: ['ret', 'Açık var', 'uyari'] };
const rozet = d => h('span', { class: 'ax-rozet ' + DURUM[d][0] }, DURUM[d][1]);
const fark = n => h('span', { class: n < 0 ? 'eksi' : n > 0 ? 'arti' : null }, isaret(n));
const top = (l, k) => l.reduce((t, a) => t + a[k], 0);

/* Halka ve çubuk rengi yüzdeye göre (Görevler ekranındaki ortak bantlar). Hedefin altı hiçbir zaman %100 görünmez. */
const yuzde = (v, hd) => { const o = hd ? Math.round(v / hd * 100) : 0; return v < hd ? Math.min(99, o) : o; };
const BANT = [[100, 'y5', '%100 ve üstü'], [90, 'y4', '%90–99'], [80, 'y3', '%80–89'], [50, 'y2', '%50–79'], [0, 'y1', '%0–49']], bant = p => BANT.find(x => p >= x[0])[1];
const oran = (v, hd) => hd ? '%' + yuzde(v, hd) : '–';
function halka(p, ad) {
  const C = 2 * Math.PI * 26;
  return svg('svg', { class: 'halka ' + bant(p), viewBox: '0 0 64 64', role: 'img', 'aria-label': `${ad}: yüzde ${p}` }, svg('circle', { cx: 32, cy: 32, r: 26 }),
    svg('circle', { class: 'c1', cx: 32, cy: 32, r: 26, 'stroke-dasharray': `${(Math.min(100, p) / 100 * C).toFixed(1)} ${C.toFixed(1)}`, transform: 'rotate(-90 32 32)' }), svg('text', { x: 32, y: 37 }, '%' + p));
}
const kart = (ad, deger, alt, sinif = '', hlk) => h('div', { class: 'kpi ' + sinif }, h('span', null, ad), h('div', { class: 'kd' }, h('b', null, deger), hlk), h('small', null, alt));
const cubuk = (v, hd) => h('div', { class: 'cubuk ' + bant(yuzde(v, hd)), role: 'img', 'aria-label': `Yüzde ${yuzde(v, hd)}` }, h('i', { stil: { width: (hd ? Math.min(100, v / hd * 100) : 0) + '%' } }));

function panel(s, is) {
  const enb = Math.max(...s.aylar.map(a => Math.max(a.hedef, a.verilen)), 1), sutun = (v, sinif, yazi) => h('span', { stil: { height: v / enb * 100 + '%' } }, yazi && h('b', null, v), h('i', { class: sinif }));
  const suz = [['', 'Tümü', 'liste'], ...Object.entries(DURUM).map(([k, d]) => [k, d[1], d[2]])];
  return [h('div', { class: 'kpiler' },
    kart('Yıllık hedef', say(s.hedef), `${s.acik} gün × ${Y().hedef} giyim. Halka: girilen haftaların payı`, '', halka(yuzde(s.beklenen, s.hedef), 'Girişi yapılan haftaların hedefteki payı')),
    kart('Verilen giyim', say(s.verilen), 'Halka: yıllık hedefin verilen bölümü', '', halka(yuzde(s.verilen, s.hedef), 'Yıllık hedefin verilen bölümü')),
    kart(s.kum < 0 ? 'Mevcut açık' : 'Mevcut fazla', isaret(s.kum), 'Girişi yapılan haftalara göre', s.kum < 0 ? 'kotu' : 'iyi'),
    kart('Devreden ek giyim', say(s.ek), 'Sonraki aya eklenen açık'),
    kart('Sonraki ay toplam kota', s.sonraki ? say(s.sonrakiKota) : 'Yıl tamam', s.sonraki ? `${s.sonraki.ad}: ${s.sonraki.hedef} hedef + ${s.ek} devir` : 'Bütün aylar girildi', 'ana')),
  h('section', { class: 'ax-kart' }, h('div', { class: 'ax-kart-bas' }, h('h3', null, 'Aylık hedef ve verilen giyim'), h('div', { class: 'gosterge' }, h('span', null, h('i', { class: 'h' }), 'Hedef'), h('span', null, h('i', { class: 'v' }), 'Verilen'), K.yaz && dugme('kucuk', 'ayarlar', 'Renkleri değiştir', { onclick: () => is.git('ayarlar') }))),
    h('div', { class: 'grafik', role: 'group', 'aria-label': 'Aylara göre hedef ve verilen giyim' }, s.aylar.map(a => h('button', { type: 'button', onclick: () => is.git('giris', a.no), 'data-ipucu': [`${a.ad} ${G.yil}`, `Hedef ${a.hedef}`, `Verilen ${a.girilen ? a.verilen : 'girilmedi'}`, a.girilen ? 'Fark ' + isaret(a.fark) : ''].filter(Boolean).join('|'), 'aria-label': `${a.ad}: hedef ${a.hedef}, verilen ${a.girilen ? a.verilen : 'girilmedi'}` },
      h('span', { class: 'sutun' }, sutun(a.hedef, 'h', true), sutun(a.verilen, 'v', a.girilen > 0)), h('em', null, a.ad.slice(0, 3)))))),
  h('h2', null, 'Ay ay takip'),
  h('div', { class: 'ax-suzme', role: 'group', 'aria-label': 'Duruma göre süz' }, suz.map(([k, ad, i]) => { const n = k ? s.aylar.filter(a => a.durum === k).length : 12; return (n || k === G.aySuz) && h('button', { type: 'button', class: 'ax-suz', id: 'd-' + k, 'aria-pressed': String(k === G.aySuz), onclick: () => { G.aySuz = k; is.ciz('d-' + k); } }, ik(i), ad, h('small', null, n)); })),
  h('div', { class: 'gosterge bantlar' }, h('span', null, 'Çubuk rengi:'), [...BANT].reverse().map(b => h('span', null, h('i', { class: b[1] }), b[2]))),
  h('div', { class: 'aylar' }, s.aylar.filter(a => !G.aySuz || a.durum === G.aySuz).map(a => h('button', { type: 'button', class: 'ay', onclick: () => is.git('giris', a.no) },
    h('span', { class: 'ust' }, h('b', null, a.ad), rozet(a.durum)),
    h('span', { class: 'buyuk' }, h('b', null, a.girilen ? say(a.verilen) : '–'), ` / ${say(a.hedef)} giyim`, a.girilen > 0 && h('em', null, oran(a.verilen, a.hedef))),
    cubuk(a.verilen, a.hedef),
    h('span', { class: 'haftacik' }, a.haftalar.map(w => h('i', { class: w.verilen === null ? null : w.fark < 0 ? 'eksi' : 'arti', title: `${w.no}. hafta: ${w.verilen === null ? 'girilmedi' : w.verilen + ' / ' + w.hedef}` }, w.no)), h('small', null, 'hafta')),
    h('span', { class: 'alt' }, h('span', null, `${a.acik} yardım günü`), h('span', null, a.durum === 'suruyor' ? 'Kalan ' + say(Math.max(0, a.kalan)) : a.girilen ? 'Fark ' + isaret(a.fark) : a.no === s.sonAy + 1 ? 'Kota ' + say(a.kota) : ''))))),
  h('h2', null, 'Genel tablo'),
  h('div', { class: 'ax-kart' }, tablo('genel', 'genel', [
    { ad: 'Ay', v: x => x.no, e: x => x.ad, h: x => h('b', null, x.ad) }, { ad: 'Takvim günü', v: x => x.takvim }, { ad: 'Pazar', v: x => x.pazar }, { ad: 'Resmî / dini tatil', v: x => x.resmi }, { ad: 'Manuel tatil', v: x => x.manuel }, { ad: 'Yardım günü', v: x => x.acik }, { ad: 'Hedef', v: x => x.hedef },
    { ad: 'Devirle kota', v: x => x.no > s.sonAy + 1 ? null : x.kota, e: x => say(x.kota), h: x => x.no > s.sonAy + 1 ? '' : say(x.kota) },
    { ad: 'Verilen', v: x => x.girilen ? x.verilen : null, e: x => say(x.verilen), h: x => x.girilen ? say(x.verilen) : '' },
    { ad: 'Aylık fark', sag: true, v: x => x.girilen ? x.fark : null, e: x => isaret(x.fark), h: x => x.girilen ? fark(x.fark) : '' },
    { ad: 'Kümülatif fark', sag: true, v: x => x.girilen ? x.kum : null, e: x => isaret(x.kum), h: x => x.girilen ? fark(x.kum) : '' },
    { ad: 'Durum', v: x => DURUM[x.durum][1], h: x => rozet(x.durum) }], s.aylar,
  ['Yıl toplamı', ...['takvim', 'pazar', 'resmi', 'manuel', 'acik'].map(k => top(s.aylar, k)), say(s.hedef), '', say(s.verilen), fark(s.verilen - s.beklenen), fark(s.kum), ''], is.ara, is.ciz))];
}

function giris(s, is) {
  const a = s.aylar[G.ay], b = (...x) => h('b', null, ...x);
  return [h('div', { class: 'aysecim', role: 'group', 'aria-label': 'Ay seçimi' }, s.aylar.map(x => h('button', { type: 'button', class: 'ax-suz', id: 'a-' + x.no, 'aria-pressed': String(x.no === G.ay), title: DURUM[x.durum][1], onclick: () => { G.ay = x.no; is.ciz('a-' + x.no); } }, ik(DURUM[x.durum][2]), x.ad))),
  h('section', { class: 'ax-kart' }, h('div', { class: 'ax-kart-bas formbas' }, h('img', { src: '/portal-v127/giyim-performans/logo.png', alt: 'Deniz Feneri', width: 93, height: 56 }), h('h3', null, `${a.ad} ${G.yil}`), rozet(a.durum)),
    h('p', { class: 'hesap' }, `${a.takvim} gün − ${a.pazar} Pazar − ${a.resmi} resmî/dini tatil − ${a.manuel} manuel tatil = `, b(`${a.acik} yardım günü`), `. ${a.acik} × ${Y().hedef} = `, b(`${a.hedef} giyim hedefi`), a.kota > a.hedef && [`, önceki aylardan ${a.kota - a.hedef} açıkla `, b(`${say(a.kota)} kota`)], '.'),
    h('div', { class: 'ax-tablo-alan', tabindex: 0 }, h('table', { class: 'ax-tablo girisler' }, h('thead', null, h('tr', null, ['Hafta', 'Yardım günü', 'Hedef', 'Verilen giyim', 'Fark'].map((x, i) => h('th', { scope: 'col', class: i === 4 && 'sag' }, x)))),
      h('tbody', null, a.haftalar.map(w => h('tr', null, h('td', null, b(`${w.no}. hafta`), h('small', null, aralik(w)), w.kapali.length > 0 && h('small', { class: 'tatil' }, w.kapali.join(', '))), h('td', null, w.acik), h('td', null, w.hedef),
        h('td', null, h('input', { class: 'ax-kutu', inputmode: 'numeric', maxlength: 5, autocomplete: 'off', id: 'g-' + w.kod, 'data-hafta': w.kod, value: w.verilen ?? '', disabled: !K.yaz, 'aria-invalid': G.hatali.has(w.kod) && 'true', 'aria-label': `${w.no}. hafta verilen giyim`, placeholder: 'Sayı' })), h('td', { class: 'sag' }, w.verilen === null ? '' : fark(w.fark))))),
      h('tfoot', null, h('tr', null, ['Ay toplamı', a.acik, a.hedef, a.girilen ? say(a.verilen) : '–', a.girilen ? fark(a.fark) : ''].map((x, i) => h('td', { class: i === 4 && 'sag' }, x)))))),
    h('p', { class: 'ax-not' }, 'Sayıyı yazıp Enter’a basın; kaydedilir, ay toplamı ve yönetim paneli kendiliğinden güncellenir. Girişi silmek için kutuyu boşaltın. Haftalar Pazartesi başlar, ay sınırında bölünür.'))];
}

function hafta(s, is) {
  const a = s.aylar[G.ay], var_ = a.girilen > 0;
  return [h('div', { class: 'kpiler dort' },
    kart('Ay hedefi', say(a.hedef), `${a.acik} yardım günü × ${Y().hedef} giyim`),
    kart('Verilen giyim', var_ ? say(a.verilen) : '–', var_ ? `Ay hedefine göre ${oran(a.verilen, a.hedef)}` : 'Henüz giriş yok'),
    kart('Aylık fark', var_ ? isaret(a.fark) : '–', 'Girişi yapılan haftalara göre', !var_ || !a.fark ? '' : a.fark < 0 ? 'kotu' : 'iyi'),
    kart('Girişi yapılan hafta', `${a.girilen} / ${a.haftalar.length}`, DURUM[a.durum][1])),
  h('section', { class: 'ax-kart' }, h('div', { class: 'ax-kart-bas' }, h('h3', null, `${a.ad} ${G.yil} haftalık hareketleri`), dugme('kucuk', 'kalem', 'Bu ayın girişini aç', { onclick: () => is.git('giris', a.no) })),
    tablo('hafta', '', [
      { ad: 'Hafta', v: x => x.no, e: x => x.no + '. hafta', h: x => h('b', null, x.no + '. hafta') },
      { ad: 'Tarih', v: x => x.bas, e: aralik, h: x => [aralik(x), x.kapali.length > 0 && h('small', { class: 'tatil' }, x.kapali.join(', '))] },
      { ad: 'Yardım günü', v: x => x.acik }, { ad: 'Hedef', v: x => x.hedef },
      { ad: 'Verilen', v: x => x.verilen, h: x => x.verilen === null ? h('span', { class: 'soluk' }, x.acik ? 'Girilmedi' : 'Kapalı hafta') : say(x.verilen) },
      { ad: 'Gerçekleşme', v: x => x.verilen === null || !x.hedef ? null : x.verilen / x.hedef, e: x => oran(x.verilen, x.hedef), h: x => x.verilen === null ? '' : x.hedef ? h('span', { class: 'satirici' }, cubuk(x.verilen, x.hedef), oran(x.verilen, x.hedef)) : '–' },
      { ad: 'Fark', sag: true, v: x => x.verilen === null ? null : x.fark, e: x => isaret(x.fark), h: x => x.verilen === null ? '' : fark(x.fark) }], a.haftalar,
    ['Ay toplamı', '', a.acik, a.hedef, var_ ? say(a.verilen) : '–', var_ ? oran(a.verilen, a.hedef) : '', var_ ? fark(a.fark) : ''], is.ara, is.ciz))];
}

const alan = (ad, kutu, sinif = '') => h('label', { class: 'ax-alan ' + sinif }, h('span', { class: 'ax-etiket' }, ad), kutu);
const secenek = (deger, ad, secili) => h('option', { value: deger, selected: secili }, ad);
function tatil(s, is) {
  const y = Y(), sinir = { type: 'date', class: 'ax-kutu', 'data-tatil': true, min: y.yil + '-01-01', max: y.yil + '-12-31' }, dusen = new Set();
  /* tur: bu listenin düşürdüğü gün türü. Aynı gün yalnız bir kayıtta "düşülür" görünür. */
  const etki = (x, tur) => { const g = s.gunTuru(x.t); if (g === 'pazar') return ['', 'Pazar, ek düşüm yok']; if (g !== tur || (x.yarim && y.arefe)) return tur === 'manuel' ? ['', 'Zaten tatil'] : ['yeni', 'Yardım var, düşülmez']; if (dusen.has(x.t)) return ['', 'Aynı gün, bir kez düşülür']; dusen.add(x.t); return ['bekleyen', '1 gün düşülür']; };
  const r = (y.resmi || tatilListesi(y)).map((k, i) => ({ ...k, i, id: 'resmi', e: etki(k, 'resmi') })), m = y.kapali.map((k, i) => ({ ...k, i, id: 'kapali', e: etki(k, 'manuel') }));
  const acik = x => G.duz && G.duz.id === x.id && G.duz.i === x.i, SURE = x => x.yarim ? 'Yarım gün' : 'Tam gün';
  const kaydet = e => is.mesgul(e.currentTarget, () => is.tatilKaydet());
  const SUT = ad => [{ ad: 'Tarih', v: x => x.t, e: x => AY[Number(x.t.slice(5, 7)) - 1], h: x => acik(x) ? h('input', { ...sinir, id: 'dt', value: x.t, 'aria-label': 'Tarih' }) : tam(x.t) }, { ad: 'Gün', v: x => (haftaGunu(x.t) + 6) % 7, e: x => GUN[haftaGunu(x.t)], h: x => GUN[haftaGunu(x.t)] },
    { ad, ara: true, v: x => x.ad, h: x => acik(x) ? h('input', { class: 'ax-kutu', id: 'da', maxlength: 80, value: x.ad, 'aria-label': ad }) : x.ad }];
  const SON = [{ ad: 'Hesaba etkisi', v: x => x.e[1], h: x => h('span', { class: 'ax-rozet ' + x.e[0] }, x.e[1]) }, ...(K.yaz ? [{ ad: 'İşlem', duz: true, gizli: true, h: x => h('span', { class: 'islem' + (acik(x) ? ' duzen' : '') }, acik(x)
    ? [dugme('ana kucuk', 'onay', 'Kaydet', { id: 'dk', onclick: kaydet }), dugme('kucuk', 'kapat', 'Vazgeç', { onclick: () => { G.duz = null; is.ciz(`dz-${x.id}-${x.i}`, true); } })]
    : [dugme('kucuk', 'kalem', 'Değiştir', { id: `dz-${x.id}-${x.i}`, onclick: () => { G.duz = { id: x.id, i: x.i }; is.ciz('da'); } }), dugme('sil kucuk', 'sil', 'Sil', { onclick: () => is.tatilSil(x) })]) }] : [])];
  const form = (id, yer) => K.yaz && h('form', { id: id + 'form', class: 'satir', onsubmit: e => { e.preventDefault(); is.mesgul(e.submitter || e.target.querySelector('button'), () => is.tatilEkle(id)); } },
    alan('Tarih', h('input', { ...sinir, id: id + '-t', required: true })), alan('Açıklama', h('input', { class: 'ax-kutu', id: id + '-a', maxlength: 80, placeholder: yer, required: true }), 'genis'),
    id === 'resmi' && alan('Süre', h('select', { class: 'ax-kutu', id: 'resmi-s' }, secenek(0, 'Tam gün'), secenek(1, 'Yarım gün'))), h('button', { class: 'ax-dugme' + (id === 'kapali' ? ' ana' : '') }, ik('arti'), 'Tatil ekle'));
  return [h('section', { class: 'ax-kart' }, h('div', { class: 'yilbas' }, h('label', { class: 'yilsec' }, h('span', { class: 'gizli' }, 'Tatil yılı'), h('select', { id: 'tyil', onchange: e => is.yil(Number(e.target.value), 'tyil') }, yilNo().map(k => secenek(k, String(k), k === y.yil))), ik('asagi')),
    h('div', null, h('h3', null, 'resmî ve dini tatilleri'), h('p', null, `${r.filter(x => x.e[1] === '1 gün düşülür').length} gün hedeften düşülüyor · ${y.resmi ? 'Liste elle değiştirildi' : 'Kendiliğinden hazırlanan liste'}`)), y.resmi && K.yaz && dugme('kucuk', 'geri', 'İlk listeye dön', { id: 'resmisifir', onclick: is.resmiSifirla })),
  form('resmi', 'Örneğin ek bayram tatili'), tablo('resmi', 'tatiller', [...SUT('Tatil'), { ad: 'Süre', v: SURE, h: x => acik(x) ? h('select', { class: 'ax-kutu', id: 'ds', 'aria-label': 'Süre' }, secenek(0, 'Tam gün'), secenek(1, 'Yarım gün', x.yarim)) : SURE(x) }, ...SON], r, null, is.ara, is.ciz)),
  h('section', { class: 'ax-kart' }, h('div', { class: 'ax-kart-bas' }, h('h3', null, 'Kurumun kapalı olduğu günler')), form('kapali', 'Örneğin idari izin'),
    m.length ? tablo('kapali', 'tatiller', [...SUT('Açıklama'), ...SON], m, null, is.ara, is.ciz) : h('p', { class: 'ax-not' }, 'Henüz kapalı gün eklenmedi. Eklenen gün o ayın ve haftanın hedefinden düşülür.'))];
}

function yillar(_, is) {
  const l = yilNo().reverse(), yeni = l.length ? l[0] + 1 : 2027, b = BAYRAM[yeni] || ['', ''];
  const tarih = (ad, id, deger, son) => alan(ad, h('input', { type: 'date', class: 'ax-kutu', 'data-tatil': true, id, required: true, min: yeni + '-01-02', max: `${yeni}-12-${son}`, value: deger }));
  return [l.length > 0 && h('section', { class: 'ax-kart' }, h('div', { class: 'ax-kart-bas' }, h('h3', null, 'Açık takip yılları')), l.map(n => { const y = K.yillar[n], s = H(n); return h('div', { class: 'yil' }, h('b', null, n), h('span', null, `${say(s.verilen)} / ${say(s.hedef)} giyim, fark `, fark(s.kum)),
    alan('Günlük hedef', h('input', { class: 'ax-kutu', id: 'yh-' + n, 'data-yh': n, inputmode: 'numeric', maxlength: 3, value: y.hedef, disabled: !K.yaz })),
    alan('Arefede yardım var mı?', h('select', { class: 'ax-kutu', id: 'ya-' + n, 'data-ya': n, disabled: !K.yaz }, secenek(1, 'Evet', y.arefe), secenek(0, 'Hayır', !y.arefe))),
    dugme('', 'ok', 'Bu yıla geç', { onclick: () => is.yil(n, null, 'panel') })); }), h('p', { class: 'ax-not' }, 'Bir yılın günlük hedefi ve arefe kuralı yalnız o yılı etkiler.')),
  K.yaz && h('section', { class: 'ax-kart' }, h('div', { class: 'ax-kart-bas' }, h('h3', null, 'Yeni takip yılı aç: ' + yeni)),
    h('form', { id: 'yilform', class: 'satir', onsubmit: e => { e.preventDefault(); is.mesgul(e.submitter || e.target.querySelector('button'), () => is.yilAc(yeni)); } }, tarih('Ramazan Bayramı 1. gün', 'yr', b[0], 29), tarih('Kurban Bayramı 1. gün', 'yk', b[1], 28),
      alan('Günlük hedef', h('input', { class: 'ax-kutu', id: 'yg', inputmode: 'numeric', maxlength: 3, value: 9, required: true })), h('button', { class: 'ax-dugme ana' }, ik('arti'), yeni + ' yılını aç')),
    h('p', { class: 'ax-not' }, 'Bayram tarihleri öneridir. Yılı açmadan önce Diyanet takviminden doğrulayın. Yeni yıl sıfırdan başlar; önceki yılın açığı devretmez ve önceki yıllar değişmez.')),
  !l.length && !K.yaz && h('p', { class: 'ax-not' }, 'Henüz takip yılı açılmadı.')];
}

function ayarlar(_, is) {
  const secim = (k, ad, diger) => h('fieldset', { class: 'renkler', disabled: !K.yaz }, h('legend', null, ad), Object.entries(RENK).map(([r, isim]) => { const dolu = r === K.renk[diger]; return h('label', { class: 'renk', title: dolu ? 'Diğer sütunda kullanılıyor' : isim }, h('input', { type: 'radio', name: 'renk-' + k, id: `r-${k}-${r.slice(1)}`, 'data-renk': k, value: r, checked: r === K.renk[k], disabled: dolu }), h('i', { stil: { background: r } }), isim); }));
  const ilk = Object.keys(ILK_RENK).every(k => K.renk[k] === ILK_RENK[k]), ornek = (v, sinif) => h('span', { stil: { height: v + '%' } }, h('i', { class: sinif }));
  return [h('section', { class: 'ax-kart' }, h('div', { class: 'ax-kart-bas' }, h('h3', null, 'Grafik renkleri'), K.yaz && !ilk && dugme('kucuk', 'geri', 'İlk renklere dön', { id: 'renkilk', onclick: () => is.renk(ILK_RENK, 'r-hedef-' + ILK_RENK.hedef.slice(1)) })),
    h('div', { class: 'renkduzen' }, h('div', null, secim('hedef', 'Hedef sütunu', 'verilen'), secim('verilen', 'Verilen sütunu', 'hedef')),
      h('div', { class: 'renkornek', role: 'img', 'aria-label': 'Seçilen renklerle örnek grafik' }, h('div', { class: 'gosterge' }, h('span', null, h('i', { class: 'h' }), 'Hedef'), h('span', null, h('i', { class: 'v' }), 'Verilen')), h('div', { class: 'ornekler' }, [[80, 64], [92, 88], [74, 78]].map(([a, b]) => h('span', { class: 'sutun' }, ornek(a, 'h'), ornek(b, 'v')))))),
    h('p', { class: 'ax-not' }, 'Seçtiğiniz renk hemen kaydedilir ve herkesin Yönetim Paneli grafiğinde görünür.'))];
}
export const EKRAN = { panel, giris, hafta, tatil, yillar, ayarlar };
