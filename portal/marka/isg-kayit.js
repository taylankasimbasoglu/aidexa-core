/* EXA-117 (İSG-K11): İSG Yönetimi sayfasının kayıt bağı. Sayfa `window.claude.hot` kancasıyla durumunu (S) verir;
   burası sunucudaki kayıtları o duruma çevirir, her değişiklikte yalnız farkı kayıt kayıt yazar.
   Ad ve birim adı sunucuya gitmez, kimlikleri gider. Yazılamayan değişiklik sessiz kalmaz: uyarı çıkar, ekran sunucudaki kayıtla yenilenir. */
const isgSayfaDurumu = () => typeof S === 'undefined' ? null : S; // sayfanın kendi durum nesnesi
(() => {
  'use strict';
  const UC = '/panel/people-v1', ISG = UC + '/isg/kayitlar', SIRA = 'aidexa.isg.kartSirasi';
  const bos = (v) => v || null, metin = (v) => String(v ?? '').trim(), tr = (v) => String(v).toLocaleLowerCase('tr-TR');
  const SINIF = { 'Az tehlikeli': 'az', 'Tehlikeli': 'tehlikeli', 'Çok tehlikeli': 'cok' }, RESMI = { az: 'Az tehlikeli', tehlikeli: 'Tehlikeli', cok: 'Çok tehlikeli' };
  let csrf = '', veri = null, S = null, son = new Map(), kimlik = new WeakMap(), sayfaKimlik = new Map(), sabit = new Map(), sira = {}, varsayilan = {}, ilk = {};
  let calisiyor = false, tekrar = false, bekleyen = null, saglik = null, KA = {}, KI = {}, BA = {}, BI = {};

  class Hata extends Error { constructor(m, kod) { super(m); this.kod = kod; } }
  async function iste(yol, govde) {
    if (govde && !csrf) csrf = (await iste(UC + '/context')).csrf;
    let r;
    try { r = await fetch(yol, { method: govde ? 'PUT' : 'GET', credentials: 'same-origin', cache: 'no-store', headers: govde ? { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf } : {}, body: govde ? JSON.stringify(govde) : undefined }); } catch (_) { throw new Hata('Bağlantı kurulamadı.', 0); }
    let d = null; try { d = await r.json(); } catch (_) { /* gövdesiz yanıt */ }
    if (!r.ok || !d) throw new Hata(r.status === 401 ? 'Oturumunuz kapandı; yeniden giriş yapın.' : (d && d.error) || (r.status === 403 ? 'Bu işlem için yetkiniz yok.' : 'Kayıt servisi yanıt vermedi.'), r.status || 500);
    return d;
  }

  /* ---- uyarı şeridi: sayfanın kendi uyarı kutusu biçimi */
  function uyar(yazi, dugme, is) {
    const ust = document.querySelector('main') || document.body; let k = document.getElementById('isg-uyari'); if (k) k.remove();
    if (!yazi) return;
    k = document.createElement('div'); k.id = 'isg-uyari'; k.className = 'kayit-uyari'; k.setAttribute('role', 'alert'); k.append(yazi + ' ');
    if (dugme !== null) { const b = document.createElement('button'); b.type = 'button'; b.className = 'btn small'; b.textContent = dugme || 'Kapat'; b.onclick = () => { k.remove(); if (is) is(); }; k.append(b); }
    ust.prepend(k); if (dugme !== null) k.scrollIntoView({ block: 'nearest' });
  }

  /* ---- sunucu -> sayfa durumu */
  const uuid = () => crypto.randomUUID();
  function bagla(nesne, id) { kimlik.set(nesne, id); return nesne; }
  // Kapsam dışı ya da silinmiş bağ da tek bir ad alır: eski kayıt bozulmadan geri yazılabilsin.
  function adi(A, I, id, yok) { if (!id) return ''; if (!A[id]) { let n = 1, a = yok; while (I[tr(a)]) a = yok + ' · ' + ++n; A[id] = a; I[tr(a)] = id; } return A[id]; }
  const kisiAd = (id) => adi(KA, KI, id, 'Kayıtta olmayan kişi'), birimAd = (id) => adi(BA, BI, id, 'Kayıtta olmayan birim');
  function kisiId(ad) { if (!metin(ad)) return null; const i = KI[tr(ad)]; if (!i) throw new Hata('“' + metin(ad) + '” personel kaydında yok; kişiyi listeden seçin.', 400); return i; }
  function birimId(ad) { if (!metin(ad)) return null; const i = BI[tr(ad)]; if (!i) throw new Hata('“' + metin(ad) + '” birim kaydında yok; birimi listeden seçin.', 400); return i; }

  const OKU = {
    iyfaaliyet: (d) => ['faaliyet', { ...d }], iykatalog: (d) => ['katalog', { ...d }], iyegttanim: (d) => ['egitimTanim', { ...d }],
    iyevrak: (d) => ['evrakTanim', { ...d, tur: 'evrak' }],
    iyrisk: (d, r) => ['risk', { tehlike: d.tehlike, fa: d.faaliyet, o: d.o, s: d.s, onlem: d.onlem, sorumlu: kisiAd(r.subject) }],
    iytemsilci: (d, r) => ['temsilci', { id: r.id, personelId: r.subject, baslangic: d.baslangic || '' }],
    iyekip: (d, r) => ['ekip', { id: r.id, ad: d.ad, tur: d.tur, birim: birimAd(d.birim), sorumlu: r.subject || '', uyeler: [...d.uyeler], baslangic: d.baslangic || '' }],
    iysablon: (d, r) => ['sablon', { id: r.id, ...d }],
    iytakip: (d, r) => ['takip', { personel: kisiAd(r.subject), tur: 'evrak', ad: d.ad, istenme: d.istenme || '', son: d.son || '', teslim: d.teslim || '' }],
    iyfirma: (d) => ['firmalar', { ...d, birim: birimAd(d.birim) }],
    iytalep: (d) => ['talep', { ...d, birim: birimAd(d.birim), son: d.son || '', gelis: d.gelis || '' }],
    iytatbikat: (d) => ['tatbikat', { ...d, belge: { ...d.belge } }], iyekipman: (d) => ['ekipman', { ...d, son: d.son || '' }],
    iydof: (d, r) => ['dof', { ...d, sorumlu: r.subject, termin: d.termin || '', kapanis: d.kapanis || '' }],
    iymevek: (d) => ['mevEk', { id: d.kod, ad: d.ad, tarih: d.tarih, kapsam: d.kapsam, durum: d.durum, link: d.link }],
    iymevaday: (d) => ['aday', { ...d }], iymevarsiv: (d) => ['arsiv', { id: d.kod, ad: d.ad, tarih: d.tarih, kapsam: d.kapsam, durum: d.durum, arsivTarih: d.arsivTarih }],
    iymevlog: (d) => ['mevGunluk', [d.tarih, d.kaynak, d.baslik, d.kod, d.aciklama]],
  };
  const LISTE = ['faaliyet', 'katalog', 'risk', 'temsilci', 'ekip', 'sablon', 'takip', 'firmalar', 'talep', 'tatbikat', 'ekipman', 'dof', 'mevEk', 'aday', 'arsiv', 'mevGunluk', 'evrakTanim', 'klasor'];

  function cevir(v) {
    const s = {}; veri = v; KA = {}; KI = {}; BA = {}; BI = {}; kimlik = new WeakMap(); sayfaKimlik = new Map(); sabit = new Map(); sira = {}; saglik = null;
    v.kisi.forEach((p) => { KA[p.id] = p.ad; }); Object.assign(KA, v.eski); Object.entries(KA).forEach(([i, a]) => { KI[tr(a)] = i; });
    v.birim.forEach((b) => { BA[b.id] = b.ad; }); Object.assign(BA, v.kapali); Object.entries(v.kapali).forEach(([i, a]) => { BI[tr(a)] = i; }); v.birim.forEach((b) => { BI[tr(b.ad)] = b.id; });
    LISTE.forEach((k) => { s[k] = []; });
    const isyeri = Object.fromEntries(v.isyeri.map((x) => [x.birim, x]));
    s.birimler = v.birim.map((b) => { const y = isyeri[b.id] || {}; return { id: b.id, ad: b.ad, lokasyon: b.lokasyon, adres: b.adres, merkez: b.merkez, sinif: b.sinif, kod: y.nace || '', resmi: SINIF[y.resmi] || '' }; });
    s.personel = v.kisi.map((p) => ({ id: p.id, ad: p.ad, birim: birimAd(p.birim), gorev: p.gorev, giris: p.giris || '', sinif: p.sinif, izinli: p.izinli }));
    s.eskiKisi = v.eski; const T = {};
    v.items.forEach((r) => {
      sira[r.kind] = Math.max(sira[r.kind] || 0, r.sort); T[r.kind] = r;
      if (r.kind === 'iyklasor') { const on = r.data.birim ? encodeURIComponent(birimAd(r.data.birim)) + '~' : ''; sabit.set('iyklasor:' + on, r.id); r.data.isaret.forEach((x) => s.klasor.push({ id: on + x.k, durum: x.d })); return; }
      if (r.kind === 'iymevust') { sabit.set('iymevust:' + r.data.kod, r.id); const { kod, ...d } = r.data; (s.srcOver = s.srcOver || {})[kod] = { ...((typeof SRC !== 'undefined' && SRC.find((x) => x.id === kod)) || {}), id: kod, ...d }; return; }
      const f = OKU[r.kind]; if (!f) { sabit.set(r.kind, r.id); return; }
      const [alan, x] = f(r.data, r); (s[alan] = s[alan] || []).push(bagla(x, r.id)); if (x.id === r.id) sayfaKimlik.set(alan + ':' + r.id, r.id);
    });
    const fa = s.faaliyet.map((x) => kimlik.get(x)); s.risk.forEach((x) => { x.fa = Math.max(0, fa.indexOf(x.fa)); });
    const k = (T.iykurum || {}).data || { ad: '', lokasyon: '', adres: '', surekli: false, hizmet: 'dis', baslangic: null };
    s.kurum = { ad: k.ad, lokasyon: k.lokasyon || v.merkez.lokasyon, adres: k.adres || v.merkez.adres, calisan: s.personel.length, surekli: k.surekli, hizmet: k.hizmet, kazasizBaslangic: k.baslangic || '' };
    if (T.iyayar) s.ayar = structuredClone(T.iyayar.data); if (T.iymevayar) s.mevzuatAyar = structuredClone(T.iymevayar.data); if (T.iysinif) s.sinifTanim = { ...T.iysinif.data };
    s.mevzuatSurum = 2; // kayıtlı ayarlar sayfanın ilk açılış değerleriyle ezilmesin
    // İSG ve Uyum ekranının kayıtları: burada yalnız görünür, geri yazılmaz.
    s.kaza = v.kaza.map((x) => ({ tarih: x.d, yer: [x.loc, x.yer].filter(Boolean).join(' · '), tur: { 'İş kazası': 'kaza', 'Ramak kala': 'ramak' }[x.tur] || 'meslek', olay: x.t, kolluk: x.kolluk, sgk: x.sgk || '', son: x.son || '', dof: x.dof }));
    s.kkd = v.kkd.map((x) => ({ personel: kisiAd(x.subject), kkd: x.kkd, model: x.model, adet: x.adet, verilis: x.verilis, yenileme: x.yenileme, tutanak: x.tutanak, egitim: x.egitim, iade: x.durum === 'Aktif' ? '' : x.durum }));
    s.egitim = v.egitim.filter((x) => !v.eski[x.subject]).map((x) => ({ calisan: kisiAd(x.subject), tur: x.tur, ad: x.ad, tarih: x.tarih, bitis: x.bitis || '' }));
    s.raporTanim = v.muayeneTuru.map((r) => ({ id: r.id, ad: r.ad, kaynak: '', tek: r.kay === 'tek', ayar: r.kay === 'sinif', ay: { az: r.ay, tehlikeli: r.ay, cok: r.ay } }));
    s.muayene = []; s.saglikDurum = '';
    try { s.kpiSira = JSON.parse(localStorage.getItem(SIRA) || '[]'); } catch (_) { s.kpiSira = []; }
    return s;
  }

  /* ---- sayfa durumu -> kayıt satırları */
  function satirlar(s) {
    const L = [], ekle = (kind, id, data, subject = null) => L.push({ kind, id, subject, data });
    const tek = (kind, data) => { if (!sabit.has(kind)) sabit.set(kind, uuid()); ekle(kind, sabit.get(kind), data); };
    const hepsi = (alan, kind, f) => (s[alan] || []).forEach((x) => {
      let id = kimlik.get(x); const a = x.id && alan + ':' + x.id; // orgSet satırı yeni nesneyle değiştirir; kimlik satırın id'sinden sürer
      if (!id && a && ['temsilci', 'ekip', 'sablon'].includes(alan)) id = sayfaKimlik.get(a);
      if (!id) id = uuid();
      kimlik.set(x, id); if (a) sayfaKimlik.set(a, id); const [d, sub] = f(x); ekle(kind, id, d, sub || null);
    });
    const k = s.kurum || {}, m = veri.merkez, uc = (o, f) => ({ az: f(o.az), tehlikeli: f(o.tehlikeli), cok: f(o.cok) });
    tek('iykurum', { ad: metin(k.ad), lokasyon: metin(k.lokasyon) === m.lokasyon ? '' : metin(k.lokasyon), adres: metin(k.adres) === m.adres ? '' : metin(k.adres), surekli: !!k.surekli, hizmet: k.hizmet || 'dis', baslangic: bos(k.kazasizBaslangic) });
    const a = s.ayar; tek('iyayar', { tekrarYil: uc(a.tekrarYil, Number), temelSaat: uc(a.temelSaat, Number), muayeneAy: uc(a.muayeneAy, (v) => v ? Number(v) : null), tatbikatAy: Number(a.tatbikatAy), esik: a.esik.map(Number) });
    if (s.mevzuatAyar) { const y = s.mevzuatAyar; tek('iymevayar', { siklik: y.siklik, saat: y.saat, kaynak: { rg: !!y.kaynak.rg, mbs: !!y.kaynak.mbs, csgb: !!y.kaynak.csgb }, onay: y.onay, bildirim: !!y.bildirim }); }
    if (s.sinifTanim) tek('iysinif', uc(s.sinifTanim, metin));
    hepsi('faaliyet', 'iyfaaliyet', (x) => [{ kod: x.kod, tanim: x.tanim, sinif: x.sinif, asil: !!x.asil }]);
    hepsi('katalog', 'iykatalog', (x) => [{ kod: x.kod, tanim: x.tanim, sinif: x.sinif }]);
    hepsi('egitimTanim', 'iyegttanim', (x) => [{ ad: metin(x.ad), kaynak: metin(x.kaynak), uygulama: metin(x.uygulama), sure: metin(x.sure), durum: metin(x.durum) }]);
    hepsi('evrakTanim', 'iyevrak', (x) => [{ ad: metin(x.ad), aciklama: metin(x.aciklama), periyot: Number(x.periyot) || 0 }]);
    hepsi('risk', 'iyrisk', (x) => [{ tehlike: metin(x.tehlike), faaliyet: kimlik.get((s.faaliyet || [])[x.fa]) || '', o: x.o, s: x.s, onlem: metin(x.onlem) }, kisiId(x.sorumlu)]);
    hepsi('temsilci', 'iytemsilci', (x) => [{ baslangic: bos(x.baslangic) }, x.personelId]);
    hepsi('ekip', 'iyekip', (x) => [{ ad: metin(x.ad), tur: x.tur, birim: birimId(x.birim), uyeler: [...(x.uyeler || [])], baslangic: bos(x.baslangic) }, x.sorumlu]);
    hepsi('sablon', 'iysablon', (x) => [{ ad: metin(x.ad), kanal: x.kanal, konu: metin(x.konu), tetik: metin(x.tetik), metin: metin(x.metin) }]);
    s.takip = s.takip || []; const T = s.takip.filter((x) => !x.ortak);
    T.forEach((x) => { if (!kimlik.has(x)) kimlik.set(x, uuid()); ekle('iytakip', kimlik.get(x), { ad: metin(x.ad), istenme: bos(x.istenme), son: bos(x.son), teslim: bos(x.teslim) }, kisiId(x.personel)); });
    hepsi('firmalar', 'iyfirma', (x) => [{ ad: metin(x.ad), tel: metin(x.tel), birim: birimId(x.birim), onay: x.onay, bitis: x.bitis, uzman: metin(x.uzman), uzmanSinif: x.uzmanSinif || '', uzmanTel: metin(x.uzmanTel), uzmanEp: metin(x.uzmanEp), hekim: metin(x.hekim), hekimTel: metin(x.hekimTel), hekimEp: metin(x.hekimEp) }]);
    hepsi('talep', 'iytalep', (x) => [{ belge: metin(x.belge), firma: metin(x.firma), birim: birimId(x.birim), istenme: x.istenme, son: bos(x.son), gelis: bos(x.gelis), not: metin(x.not) }]);
    hepsi('tatbikat', 'iytatbikat', (x) => [{ tur: x.tur, tarih: x.tarih, senaryo: metin(x.senaryo), katilim: x.katilim, periyot: x.periyot, belge: Object.fromEntries(['katilim', 'form', 'rapor', 'dof', 'plan'].map((i) => [i, !!(x.belge || {})[i]])) }]);
    hepsi('ekipman', 'iyekipman', (x) => [{ ad: metin(x.ad), grup: x.grup, kod: metin(x.kod), son: bos(x.son), periyot: x.periyot, kontrolor: metin(x.kontrolor) }]);
    hepsi('dof', 'iydof', (x) => [{ tespit: x.tespit, kaynak: x.kaynak, aciklama: metin(x.aciklama), kok: metin(x.kok), faaliyet: metin(x.faaliyet), termin: bos(x.termin), kapanis: bos(x.kapanis) }, x.sorumlu]);
    const mev = (x) => ({ kod: x.id, ad: metin(x.ad), tarih: metin(x.tarih), kapsam: metin(x.kapsam), durum: metin(x.durum) });
    hepsi('mevEk', 'iymevek', (x) => [{ ...mev(x), link: metin(x.link) }]); hepsi('arsiv', 'iymevarsiv', (x) => [{ ...mev(x), arsivTarih: x.arsivTarih }]);
    hepsi('aday', 'iymevaday', (x) => [{ kod: x.kod, tarih: metin(x.tarih), kapsam: metin(x.kapsam), durum: metin(x.durum) }]);
    hepsi('mevGunluk', 'iymevlog', (x) => [{ tarih: x[0], kaynak: x[1], baslik: metin(x[2]), kod: x[3], aciklama: metin(x[4]) }]);
    Object.entries(s.srcOver || {}).forEach(([kod, x]) => { const q = 'iymevust:' + kod; if (!sabit.has(q)) sabit.set(q, uuid()); ekle('iymevust', sabit.get(q), mev({ ...x, id: kod })); });
    const G = {}; (s.klasor || []).forEach((x) => { const i = x.id.indexOf('~'), on = i < 0 ? '' : x.id.slice(0, i + 1); (G[on] = G[on] || []); if (x.durum) G[on].push({ k: x.id.slice(on.length), d: x.durum }); });
    Object.entries(G).forEach(([on, l]) => { const q = 'iyklasor:' + on; if (!sabit.has(q)) { if (!l.length) return; sabit.set(q, uuid()); } ekle('iyklasor', sabit.get(q), { birim: on ? birimId(decodeURIComponent(on.slice(0, -1))) : null, isaret: l.sort((p, r) => p.k < r.k ? -1 : 1) }); });
    return L;
  }
  const imza = (r) => JSON.stringify([r.subject, r.data]);

  /** Sunucudan gelen hâl: ilk karşılaştırma aynı çeviriden geçtiği için yalnız kullanıcının değiştirdiği fark sayılır. */
  function esitle() {
    const surum = new Map(veri.items.map((r) => [r.id, r])); son = new Map(); varsayilan = {};
    satirlar(S).forEach((r) => { const v = surum.get(r.id); if (v) son.set(r.id, { kind: r.kind, version: v.version, sort: v.sort, imza: imza(r) }); else (varsayilan[r.kind] = varsayilan[r.kind] || {})[r.id] = imza(r); });
  }

  function fark() {
    const L = satirlar(S), var_ = new Set(L.map((r) => r.id)), out = [];
    // Sayfanın hazır gelen tanımları kullanıcı değiştirene kadar kayıt sayılmaz; biri değişince (ya da silinince) o türün hepsi yazılır.
    const dokunuldu = (kind) => { const h = varsayilan[kind]; return !h || Object.keys(h).some((i) => !var_.has(i)) || L.some((r) => r.kind === kind && h[r.id] !== imza(r)); };
    L.forEach((r) => {
      const e = son.get(r.id), g = imza(r);
      if (e ? e.imza !== g : dokunuldu(r.kind)) { if (!e) sira[r.kind] = Math.min(100000, (sira[r.kind] || 0) + 1); out.push({ kind: r.kind, id: r.id, version: e ? e.version : null, subject: r.subject, sort: e ? e.sort : sira[r.kind], data: r.data, imza: g }); }
    });
    son.forEach((e, id) => { if (!var_.has(id)) out.push({ kind: e.kind, id, version: e.version, subject: null, sort: e.sort, data: null }); });
    return out;
  }

  async function yaz() {
    if (calisiyor) { tekrar = true; return; }
    calisiyor = true;
    try {
      do {
        tekrar = false; if (S.kpiSira) try { localStorage.setItem(SIRA, JSON.stringify(S.kpiSira)); } catch (_) { /* yalnız görünüm tercihi */ }
        const F = fark(); if (!F.length) break;
        if (!veri.yaz) throw new Hata(veri.neden, 403);
        bekleyen = F;
        for (let i = 0; i < F.length; i += 200) {
          const D = F.slice(i, i + 200);
          await iste(ISG, { changes: D.map(({ imza: _, ...x }) => x), topic: 'İSG Yönetimi', summary: '' });
          D.forEach((x) => { if (x.data === null) son.delete(x.id); else { son.set(x.id, { kind: x.kind, version: (x.version || 0) + 1, sort: x.sort, imza: x.imza }); if (varsayilan[x.kind]) delete varsayilan[x.kind]; } });
        }
        bekleyen = null;
      } while (tekrar);
    } catch (e) {
      if (!(e instanceof Hata)) console.error(e);
      if (e.kod === 0) uyar('Bağlantı kurulamadı; son değişiklik henüz kaydedilmedi. Sayfayı kapatmayın.', 'Yeniden dene', yaz);
      else await geri((e instanceof Hata ? e.message : 'Kayıt hazırlanamadı.') + ' Son değişiklik kaydedilmedi; ekran kayıtlı bilgiyle yenilendi.');
    } finally { calisiyor = false; }
  }

  async function geri(yazi) {
    bekleyen = null;
    try { yukle(await iste(ISG)); uyar(yazi); } catch (e) { bekleyen = [1]; uyar('Son değişiklik kaydedilmedi. ' + e.message + ' Sayfayı yenileyin.', null); }
  }
  function yukle(v) {
    const yeni = cevir(v); Object.keys(ilk).forEach((k) => { if (!(k in yeni)) yeni[k] = structuredClone(ilk[k]); }); yeni.srcOver = yeni.srcOver || {};
    Object.assign(S, yeni); esitle(); ciz();
  }
  const ciz = () => { if (typeof render === 'function') render(); };

  const hot = {
    async ready(cb) {
      if (document.readyState === 'loading') await new Promise((r) => document.addEventListener('DOMContentLoaded', r, { once: true }));
      uyar('Kayıtlar açılıyor…', null);
      try {
        cb({ S: cevir(await iste(ISG)) }); S = isgSayfaDurumu(); esitle();
        ilk = structuredClone({ ayar: S.ayar, mevzuatAyar: S.mevzuatAyar, sinifTanim: S.sinifTanim, egitimTanim: S.egitimTanim });
        uyar(veri.yaz ? '' : veri.neden + ' Bu ekranda yaptığınız değişiklik kaydedilmez.', null);
      } catch (e) { if (!(e instanceof Hata)) throw e; uyar('Kayıtlar açılamadı. ' + e.message, 'Yeniden dene', () => location.reload()); }
    },
    snapshot() { if (S) yaz(); },
  };
  addEventListener('beforeunload', (e) => { if (bekleyen) e.preventDefault(); });

  window.claude = { hot };
  window.isgKayit = {
    uyar,
    /** NACE ve resmî sınıf: İSG ve Uyum ekranındaki işyeri kaydının kendisi. */
    async isyeri(birim, nace, sinif) {
      const e = veri.isyeri.find((x) => x.birim === birim), data = { birim, nace: metin(nace), resmi: RESMI[sinif] || '' };
      try {
        if (!veri.yaz) throw new Hata(veri.neden, 403);
        const x = { kind: 'isyeri', id: e ? e.id : uuid(), version: e ? e.version : null, subject: null, sort: e ? e.sort : 0, data };
        await iste(ISG, { changes: [x], topic: 'İSG Yönetimi', summary: 'İşyeri sicil bilgisi' });
        if (e) Object.assign(e, data, { version: e.version + 1 }); else veri.isyeri.push({ ...data, id: x.id, version: 1, sort: 0 });
        const b = S.birimler.find((y) => y.id === birim); if (b) { b.kod = data.nace; b.resmi = sinif || ''; } ciz(); return true;
      } catch (h) { if (!(h instanceof Hata)) throw h; if (h.kod === 409) await geri(h.message); else uyar(h.message + ' Değişiklik kaydedilmedi.'); return false; }
    },
    /** Muayene ve test kayıtları: yalnız sağlık ekranı açılınca istenir; her okuma sunucuda iz bırakır. */
    saglik() {
      if (saglik || !veri) return saglik; S.saglikDurum = 'yukleniyor';
      saglik = iste(UC + '/isg/saglik').then((r) => {
        S.saglikDurum = r.kapali || 'hazir'; S.muayene = r.muayene.filter((x) => KA[x.subject] && !veri.eski[x.subject]).map((x) => ({ calisan: kisiAd(x.subject), tur: x.tur, tarih: x.tarih, yenileme: x.yenileme || '' }));
        S.takip = S.takip.filter((x) => !x.ortak).concat(r.test.filter((x) => KA[x.subject]).map((x) => ({ ortak: true, personel: kisiAd(x.subject), tur: 'test', ad: x.ad, istenme: x.istenme || '', son: x.son || '', teslim: x.durum === 'Teslim alındı' ? 'var' : '' })));
      }).catch((e) => { S.saglikDurum = e.message; }).then(ciz); return saglik;
    },
  };
})();
