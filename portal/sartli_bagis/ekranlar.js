// EXA-137: dokuz sayfa ve bağış raporu. Her işlev düğüm döndürür; geçiş ve iletiler `is` nesnesinden gelir (ana.js).
import { h, ik, dugme, bag, nf, tl, gun, bugun, kurus, kucuk, buyuk, sirala, sayi, K, DUR, cikislar, verilen, kalan, durum, yaz, alinan, sartAd, sartlar, kaydet, sil, denetle, aktar, indir } from './temel.js';
import { oku, paketle } from './excel.js';
import { ORNEK } from './ornek.js';
import { aramaKutusu } from './arama.js';

export const SAYFA = { genel: ['Genel bakış', 'genel'], bagislar: ['Şartlı bağışlar', 'liste'], bagiscilar: ['Bağışçılar', 'kisi'], giris: ['Bağış girişi', 'ekle'], ver: ['Aileye ver', 'ver'], verilenler: ['Ailelere verilenler', 'aileler'], belge: ['Belge takibi', 'zincir'], aktar: ["Excel'den aktar", 'aktar'], tanim: ['Tanımlar ve ayarlar', 'ayar'] };
const TUR = { nakit: ['Nakit para', 'nakit'], kart: ['Alışveriş kartı', 'kart'] };
/* Süzme ve sıralama, sayfalar arasında gezerken korunur */
const S = { q: '', kisi: '', kq: '', kdur: '', ktur: '', tur: '', sart: '', durum: '', bq: '', bas: '', son: '', ak: 'bagis' }, SIRA = {};
const suzgec = ek => Object.assign(S, { q: '', kisi: '', tur: '', sart: '', durum: '' }, ek);
const bagislar = () => [...K.bagis.values()], topla = (l, f) => kurus(l.reduce((t, x) => t + f(x), 0));
const baslik = (simge, ad, ...dug) => h('div', { class: 'bas' }, h('h1', null, ik(simge), ad), dug);
const alt = (simge, ad) => h('h2', null, ik(simge), ad);
const etiket = d => h('span', { class: 'etiket ' + d }, ik(d), DUR[d]);
const verDugme = (is, x) => K.yaz && dugme('', 'ver', 'Aileye ver', () => is.git('ver', x));
const girisDugme = is => K.yaz && dugme('ana', 'ekle', 'Bağış girişi', () => is.git('giris'));
/* Kayıt bu arada değişti ya da silindi: ekran güncel hâliyle yeniden çizilir, eski bilgiler üstüne yazılmaz */
function cakisma(is, e) { if (![404, 409].includes(e.kod)) return false; is.ciz(); is.hata(e.message); return true; }
const surum = x => x ? { version: x.version } : {};
async function calis(b, is, f) { if (b) b.disabled = true; try { return await f(); } catch (e) { cakisma(is, e) || is.hata(e.message); } finally { if (b) b.disabled = false; } }
const indirme = (is, simge, ad, yol, govde) => dugme('', simge, ad, e => calis(e.currentTarget, is, () => indir(yol, govde && govde())));

/* Tablo. sut: {k, ad, v: sıralama değeri, h: hücre, sag, bas: satır başlığı, suz: süzgece götür, etkin}. Çok kayıtta 200'er satır gösterilir. */
function tablo(id, sut, satirlar, bos, { ilk = 200, satir } = {}) {
  const kap = h('div', { class: 'tablo', tabindex: 0 }); let n = ilk;
  function ciz(odak) {
    const l = satirlar(), [k, yon] = SIRA[id] || [], c = k && sut.find(x => x.k === k);
    if (!l.length) { kap.replaceChildren(h('p', { class: 'bosluk' }, ik('ara'), bos)); return; }
    const s = c ? l.map(x => [c.v(x), x]).sort((a, b) => yon * sirala(a[0], b[0])).map(x => x[1]) : l;
    kap.replaceChildren(h('table', { class: 'ax-tablo' }, h('thead', null, h('tr', null, sut.map(c => {
      if (!c.k) return h('th', { scope: 'col' }, c.simge && ik(c.simge), c.ad);
      const on = c.k === k; return h('th', { scope: 'col', class: c.sag && 'sag', 'aria-sort': on && (yon > 0 ? 'ascending' : 'descending') }, c.ad + ' ',
        h('button', { type: 'button', class: 'bd' + (on ? ' etkin' : ''), id: `s-${id}-${c.k}`, 'aria-label': `${c.ad} sütununa göre sırala`, title: 'Sırala', onclick: () => { SIRA[id] = [c.k, on ? -yon : 1]; ciz(`s-${id}-${c.k}`); } }, ik('sirala')),
        c.suz && h('button', { type: 'button', class: 'bd' + (c.etkin() ? ' etkin' : ''), 'aria-label': `${c.ad} sütununu filtrele`, title: 'Filtrele', onclick: () => { const e = document.querySelector(c.suz); e.ac ? e.ac() : e.focus(); } }, ik('huni')));
    }))), h('tbody', null, s.slice(0, n).flatMap(x => satir ? satir(x) : h('tr', null, sut.map(c => c.bas ? h('th', { scope: 'row' }, c.h(x)) : h('td', { class: c.sag && 'sag' }, c.h(x))))))),
    s.length > n && h('div', { class: 'dahasi' }, dugme('', 'asagi', `Daha fazla göster (${nf(s.length - n)} kayıt daha)`, () => { n += 200; ciz(); })) || '');
    if (odak) document.getElementById(odak).focus();
  }
  ciz(); return [kap, ciz];
}

/* Açılır kutunun oku da kütüphanedeki SVG simgedir; tarayıcının kendi oku gizlenir */
const oklu = kutu => kutu.tagName === 'SELECT' ? h('div', { class: 'acilir' }, kutu, ik('asagi')) : kutu;
/* Alan: etiket, kutu ve altındaki açıklama ya da hata */
function alan(id, simge, ad, kutu, not = '') {
  const m = h('small', { id: id + '-h' }, not); kutu.id = id; kutu.setAttribute('aria-describedby', id + '-h');
  const hata = x => { m.textContent = x || not; m.classList.toggle('hata', !!x); x ? kutu.setAttribute('aria-invalid', 'true') : kutu.removeAttribute('aria-invalid'); };
  kutu.addEventListener('input', () => hata('')); return { e: h('div', { class: 'alan' }, h('label', { for: id }, ik(simge), ad), oklu(kutu), m), kutu, hata, not: x => { not = x; hata(''); } };
}
const girdi = (v, oz) => { const e = h('input', { class: 'ax-kutu', type: 'text', autocomplete: 'off', ...oz }); e.value = v ?? ''; return e; };
const secim = (v, ilk, L, oz) => { const e = h('select', { class: 'ax-kutu', ...oz }, h('option', { value: '' }, ilk), L.map(([k, ad]) => h('option', { value: k }, ad))); e.value = v || ''; return e; };
const suzAlan = (id, simge, ad, kutu) => h('div', { class: 'alan' }, h('label', { for: id }, ik(simge), ad), (kutu.id = id, oklu(kutu)));
/* Hataları gösterir, ilk hatalı kutuya götürür; hata varsa true */
function hatalar(A, H) { const k = Object.keys(A).filter(x => { A[x].hata(H[x]); return H[x]; }); if (k.length) A[k[0]].kutu.focus(); return k.length > 0; }
/* Sunucunun hatası, ilgili kutunun altında; kutusu yoksa üstte */
function sunucuHatasi(A, is, e) { if (e.alan && A[e.alan]) { A[e.alan].hata(e.message); A[e.alan].kutu.focus(); } else is.hata(e.message); }
const sureli = f => { let is_ = false; return async e => { e.preventDefault(); if (is_) return; is_ = true; const b = e.target.querySelector('[type=submit]'); b.disabled = true; try { await f(e); } finally { is_ = false; b.disabled = false; } }; };

/* ---- Genel bakış ---- */
function genel(_, is) {
  const B = bagislar();
  const ozet = Object.entries(TUR).map(([t, [ad, simge]]) => {
    const l = B.filter(b => b.tur === t), kart = t === 'kart', a = topla(l, b => b.miktar), v = topla(l, b => verilen(b)), aT = topla(l, b => b.miktar * b.birim), vT = topla(l, b => verilen(b) * b.birim), y = (n, m) => kart ? `${nf(n)} kart, ${tl(m)}` : tl(m);
    return h('section', { class: 'ax-kart' }, alt(simge, ad), h('div', { class: 'buyuk' }, h('b', null, kart ? nf(kurus(a - v)) + ' kart' : tl(kurus(aT - vT))), h('span', null, 'kaldı' + (kart ? ', değeri ' + tl(kurus(aT - vT)) : ''))),
      h('progress', { class: 'cubuk', max: aT || 1, value: vT, 'aria-label': `${ad}: verilen bölüm` }), h('div', { class: 'iki' }, h('span', null, 'Verilen ' + y(v, vT)), h('span', null, 'Alınan ' + y(a, aT))));
  });
  const sart = [...new Set(B.map(b => b.sart))].map(i => { const l = B.filter(b => b.sart === i), t = (tur, f) => { const m = l.filter(b => b.tur === tur); return m.length ? topla(m, f) : null; }; return { i, ad: sartAd(i), na: t('nakit', b => b.miktar), nk: t('nakit', b => kalan(b)), ka: t('kart', b => b.miktar), kk: t('kart', b => kalan(b)) }; }).sort((a, b) => sirala(a.ad, b.ad));
  const s = (k, ad, f, koyu) => ({ k, ad, sag: true, v: x => x[k] ?? -1, h: x => x[k] === null ? 'Yok' : koyu ? h('strong', null, f(x[k])) : f(x[k]) }), kart = n => nf(n) + ' kart';
  return [baslik('genel', 'Genel bakış', verDugme(is), girisDugme(is)), h('div', { class: 'izgara' }, ozet), alt('kismen', 'Bağışların durumu'),
    h('div', { class: 'sayac' }, Object.entries(DUR).map(([k, ad]) => h('button', { type: 'button', class: 'kutu ' + k, onclick: () => { suzgec({ durum: k }); is.git('bagislar'); } }, ik(k), h('b', null, nf(B.filter(b => durum(b) === k).length)), ad))),
    alt('sart', 'Şarta göre kalan'), tablo('sart', [{ k: 'ad', ad: 'Bağışın şartı', bas: true, v: x => x.ad, h: x => bag('sart', x.ad, () => { suzgec({ sart: x.i }); is.git('bagislar'); }) }, s('na', 'Nakit alınan', tl), s('nk', 'Nakit kalan', tl, true), s('ka', 'Kart alınan', kart), s('kk', 'Kart kalan', kart, true)], () => sart, 'Henüz bağış girilmedi.')[0],
    alt('aileler', 'Son verilenler'), hareketler([...K.cikis.values()], is, 'Henüz bir aileye verilmedi.', 5)];
}

/* ---- Şartlı bağışlar ---- */
function liste(_, is) {
  const tur = secim(S.tur, 'Tümü', Object.entries(TUR).map(([k, x]) => [k, x[0]])), kul = new Set(bagislar().map(b => b.sart)), sart = secim(S.sart, 'Tümü', sartlar().filter(x => kul.has(x.id)).map(x => [x.id, x.ad])), dz = h('div', { class: 'ax-suzme suzme', id: 'durumlar', role: 'group', 'aria-label': 'Verilme durumu' });
  S.sart = sart.value;
  const temel = () => { const a = kucuk(S.q.trim()); return bagislar().filter(b => (!S.tur || b.tur === S.tur) && (!S.sart || b.sart === S.sart) && (S.kisi ? kucuk(b.bId) === S.kisi : !a || kucuk([b.no, b.bId, b.bAd].join(' ')).includes(a))).sort((x, y) => y.tarih.localeCompare(x.tarih) || sirala(y.no, x.no)); };
  const gorunen = () => temel().filter(b => !S.durum || durum(b) === S.durum);  // tablo ve arama paneli aynı listeyi gösterir
  const d0 = Object.keys(DUR), ara = { suz: '#ara-d', etkin: () => !!S.q }, dur = { suz: '#durumlar button', etkin: () => !!S.durum };
  const [t, ciz] = tablo('liste', [
    { k: 'no', ad: 'Belge no', bas: true, v: b => b.no, h: b => [b.no, h('div', null, gun(b.tarih))], ...ara }, { k: 'bAd', ad: 'Bağışçı', v: b => b.bAd, h: b => [b.bAd, h('div', null, b.bId)], ...ara }, { k: 'sart', ad: 'Şartı', v: b => sartAd(b.sart), h: b => sartAd(b.sart), suz: '#fsart', etkin: () => !!S.sart },
    { k: 'alinan', ad: 'Alınan', sag: true, v: b => b.miktar * b.birim, h: b => [alinan(b), h('div', null, b.tur === 'kart' ? 'Toplam ' + tl(kurus(b.miktar * b.birim)) : 'Nakit para')], suz: '#tur', etkin: () => !!S.tur },
    { k: 'kalan', ad: 'Kalan', sag: true, v: b => kalan(b) * b.birim, h: b => [h('strong', null, yaz(b, kalan(b))), b.tur === 'kart' && h('div', null, tl(kurus(kalan(b) * b.birim)))], ...dur }, { k: 'durum', ad: 'Durum', v: b => d0.indexOf(durum(b)), h: b => etiket(durum(b)), ...dur },
    { ad: 'İşlem', simge: 'kalem', h: b => h('div', { class: 'islem' }, bag('rapor', 'Rapor', () => is.git('rapor', b.id), { 'aria-label': `${b.no} numaralı bağışın raporunu aç` }), K.yaz && kalan(b) > 0 && bag('ver', 'Aileye ver', () => is.git('ver', b.id), { 'aria-label': `${b.no} numaralı bağıştan aileye ver` })) }],
  () => gorunen(), K.bagis.size ? 'Bu aramaya uyan bağış yok. Aramayı veya filtreleri değiştir.' : 'Henüz bağış girilmedi.');
  const durumlar = odak => { const l = temel(); dz.replaceChildren(...[['', 'Tümü', 'liste'], ...Object.entries(DUR).map(([k, ad]) => [k, ad, k])].map(([k, ad, i]) => h('button', { type: 'button', class: 'ax-suz', 'aria-pressed': String(S.durum === k), onclick: () => { S.durum = k; durumlar(k); ciz(); } }, ik(i), `${ad} (${nf(l.filter(b => !k || durum(b) === k).length)})`))); if (odak !== undefined) dz.querySelector('[aria-pressed=true]').focus(); };
  const degis = () => { S.tur = tur.value; S.sart = sart.value; durumlar(); ciz(); };
  const q = aramaKutusu('ara', S.q, { ad: 'Belge no, bağışçı ID veya adı', degis: v => { S.q = v; S.kisi = ''; degis(); }, kayitlar: n => { const l = gorunen(); return { n: l.length, l: l.slice(0, n).map(b => ({ ad: `${b.no}, ${b.bAd}`, ek: gun(b.tarih), q: b.no })) }; } });
  tur.addEventListener('change', degis); sart.addEventListener('change', degis); durumlar();
  return [baslik('liste', 'Şartlı bağışlar', K.yaz && dugme('', 'aktar', "Excel'den aktar", () => is.git('aktar')), verDugme(is), girisDugme(is)), h('div', { class: 'suz' }, suzAlan('tur', 'huni', 'Tür', tur), suzAlan('fsart', 'sart', 'Bağışın şartı', sart)), h('div', { class: 'suzsatir' }, dz, q), t];
}

/* ---- Bağışçılar: her bağışçı tek satır (SBT-K23) ---- */
function bagiscilar(_, is) {
  const grup = new Map(); for (const b of bagislar().sort((x, y) => y.tarih.localeCompare(x.tarih) || sirala(y.no, x.no))) { const a = kucuk(b.bId), l = grup.get(a); if (l) l.push(b); else grup.set(a, [b]); }
  const t = (l, tur, f) => { const m = l.filter(b => b.tur === tur); return m.length ? topla(m, f) : null; };
  // Kutu seçiliyse yalnız o türün bağışları sayılır ve yalnız o türün sütunları görünür
  const satir = (a, hep, l) => ({ a, l, id: hep[0].bId, ad: hep[0].bAd, n: l.length, yok: l.filter(b => durum(b) === 'yok').length, na: t(l, 'nakit', b => b.miktar), nk: t(l, 'nakit', b => kalan(b)), ka: t(l, 'kart', b => b.miktar), kk: t(l, 'kart', b => kalan(b)) });
  const arali = tur => { const s = kucuk(S.kq.trim()); return [...grup].filter(([, l]) => !s || l.some(b => kucuk(b.bId + ' ' + b.bAd).includes(s))).map(([a, l]) => satir(a, l, l.filter(b => !tur || b.tur === tur))).filter(x => x.n).sort((x, y) => sirala(x.ad, y.ad) || sirala(x.id, y.id)); };
  const dz = h('div', { class: 'ax-suzme suzme', id: 'kdurum', role: 'group', 'aria-label': 'Dağıtım durumu' }), kz = h('div', { class: 'turkutular', id: 'ktur', role: 'group', 'aria-label': 'Bağış türü' });
  const uyan = (x, k) => !k || x.yok > 0, ara = { suz: '#kara-d', etkin: () => !!S.kq }, dur = { suz: '#kdurum button', etkin: () => !!S.kdur }, git = (x, ek) => { suzgec({ q: x.id, kisi: x.a, tur: S.ktur, ...ek }); is.git('bagislar'); };
  const s = (k, ad, f, koyu) => ({ k, ad, sag: true, v: x => x[k] ?? -1, h: x => x[k] === null ? 'Yok' : koyu ? h('strong', null, f(x[k])) : f(x[k]) }), kart = n => nf(n) + ' kart', sut = [];
  const sutunlar = () => sut.splice(0, sut.length, { k: 'ad', ad: 'Bağışçı', bas: true, v: x => x.ad, h: x => [bag('kisi', x.ad, () => git(x), { 'aria-label': `${x.ad} bağışlarını göster` }), h('div', null, x.id)], ...ara }, s('n', 'Bağış sayısı', nf),
    { ...s('yok', 'Verilmedi', nf), ...dur, h: x => x.yok ? bag('yok', nf(x.yok), () => git(x, { durum: 'yok' }), { 'aria-label': `${x.ad}: verilmemiş ${x.yok} bağışı göster` }, 'kr') : '0' },
    ...(S.ktur === 'kart' ? [] : [s('na', 'Nakit alınan', tl), s('nk', 'Nakit kalan', tl, true)]), ...(S.ktur === 'nakit' ? [] : [s('ka', 'Kart alınan', kart), s('kk', 'Kart kalan', kart, true)]));
  const gorunen = () => arali(S.ktur).filter(x => uyan(x, S.kdur));
  sutunlar(); const [tb, ciz] = tablo('kisi', sut, () => gorunen(), grup.size ? 'Bu aramaya uyan bağışçı yok. Aramayı veya filtreyi değiştir.' : 'Henüz bağış girilmedi.');
  const dugmeler = odak => { const l = arali(S.ktur); dz.replaceChildren(...[['', 'Tümü', 'liste'], ['yok', 'Verilmemiş bağışı olanlar', 'yok']].map(([k, ad, i]) => h('button', { type: 'button', class: 'ax-suz', 'aria-pressed': String(S.kdur === k), onclick: () => { S.kdur = k; dugmeler(true); ciz(); } }, ik(i), `${ad} (${nf(l.filter(x => uyan(x, k)).length)})`))); if (odak) dz.querySelector('[aria-pressed=true]').focus(); };
  const kutular = odak => {
    kz.replaceChildren(...Object.entries(TUR).map(([k, [ad, simge]]) => {
      const B = arali(k).flatMap(x => x.l), kl = topla(B, b => kalan(b));
      return h('button', { type: 'button', class: 'turkutu', id: 'ktur-' + k, 'aria-pressed': String(S.ktur === k), title: S.ktur === k ? 'Filtreyi kaldır' : `Yalnız ${ad.toLocaleLowerCase('tr')} bağışlarını göster`, onclick: () => { S.ktur = S.ktur === k ? '' : k; sutunlar(); kutular('ktur-' + k); dugmeler(); ciz(); } },
        ik(simge), h('span', null, ad, h('span', { class: 'deger' }, h('b', null, k === 'kart' ? kart(kl) : tl(kl)), ' kaldı')));
    }));
    if (odak) document.getElementById(odak).focus();
  };
  kutular(); dugmeler();
  const q = aramaKutusu('kara', S.kq, { ad: 'Bağışçı ID veya adı', degis: v => { S.kq = v; kutular(); dugmeler(); ciz(); }, kayitlar: n => { const l = gorunen(); return { n: l.length, l: l.slice(0, n).map(x => ({ ad: x.ad, ek: x.id, q: x.id })) }; } });
  return [baslik('kisi', 'Bağışçılar', girisDugme(is)), kz, h('div', { class: 'suzsatir' }, dz, q), tb];
}

/* ---- Bağış girişi ve düzeltme ---- */
function giris(id, is) {
  const eski = K.bagis.get(id); if (id && !eski) return yokSayfa(is);
  let cik = eski ? cikislar(eski) : []; const kart0 = eski && eski.tur === 'kart', yeni = eski ? eski.id : crypto.randomUUID(); let tur = eski ? eski.tur : 'nakit', onay = false;
  const p = n => n === undefined ? '' : n.toLocaleString('tr-TR', { maximumFractionDigits: 2 });
  const sl = sartlar().filter(x => x.aktif || eski && x.id === eski.sart);
  const A = { tarih: alan('g-tarih', 'takvim', 'Tarih', girdi(eski ? eski.tarih : bugun(), { type: 'date' })), no: alan('g-no', 'belge', 'Belge numarası', girdi(eski && eski.no, { maxlength: 40 })),
    bId: alan('g-bId', 'kimlik', 'Bağışçı ID', girdi(eski && eski.bId, { maxlength: 40 }), 'Kayıtlı ID yazılınca ad kendiliğinden gelir.'), bAd: alan('g-bAd', 'kisi', 'Bağışçı adı', girdi(eski && eski.bAd, { maxlength: 120 })),
    adet: alan('g-adet', 'kart', 'Kart adedi', girdi(kart0 ? p(eski.miktar) : '', { inputmode: 'numeric' })), tutar: alan('g-tutar', 'nakit', '', girdi(eski && p(kart0 ? eski.birim : eski.miktar), { inputmode: 'decimal' })),
    sart: alan('g-sart', 'sart', 'Bağışın şartı', secim(eski && eski.sart, 'Şart seç', sl.map(x => [x.id, x.ad])), sl.length ? 'Liste Tanımlar ve ayarlar sayfasından gelir.' : 'Listede şart yok. Önce Tanımlar ve ayarlar sayfasından ekle.') };
  const v = k => A[k].kutu.value.trim(), top = h('b'), hTur = h('p', { class: 'hata', role: 'alert' }), turler = h('div', { class: 'turler', role: 'group', 'aria-label': 'Bağış türü' }), dikkat = h('div'), tus = h('span', null, 'Kaydet');
  const toplam = () => { const t = sayi(v('tutar')), n = tur === 'kart' ? t * sayi(v('adet')) : t; top.textContent = tl(n > 0 ? kurus(n) : 0); };
  const vaz = x => { onay = x; tus.textContent = x ? 'Evet, şartı düzelt' : 'Kaydet'; dikkat.replaceChildren(x ? h('div', { class: 'dikkat', role: 'alert' }, ik('hata'), `Bu bağıştan ailelere ${cik.length} kez verilmiş. Şart ${sartAd(eski.sart)} yerine ${sartAd(v('sart'))} olursa bu kayıtların amacı da ${sartAd(v('sart'))} olur.`) : ''); };
  const turCiz = () => { turler.replaceChildren(...Object.entries(TUR).map(([k, [ad, i]]) => h('button', { type: 'button', class: 'secenek', 'aria-pressed': String(k === tur), onclick: () => { tur = k; hTur.textContent = ''; turCiz(); turler.querySelector('[aria-pressed=true]').focus(); } }, ik(i), ad))); A.adet.e.hidden = tur !== 'kart'; A.tutar.e.querySelector('label').replaceChildren(ik('nakit'), tur === 'kart' ? 'Bir kartın tutarı (TL)' : 'Tutar (TL)'); toplam(); };
  A.bId.kutu.addEventListener('input', () => { const b = v('bId') && bagislar().find(b => buyuk(b.bId) === buyuk(v('bId'))); if (b) { A.bAd.kutu.value = b.bAd; A.bAd.hata(''); } });
  A.sart.kutu.addEventListener('change', () => vaz(false)); for (const k of ['adet', 'tutar']) A[k].kutu.addEventListener('input', toplam); turCiz();
  const gonder = sureli(async () => {
    const H = {}, t = sayi(v('tutar')), n = sayi(v('adet')), kart = tur === 'kart'; hTur.textContent = '';
    for (const k of ['tarih', 'no', 'bId', 'bAd', 'sart']) if (!v(k)) H[k] = 'Bu alanı doldur.';
    if (v('no') && bagislar().some(b => b !== eski && b.id !== yeni && buyuk(b.no) === buyuk(v('no')))) H.no = 'Bu belge numarası daha önce girilmiş.';
    if (!(t > 0)) H.tutar = 'Sıfırdan büyük bir tutar yaz. Örnek: 2.500';
    if (kart && !(n > 0 && Number.isInteger(n))) H.adet = 'Kart sayısını tam sayı yaz. Örnek: 10';
    if (cik.length) {
      const vr = verilen(eski), ilk = cik[0].tarih;
      if (tur !== eski.tur) hTur.textContent = 'Bu bağıştan ailelere verildiği için türü değiştirilemez.';
      else if ((kart ? n : t) < vr) H[kart ? 'adet' : 'tutar'] = `Ailelere ${yaz(eski, vr)} verilmiş. Bundan az olamaz.`;
      if (v('tarih') > ilk) H.tarih = `İlk verme tarihi ${gun(ilk)}. Bağış bundan sonra olamaz.`;
    }
    if (hatalar(A, H) || hTur.textContent) return vaz(false);
    const sartD = cik.length > 0 && v('sart') !== eski.sart; if (sartD && !onay) return vaz(true);
    try {
      const r = await kaydet('bagis', yeni, { ...surum(eski), tur, tarih: v('tarih'), no: v('no'), bId: v('bId'), bAd: v('bAd'), sart: v('sart'), adet: kart ? n : null, tutar: t, sart_onay: onay });
      is.git('rapor', r.id, `Bağış ${eski ? 'düzeltildi' : 'kaydedildi'}: ${v('no')}, ${tl(kurus(kart ? t * n : t))}.` + (sartD ? ` ${cik.length} verilen kaydının amacı da ${sartAd(v('sart'))} oldu.` : ''), r.islem);
    } catch (e) { if (e.alan === 'sart_onay') { cik = cikislar(eski); return vaz(true); } if (eski && cakisma(is, e)) return; vaz(false); if (e.alan === 'tur') hTur.textContent = e.message; else sunucuHatasi(A, is, e); }
  });
  return h('form', { class: 'dar', novalidate: true, onsubmit: gonder }, baslik(eski ? 'kalem' : 'ekle', eski ? 'Bağışı düzelt: ' + eski.no : 'Bağış girişi'), turler, hTur, h('div', { class: 'alanlar' }, ['tarih', 'no', 'bId', 'bAd', 'adet', 'tutar', 'sart'].map(k => A[k].e)), dikkat,
    h('div', { class: 'son' }, h('div', { class: 'toplam' }, ik('nakit'), 'Toplam', top), dugme('', 'carpi', 'Vazgeç', () => eski ? is.git('rapor', eski.id) : is.git('bagislar')), h('button', { type: 'submit', class: 'ax-dugme ana' }, ik('tik'), tus)));
}
const yokSayfa = is => [h('p', { class: 'bosluk' }, ik('ara'), 'Bu kayıt bulunamadı. Silinmiş olabilir.'), dugme('', 'liste', 'Şartlı bağışlara dön', () => is.git('bagislar'))];

/* ---- Aileye verme ve verilen kaydı düzeltme ---- */
const verme = (bagisId, is) => verForm(null, K.bagis.get(bagisId), is);
const verDuzelt = (id, is) => { const c = K.cikis.get(id); return c ? verForm(c, K.bagis.get(c.bagis), is) : yokSayfa(is); };
function verForm(eski, b0, is) {
  const yeni = eski ? eski.id : crypto.randomUUID(), haric = eski && eski.id, acik = i => bagislar().filter(b => b.sart === i && kalan(b, haric) > 0).sort((a, b) => a.tarih.localeCompare(b.tarih) || sirala(a.no, b.no)), amaclar = sartlar().filter(x => x.aktif || acik(x.id).length || b0 && x.id === b0.sart);
  const A = { amac: alan('v-amac', 'sart', 'Yardımın amacı', secim(b0 && b0.sart, 'Amaç seç', amaclar.map(x => [x.id, x.ad])), 'Yalnızca şartı bu amaca uyan bağışlar listelenir.'), no: alan('v-bagis', 'liste', 'Hangi şartlı bağıştan', secim('', '', [])),
    tarih: alan('v-tarih', 'takvim', 'Tarih', girdi(eski ? eski.tarih : bugun(), { type: 'date' })), aId: alan('v-aId', 'kimlik', 'Aile ID', girdi(eski && eski.aId, { maxlength: 40 }), 'Kayıtlı ID yazılınca ad kendiliğinden gelir.'), aAd: alan('v-aAd', 'aileler', 'Aile adı soyadı', girdi(eski && eski.aAd, { maxlength: 120 })),
    miktar: alan('v-miktar', 'nakit', '', girdi(eski && eski.miktar.toLocaleString('tr-TR', { maximumFractionDigits: 2 }), { inputmode: 'decimal' })), makbuz: alan('v-makbuz', 'makbuz', 'Gider makbuzu numarası', girdi(eski && eski.makbuz, { maxlength: 40 })) };
  const v = k => A[k].kutu.value.trim(), secili = () => K.bagis.get(v('no')), kutu = h('div'), sonra = h('dd');
  const hesap = () => { const b = secili(), n = sayi(v('miktar')); if (!b) return; const k = kalan(b, haric); sonra.textContent = n > 0 && n <= k ? yaz(b, kurus(k - n)) : n > k ? 'Yetmiyor' : yaz(b, k); sonra.classList.toggle('hata', n > k); };
  const sec = () => {
    const b = secili(), d = (i, ad, x) => h('div', null, h('dt', null, ik(i), ad), x.nodeType ? x : h('dd', null, x));
    kutu.replaceChildren(b ? h('dl', { class: 'secili' }, d('sart', 'Bağışın şartı', sartAd(b.sart)), d('kisi', 'Bağışçı', b.bAd), d('kalan', 'Kalan', yaz(b, kalan(b, haric))), d('kalan', 'Bu kayıttan sonra', sonra)) : '');
    A.miktar.e.querySelector('label').replaceChildren(ik(b && b.tur === 'kart' ? 'kart' : 'nakit'), b && b.tur === 'kart' ? 'Verilen kart adedi' : 'Verilen tutar (TL)'); A.miktar.not(b && b.tur === 'kart' ? 'Bir kart ' + tl(b.birim) : ''); hesap();
  };
  const doldurB = i => { const am = v('amac'), l = am ? acik(am) : []; A.no.kutu.replaceChildren(h('option', { value: '' }, !am ? 'Önce amacı seç' : l.length ? 'Bağış seç' : 'Uygun bağış yok'), ...l.map(b => h('option', { value: b.id }, `${b.no} · ${b.bAd} · kalan ${yaz(b, kalan(b, haric))}`))); A.no.kutu.disabled = !l.length; A.amac.hata(am && !l.length ? `Şartı ${sartAd(am)} olan ve kalanı bulunan bağış yok. Başka şartlı bağıştan verilemez.` : ''); A.no.kutu.value = l.some(b => b.id === i) ? i : l.length === 1 ? l[0].id : ''; A.no.hata(''); sec(); };
  A.amac.kutu.addEventListener('change', () => doldurB('')); A.no.kutu.addEventListener('change', sec); A.miktar.kutu.addEventListener('input', hesap);
  A.aId.kutu.addEventListener('input', () => { const c = v('aId') && [...K.cikis.values()].find(c => buyuk(c.aId) === buyuk(v('aId'))); if (c) { A.aAd.kutu.value = c.aAd; A.aAd.hata(''); } });
  doldurB(b0 && b0.id);
  const gonder = sureli(async () => {
    const H = {}, b = secili(), n = sayi(v('miktar'));
    if (!v('amac')) H.amac = 'Önce yardımın amacını seç.'; else if (!b) H.no = 'Bağışı seç.';
    for (const k of ['tarih', 'aId', 'aAd', 'makbuz']) if (!v(k)) H[k] = 'Bu alanı doldur.';
    if (b && v('tarih') && v('tarih') < b.tarih) H.tarih = `Bağış ${gun(b.tarih)} tarihinde alındı. Daha önceki bir gün seçilemez.`;
    if (!(n > 0)) H.miktar = 'Sıfırdan büyük bir sayı yaz.'; else if (b && b.tur === 'kart' && !Number.isInteger(n)) H.miktar = 'Kart bölünemez, tam sayı yaz.'; else if (b && n > kalan(b, haric)) H.miktar = `Bu bağıştan en fazla ${yaz(b, kalan(b, haric))} verilebilir.`;
    if (b && v('makbuz') && [...K.cikis.values()].some(c => c.id !== yeni && c.bagis !== b.id && buyuk(c.makbuz) === buyuk(v('makbuz')))) H.makbuz = 'Bu gider makbuzu başka bir bağışa bağlı.';
    if (hatalar(A, H)) return;
    try {
      const r = await kaydet('cikis', yeni, { ...surum(eski), amac: v('amac'), bagis: b.id, tarih: v('tarih'), aId: v('aId'), aAd: v('aAd'), miktar: n, makbuz: v('makbuz') });
      is.git('rapor', b.id, `${v('aAd')} için ${yaz(b, n)} ${eski ? 'olarak düzeltildi' : 'kaydedildi'}. Kalan ${yaz(b, kalan(b))}.`, r.islem);
    } catch (e) { if (eski && cakisma(is, e)) return; sunucuHatasi(A, is, e); hesap(); }
  });
  return h('form', { class: 'dar', novalidate: true, onsubmit: gonder }, baslik(eski ? 'kalem' : 'ver', eski ? 'Verilen kaydı düzelt' : 'Aileye ver'), A.amac.e, A.no.e, kutu, h('div', { class: 'alanlar' }, ['aId', 'aAd', 'miktar', 'tarih', 'makbuz'].map(k => A[k].e)),
    h('div', { class: 'son' }, dugme('', 'carpi', 'Vazgeç', () => b0 ? is.git('rapor', b0.id) : is.git('bagislar')), h('button', { type: 'submit', class: 'ax-dugme ana' }, ik('tik'), 'Kaydet')));
}

/* ---- Verilenler tablosu: genel bakış, rapor ve Ailelere verilenler ---- */
function hareketler(l, is, bos, ilk) {
  const B = c => K.bagis.get(c.bagis); l = l.filter(B).sort((a, b) => b.tarih.localeCompare(a.tarih) || sirala(b.makbuz, a.makbuz)); if (ilk) l = l.slice(0, ilk);
  const islem = c => {
    const kap = h('div', { class: 'islem' }), ad = `${c.aAd}, ${gun(c.tarih)} kaydını`;
    const normal = () => kap.replaceChildren(bag('kalem', 'Düzelt', () => is.git('verilen', c.id), { 'aria-label': ad + ' düzelt' }), bag('sil', 'Sil', () => { kap.replaceChildren(dugme('sil kucuk', 'sil', 'Evet, sil', e => calis(e.currentTarget, is, async () => { const b = B(c), i = await sil('cikis', c), [k, x] = location.hash.slice(1).split('/'); is.git(k || 'genel', x, `${c.aAd} için ${yaz(b, c.miktar)} kaydı silindi, kalana geri eklendi.`, i); }), { 'aria-label': ad + ' silmeyi onayla' }), bag('carpi', 'Vazgeç', normal)); kap.firstChild.focus(); }, { 'aria-label': ad + ' sil' }, 'kr'));
    normal(); return kap;
  };
  return tablo('har', [{ k: 'aAd', ad: 'Aile', bas: true, v: c => c.aAd, h: c => [c.aAd, h('div', null, c.aId)] }, { k: 'tarih', ad: 'Tarih', v: c => c.tarih, h: c => gun(c.tarih) }, { k: 'no', ad: 'Bağış belgesi', v: c => B(c).no, h: c => bag('rapor', B(c).no, () => is.git('rapor', c.bagis), { 'aria-label': `${B(c).no} numaralı bağışın raporunu aç` }) },
    { k: 'sart', ad: 'Bağışın şartı', v: c => sartAd(B(c).sart), h: c => sartAd(B(c).sart) }, { k: 'makbuz', ad: 'Gider makbuzu', v: c => c.makbuz, h: c => c.makbuz }, { k: 'miktar', ad: 'Verilen', sag: true, v: c => c.miktar * B(c).birim, h: c => [h('strong', null, yaz(B(c), c.miktar)), h('div', null, B(c).tur === 'kart' ? tl(kurus(c.miktar * B(c).birim)) : 'Nakit para')] },
    ...(K.yaz ? [{ ad: 'İşlem', simge: 'kalem', h: islem }] : [])], () => l, bos)[0];
}
const verilenler = (_, is) => [baslik('aileler', 'Ailelere verilenler', verDugme(is)), hareketler([...K.cikis.values()], is, 'Henüz bir aileye verilmedi.')];

/* ---- Bir bağışın raporu ---- */
function rapor(id, is) {
  const b = K.bagis.get(id); if (!b) return yokSayfa(is);
  const l = cikislar(b), bilgi = [['kisi', 'Bağışçı', b.bAd], ['kimlik', 'Bağışçı ID', b.bId], ['takvim', 'Tarih', gun(b.tarih)], ['sart', 'Bağışın şartı', sartAd(b.sart)], [TUR[b.tur][1], 'Alınan', alinan(b)], ['ver', 'Verilen', yaz(b, verilen(b))], ['kalan', 'Kalan', yaz(b, kalan(b)) + (b.tur === 'kart' ? ` (${tl(kurus(kalan(b) * b.birim))})` : '')]];
  const kap = h('div', { class: 'satir' }), uc = '/rapor/bagis/' + b.id;
  const normal = () => kap.replaceChildren(bag('kalem', 'Bağışı düzelt', () => is.git('giris', b.id)), bag('sil', 'Bağışı sil', () => {
    if (l.length) return kap.append(h('span', { class: 'hata', role: 'alert' }, 'Bu bağıştan ailelere verilmiş. Önce aşağıdaki verilenleri sil, sonra bağışı silebilirsin.'));
    kap.replaceChildren(h('b', null, 'Bu bağış silinsin mi?'), dugme('sil kucuk', 'sil', 'Sil', e => calis(e.currentTarget, is, async () => { const i = await sil('bagis', b); is.git('bagislar', '', b.no + ' numaralı bağış silindi.', i); })), bag('carpi', 'Vazgeç', normal)); kap.querySelector('button').focus();
  }, { id: 'bagis-sil' }, 'kr'));
  if (K.yaz) normal();
  return [bag('geri', 'Şartlı bağışlara dön', () => is.git('bagislar')), baslik('rapor', 'Bağış raporu: ' + b.no, etiket(durum(b)), indirme(is, 'indir', 'PDF', uc + '/pdf'), indirme(is, 'indir', 'Excel', uc + '/xlsx'), kalan(b) > 0 && K.yaz && dugme('ana', 'ver', 'Aileye ver', () => is.git('ver', b.id))),
    h('dl', null, bilgi.map(([i, ad, x]) => h('div', null, h('dt', null, ik(i), ad), h('dd', null, x)))), kap, alt('aileler', 'Bu bağıştan verilenler'), hareketler(l, is, 'Bu bağıştan henüz bir aileye verilmedi.')];
}

/* ---- Belge takibi: alınan her belgenin altında teslim belgeleri. Süzme ve sıralama, inen raporla aynıdır (sartli_bagis_cikti.py). ---- */
function belge(_, is) {
  const bas = girdi(S.bas, { type: 'date' }), son = girdi(S.son, { type: 'date' }), top = h('div');
  const suzulen = () => { const a = kucuk(S.bq.trim()); return bagislar().filter(b => (!S.bas || b.tarih >= S.bas) && (!S.son || b.tarih <= S.son) && (!a || kucuk([b.no, b.bId, b.bAd, ...cikislar(b).flatMap(c => [c.makbuz, c.aId, c.aAd])].join(' ')).includes(a))).sort((x, y) => x.tarih.localeCompare(y.tarih) || sirala(x.no, y.no)); };
  const toplam = () => top.replaceChildren(...Object.entries(TUR).flatMap(([t, [ad, i]]) => { const l = suzulen().filter(b => b.tur === t), y = f => t === 'kart' ? `${nf(topla(l, f))} kart (${tl(topla(l, b => f(b) * b.birim))})` : tl(topla(l, f)); return l.length ? [h('p', { class: 'not' }, ik(i), h('b', null, `${ad}: alınan ${y(b => b.miktar)}, teslim edilen ${y(b => verilen(b))}, kalan ${y(b => kalan(b))}`))] : []; }));
  const satir = b => { const l = cikislar(b); return [h('tr', { class: 'ust' }, h('td', null, bag('rapor', b.no, () => is.git('rapor', b.id), { 'aria-label': `${b.no} numaralı bağışın raporunu aç` })), h('td', { class: 'kirmizi' }, !l.length && [ik('yok'), 'Teslim edilmedi']), h('td', null, gun(b.tarih)), h('td', null, b.bAd, h('div', null, sartAd(b.sart))), h('td', { class: 'sag' }, alinan(b)), h('td', { class: 'sag' }, yaz(b, verilen(b))), h('td', { class: 'sag' }, yaz(b, kalan(b)))),
    ...l.map(c => h('tr', null, h('td'), h('td', null, ik('makbuz'), c.makbuz), h('td', null, gun(c.tarih)), h('td', null, c.aAd, h('div', null, c.aId)), h('td'), h('td', { class: 'sag' }, yaz(b, c.miktar)), h('td')))]; };
  const [t, ciz] = tablo('bt', [{ k: 'no', ad: 'Alınan belge', v: b => b.no }, { k: 'mk', ad: 'Teslim belgesi', v: b => (cikislar(b)[0] || { makbuz: '' }).makbuz }, { k: 'tarih', ad: 'Tarih', v: b => b.tarih }, { k: 'ad', ad: 'Bağışçı / Aile', v: b => b.bAd }, { k: 'a', ad: 'Alınan', sag: true, v: b => b.miktar * b.birim }, { k: 'v', ad: 'Teslim edilen', sag: true, v: b => verilen(b) * b.birim }, { k: 'kl', ad: 'Kalan', sag: true, v: b => kalan(b) * b.birim }],
    suzulen, K.bagis.size ? 'Bu aramaya uyan belge yok. Aramayı veya tarihleri değiştir.' : 'Henüz bağış girilmedi.', { satir });
  const degis = () => { S.bas = bas.value; S.son = son.value; ciz(); toplam(); }; for (const e of [bas, son]) e.addEventListener('input', degis); toplam();
  const q = aramaKutusu('b-ara', S.bq, { ad: 'Alınan veya teslim belgesi, kişi adı', degis: v => { S.bq = v; degis(); }, kayitlar: n => { const l = suzulen(); return { n: l.length, l: l.slice(0, n).map(b => ({ ad: `${b.no}, ${b.bAd}`, ek: gun(b.tarih), q: b.no })) }; } });
  const govde = () => { const [k, y] = SIRA.bt || ['', 1]; return { ara: S.bq, bas: S.bas, son: S.son, sira: k, yon: y }; };
  return [baslik('zincir', 'Belge takibi', indirme(is, 'indir', 'PDF', '/rapor/belge/pdf', govde), indirme(is, 'indir', 'Excel', '/rapor/belge/xlsx', govde)), h('div', { class: 'suz' }, suzAlan('b-bas', 'takvim', 'Alınma tarihi, ilk gün', bas), suzAlan('b-son', 'takvim', 'Alınma tarihi, son gün', son), q), t, top];
}

/* ---- Excel'den aktar ---- */
function aktarma(_, is) {
  const kap = h('div'), AD = { bagis: ['Bağışlar', 'liste'], cikis: ['Ailelere verilenler', 'aileler'] }; let sira = 0;
  const NOT = { bagis: 'Şablonu indir, doldur, sonra buradan seç. Nakit bağışta kart adedi boş kalır. Kartta tutar, bir kartın tutarıdır.', cikis: 'Şablonu indir, doldur, sonra buradan seç. Yardımın amacı, bağışın şartıyla aynı olmalı. Verilen sütununa nakitte tutar, kartta kart adedi yazılır.' };
  const BAS = { bagis: ['Tarih', 'Belge no', 'Bağışçı', 'Şartı', 'Tutar'], cikis: ['Tarih', 'Bağış belgesi', 'Aile', 'Amacı', 'Verilen', 'Gider makbuzu'] };
  function ilk(hata, bilgi) {
    const no = ++sira, tur = S.ak, k = K.sutun[tur], m = h('p', { class: hata ? 'hata' : 'yesil', role: hata ? 'alert' : 'status' }, hata || bilgi), dosya = h('input', { type: 'file', accept: '.xlsx', 'aria-label': 'Doldurulan şablonu seç' });
    dosya.addEventListener('change', async () => {
      const f = dosya.files[0]; if (!f) return; m.className = 'not'; m.textContent = 'Dosya denetleniyor…';
      const r = await oku(f, tur); if (no !== sira) return; if (r.hata) return ilk(r.hata);
      try { const p = await paketle(r.satir), d = await denetle(tur, p); if (no === sira) sonuc(f.name, p, d); } catch (e) { if (no === sira) ilk(e.message); }
    });
    // KAR-058: kütüphanedeki "Excel'den aktar" düzeni (ax-aktar)
    kap.replaceChildren(h('div', { class: 'ax-aktar' },
      h('div', { class: 'ax-aktar-liste', role: 'group', 'aria-label': 'Aktarılacak liste' }, Object.entries(AD).map(([x, [ad, i]]) => h('button', { type: 'button', 'aria-pressed': String(x === tur), onclick: () => { S.ak = x; ilk(); kap.querySelector('[aria-pressed=true]').focus(); } }, ik(i), ad))),
      h('h2', { class: 'ax-aktar-sutun' }, ik('tablo'), 'Şablondaki sütunlar'), h('p', { class: 'ax-aktar-not' }, NOT[tur]),
      h('div', { class: 'ax-aktar-tablo', tabindex: 0, role: 'group', 'aria-label': 'Şablondaki sütunlar' }, h('table', null, h('thead', null, h('tr', null, k.map(c => h('th', { scope: 'col' }, c[1])))), h('tbody', null, h('tr', null, k.map(c => h('td', null, c[2])))))),
      h('div', { class: 'ax-aktar-dugmeler' }, h('button', { type: 'button', class: 'ana', onclick: async e => { const b = e.currentTarget; b.disabled = true; try { await indir('/sablon/' + tur); if (no === sira) ilk('', 'Şablon indirildi.'); } catch (h_) { if (no === sira) ilk(h_.message); } finally { b.disabled = false; } } }, ik('indir'), 'Şablonu indir'),
        h('label', null, ik('sec'), 'Doldurulan şablonu seç', dosya), h('button', { type: 'button', class: 'yazi', onclick: () => { sonuc('Örnek liste', '', ORNEK[tur], true); kap.querySelector('h2').focus(); } }, ik('tablo'), 'Örnek listeyle dene'))), m);
  }
  function sonuc(ad, paket, d, ornek) {
    const no = ++sira, tur = S.ak, n = d.uygun + d.hatali;
    kap.replaceChildren(h('h2', { tabindex: -1 }, ik('aktar'), ad), ornek ? h('p', { class: 'not' }, 'Bu satırlar örnektir, hiçbiri kaydedilmez.') : '', h('p', { class: 'not', role: 'status' }, h('strong', { class: 'yesil' }, ik('tam'), nf(d.uygun) + ' satır uygun'), d.hatali > 0 && ['   ', h('strong', { class: 'kirmizi' }, ik('hata'), nf(d.hatali) + ' satır hatalı, aktarılmaz')]),
      h('div', { class: 'tablo sinirli', tabindex: 0 }, h('table', { class: 'ax-tablo' }, h('thead', null, h('tr', null, ['Satır', 'Sonuç', ...BAS[tur]].map(x => h('th', { scope: 'col' }, x)))), h('tbody', null, d.satir.map(r => h('tr', null, h('th', { scope: 'row' }, r.s), h('td', { class: r.ok ? 'yesil' : 'kirmizi' }, ik(r.ok ? 'tam' : 'hata'), r.sonuc), r.h.map(x => h('td', null, x))))))),
      n > d.satir.length && h('p', { class: 'not' }, 'İlk 200 satır gösteriliyor, hatalı olanlar üstte. Aktarınca uygun satırların tümü alınır.') || '',
      h('div', { class: 'son' }, ornek ? dugme('', 'geri', 'Geri dön', () => ilk()) : dugme('', 'carpi', 'Vazgeç', () => ilk()), !ornek && d.uygun > 0 && dugme('ana', 'aktar', nf(d.uygun) + ' satırı aktar', async e => {
        const b = e.currentTarget; b.disabled = true;
        try { const i = await aktar(tur, paket, d.uygun); if (tur === 'bagis') suzgec({}); is.git(tur === 'bagis' ? 'bagislar' : 'verilenler', '', nf(d.uygun) + (tur === 'bagis' ? ' bağış' : ' verilen kaydı') + ' aktarıldı.' + (d.hatali ? ` ${nf(d.hatali)} hatalı satır aktarılmadı.` : ''), i); } catch (h_) {
          is.hata(h_.message); b.disabled = false; if (h_.kod === 409) try { const y = await denetle(tur, paket); if (no === sira) sonuc(ad, paket, y); } catch { /* ileti ekranda */ }
        }
      })));
  }
  ilk(); return [baslik('aktar', "Excel'den aktar"), kap];
}

/* ---- Tanımlar ve ayarlar ---- */
function tanim(_, is) {
  const duzenle = (x, li) => {
    const a = alan('sart-ad', 'sart', 'Şartın adı', girdi(x.ad, { maxlength: 60 }));
    li.replaceChildren(h('form', { class: 'ekle', novalidate: true, onsubmit: sureli(async () => { const ad = a.kutu.value.trim().replace(/\s+/g, ' '); if (ad === x.ad) return is.ciz(); await yazSart(a, x, { ad, aktif: x.aktif }, `${x.ad} adı ${ad} oldu. Bağlı bağışlar da güncellendi.`); }) }, a.e, dugme('', 'carpi', 'Vazgeç', () => is.ciz()), h('button', { type: 'submit', class: 'ax-dugme ana' }, ik('tik'), 'Kaydet'))); a.kutu.focus();
  };
  async function yazSart(a, x, d, m) {
    const H = !d.ad ? 'Şartın adını yaz.' : [...K.sart.values()].some(s => s !== x && buyuk(s.ad) === buyuk(d.ad)) ? 'Bu şart listede zaten var.' : ''; if (H) { a.hata(H); a.kutu.focus(); return; }
    try { const r = await kaydet('sart', x && x.id, { ...surum(x), ...d }); is.git('tanim', '', m, r.islem); } catch (e) { if (x && cakisma(is, e)) return; if (a) sunucuHatasi({ ad: a }, is, e); else is.hata(e.message); }
  }
  const y = alan('yeni-sart', 'sart', 'Yeni şart', girdi('', { maxlength: 60 }));
  return h('div', { class: 'dar' }, baslik('ayar', 'Tanımlar ve ayarlar'), alt('sart', 'Bağış şartları'), h('p', { class: 'not' }, 'Bağış girişinde şart bu listeden seçilir.'),
    K.yaz && h('form', { class: 'ekle', novalidate: true, onsubmit: sureli(async () => { const ad = y.kutu.value.trim().replace(/\s+/g, ' '); await yazSart(y, null, { ad, aktif: true }, `${ad} eklendi. Bağış girişinde seçilebilir.`); }) }, y.e, h('button', { type: 'submit', class: 'ax-dugme ana' }, ik('ekle'), 'Ekle')),
    K.sart.size ? h('ul', { class: 'liste' }, sartlar().map(x => { const n = bagislar().filter(b => b.sart === x.id).length, li = h('li'); li.append(h('div', { class: 'satir' }, h('div', { class: 'ad' + (x.aktif ? '' : ' pasif') }, h('b', null, ik('sart'), x.ad), `${x.aktif ? 'Kullanımda' : 'Kullanımdan kaldırıldı'} · ${nf(n)} bağış`),
      K.yaz && [bag('kalem', 'Adını değiştir', () => duzenle(x, li), { 'aria-label': x.ad + ' adını değiştir' }), bag(x.aktif ? 'kaldir' : 'tam', x.aktif ? 'Kullanımdan kaldır' : 'Kullanıma al', e => calis(e.currentTarget, is, () => yazSart(null, x, { ad: x.ad, aktif: !x.aktif }, x.ad + (x.aktif ? ' kullanımdan kaldırıldı. Eski bağışlarda görünmeye devam eder.' : ' yeniden kullanımda.'))), { 'aria-label': x.ad + (x.aktif ? ' şartını kullanımdan kaldır' : ' şartını kullanıma al') })])); return li; })) : h('p', { class: 'bosluk' }, ik('sart'), 'Henüz şart eklenmedi.'));
}

export const EKRAN = { genel, bagislar: liste, bagiscilar, giris, ver: verme, verilen: verDuzelt, verilenler, rapor, belge, aktar: aktarma, tanim };
