/* EXA-121 · İnsan Kaynakları ekranlarının ortak gerçek veri katmanı.
   Yalnız gerçek veriye bağlanan ekranlarda (insan_kaynaklari/__init__.py: BAGLI) ekran motorundan önce yüklenir.
   - window.BKY_HAZIR: kayıtlar sunucudan gelince çözülen söz; motor ekran betiğini ancak bundan sonra çalıştırır.
     Kayıt alınamazsa söz çözülmez, ekran kurulmaz ve kullanıcı nedenini görür. Örnek veriye dönüş yoktur.
   - window.BKY_GERCEK: ekranların kullandığı okuma ve yazma işlevleri (aşağıdaki "Ekranların kullandığı yüz").
   Kayıtlar yalnız sayfanın belleğinde durur; localStorage ve sessionStorage okunmaz, yazılmaz. */
(function () {
  'use strict';
  var KOK = '/panel/people-v1', SURE = 20000;
  var el = document.documentElement;
  var KAYNAK = {
    baglam: ['/admin/context', function (j) { return typeof j.csrf === 'string' ? j : null; }],
    birim: ['/admin/units', liste], tur: ['/admin/unit-types', liste],
    unvan: ['/admin/titles?all=1', function (j) { return Array.isArray(j.items) && Array.isArray(j.groups) ? j : null; }],
    kisi: ['/admin/hr/people', liste],
    sehir: ['/admin/cities', function (j) { return Array.isArray(j.cities) ? j.cities : null; }],
    izintalep: ['/admin/leave-requests', liste],
    /* Yönetici ucu kullanmayan ekran (Görevler): yönetici doğrulaması istemez, kendi oturumunun bilgisi yeter. */
    oturum: ['/context', function (j) { return typeof j.csrf === 'string' ? j : null; }],
    izinozet: ['/admin/leave-overview', function (j) { return Array.isArray(j.people) && Array.isArray(j.types) && Array.isArray(j.holidays) ? j : null; }]
  };
  var istenen = (el.getAttribute('data-bky-gercek') || '').split(' ').filter(Boolean);
  var kisisel = istenen.indexOf('oturum') >= 0;
  if (!kisisel) istenen.unshift('baglam');
  var gerekli = el.getAttribute('data-bky-gerekli') || '';
  var KAYITSIZ = 'Henüz sunucuya kaydedilmiyor';
  var veri = {}, alindi = null;

  function liste(j) { return Array.isArray(j.items) ? j.items : null; }
  function hata(durum, metin) { var e = new Error(metin); e.durum = durum; return e; }
  function varsayilan(durum) {
    if (durum === 401) return 'Oturumunuz sona ermiş. Yeniden giriş yapın.';
    if (durum === 403) return 'Bu işlem için yetkiniz yok ya da yönetici doğrulamanızın süresi doldu. Sayfayı yenileyip yeniden doğrulayın.';
    if (durum === 409) return 'Kayıt siz açtıktan sonra değişti. Güncel bilgiyi yeniden alın.';
    if (durum === 0) return 'Sunucuya ulaşılamadı.';
    return 'Sunucu isteği tamamlayamadı (' + durum + ').';
  }
  function istek(yontem, yol, govde) {
    var kes = new AbortController(), t = setTimeout(function () { kes.abort(); }, SURE);
    var o = { method: yontem, credentials: 'same-origin', cache: 'no-store', signal: kes.signal, headers: { Accept: 'application/json' } };
    if (yontem !== 'GET') { o.headers['Content-Type'] = 'application/json'; o.headers['X-CSRF-Token'] = veri.baglam.csrf; o.body = JSON.stringify(govde); }
    return fetch(KOK + yol, o).then(function (r) {
      return r.json().catch(function () { return null; }).then(function (j) {
        if (!r.ok) throw hata(r.status, j && typeof j.error === 'string' && j.error ? j.error : varsayilan(r.status));
        if (!j || typeof j !== 'object') throw hata(502, 'Sunucudan beklenmeyen bir yanıt geldi.');
        return j;
      });
    }, function () { throw hata(0, varsayilan(0)); }).finally(function () { clearTimeout(t); });
  }
  function yenile() {
    return Promise.all(istenen.map(function (k) {
      return istek('GET', KAYNAK[k][0]).then(function (j) {
        var v = KAYNAK[k][1](j);
        if (!v) throw hata(502, 'Sunucudan beklenmeyen bir yanıt geldi.');
        return v;
      });
    })).then(function (l) {
      var y = {}; istenen.forEach(function (k, i) { y[k] = l[i]; });
      if (kisisel) y.baglam = y.oturum;
      veri = y; alindi = new Date(); return y;
    });
  }
  /* Sunucuya yazar, sonra güncel kayıtları yeniden alır. Dönen söz ancak sunucu yanıtından sonra çözülür.
     Sonuçta _eski=true ise kayıt yazılmış, ama liste yenilenememiştir. */
  function yaz(yontem, yol, govde) {
    return istek(yontem, yol, govde).then(function (j) {
      return yenile().then(function () { return j; }, function () { return Object.assign({}, j, { _eski: true }); });
    }, function (e) {
      if (e.durum === 0) throw hata(0, 'Sunucudan yanıt gelmedi; kaydın yazılıp yazılmadığı bilinmiyor. Yeniden kaydetmeden önce sayfayı yenileyip kontrol edin.');
      if (e.durum !== 409) throw e;
      return yenile().then(function () { throw e; }, function () { throw e; });
    });
  }

  /* ---------- yükleniyor, hata ve boş durumları ---------- */
  function durum(baslik, metin, dugmeler) {
    var k = document.getElementById('bky-durum');
    if (k) k.remove();
    if (!baslik) return;
    k = document.createElement('main'); k.id = 'bky-durum'; k.className = 'bky-durum';
    var h = document.createElement('h1'), p = document.createElement('p'), d = document.createElement('div');
    h.textContent = baslik; p.textContent = metin; p.setAttribute('role', dugmeler ? 'alert' : 'status');
    (dugmeler || []).forEach(function (x) {
      var b = document.createElement(typeof x[1] === 'string' ? 'a' : 'button');
      if (typeof x[1] === 'string') b.href = x[1]; else { b.type = 'button'; b.onclick = x[1]; }
      b.textContent = x[0]; d.appendChild(b);
    });
    k.append(h, p, d); document.body.appendChild(k);
  }
  function hataGoster(e, tekrar) {
    var panel = ['Çalışma Sayfam', '/panel'];
    if (e.durum === 401) return durum('Oturumunuz sona ermiş', 'Kayıtları görmek için yeniden giriş yapın.', [['Giriş yap', '/giris']]);
    if (e.durum === 403 && kisisel) return durum('Bu sayfayı açma yetkiniz yok', 'Portal yöneticinize başvurun.', [panel]);
    if (e.durum === 403) return durum('Yönetici doğrulaması gerekiyor', 'Bu ekran yönetici yetkisi ve yeni yapılmış iki adımlı doğrulama ister. Yetkiniz varsa yeniden doğrulayın; yoksa portal yöneticinize başvurun.',
      [['Yeniden doğrula', '/giris/yeniden-dogrula?next=' + encodeURIComponent(location.pathname)], panel]);
    durum('Kayıtlar alınamadı', (e.message || varsayilan(0)) + ' Ekranda örnek veri gösterilmez.', [['Yeniden dene', tekrar], panel]);
  }

  /* ---------- ortak yardımcılar ---------- */
  function kucuk(s) { return String(s == null ? '' : s).trim().replace(/\s+/g, ' ').toLocaleLowerCase('tr'); }
  function sirala(l, f) { return l.slice().sort(function (a, b) { return f(a).localeCompare(f(b), 'tr'); }); }
  function adi(p) { return (p.first_name + ' ' + p.last_name).trim(); }
  function harf(ad) { var t = String(ad).trim().split(/\s+/); return (t[0].charAt(0) + (t.length > 1 ? t[t.length - 1].charAt(0) : '')).toLocaleUpperCase('tr'); }
  function iki(n) { return (n < 10 ? '0' : '') + n; }
  function ne_zaman() { return iki(alindi.getDate()) + '.' + iki(alindi.getMonth() + 1) + '.' + alindi.getFullYear() + ' ' + iki(alindi.getHours()) + ':' + iki(alindi.getMinutes()); }
  function kimlik() {
    if (crypto.randomUUID) return crypto.randomUUID();
    var b = crypto.getRandomValues(new Uint8Array(16)); b[6] = b[6] & 15 | 64; b[8] = b[8] & 63 | 128;
    return Array.from(b, function (x) { return (x + 256).toString(16).slice(1); }).join('').replace(/^(.{8})(.{4})(.{4})(.{4})/, '$1-$2-$3-$4-');
  }
  function ben() {
    var p = (veri.kisi || []).find(function (x) { return x.subject === veri.baglam.subject; });
    return p ? { ad: adi(p), alt: p.title || '', ini: harf(adi(p)) } : { ad: 'Yönetici oturumu', alt: 'Personel kaydı eşleşmemiş', ini: '–' };
  }

  /* ---------- Organizasyon Tanımları'nın kayıt biçimi ---------- */
  function tanim() {
    var kod = {}, unvanAd = {}, unvanId = {}, grup = {};
    veri.birim.forEach(function (u) { kod[u.id] = u.code; });
    veri.unvan.groups.forEach(function (g) { grup[g.id] = g.name; });
    var turKod = {}; (veri.tur || []).forEach(function (t) { turKod[t.id] = t.code; });
    var titles = veri.unvan.items.map(function (t) { return { id: t.id, ad: t.name, grup: t.group_name || grup[t.group_id] || '—', gid: t.group_id, aktif: t.active, into: t.merged_into || '', kisi: t.used_count, v: t.version }; });
    titles.forEach(function (t) { unvanId[t.id] = t; unvanAd[kucuk(t.ad)] = t; });
    function hedef(t) { var n = 0; while (t && t.into && unvanId[t.into] && n++ < 20) t = unvanId[t.into]; return t; }
    var kisi = (veri.kisi || []).filter(function (p) { return p.active; }).map(function (p) {
      return { id: p.subject, ad: adi(p), u: kod[p.unit_id] || '', t: (p.titles || []).map(function (t) { return t.id; }), tam: p.title || '', amir: p.manager || null };
    });
    var units = veri.birim.map(function (u) {
      return { k: u.code, id: u.id, v: u.version, ad: u.name, tur: turKod[u.unit_type_id] || '', turAd: u.unit_type ? u.unit_type.name : '', ust: kod[u.parent_id] || '', lok: u.city_code || '',
        mt: u.manager_title_raw || '', mtv: u.manager_title || '', yon: u.manager_subject || '', fb: kod[u.functional_unit_id] || '', ord: u.sort_order || 0, aktif: u.active };
    });
    var kadro = [];
    veri.birim.forEach(function (u) {
      var satir = {};
      function ekle(t, bas) {
        if (!t) return null;
        if (!satir[t.id]) { satir[t.id] = { u: u.code, t: t.id, ad: t.ad, grup: t.grup || '', bas: !!bas, f: [] }; kadro.push(satir[t.id]); }
        return satir[t.id];
      }
      if (u.manager_title) ekle(hedef(unvanAd[kucuk(u.manager_title)]) || { id: 'm:' + u.manager_title, ad: u.manager_title, grup: '' }, true);
      (u.titles || []).forEach(function (t) { ekle(hedef(unvanId[t.id]) || { id: t.id, ad: t.name, grup: '' }); });
      kisi.forEach(function (p) {
        if (p.u !== u.code) return;
        if (!p.t.length) { ekle({ id: '-', ad: 'Unvan girilmemiş', grup: '' }).f.push(p); return; }
        p.t.forEach(function (id) { ekle(hedef(unvanId[id]) || { id: id, ad: p.tam, grup: '' }).f.push(p); });
      });
    });
    return { units: units, titles: titles, kadro: kadro, kisi: kisi,
      types: (veri.tur || []).map(function (t) { return { k: t.code, id: t.id, v: t.version, ad: t.name, myon: t.default_manager_title, ord: t.sort_order, aktif: t.active }; }),
      groups: veri.unvan.groups.map(function (g) { return { id: g.id, ad: g.name, aktif: g.active }; }),
      locs: sirala((veri.sehir || []).map(function (c) { return { id: c.code, ad: c.name, aktif: c.active !== false }; }), function (c) { return c.ad; }) };
  }

  /* ---------- Organizasyon Şeması'nın çizim verisi: kutular birim ağacından kurulur ---------- */
  var RENK = { YHD: 'd-yh', KGID: 'd-kg', YAD: 'd-ya', UID: 'd-ul', STB: 'd-tm' };
  var MAKAM = { gb: 'YK', sb: 'SBK', sm: '0006', gm: '0034', rdk: 'RDK' };
  var GM = 'Genel Merkez';
  function sema() {
    var T = tanim(), U = {}, alt = {}, P = [], yer = {};
    var dolu = {}; T.kisi.forEach(function (p) { dolu[p.u] = 1; });
    T.units.filter(function (u) { return u.aktif || dolu[u.k]; }).forEach(function (u) { U[u.k] = u; });
    Object.keys(U).forEach(function (k) { var a = U[U[k].ust] ? U[k].ust : ''; (alt[a] = alt[a] || []).push(U[k]); });
    Object.keys(alt).forEach(function (k) { alt[k].sort(function (a, b) { return a.ord - b.ord || a.ad.localeCompare(b.ad, 'tr'); }); });
    function altlar(k) { return alt[k] || []; }
    function torun(k) { return altlar(k).reduce(function (a, u) { return a.concat([u], torun(u.k)); }, []); }
    var no = {}; Object.keys(U).forEach(function (k, i) { no[k] = 'b' + i; });
    var kisiler = {}; T.kisi.forEach(function (p) { kisiler[p.id] = p; });
    var fonk = {}; // birim -> fonksiyonel bağlı olduğu Genel Merkez birimi (en yakın üst kayıt)
    function fonkOf(k) { var n = 0, u = U[k]; while (u && n++ < 50) { if (u.fb && U[u.fb]) return u.fb; if (fnk[u.k]) return u.k; u = U[u.ust]; } return ''; }
    var gmAlt = torun(MAKAM.gm).filter(function (u) { return !ust(u.k, 'STB'); });
    function ust(k, a) { var n = 0, u = U[k]; while (u && n++ < 50) { if (u.k === a) return true; u = U[u.ust]; } return false; }
    var fnk = {}; gmAlt.forEach(function (u) { if (u.tur === 'MUDURLUK' || u.tur === '' && /Müdürlüğü$/.test(u.ad)) fnk[u.k] = 1; });
    T.units.forEach(function (u) { if (U[u.k] && u.fb && U[u.fb]) fnk[u.fb] = 1; });
    Object.keys(U).forEach(function (k) { fonk[k] = fonkOf(k); });

    // Birimin pozisyonları: yönetici önce; kişisi olmayan her tanımlı unvan "Boş kadro" olarak görünür.
    var satirlar = {}; T.kadro.forEach(function (r) { (satirlar[r.u] = satirlar[r.u] || []).push(r); });
    function koy(u, o) {
      var p = Object.assign({ id: P.length, sub: '', name: 'Boş kadro', title: '', full: '', loc: GM, tag: u.ad, birim: u.ad, kod: u.k, u: no[u.k], d: 'mk', f: fonk[u.k] ? [fonk[u.k]] : [], head: false, kad: true, bos: true, av: -1, ini: '–' }, o);
      p.full = p.full || p.title; P.push(p); return p.id;
    }
    function pozisyon(k, ek) {
      var u = U[k], bas = null, l = [], gorulen = {}, y = kisiler[u.yon];
      function kisi(p, head) { gorulen[p.id] = 1; return koy(u, Object.assign({ sub: p.id, name: p.ad, title: p.tam || 'Unvan girilmemiş', ini: harf(p.ad), bos: false, head: head }, ek)); }
      if (y) bas = kisi(y, true);
      (satirlar[k] || []).forEach(function (r) {
        var f = r.f.filter(function (p) { return !gorulen[p.id]; });
        if (r.bas) {
          if (bas === null) { bas = f.length ? kisi(f.shift(), true) : koy(u, Object.assign({ title: r.ad, head: true }, ek)); }
          f.forEach(function (p) { l.push(kisi(p, false)); });
          return;
        }
        if (!r.f.length) l.push(koy(u, Object.assign({ title: r.ad }, ek)));
        else f.forEach(function (p) { l.push(kisi(p, false)); });
      });
      return { bas: bas, l: l, hepsi: (bas === null ? [] : [bas]).concat(l) };
    }
    function kutu(u, ek) { // birim kutusu; alt birimler kutunun içinde ayrı başlıkla durur
      var z = pozisyon(u.k, ek), subs = torun(u.k).map(function (a) { return { label: a.ad + ' (alt birim)', kod: a.k, ids: pozisyon(a.k, ek).hepsi }; });
      return { k: no[u.k], kod: u.k, label: u.ad, ids: z.hepsi, bas: z.bas, subs: subs, sub: [].concat.apply([], subs.map(function (s) { return s.ids; })) };
    }
    function dugumler(b) {
      return [{ k: b.k, label: b.label, l: b.ids }].concat(b.subs.map(function (s) { return { k: no[s.kod], label: s.label, l: s.ids }; })).filter(function (n) { return n.l.length; })
        .map(function (n) { return { k: n.k, label: n.label, head: n.l[0], kids: n.l.slice(1) }; });
    }

    var D = { M: {}, MK: {}, COLS: [], SB: [], FNS: [], FNGM: {}, FDIR: {}, TCLS: {}, BIRIM: [['', 'Tümü'], ['d:mk', 'Makam']], LOCS: [GM], PLACES: [], TEM: [], EX: [], COLOR: { mk: 'd-mk', sb: 'd-mk' }, SUBE: 'Şube' };
    var kullanildi = {}, digerMakam = [], sube = U[MAKAM.sm];
    if (sube) { D.SUBE = sube.ad; D.LOCS.push(sube.ad); D.PLACES.push({ loc: sube.ad, label: sube.ad }); }
    Object.keys(MAKAM).forEach(function (m) {
      var u = U[MAKAM[m]]; if (!u) return; kullanildi[u.k] = 1;
      var z = pozisyon(u.k, { loc: m === 'sb' || m === 'sm' ? D.SUBE : GM, tag: 'Makam', kad: false, d: 'mk' });
      if (z.bas === null) z.bas = koy(u, { title: u.mtv || 'Yönetici unvanı tanımlı değil', tag: 'Makam', kad: false, head: true, loc: m === 'sb' || m === 'sm' ? D.SUBE : GM });
      D.M[m] = z.bas; D.MK[m] = { ust: P[z.bas].title, alt: u.ad };
      if (m === 'rdk' && z.l.length) { D.M.ic = z.l.shift(); D.MK.ic = { ust: P[D.M.ic].title, alt: u.ad }; }
      if (z.l.length) digerMakam.push({ k: no[u.k] + 'x', label: u.ad + ' · diğer unvanlar', ids: z.l, sub: [], subs: [], sube: m === 'sm' || m === 'sb' });
    });
    if (sube) {
      var sek = { loc: D.SUBE, d: 'sb' };
      digerMakam.filter(function (b) { return b.sube; }).forEach(function (b) { b.ids.forEach(function (i) { P[i].d = 'sb'; }); D.SB.push(b); });
      altlar(sube.k).forEach(function (u) { D.SB.push(kutu(u, sek)); });
      D.BIRIM.push(['d:sb', sube.ad + ' alt birimleri']);
    }
    function sutun(u, altYazi) {
      var k = 'c' + no[u.k], cls = RENK[u.k] || 'd-yh', c = { k: k, title: u.ad, tur: u.turAd, sub: altYazi, name: null, cls: cls, units: [], nodes: [] };
      D.COLOR[k] = cls; D.BIRIM.push(['d:' + k, u.ad]);
      if (u.k === 'STB') {
        var z0 = pozisyon(u.k, { d: k, tag: u.ad });
        if (z0.bas !== null) c.name = z0.bas;
        if (z0.l.length) c.units.push({ k: no[u.k] + 'x', label: u.ad + ' · doğrudan bağlı', ids: z0.l, sub: [], subs: [] });
        var heads = [];
        altlar(u.k).forEach(function (t) {
          var kisa = t.ad.replace(/ Temsilciliği$/, ''), ek = { loc: kisa, d: k, u: 'tems' }, z = pozisyon(t.k, Object.assign({}, ek, { tag: 'Temsilcilik' }));
          if (z.bas === null) z.bas = koy(t, Object.assign({}, ek, { title: 'Yönetici unvanı tanımlı değil', tag: 'Temsilcilik', head: true }));
          P[z.bas].title += ' · ' + kisa;
          var kids = z.l.concat.apply(z.l, torun(t.k).map(function (a) { if (fonk[a.k]) D.TCLS[a.ad] = fonk[a.k]; return pozisyon(a.k, ek).hepsi; }));
          heads.push(z.bas); D.TEM.push([kisa, z.bas, t.ad, torun(t.k).length]); D.LOCS.push(kisa); D.PLACES.push({ loc: kisa, label: t.ad });
          c.nodes.push({ k: 't' + no[t.k], label: t.ad, head: z.bas, kids: kids });
        });
        if (heads.length) { c.units.push({ k: 'tems', label: 'Temsilciler', ids: heads, sub: [], subs: [] }); }
        D.TM = c; return c;
      }
      var z = pozisyon(u.k, { d: k, tag: u.ad });
      if (z.bas !== null) c.name = z.bas;
      if (z.l.length) { c.units.push({ k: no[u.k] + 'x', label: u.ad + ' · doğrudan bağlı', ids: z.l, sub: [], subs: [] }); c.nodes.push({ k: no[u.k] + 'x', label: u.ad, head: z.l[0], kids: z.l.slice(1) }); }
      altlar(u.k).forEach(function (a) { var b = kutu(a, { d: k }); c.units.push(b); D.BIRIM.push(['u:' + b.k, '– ' + b.label]); torun(a.k).forEach(function (s) { D.BIRIM.push(['u:' + no[s.k], '– ' + s.ad]); }); c.nodes = c.nodes.concat(dugumler(b)); });
      return c;
    }
    altlar(MAKAM.gm).forEach(function (u) { D.COLS.push(sutun(u, u.k === 'STB' ? altlar(u.k).length + ' temsilcilik' : altlar(u.k).length ? altlar(u.k).length + ' birim' : U[MAKAM.gm].ad + ' birimine bağlı')); });
    // Bilinen makam ağacının dışında kalan birimler de gösterilir; hiçbir birim şemadan düşmez.
    ['', MAKAM.gb, MAKAM.sb, MAKAM.rdk].forEach(function (a) { altlar(a).forEach(function (u) { if (!kullanildi[u.k]) D.COLS.push(sutun(u, a && U[a] ? U[a].ad + ' birimine bağlı' : 'Üst birimi yok')); }); });
    var gmx = digerMakam.filter(function (b) { return !b.sube; });
    if (gmx.length) { D.COLOR.mkx = 'd-mk'; D.BIRIM.push(['d:mkx', 'Makam birimleri']); gmx.forEach(function (b) { b.ids.forEach(function (i) { P[i].d = 'mkx'; }); }); D.COLS.unshift({ k: 'mkx', title: 'Makam birimleri', tur: 'Makam', sub: 'Doğrudan bağlı unvanlar', name: null, cls: 'd-mk', units: gmx, nodes: gmx.map(function (b) { return { k: b.k, label: b.label, head: b.ids[0], kids: b.ids.slice(1) }; }) }); }
    D.TM = D.TM || { k: 'tm', title: 'Temsilcilikler', sub: '', name: null, cls: 'd-tm', units: [], nodes: [] };

    Object.keys(fnk).sort(function (a, b) { return U[a].ad.localeCompare(U[b].ad, 'tr'); }).forEach(function (k) {
      D.FNS.push(k); D.FNGM[k] = U[k].ad;
      var c = D.COLS.find(function (x) { return x.units.some(function (b) { return b.kod === k || (b.subs || []).some(function (s) { return s.kod === k; }); }) || x.k === 'c' + no[k]; });
      D.FDIR[k] = c || { title: U[k].ust && U[U[k].ust] ? U[U[k].ust].ad : U[k].ad, cls: 'd-yh', name: null };
    });
    Object.keys(D.TCLS).forEach(function (t) { D.TCLS[t] = (D.FDIR[D.TCLS[t]] || {}).cls || 'd-tm'; });

    // Amir bilgisi sunucunun hesabıdır (elle atama ve birim ağacı); burada yeniden hesaplanmaz.
    function amir(s) { var p = kisiler[s]; return p && p.amir && kisiler[p.amir] ? p.amir : null; }
    function zincir(s) { var l = [], a = amir(s); while (a && l.indexOf(a) < 0 && a !== s) { l.push(a); a = amir(a); } return l; }
    function ekip(s) { return s ? T.kisi.filter(function (p) { return amir(p.id) === s; }).map(function (p) { return p.id; }) : []; }
    function tum(s) { var l = [], q = [s]; while (q.length) ekip(q.shift()).forEach(function (x) { if (l.indexOf(x) < 0 && x !== s) { l.push(x); q.push(x); } }); return l; }
    function mesleki(k, s) { var n = 0, u = U[k]; while (u && n++ < 50) { if (u.fb && U[u.fb]) { var y = kisiler[U[u.fb].yon]; return y && y.id !== s ? y.ad : ''; } u = U[u.ust]; } return ''; }
    D.P = P;
    D.ORG = { chain: zincir, altTum: tum, ekip: ekip, amirAd: function (s) { var a = amir(s); return a ? kisiler[a].ad : ''; }, mesleki: mesleki };
    D.birimsiz = T.kisi.filter(function (p) { return !U[p.u]; }).length;
    D.kisiSay = T.kisi.length;
    D.bosSay = P.filter(function (p) { return p.bos; }).length;
    return D;
  }
  /* Verilen kart ya da sıra numaralarındaki gerçek kişi sayısı; boş kadro sayılmaz, iki kutuda duran kişi bir kez sayılır. */
  function kisiSay(P, l) { var o = {}; l.forEach(function (x) { var p = typeof x === 'number' ? P[x] : x; if (p.sub) o[p.sub] = 1; }); return Object.keys(o).length; }
  /* Üst arama kutusunun kişi ve birim sonuçları: [ad, açıklama, ekran] */
  function arama() {
    if (!veri.birim || !veri.unvan) return { kisi: [], birim: [] }; // bu listeleri almayan ekranda yalnız ekran adları aranır
    var T = tanim(), ad = {}; T.units.forEach(function (u) { ad[u.k] = u.ad; });
    return { kisi: T.kisi.map(function (p) { return [p.ad, [p.tam, ad[p.u] || 'Birimi yok'].filter(Boolean).join(' · '), 'OrganizasyonSemasiTam']; }),
      birim: T.units.filter(function (u) { return u.aktif; }).map(function (u) { return [u.ad, T.kisi.filter(function (p) { return p.u === u.k; }).length + ' personel', 'OrganizasyonTanimlari']; }) };
  }

  /* ---------- Tek kişinin kaydı (EXA-121, personel ekranları) ----------
     oku: kişi, araç, aile, kullanıcı dizini ve sicil önerisi gibi yalnız gerektiğinde alınan kayıtlar.
     gonder: yazar ama listeyi yenilemez; birden çok uca yazan form sonunda bir kez yeniler. */
  function oku(yol) { return istek('GET', yol); }
  function gonder(yontem, yol, govde) {
    return istek(yontem, yol, govde).catch(function (e) { throw e.durum === 0 ? hata(0, 'Sunucudan yanıt gelmedi; bu bölümün yazılıp yazılmadığı bilinmiyor.') : e; });
  }
  function kisiYolu(sub) { return '/admin/hr/people/' + encodeURIComponent(sub); }
  function foto(sub, surum) { return KOK + kisiYolu(sub) + '/photo?v=' + encodeURIComponent(surum); }
  /* { p: liste satırı, kart, arac, aile }. Kayıt yoksa 404 hatası. */
  function kisiKaydi(sub) {
    return Promise.all([oku(kisiYolu(sub)), oku(kisiYolu(sub) + '/vehicle'), oku('/admin/people/' + encodeURIComponent(sub) + '/family'), istek('GET', KAYNAK.kisi[0])]).then(function (l) {
      var p = (liste(l[3]) || []).find(function (x) { return x.subject === sub; });
      if (!p) throw hata(404, 'Personel kaydı bulunamadı');
      return { p: p, kart: l[0], arac: l[1], aile: liste(l[2]) || [] };
    });
  }

  /* ---------- Ekranların kullandığı yüz ---------- */
  window.BKY_GERCEK = { KAYITSIZ: KAYITSIZ, veri: function () { return veri; }, yenile: yenile, yaz: yaz, kimlik: kimlik, ben: ben, harf: harf,
    neZaman: ne_zaman, tanim: tanim, sema: sema, kisiSay: kisiSay, arama: arama,
    oku: oku, gonder: gonder, kisiYolu: kisiYolu, kisiKaydi: kisiKaydi, foto: foto };
  window.BKY_HAZIR = new Promise(function (tamam) {
    function basla() {
      durum('Kayıtlar yükleniyor', kisisel ? 'Oturum bilginiz sunucudan alınıyor.' : 'Birim, unvan ve personel kayıtları sunucudan alınıyor.');
      yenile().then(function () {
        if (gerekli && !veri[gerekli].some(function (x) { return x.active; })) {
          return durum('Henüz birim tanımı yok', 'Organizasyon şeması, birimler tanımlandıktan sonra burada görünür.', [['Organizasyon Tanımları', '/insan-kaynaklari/organizasyon-tanimlari'], ['Çalışma Sayfam', '/panel']]);
        }
        durum(''); tamam();
      }).catch(function (e) { hataGoster(e, basla); });
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', basla); else basla();
  });
})();
