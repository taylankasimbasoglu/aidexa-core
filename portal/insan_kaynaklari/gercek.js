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
    /* Organizasyon Tanımları ve Şeması: lokasyonlar, son değişiklikler, şemada gizlenenler, yapının değiştiği günler */
    lokasyon: ['/admin/locations', liste], orggunluk: ['/admin/org/changes', liste],
    gizli: ['/admin/org/hidden', function (j) { return Array.isArray(j.items) && j.version ? j : null; }], gecmis: ['/admin/org/history', function (j) { return Array.isArray(j.days) ? j : null; }],
    izintalep: ['/admin/leave-requests', liste],
    /* Yönetici ucu kullanmayan ekran (Görevler): yönetici doğrulaması istemez, kendi oturumunun bilgisi yeter. */
    oturum: ['/context', function (j) { return typeof j.csrf === 'string' ? j : null; }],
    izinozet: ['/admin/leave-overview', function (j) { return Array.isArray(j.people) && Array.isArray(j.types) && Array.isArray(j.allTypes) && Array.isArray(j.holidays) && j.settings ? j : null; }],
    isealim: ['/admin/recruitment', function (j) { return Array.isArray(j.definitions) && Array.isArray(j.positions) && Array.isArray(j.candidates) && Array.isArray(j.log) ? j : null; }],
    isebaslatma: ['/admin/onboarding', function (j) { return Array.isArray(j.items) && Array.isArray(j.removed) ? j : null; }],
    giriscikis: ['/admin/attendance', function (j) { return Array.isArray(j.people) && Array.isArray(j.days) && Array.isArray(j.leaves) && Array.isArray(j.entries) && Array.isArray(j.corrections) && Array.isArray(j.overtime) ? j : null; }],
    borc: ['/admin/para/borc', function (j) { return Array.isArray(j.turler) && Array.isArray(j.plan) && Array.isArray(j.kalem) && Array.isArray(j.kisiler) && Array.isArray(j.log) ? j : null; }],
    harcama: ['/admin/para/harcama', function (j) { return Array.isArray(j.kategoriler) && Array.isArray(j.items) && Array.isArray(j.kisiler) && Array.isArray(j.log) ? j : null; }],
    bordro: ['/admin/para/bordro', function (j) { return Array.isArray(j.tanimlar) && Array.isArray(j.donemler) && Array.isArray(j.satirlar) && Array.isArray(j.ucretler) && Array.isArray(j.log) ? j : null; }],
    butce: ['/admin/para/butce', function (j) { return Array.isArray(j.bolumler) && Array.isArray(j.planlar) && Array.isArray(j.revizyonlar) && Array.isArray(j.log) ? j : null; }],
    ailetalep: ['/admin/family-requests', liste], belgetalep: ['/admin/document-requests', liste], iletisimtalep: ['/admin/contact-requests', liste],
    kart: ['/admin/hr/records/kart', defterMi], degisiklik: ['/admin/hr/changes', function (j) { return Array.isArray(j.items) ? j : null; }],
    performans: ['/admin/hr/records/performans', defterMi], zimmet: ['/admin/hr/records/zimmet', defterMi],
    dokuman: ['/admin/hr/records/dokuman', function (j) { return defterMi(j) && Array.isArray(j.dosyalar) && Array.isArray(j.yetkiler) && !!j.onaylar && typeof j.onaylar === 'object' && !!j.numaralar ? j : null; }],
    teblig: ['/admin/hr/notices', function (j) { return Array.isArray(j.items) && Array.isArray(j.turler) && Array.isArray(j.hazir) && Array.isArray(j.gruplar) && Array.isArray(j.yerler) && Array.isArray(j.seriler) && !!j.duzen ? j : null; }],
    isg: ['/admin/hr/records/isg', defterMi], egitim: ['/admin/hr/records/egitim', defterMi], isgegitim: ['/admin/hr/learning', liste],
    isgsaglik: ['/admin/hr/safety/health', function (j) { return Array.isArray(j.items) && typeof j.kapali === 'string' ? j : null; }],
    vekalet: ['/admin/hr/delegations', function (j) { return Array.isArray(j.items) ? j : null; }],
    iktanim: ['/admin/hr/definitions', function (j) { return Array.isArray(j.items) && Array.isArray(j.log) && j.rule ? j : null; }],
    rapor: ['/admin/hr/reports', function (j) { return Array.isArray(j.candidates) && Array.isArray(j.runs) && j.reminders && j.lastRuns ? j : null; }],
    /* Benim Sayfam Yönetimi'nin kart metni, konu ve duyuruları; Bildirimler'in hatırlatmaları (iş 85). */
    sayfa: ['/admin/hr/page', function (j) { return j.texts && Array.isArray(j.topics) && Array.isArray(j.announcements) ? j : null; }],
    hatirlatma: ['/admin/hr/reminders', function (j) { return Array.isArray(j.items) && j.preferences ? j : null; }],
    ikozet: ['/admin/hr/summary', function (j) { return Array.isArray(j.onLeave) && Array.isArray(j.pending) ? j : null; }]
  };
  var istenen = (el.getAttribute('data-bky-gercek') || '').split(' ').filter(Boolean);
  var kisisel = istenen.indexOf('oturum') >= 0;
  if (!kisisel) istenen.unshift('baglam');
  /* Girişte açılan /benim-sayfam: bağlantılar portalın kendi sayfalarına gider. İK yetkisi olmayan personelde (data-gor)
     modül ekranları aranmaz, yönetici uçları çağrılmaz. */
  var gorCalisan = el.getAttribute('data-gor') === 'calisan', okunmamis = 0, ADR = window.BKY_ADRES || {};
  if (location.pathname.indexOf('/benim-sayfam') === 0) ADR.BenimSayfam = '/benim-sayfam';
  if (gorCalisan) { ADR.Gorevler = '/benim-sayfam?ekran=gorevler'; ADR.Bildirimler = '/benim-sayfam#kurum'; ADR.EgitimAkademisi = '/benim-sayfam/gelisimim'; }
  /* Çalışanın kendi okunmamış duyuru sayısı; üst çubuktaki ve menüdeki rozet bunu gösterir. */
  function okunmamisYaz(n) { if (n === okunmamis) return; okunmamis = n; document.dispatchEvent(new Event('bky-yenilendi')); }
  var gerekli = el.getAttribute('data-bky-gerekli') || '';
  var KAYITSIZ = 'Henüz sunucuya kaydedilmiyor';
  var veri = {}, alindi = null;

  function defterMi(j) { return Array.isArray(j.items) && Array.isArray(j.log) && typeof j.today === 'string' ? j : null; }
  function liste(j) { return Array.isArray(j.items) ? j.items : null; }
  function hata(durum, metin) { var e = new Error(metin); e.durum = durum; return e; }
  function varsayilan(durum) {
    if (durum === 401) return 'Oturumunuz sona ermiş. Yeniden giriş yapın.';
    if (durum === 403) return 'Bu işlem için yetkiniz yok ya da yönetici doğrulamanızın süresi doldu. Sayfayı yenileyip yeniden doğrulayın.';
    if (durum === 409) return 'Kayıt siz açtıktan sonra değişti. Güncel bilgiyi yeniden alın.';
    if (durum === 0) return 'Sunucuya ulaşılamadı.';
    return 'Sunucu isteği tamamlayamadı (' + durum + ').';
  }
  function istek(yontem, yol, govde, kok, sure) {
    var kes = new AbortController(), t = setTimeout(function () { kes.abort(); }, sure || SURE);
    var o = { method: yontem, credentials: 'same-origin', cache: 'no-store', signal: kes.signal, headers: { Accept: 'application/json' } };
    if (yontem !== 'GET') { o.headers['Content-Type'] = 'application/json'; o.headers['X-CSRF-Token'] = veri.baglam.csrf; o.body = JSON.stringify(govde); }
    return fetch((kok || KOK) + yol, o).then(function (r) {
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
      return y.gecmis && gecmisGun ? istek('GET', '/admin/org/history/' + gecmisGun).then(function (g) { return gecmiseCevir(y, g); }) : y;
    }).then(function (y) {
      veri = y; alindi = new Date(); document.dispatchEvent(new Event('bky-yenilendi')); return y;
    });
  }
  /* Geçmiş tarihli yapı (?tarih=YYYY-AA-GG): birimler, kadro ve kişilerin yeri o günün kaydından gelir; kişi adı ve resmi bugünkü karttandır. */
  var gecmisGun = istenen.indexOf('gecmis') >= 0 ? (/[?&]tarih=(\d{4}-\d{2}-\d{2})(?:&|$)/.exec(location.search) || [])[1] || '' : '';
  function gecmiseCevir(y, g) {
    var o = {}; g.people.forEach(function (p) { o[p.subject] = p; });
    y.birim = g.units;
    y.kisi = y.kisi.filter(function (p) { return o[p.subject]; }).map(function (p) { var e = o[p.subject]; return Object.assign({}, p, { unit_id: e.unit_id, active: e.active, titles: e.titles, manager: e.manager, title: e.titles.map(function (t) { return t.name; }).join(', ') }); });
    return y;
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
  function harf(ad) { var t = String(ad).replace(/ \([^)]*\)( · \d+)?$/, '').trim().split(/\s+/); return (t[0].charAt(0) + (t.length > 1 ? t[t.length - 1].charAt(0) : '')).toLocaleUpperCase('tr'); }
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
      return { k: u.code, id: u.id, v: u.version, ad: u.name, tur: turKod[u.unit_type_id] || '', turAd: u.unit_type ? u.unit_type.name : '', ust: kod[u.parent_id] || '', lok: u.city_code || '', yer: u.location_id || '',
        mt: u.manager_title_raw || '', mtv: u.manager_title || '', yon: u.manager_subject || '', fb: kod[u.functional_unit_id] || '', ord: u.sort_order || 0, aktif: u.active };
    });
    var kadro = [];
    veri.birim.forEach(function (u) {
      var satir = {};
      function ekle(t, bas) {
        if (!t) return null;
        if (!satir[t.id]) { satir[t.id] = { u: u.code, t: t.id, ad: t.ad, grup: t.grup || '', bas: !!bas, f: [], n: null, v: null, uid: u.id }; kadro.push(satir[t.id]); }
        return satir[t.id];
      }
      if (u.manager_title) ekle(hedef(unvanAd[kucuk(u.manager_title)]) || { id: 'm:' + u.manager_title, ad: u.manager_title, grup: '' }, true);
      /* n: norm kadro sayısı (null = girilmemiş), v: kadro satırının sürümü (null = birime henüz bağlanmamış) */
      (u.titles || []).forEach(function (t) { var r = ekle(hedef(unvanId[t.id]) || { id: t.id, ad: t.name, grup: '' }); if (r.t === t.id) { r.n = t.norm == null ? null : t.norm; r.v = t.version || null; } });
      kisi.forEach(function (p) {
        if (p.u !== u.code) return;
        if (!p.t.length) { ekle({ id: '-', ad: 'Unvan girilmemiş', grup: '' }).f.push(p); return; }
        p.t.forEach(function (id) { ekle(hedef(unvanId[id]) || { id: id, ad: p.tam, grup: '' }).f.push(p); });
      });
    });
    return { units: units, titles: titles, kadro: kadro, kisi: kisi,
      yerler: (veri.lokasyon || []).map(function (l) { return { id: l.id, v: l.version, ad: l.name, tur: l.kind, sehir: l.city_code || '', sehirAd: l.city || '', adres: l.address, bagli: l.parent_id || '', aktif: l.active }; }),
      gunluk: (veri.orggunluk || []).map(function (a) { return { tab: a.tab, rec: a.target, name: a.name, op: a.op, who: a.by || 'Yönetici oturumu', sub: a.subject || '', when: zaman(a.at) }; }),
      types: (veri.tur || []).map(function (t) { return { k: t.code, id: t.id, v: t.version, ad: t.name, myon: t.default_manager_title, ord: t.sort_order, aktif: t.active }; }),
      groups: veri.unvan.groups.map(function (g) { return { id: g.id, ad: g.name, aktif: g.active }; }),
      locs: sirala((veri.sehir || []).map(function (c) { return { id: c.code, ad: c.name, aktif: c.active !== false }; }), function (c) { return c.ad; }) };
  }

  /* ---------- Organizasyon Şeması'nın çizim verisi: kutular birim ağacından kurulur ---------- */
  var RENK = { YHD: 'd-yh', KGID: 'd-kg', YAD: 'd-ya', UID: 'd-ul', STB: 'd-tm' };
  var MAKAM = { gb: 'YK', sb: 'SBK', sm: '0006', gm: '0034', rdk: 'RDK' };
  var GM = 'Genel Merkez';
  function sema() {
    var T = tanim(), U = {}, alt = {}, P = [], yer = {}, bosNo = {};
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
      /* Şemada gizleme anahtarı: kişi kimliği; boş kadroda birim, unvan ve kaçıncı boş kutu olduğu. */
      var b = u.id + ':' + (p.unv && p.unv.indexOf('m:') ? p.unv : 'm'); if (p.bos) bosNo[b] = (bosNo[b] || 0) + 1;
      p.anahtar = p.bos ? 'b:' + b + ':' + (bosNo[b] - 1) : 'k:' + p.sub;
      p.full = p.full || p.title; P.push(p); return p.id;
    }
    function pozisyon(k, ek) {
      var u = U[k], bas = null, l = [], gorulen = {}, y = kisiler[u.yon];
      function kisi(p, head) { gorulen[p.id] = 1; return koy(u, Object.assign({ sub: p.id, name: p.ad, title: p.tam || 'Unvan girilmemiş', ini: harf(p.ad), bos: false, head: head }, ek)); }
      if (y) bas = kisi(y, true);
      (satirlar[k] || []).forEach(function (r) {
        var f = r.f.filter(function (p) { return !gorulen[p.id]; });
        var bosluk = r.n == null ? (r.f.length ? 0 : 1) : Math.max(0, r.n - r.f.length); // sayı girilmemişse boş unvan tek kutudur
        function boslar() { while (bosluk-- > 0) l.push(koy(u, Object.assign({ title: r.ad, unv: r.t }, ek))); }
        if (r.bas) {
          if (bas === null) { if (f.length) bas = kisi(f.shift(), true); else { bas = koy(u, Object.assign({ title: r.ad, head: true, unv: r.t }, ek)); bosluk--; } }
          else if (y && !r.f.some(function (p) { return p.id === y.id; })) bosluk--; // birim yöneticisi atanmış; makam kadrosu onundur
          f.forEach(function (p) { l.push(kisi(p, false)); }); boslar();
          return;
        }
        f.forEach(function (p) { l.push(kisi(p, false)); }); boslar();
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
    D.P = P; D.EX = gizliler(P);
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
  /* Baş harfli yuvarlağın üstüne kişinin fotoğrafı (prototipteki kişi resminin yeri); fotoğraf yoksa boş metin döner, baş harf görünür. */
  function resim(sub) { var p = sub && kisiBul(sub); return p && p.photo ? ';background-image:url("' + foto(sub, p.photo) + '");background-size:cover;background-position:center;color:transparent' : ''; }

  /* Kişileri kadro() adıyla gösteren ekranlar için aynı resim; ad kadroda tekildir (aynı adlılar sicille ayrılır). */
  var resimVeri = null, resimSub = {};
  function resimAd(ad) {
    if (resimVeri !== veri) { resimVeri = veri; resimSub = {}; if (veri.kisi) kadro().forEach(function (k) { resimSub[k.ad] = k.sub; }); }
    return resim(resimSub[ad]);
  }

  /* ---------- Hassas veri (aidexa_people/hassas.py) ----------
     hassasOzet her zaman çözülür: { acik, neden, yetki, alanlar: {alan: {maske, version}}, belgeler, turler, enCokBayt }. Özet yalnız maske taşır.
     Açık değer yalnız hassasGoster ile, tek alan olarak alınır; sunucu her çağrıyı görüntüleme kaydına yazar. Değer ekranın belleğinden başka yerde tutulmaz. */
  function hassasOzet(sub) {
    var bos = { yetki: {}, alanlar: {}, belgeler: [], turler: [], enCokBayt: 0 };
    return oku(sub ? kisiYolu(sub) + '/hassas' : '/admin/hr/hassas/yeni').then(function (j) {
      (j.gizli || []).forEach(function (f) { j.alanlar[f] = { maske: 'Yetki gerekli', version: null, gizli: true }; });  // rolün göstermediği bilgi boş sanılmasın
      return Object.assign(bos, j, { acik: true, neden: '' });
    },
      function (e) { return Object.assign(bos, { acik: false, neden: String(e.message).replace(/([^.])$/, '$1.') }); });
  }
  function hassasGoster(sub, alan) { return oku(kisiYolu(sub) + '/hassas/' + alan); }
  function hassasYaz(sub, alan, version, deger) { return gonder('PUT', kisiYolu(sub) + '/hassas/' + alan, { version: version, deger: deger }); }
  /* Dosyayı yalnız tarayıcıda okur. İçerik denetimi sunucudadır. */
  function belgeOku(d, enCok) {
    return new Promise(function (tamam, red) {
      if (!d) return red(hata(0, 'Dosya seçilmedi.'));
      if (['application/pdf', 'image/jpeg', 'image/png'].indexOf(d.type) < 0) return red(hata(0, 'Yalnız PDF, JPEG ve PNG dosyası yüklenebilir.'));
      if (!d.size || d.size > enCok) return red(hata(0, d.size ? 'Dosya en çok ' + Math.floor(enCok / 1024) + ' KB olabilir.' : 'Dosya boş.'));
      var r = new FileReader(); r.onerror = function () { red(hata(0, 'Dosya okunamadı.')); };
      r.onload = function () {
        var b = String(r.result).split(',')[1] || '';
        if (!/^(JVBERi0|\/9j\/|iVBORw0KGg)/.test(b)) return red(hata(0, 'Dosyanın içeriği PDF, JPEG veya PNG değil.'));
        tamam({ id: kimlik(), ad: d.name, boyut: d.size, icerik: b });
      }; r.readAsDataURL(d);
    });
  }
  function belgeYukle(sub, tur, b) { return gonder('PUT', kisiYolu(sub) + '/hassas/belge/' + b.id, { tur: tur, ad: b.ad, icerik: b.icerik }); }
  function belgeSil(sub, id) { return gonder('DELETE', kisiYolu(sub) + '/hassas/belge/' + id, {}); }
  function dosyaAl(yol) {
    return fetch(KOK + yol, { credentials: 'same-origin', cache: 'no-store' }).then(function (r) {
      if (r.ok) return r.blob();
      return r.json().catch(function () { return null; }).then(function (j) { throw hata(r.status, j && j.error || varsayilan(r.status)); });
    }, function () { throw hata(0, varsayilan(0)); });
  }
  function belgeIndir(sub, b) {
    return dosyaAl(kisiYolu(sub) + '/hassas/belge/' + b.id).then(function (veri) {
      var u = URL.createObjectURL(veri), a = document.createElement('a'); a.href = u; a.download = b.ad; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(u); }, 10000);
    });
  }
  /* Tebliğ dosyası (EXA-133): 700 KB'lik parçalarla yüklenir, kesilen parça yeniden denenir. mb: ayardaki sınır, yoksa boş. ilerle(yüzde).
     Yanıtı kaybolan parça yeniden gönderilebilir; sunucu aynı parçayı iki kez yazmaz. Sonuç: { id, ad, bicim, boyut }. */
  function dosyaYukle(yol, d, mb, ilerle) {
    if (!d) return Promise.reject(hata(0, 'Dosya seçilmedi.'));
    if (!d.size) return Promise.reject(hata(0, 'Dosya boş.'));
    if (mb && d.size > mb * 1048576) return Promise.reject(hata(0, 'Dosya en çok ' + mb + ' MB olabilir.'));
    var id = kimlik(), bicim = '';
    function oku64(b) {
      return new Promise(function (tamam, red) { var r = new FileReader(); r.onerror = function () { red(hata(0, 'Dosya okunamadı.')); }; r.onload = function () { tamam(String(r.result).split(',')[1] || ''); }; r.readAsDataURL(b); });
    }
    function gonderParca(i, icerik, kalan) {
      return istek('PUT', yol + '/' + id + '/' + i, { icerik: icerik }, null, 180000).catch(function (e) {
        if (!kalan || e.durum && e.durum < 500) throw e.durum === 0 ? hata(0, 'Bağlantı kesildi, dosya yüklenemedi. Yeniden deneyin.') : e;
        return new Promise(function (t) { setTimeout(t, 1500); }).then(function () { return gonderParca(i, icerik, kalan - 1); });
      });
    }
    return oku64(d.slice(0, 12)).then(function (bas) {
      bicim = /^JVBERi0/.test(bas) ? 'application/pdf' : /^\/9j\//.test(bas) ? 'image/jpeg' : /^iVBORw0KGg/.test(bas) ? 'image/png' : '';
      if (!bicim) throw hata(0, 'Yalnız PDF, JPEG ve PNG dosyası yüklenebilir. Word ve Excel dosyasını önce PDF olarak kaydedin.');
      return bicim === 'application/pdf' ? pdfAc(d).then(function (x) { return x.loadingTask.destroy(); }) : null;  // açılamayan ya da parolalı PDF personele gitmez
    }).then(function () { return istek('PUT', yol + '/' + id, { ad: d.name, boyut: d.size }); }).then(function (j) {
      function sirada(i) {
        if (ilerle) ilerle(Math.round(i * 100 / j.parca));
        return i === j.parca ? null : oku64(d.slice(i * j.parcaBoyu, (i + 1) * j.parcaBoyu)).then(function (b) { return gonderParca(i, b, 2); }).then(function () { return sirada(i + 1); });
      }
      return sirada(0);
    }).then(function () { return { id: id, ad: d.name.replace(/\.[^.]*$/, ''), bicim: bicim, boyut: d.size }; });
  }
  /* PDF sayfa içinde pdf.js ile çizilir (pdfjs/); belgedeki betik çalışmaz. kaynak: dosya ya da sunucu yolu. */
  var pdfjs = null, VARLIK = document.documentElement.getAttribute('data-bky-varlik');
  function pdfAc(kaynak) {
    pdfjs = pdfjs || import(VARLIK + 'pdfjs/pdf.min.mjs').then(function (m) { m.GlobalWorkerOptions.workerSrc = VARLIK + 'pdfjs/pdf.worker.min.mjs'; return m; }, function () { pdfjs = null; throw hata(0, 'PDF görüntüleyici yüklenemedi. Sayfayı yenileyin.'); });
    return Promise.all([pdfjs, typeof kaynak === 'string' ? dosyaAl(kaynak).then(function (b) { return b.arrayBuffer(); }) : kaynak.arrayBuffer()]).then(function (l) {
      return l[0].getDocument({ data: new Uint8Array(l[1]), useWasm: false, wasmUrl: VARLIK + 'pdfjs/', enableXfa: false }).promise.catch(function (e) { throw hata(0, e && e.name === 'PasswordException' ? 'PDF parolalı. Parolasını kaldırıp yeniden kaydedin.' : 'PDF açılamadı. Dosya bozuk olabilir.'); });
    });
  }
  /* PDF'i e içine çizer. Sayfaların yeri baştan ayrılır, görünen sayfa çizilir. o: { kok: kaydırılan kutu, acildi(), hata(metin) }.
     Dönen: kapat() bırakır; hepsi() yazdırmadan önce bütün sayfaları çizer. */
  function pdfYaz(e, kaynak, ad, o) {
    var belge = null, goz = null, bitti = false, S = [];
    function ciz(k, en) {
      if (!k._p) return k._s; var p = k._p, c = document.createElement('canvas'), v0 = p.getViewport({ scale: 1 }), v = p.getViewport({ scale: Math.min(3, Math.max(k.clientWidth, en || 0) / v0.width * (window.devicePixelRatio || 1)) });
      k._p = null; c.width = Math.ceil(v.width); c.height = Math.ceil(v.height); k.appendChild(c);
      k._s = p.render({ canvas: c, viewport: v }).promise.catch(function () { if (!bitti) o.hata('Sayfa çizilemedi. Dosyayı indirip okuyabilirsiniz.'); }); return k._s;
    }
    function sayfa(d, i) {
      if (bitti || i > d.numPages) return null;
      return d.getPage(i).then(function (p) { var v = p.getViewport({ scale: 1 }), k = document.createElement('div'); k.style.aspectRatio = v.width + ' / ' + v.height; k.setAttribute('role', 'img'); k.setAttribute('aria-label', ad + ', sayfa ' + i + ' / ' + d.numPages); k._p = p; S.push(k); return sayfa(d, i + 1); });
    }
    e.textContent = 'Belge açılıyor…';
    var hazir = pdfAc(kaynak).then(function (d) {
      if (bitti) { d.loadingTask.destroy(); return; } belge = d;
      return Promise.resolve(sayfa(d, 1)).then(function () {
        if (bitti) return; e.replaceChildren.apply(e, S);
        goz = new IntersectionObserver(function (L) { L.forEach(function (x) { if (x.isIntersecting) ciz(x.target); }); }, { root: o.kok || null, rootMargin: '600px 0px' });
        S.forEach(function (k) { goz.observe(k); }); if (o.acildi) o.acildi();
      });
    }).catch(function (h) { if (!bitti) { e.textContent = ''; o.hata(h.message, true); } });
    return { kapat: function () { bitti = true; if (goz) goz.disconnect(); if (belge) belge.loadingTask.destroy(); e.replaceChildren(); },
      hepsi: function () { return hazir.then(function () { return S.reduce(function (z, k) { return z.then(function () { return ciz(k, 794); }); }, Promise.resolve()); }); } };
  }
  /* Seçilen resmin yüklenmeden önceki ön izlemesi (data: adresi). */
  function resimOku(d) { return new Promise(function (tamam, red) { var r = new FileReader(); r.onerror = function () { red(hata(0, 'Dosya okunamadı.')); }; r.onload = function () { tamam(String(r.result)); }; r.readAsDataURL(d); }); }
  function dosyaYolu(yol) { return KOK + yol; }
  /* Doküman Yönetimi dosyası. islem: goruntule | indir; sunucu her ikisini de kaydeder. */
  function dokumanAl(id, islem) { return dosyaAl('/admin/hr/documents/' + id + '?islem=' + islem); }
  /* Çalışanın kendisine açık kural, talimat ve kurum belgesi. */
  function benimBelgeAl(id, islem) { return dosyaAl('/me/documents/' + encodeURIComponent(id) + '?islem=' + islem); }
  /* Çalışanın onayladığı sürüm; yenisi çıksa da açılır. */
  function onayliBelgeAl(id, islem) { return dosyaAl('/me/approvals/' + encodeURIComponent(id) + '?islem=' + islem); }
  function tl(v) { var a = String(v).split('.'); return '₺ ' + a[0].replace(/\B(?=(\d{3})+$)/g, '.') + (a[1] && a[1] !== '00' ? ',' + a[1] : ''); }

  /* { p: liste satırı, kart, arac, aile, hs: hassas özet }. Kayıt yoksa 404 hatası. */
  function kisiKaydi(sub) {
    return Promise.all([oku(kisiYolu(sub)), oku(kisiYolu(sub) + '/vehicle'), oku('/admin/people/' + encodeURIComponent(sub) + '/family'), istek('GET', KAYNAK.kisi[0]), hassasOzet(sub), istek('GET', KAYNAK.kart[0])]).then(function (l) {
      var p = (liste(l[3]) || []).find(function (x) { return x.subject === sub; });
      if (!p) throw hata(404, 'Personel kaydı bulunamadı');
      return { p: p, kart: l[0], arac: l[1], aile: liste(l[2]) || [], hs: l[4], kk: kisininKarti((defterMi(l[5]) || { items: [] }).items, sub) };
    });
  }

  /* ---------- Personel kayıtları (kart defteri): çalışan ve belge türleri, deneme kuralı, metin imzaları, ayrılış ---------- */
  /* İmzası takip edilen metinler. Aydınlatma bilgilendirmedir; açık rıza isteğe bağlıdır ve ayrı alınır. */
  var METIN = [
    { id: 'm1', ad: 'Çalışan aydınlatma metni (KVKK)', tur: 'Aydınlatma', oz: 'Kurumun hangi kişisel verileri, hangi amaçla ve ne kadar süre işlediğini; çalışanın haklarını anlatır.' },
    { id: 'm2', ad: 'Kamera ve giriş-çıkış kayıtları aydınlatma metni', tur: 'Aydınlatma', oz: 'Bina güvenliği için kamera ve kartlı geçiş kayıtlarının nasıl tutulduğunu anlatır.' },
    { id: 'm3', ad: 'Sağlık verisi (kan grubu) açık rıza metni', tur: 'Açık rıza', oz: 'Acil durumda kullanılmak üzere kan grubunun kaydedilmesine izin verir. İstenildiğinde geri alınır.' },
    { id: 'm4', ad: 'Fotoğraf ve görüntü kullanımı açık rıza metni', tur: 'Açık rıza', oz: 'Fotoğraf ve videonun kurum yayınlarında kullanılmasına izin verir. Rıza vermemek işe alımı etkilemez.' },
    { id: 'm5', ad: 'Yurt dışına veri aktarımı açık rıza metni', tur: 'Açık rıza', oz: 'Yurt dışı görev ve seyahat işlemleri için verinin aktarılmasına izin verir. Yalnız gerekiyorsa alınır.' },
    { id: 'm6', ad: 'Gizlilik taahhütnamesi', tur: 'Taahhüt', oz: 'Bağışçı, yararlanıcı ve kurum bilgilerinin gizli tutulacağına ilişkin taahhüttür.' },
    { id: 'm7', ad: 'Bilgi güvenliği ve cihaz kullanım taahhütnamesi', tur: 'Taahhüt', oz: 'Hesap, parola, e-posta ve cihazların kurallara uygun kullanılacağına ilişkin taahhüttür.' },
    { id: 'm8', ad: 'Personel ve Disiplin Yönetmeliği tebliği', tur: 'Tebliğ', oz: 'Yönetmeliklerin çalışana teslim edildiğini gösterir.' },
    { id: 'm9', ad: 'Kurum aracı kullanım taahhütnamesi', tur: 'Taahhüt', arac: true, oz: 'Kurum aracını kullanma kurallarının kabul edildiğini gösterir. Yalnız araç kullananlardan alınır.' }
  ];
  var KART0 = { yaka: '', yemek: '', yol: '', tur: null, metin: [] };
  function kartL(tur) { return veri.kart ? veri.kart.items.filter(function (r) { return r.kind === tur; }) : []; }
  /* v: formdaki seçenek değeri; üç temel türde sabit kod, sonradan eklenende kaydın kimliği. */
  function calisanTurleri() { return kartL('kturu').map(function (r) { return Object.assign({ id: r.id, v: r.data.kod || r.id, version: r.version, sort: r.sort }, r.data); }); }
  function kisininKarti(items, sub) { var r = items.find(function (x) { return x.kind === 'kkart' && x.subject === sub; }); return r ? { id: r.id, version: r.version, data: Object.assign({}, KART0, r.data) } : { id: null, version: null, data: Object.assign({}, KART0) }; }
  /* Sözleşme bilgisine uyan tür: önce kişiye seçilen tür, yoksa bayrakları tutan temel tür. */
  function turOf(kk, d) {
    if (!d || !d.contract_type) return null;
    var l = calisanTurleri(), b = d.contract_type === 'belirli', x = kk && kk.tur && l.find(function (t) { return t.id === kk.tur; });
    if (x && x.belirli === b) return x;
    return temelTur(b, !b && !!d.probation_end);
  }
  function temelTur(belirli, deneme) {
    var l = calisanTurleri(), kod = belirli ? 'sozlesmeli' : deneme ? 'deneme' : 'kadrolu';
    return l.find(function (t) { return t.kod === kod; }) || l.find(function (t) { return t.belirli === belirli && (belirli || t.deneme === deneme); }) || null;
  }
  function kartYaz(changes, topic, summary) { return yaz('PUT', KAYNAK.kart[0], { changes: changes, topic: topic || '', summary: summary || '' }); }
  function degisen(kind, r, sub, data, sort) { return { kind: kind, id: r && r.id || kimlik(), version: r && r.version || null, subject: sub || null, sort: sort || 0, data: data }; }
  /* Kişiye bağlı demirbaşlar: Zimmet Paneli'nin kaydı. */
  function zimmetler(sub) {
    var items = veri.zimmet ? veri.zimmet.items : [], k = {}, g = function (v) { return String(v || '').slice(0, 10).split('-').reverse().join('.'); };
    items.forEach(function (r) { if (r.kind === 'zkalem') k[r.id] = r.data; });
    return items.filter(function (r) { return r.kind === 'zdemirbas' && r.subject === sub; }).map(function (r) {
      var d = r.data, a = k[d.k] || {};
      return { id: r.id, no: 'ZMT-' + d.no, ad: [a.ad, a.marka, a.model].filter(Boolean).join(' · ') || 'Kalem', seri: 'ZMT-' + d.no + (d.seri ? ' · ' + d.seri : ''), tarih: g(d.d), durum: d.st, tut: d.tut, cls: d.st === 'Zimmette' ? 'g' : 'a' };
    });
  }
  /* Kişinin son dönem değerlendirmesi. Genel puan, Performans ekranındaki ağırlıkla hesaplanır. */
  function performansi(sub) {
    var items = veri.performans ? veri.performans.items : [], bul = function (k) { return items.filter(function (r) { return r.kind === k; }); }, donem = {};
    bul('donem').forEach(function (r) { donem[r.id] = r.data; });
    var l = bul('degerlendirme').filter(function (r) { return r.subject === sub && donem[r.data.donem]; }).sort(function (a, b) { return donem[a.data.donem].bas < donem[b.data.donem].bas ? 1 : -1; });
    if (!l.length) return null;
    var d = l[0].data, kal = bul('kalibrasyon')[0], w = (kal ? kal.data.hedefAg : 60) / 100, y = d.yon != null ? d.yon : d.oz;
    var g360 = bul('geri360').filter(function (r) { return r.subject === sub; })[0], bir = function (n) { return (Math.round(n * 10) / 10).toFixed(1).replace('.', ','); };
    return { donem: donem[d.donem].ad, durum: d.durum, hedef: d.hedef, yetkinlik: y == null ? '' : bir(y), genel: y == null ? '' : bir(d.hedef / 20 * w + y * (1 - w)), geri: g360 ? g360.data.yanit.length + ' / ' + g360.data.kisiler.length + ' yanıt' : '' };
  }
  /* Son değişiklikler: sunucudaki denetim kaydından, değer taşımaz. */
  function degisiklikler(l) { return (l || (veri.degisiklik ? veri.degisiklik.items : [])).map(function (x) { return { kisi: x.kim || 'Sistem', islem: x.islem, ad: x.kisi, tarih: zamanYaz(x.at) }; }); }
  function kartGunlugu(konu) {
    var ad = {}; (veri.kisi || []).forEach(function (p) { ad[p.subject] = (p.first_name + ' ' + p.last_name).trim(); });
    return (veri.kart ? veri.kart.log : []).filter(function (r) { return !konu || r.topic === konu; }).map(function (r) { var a = String(r.summary).split(': '); return { kisi: ad[r.actor] || 'Yönetici', islem: a[0], ad: a.slice(1).join(': '), tarih: zamanYaz(r.created_at) }; });
  }
  function zamanYaz(v) { var d = new Date(v); return isNaN(d.getTime()) ? '' : iki(d.getDate()) + '.' + iki(d.getMonth() + 1) + '.' + d.getFullYear() + ' ' + iki(d.getHours()) + ':' + iki(d.getMinutes()); }
  /* Kişiden aranan belgeler: yabancı uyruklu koşulu yalnız ilgili personelde aranır; oran yalnız zorunluları sayar. */
  function arananBelge(turler, yabanci) { return turler.filter(function (t) { return t.kosul !== 'yabanci' || yabanci; }); }
  function dosyaVer(yol, ad) {
    return dosyaAl(yol).then(function (v) { var u = URL.createObjectURL(v), a = document.createElement('a'); a.href = u; a.download = ad; a.click(); setTimeout(function () { URL.revokeObjectURL(u); }, 1000); });
  }

  /* ---------- Onay işleri (EXA-121): İzin Takvimi, Bildirimler ve İK Paneli aynı kuralları kullanır ----------
     r: sunucunun talep satırı. Kurallar yalnız bilgilendirir; son denetim her zaman sunucudadır. */
  var AY = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];
  var IZIN_SONUC = { approve: 'talep onaylandı.', reject: 'talep reddedildi.', cancel: 'onaylı izin iptal edildi.', complete: 'izin tamamlandı olarak işlendi.' };
  function gunSay(n) { return String(Math.round(Number(n || 0) * 100) / 100).replace('.', ','); }
  function gunAy(s) { return Number(s.slice(8, 10)) + ' ' + AY[Number(s.slice(5, 7)) - 1]; }
  /* Aile ve özel gün kaydı. Yılı olmayan eski kayıtta yalnız gün ve ay yazılır. */
  var YAKIN = { self: 'Kendisi', spouse: 'Eş', child: 'Çocuk', other: 'Diğer' }, GUNTUR = { birth: 'Doğum günü', marriage: 'Evlilik günü', death: 'Vefat günü', other: 'Diğer özel gün' };
  function ozelIki(n) { return String(n).padStart(2, '0'); }
  var ozelGun = { YAKIN: YAKIN, TUR: GUNTUR, yakin: function (k) { return k === 'marriage' ? 'spouse' : k; },
    ad: function (k, t) { return (YAKIN[ozelGun.yakin(k)] || 'Aile') + ' · ' + (GUNTUR[t] || GUNTUR.other); },
    iso: function (x) { return x.year ? x.year + '-' + ozelIki(x.month) + '-' + ozelIki(x.day) : ''; },
    tarih: function (x) { return x.year ? ozelIki(x.day) + '.' + ozelIki(x.month) + '.' + x.year : x.day + ' ' + AY[x.month - 1]; } };
  function tarih(s) { return s ? gunAy(s) + ' ' + s.slice(0, 4) : '—'; }
  function aralik(a, b) { return a === b ? tarih(a) : a.slice(0, 7) === b.slice(0, 7) ? Number(a.slice(8, 10)) + ' – ' + tarih(b) : (a.slice(0, 4) === b.slice(0, 4) ? gunAy(a) : tarih(a)) + ' – ' + tarih(b); }
  /* KAR-035, KAR-038: liste başlığında Sırala ve Filtrele. S: [ad, genişlik, metin(satır), değer(satır) | null, süzgeçli mi]. Filtrele: süzgeçli sütunda süzme düğmelerine,
     ötekilerde aramaya geçer ve aramayı o sütunla sınırlar. ayar: {ara: arama kutusunun kimliği, suz: süzme grubunun kimliği, suzuk: süzgeç açık mı, q, yer: genel ipucu, genel: aramanın baktığı metin} */
  function sutunlar(ekran, alan, S, ayar) {
    var d = ekran.state[alan] || {}, q = kucuk(ayar.q), on = d.f == null ? null : S[d.f];
    function koy(o) { var y = {}; y[alan] = Object.assign({}, ekran.state[alan], o); ekran.setState(y); }
    function git(id) { setTimeout(function () { var e = document.getElementById(id); if (e) (e.matches('input') ? e : e.querySelector('button')).focus(); }, 0); }
    return {
      yer: on ? on[0] + ' sütununda ara' : ayar.yer,
      bas: S.map(function (x, i) {
        var sirali = d.k === i, suzuk = x[4] ? !!ayar.suzuk : d.f === i;
        return { ad: x[0], en: x[1], yon: sirali ? (d.t ? 'descending' : 'ascending') : 'none', sOn: sirali ? '1' : '0', fOn: suzuk ? '1' : '0', sA: x[0] + ' sütununa göre sırala', fA: x[0] + ' sütununu filtrele',
          sirala: function () { koy({ k: i, t: sirali && !d.t }); }, filtre: function () { if (x[4]) return git(ayar.suz); koy({ f: d.f === i ? null : i }); git(ayar.ara); } };
      }),
      uygula: function (L) {
        var m = on ? on[2] : ayar.genel, x = S[d.k], deger = x && (x[3] || x[2]);
        L = L.filter(function (r) { return !q || kucuk(m(r)).indexOf(q) >= 0; });
        return !x ? L : L.slice().sort(function (a, b) {
          a = deger(a); b = deger(b); var ba = a == null || a === '', bb = b == null || b === '';
          if (ba || bb) return ba - bb; /* boş değer her yönde sonda */
          return (typeof a === 'number' && typeof b === 'number' ? a - b : String(a).localeCompare(String(b), 'tr', { numeric: true })) * (d.t ? -1 : 1);
        });
      } };
  }
  function zaman(t) { var d = new Date(t || ''); return isNaN(d) ? '—' : d.toLocaleString('tr-TR', { timeZone: 'Europe/Istanbul', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }); }
  function gunEkle(s, n) { var d = new Date(s + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
  function kisiBul(sub) { return (veri.kisi || []).find(function (p) { return p.subject === sub; }) || null; }
  function izinBakiye(sub) {
    var r = veri.izinozet.people.find(function (x) { return x.subject === sub; });
    if (!r || r.as_of == null) return null;
    var hak = Number(r.carry || 0) + Number(r.earned || 0), ile = Number(r.pending || 0) + Number(r.reserved || 0), kul = Number(r.used || 0);
    return { hak: hak, ile: ile, kul: kul, kal: hak - ile - kul, asOf: r.as_of };
  }
  /* [uygun mu, başlık, açıklama] satırları */
  function izinKurallari(r) {
    var bugun = veri.izinozet.today, t = veri.izinozet.allTypes.find(function (x) { return x.code === r.kind; }), b = izinBakiye(r.subject), K = [], son = r.approval === 'manager';
    var bek = r.status === 'pending', kisi = kisiBul(r.subject), ist = Number(r.requested);
    if (bek && r.manager_status === 'pending') K.push([0, 'Amir onayı bekleniyor.', son ? 'Bu türde son onayı amir verir; şimdi yalnız reddedebilirsiniz.' : 'İK onayı, amir onayladıktan sonra açılır; şimdi yalnız reddedebilirsiniz.']);
    else if (r.manager_status === 'approved') K.push([1, 'Amir onayladı.', r.manager ? [r.manager_first, r.manager_last].filter(Boolean).join(' ') : '']);
    else if (r.manager_status === 'none' && bek) K.push([1, 'Amir adımı yok.', r.approval === 'hr' ? 'Bu türün onay akışı yalnız İK adımından oluşur.' : 'Personelin amiri tanımlı olmadığı için talep doğrudan İK onayına geldi.']);
    if (bek && t && t.uses_balance) {
      if (!b) K.push([0, 'Doğrulanmış bakiye yok.', 'Onaydan önce izin bakiyesi girilmeli.']);
      else K.push(b.kal >= ist ? [1, 'Bakiye yeterli.', 'Onaydan sonra ' + gunSay(b.kal - ist) + ' gün kalır.'] : [0, 'Bakiye yetersiz.', 'Kullanılabilir ' + gunSay(b.kal) + ' gün, istenen ' + gunSay(ist) + ' gün.']);
    } else if (bek && t) K.push([1, 'Bakiyeden düşmez.', t.name + ' yıllık izin bakiyesini etkilemez.']);
    if (bek && t && r.starts < bugun && !t.backdate_days) K.push([0, 'Başlangıç tarihi geçmiş.', 'Bu tür için sunucu geçmiş başlangıçlı talebi onaylamaz.']);
    if (bek && t && t.yearly_days) K.push([1, 'Yıllık sınır var.', 'Takvim yılında en çok ' + t.yearly_days + ' gün; onayda sunucu denetler.']);
    if (bek && t && t.document_name) K.push(r.document_ref ? [1, 'Belge girildi.', t.document_name + ': ' + r.document_ref] : [0, 'Belge zorunlu.', t.document_name + ' talepte girilmemiş; onaydan önce personelden isteyin.']);
    var es = (bek || r.status === 'approved') && esikDurumu(r, kisi); if (es) K.push(es);
    if (r.status === 'approved') K.push([1, son && r.manager_status === 'approved' ? 'Onaylandı.' : 'İK onayladı.', 'Onaylanan ' + gunSay(r.charged) + ' gün.' + (r.ends >= bugun ? ' Bitiş gününden sonra "Tamamla" ile kapatılır.' : ' İzin bitti; "Tamamla" ile kapatabilirsiniz.')]);
    if (kisi && kisi.active && kendi(r) && (bek || r.status === 'approved')) K.push([0, 'Bu sizin talebiniz.', 'İK yöneticisi kendi talebini sonuçlandıramaz; işlemi başka bir yetkili yapmalıdır.']);
    return K;
  }
  /* Birim eşiği (Kurallar › Birim eşiği): aynı birimde aynı gün izinli en çok kişi. Tanım yoksa satır çıkmaz; uyarıdır, onayı engellemez. */
  function esikDurumu(r, p) {
    var a = veri.izinozet.settings, o = p && p.unit_id && (a[p.unit_id] || a.threshold), en = 0, g = r.starts, n = 0;
    if (!o || !p.active) return null;
    var l = (veri.izintalep || []).filter(function (x) { var k = x.id !== r.id && x.subject !== r.subject && /^(pending|approved|completed)$/.test(x.status) && x.starts <= r.ends && x.ends >= r.starts && kisiBul(x.subject); return k && k.active && k.unit_id === p.unit_id; });
    for (; g <= r.ends && n < 366; g = gunEkle(g, 1), n++) en = Math.max(en, l.filter(function (x) { return x.starts <= g && x.ends >= g; }).length + 1);
    return en > o.data.limit ? [0, 'Birim eşiği aşılıyor.', 'Bu izinle aynı gün ' + en + ' kişi izinli olur; eşik ' + o.data.limit + ' kişi.'] : [1, 'Birim eşiği aşılmıyor.', 'Aynı gün en çok ' + en + ' kişi izinli; eşik ' + o.data.limit + ' kişi.'];
  }
  function kendi(r) { return r.subject === veri.baglam.subject; }
  /* Onay zinciri: talep eden, amir (varsa), İK. tarih: sunucu zamanı ya da boş. */
  function izinZinciri(r) {
    var bek = r.status === 'pending', amirde = bek && r.manager_status === 'pending', ad = adi(r), p = kisiBul(r.subject), m = r.manager && kisiBul(r.manager), ms = r.manager_status;
    var Y = '#0e6b2f', K = '#b10e1c', T = '#8a4500', N = '#39424e';
    function Z(o) { return Object.assign({ not: '', done: false, rej: false, wait: false, next: true, fg: N, tarih: '' }, o); }
    var l = [Z({ ini: harf(ad), ad: ad, unvan: p && p.title || 'Unvan girilmemiş', rol: 'Talep eden', durum: r.entered_by ? 'İK girdi' : 'Talep etti', tarih: r.created_at, not: r.entered_by ? 'Giren: ' + ([r.entered_first, r.entered_last].filter(Boolean).join(' ') || 'İK kullanıcısı') : '', done: true, fg: Y })];
    if (ms !== 'none') {
      var on = ms === 'approved', ret = ms === 'rejected', mad = [r.manager_first, r.manager_last].filter(Boolean).join(' ');
      l.push(Z({ ini: harf(mad || '–'), ad: mad, unvan: m && m.title || '', rol: 'Amir', durum: on ? 'Onayladı' : ret ? 'Reddetti' : amirde ? 'Bekliyor' : 'Karar vermedi', tarih: r.manager_at, not: r.manager_note ? 'Not: ' + r.manager_note : '',
        done: on, rej: ret, wait: amirde, fg: on ? Y : ret ? K : amirde ? T : N }));
    }
    if (r.approval === 'manager' && ms !== 'none' && r.status !== 'cancelled' && r.status !== 'completed') { l[l.length - 1].next = false; return l; }
    var amirRet = ms === 'rejected', ok = r.status === 'approved' || r.status === 'completed', ikRet = r.status === 'rejected' && !amirRet;
    l.push(Z({ ini: 'İK', ad: 'İnsan Kaynakları', unvan: 'Son onay', rol: 'İK', next: false, done: ok, rej: ikRet, wait: bek && !amirde,
      durum: bek ? (amirde ? 'Amirden sonra' : 'Sırada') : r.status === 'completed' ? 'Tamamlandı' : ok ? 'Onayladı' : r.status === 'cancelled' ? 'İptal edildi' : amirRet ? 'Süreç durdu' : 'Reddetti',
      tarih: bek || amirRet ? '' : r.updated_at, fg: ok ? Y : ikRet ? K : bek && !amirde ? T : N }));
    return l;
  }
  function gunGecerli(g) { return /^\d+(\.\d{1,2})?$/.test(String(g)) && Number(g) > 0; }
  /* yaz() için [yöntem, yol, gövde]; gün yalnız onayda gider */
  function izinIstegi(r, islem, gun) {
    var g = { version: r.version, action: islem };
    if (islem === 'approve') g.charged = String(gun);
    return ['PATCH', '/admin/leave-requests/' + encodeURIComponent(r.subject) + '/' + r.id, g];
  }
  function aileIstegi(r, islem, not) { return ['PATCH', '/admin/family-requests/' + r.id, { version: r.version, action: islem, note: not || null }]; }
  function iletisimIstegi(r, islem, not) { return ['PATCH', '/admin/contact-requests/' + r.id, { version: r.version, action: islem, note: not || null }]; }
  function belgeIstegi(r, islem, teslim, not) { return ['PATCH', '/admin/document-requests/' + r.id, { version: r.version, action: islem, delivery: islem === 'deliver' ? teslim : null, note: not || null }]; }
  function belgeAcik(r) { return r.status === 'received' || r.status === 'preparing'; }
  /* Bekleyen iş sayıları; toplam yalnız İK'nın sırasındaki işlerdir, amir onayındaki izin ayrıca verilir. */
  function bekleyen(v) {
    v = v || veri;
    var iz = v.izintalep.filter(function (r) { return r.status === 'pending'; }), am = iz.filter(function (r) { return r.manager_status === 'pending'; }).length;
    var o = { izin: iz.length - am, amirde: am, aile: v.ailetalep.length, belge: v.belgetalep.filter(belgeAcik).length, iletisim: v.iletisimtalep.length };
    o.toplam = o.izin + o.aile + o.belge + o.iletisim; return o;
  }
  /* Üst bardaki rozet: ekran bu listeleri zaten aldıysa oradan, almadıysa bir kez sunucudan. */
  function bekleyenAl() {
    if (kisisel) return Promise.resolve(okunmamis); // yönetici ucu kullanmayan ekran (Görevler) onay listelerini istemez
    var k = ['izintalep', 'ailetalep', 'belgetalep', 'iletisimtalep'];
    // Okunmamış hatırlatmalar da sayılır; kişinin sessiz saatinde sayılmaz, alınamazsa onay sayısı yine görünür.
    var h = veri.hatirlatma || istek('GET', KAYNAK.hatirlatma[0]).then(KAYNAK.hatirlatma[1]).catch(function () { return null; });
    return Promise.all(k.map(function (x) { return veri[x] || istek('GET', KAYNAK[x][0]).then(KAYNAK[x][1]); }).concat([h])).then(function (l) {
      return bekleyen({ izintalep: l[0], ailetalep: l[1], belgetalep: l[2], iletisimtalep: l[3] }).toplam + (l[4] && !l[4].quietNow ? l[4].unread : 0);
    });
  }
  /* Bugünden sonraki `gun` gün: başlayacak onaylı izin, deneme süresi bitişi, çalışma yılı dönümü, doğum günü, resmî tatil. */
  function yaklasan(gun) {
    var b = veri.izinozet.today, son = gunEkle(b, gun), L = [], y = Number(b.slice(0, 4));
    function icinde(t) { return t >= b && t <= son; }
    veri.izintalep.forEach(function (r) { if (r.status === 'approved' && r.starts > b && r.starts <= son) L.push({ t: r.starts, tur: 'izin', baslik: 'İzin başlangıcı', ad: adi(r) + ' · ' + aralik(r.starts, r.ends), id: r.id }); });
    veri.kisi.filter(calisan).forEach(function (p) {
      if (p.probation_end && icinde(p.probation_end)) L.push({ t: p.probation_end, tur: 'deneme', baslik: 'Deneme süresi bitişi', ad: adi(p), id: p.subject });
      if (!p.start_date) return;
      [y, y + 1].forEach(function (z) { var t = p.start_date.slice(5) === '02-29' && new Date(Date.UTC(z, 1, 29)).getUTCMonth() !== 1 ? z + '-02-28' : z + p.start_date.slice(4), n = z - Number(p.start_date.slice(0, 4)); if (n > 0 && icinde(t)) L.push({ t: t, tur: 'yil', baslik: n + '. çalışma yılı', ad: adi(p), id: p.subject }); });
    });
    ((veri.ikozet || {}).birthdays || []).forEach(function (d) { var p = kisiBul(d.subject); if (p && icinde(d.on)) L.push({ t: d.on, tur: 'dogum', baslik: 'Doğum günü', ad: adi(p), id: d.subject }); });
    veri.izinozet.holidays.forEach(function (h) { if (icinde(h.starts)) L.push({ t: h.starts, tur: 'tatil', baslik: h.title, ad: 'Resmî tatil' + (h.half_day ? ' (yarım gün)' : ''), id: '' }); });
    return L.sort(function (a, c) { return a.t < c.t ? -1 : a.t > c.t ? 1 : a.ad.localeCompare(c.ad, 'tr'); });
  }
  /* Çalışan: aktif ve ayrılış tarihi geçmemiş (sunucudaki tanımla aynı) */
  function calisan(p) { return p.active && !(p.leave_date && p.leave_date < veri.izinozet.today); }

  /* ---------- Lokasyonlar ve personel kadrosu (EXA-121; Performans, Zimmet Paneli) ----------
     Lokasyon: Genel Merkez, Ankara Şube ve temsilcilikler. Kişinin lokasyonu, biriminin en yakın üst lokasyonudur. */
  function yerler() {
    var T = tanim(), U = {}, sehir = {}, l = [], kod = {};
    T.units.forEach(function (u) { U[u.k] = u; });
    T.locs.forEach(function (c) { sehir[c.id] = c.ad; });
    function ekle(u, ad) { var y = { id: u.id, ad: ad, kisa: ad.split(' (')[0], aktif: u.aktif }; l.push(y); kod[u.k] = y; }
    if (U[MAKAM.gm]) ekle(U[MAKAM.gm], GM);
    if (U[MAKAM.sm]) ekle(U[MAKAM.sm], U[MAKAM.sm].ad);
    sirala(T.units.filter(function (u) { return u.ust === 'STB'; }), function (u) { return u.ad; }).forEach(function (u) {
      var k = u.ad.replace(/ Temsilciliği$/, ''), s = sehir[u.lok]; ekle(u, s ? k + ' (' + s + ')' : k);
    });
    return { liste: l, birimden: function (k) { var n = 0, u = U[k]; while (u && n++ < 50) { if (kod[u.k]) return kod[u.k]; u = U[u.ust]; } return kod[MAKAM.gm] || null; } };
  }
  /* Ekranlar kişiyi ve birimi listede adıyla bulur; aynı ad iki kez kalırsa sıra no eklenir ve ad tekil olur. */
  function tekilAd(l, kimlik, ad, yaz) {
    var sahip = {};
    l.slice().sort(function (a, b) { return kimlik(a) < kimlik(b) ? -1 : kimlik(a) > kimlik(b) ? 1 : 0; }).forEach(function (x) {
      var k = kimlik(x), taban = ad(x), a = taban, n = 1; while (sahip[a] !== undefined && sahip[a] !== k) a = taban + ' · ' + (++n);
      sahip[a] = k; if (a !== taban) yaz(x, a);
    });
  }
  /* Bütün personel (ayrılanlar aktif=false). ad: aynı adı taşıyanlarda sicil no, sicil yoksa unvan eklenir; birimAd: aynı adlı birimlerde lokasyon eklenir.
     İkisi de tekildir: gerekirse sonuna sıra no gelir. */
  function kadro() {
    var T = tanim(), Y = yerler(), U = {}, kod = {}, say = {}, kac = {};
    function lojistik(k) { var n = 0, u = kod[k]; while (u && n++ < 50) { if (/lojistik|dağıtım/i.test(u.ad)) return true; u = kod[u.ust]; } return false; }
    veri.kisi.forEach(function (p) { var a = adi(p); kac[a] = (kac[a] || 0) + 1; });
    T.units.forEach(function (u) { U[u.id] = u; kod[u.k] = u; say[u.ad] = (say[u.ad] || 0) + 1; });
    var K = veri.kisi.map(function (p) {
      var a = adi(p), u = U[p.unit_id], y = u ? Y.birimden(u.k) : null;
      return { sub: p.subject, tehlike: p.hazard_class || '', ad: kac[a] > 1 ? a + ' (' + (p.registry_no || p.title || 'sicil yok') + ')' : a, unvan: p.title || 'Unvan girilmemiş', aktif: !!p.active, birim: u ? u.id : '',
        birimAd: u ? (say[u.ad] > 1 && y ? u.ad + ' (' + y.kisa + ')' : u.ad) : 'Birimi yok', yer: y ? y.ad : '—', yerId: y ? y.id : '', bas: !!u && u.yon === p.subject, yon: u ? u.yon || '' : '', amir: p.manager || '', loj: !!u && lojistik(u.k), arac: p.vehicle_use == null ? (p.titles || []).some(function (t) { return t.vehicle_use; }) : !!p.vehicle_use };
    });
    tekilAd(K, function (k) { return k.sub; }, function (k) { return k.ad; }, function (k, a) { k.ad = a; });
    tekilAd(K, function (k) { return k.birim; }, function (k) { return k.birimAd; }, function (k, a) { k.birimAd = a; });
    return sirala(K, function (k) { return k.ad; });
  }

  /* A-281: eski kayıtta kişinin o günkü birimi ve unvanı. gun: "yyyy-aa-gg", zaman damgası ya da "gg.aa.yyyy …".
     O günden bugüne değişmediyse null döner; ekran bugünkü bilgiyi gösterir. yer: o birimin yeri; bilinmiyorsa "—". */
  function oGun(sub, gun) {
    var p = veri.kisi.find(function (x) { return x.subject === sub; }); if (!p || !p.past || !gun) return null;
    var g = String(gun); if (/^\d\d\.\d\d\.\d{4}/.test(g)) g = g.slice(6, 10) + '-' + g.slice(3, 5) + '-' + g.slice(0, 2);
    else if (g.length > 10) { g = new Date(g); if (isNaN(g)) return null; g = g.toLocaleDateString('sv-SE', { timeZone: 'Europe/Istanbul' }); }
    var e = p.past.find(function (x) { return g < x.until; }); if (!e) return null;
    var u = e.unitId && veri.birim ? veri.birim.find(function (x) { return x.id === e.unitId; }) : null, y = u ? yerler().birimden(u.code) : null;
    return { unvan: e.title || 'Unvan girilmemiş', birim: u ? u.id : '', birimAd: e.unit || 'Birimi yok', yer: y ? y.ad : '—', sehir: u ? u.city_code || '' : '' };
  }

  /* İSG hedef kitlesi (k: kadro satırı). Sunucuda "elle taşıma yapan" işareti yoktur; Lojistik ve Dağıtım birimleri sayılır. */
  function hedefKitle(kod, k) { return k.aktif && (kod === 'all' || (kod === 'arac' ? k.arac : (kod === 'loj' || kod === 'tasima') && k.loj)); }

  /* ---------- Kayıt defteri (EXA-121; hr_records.py) ----------
     Ekranın durumu ile sunucu kaydı arasındaki tek köprü. Ekran, değişikliği setState ile bildirir; kalıcı alan değişmişse
     fark tek istekte sunucuya yazılır ve ekran ancak sunucu yanıtından sonra güncellenir. Hata olursa pencere açık kalır.
     o.kaynak: KAYNAK adı · o.gunluk: işlem kaydının durum anahtarı · o.gunlukOku(satır) · o.gunlukYaz(satır) -> [konu, özet]
     o.hata(mesaj): ekranın kendi hata yeri · o.once(): kişi ve birim listelerini tazeler
     o.harita[anahtar] = { tur, sec(kayıt)?, al(kayıtlar) -> durum, ver(durum) -> [{ u, sub, data }], sirali? } */
  function sabit(v) {
    return JSON.stringify(v, function (k, x) { return x && typeof x === 'object' && !Array.isArray(x) ? Object.keys(x).sort().reduce(function (a, b) { a[b] = x[b]; return a; }, {}) : x; });
  }
  function defter(T, o) {
    var kilit = false, sozler = [];
    function kayit(k) { var h = o.harita[k]; return veri[o.kaynak].items.filter(function (r) { return r.kind === h.tur && (!h.sec || h.sec(r)); }); }
    function oku() {
      var s = {}; if (o.once) o.once();
      Object.keys(o.harita).forEach(function (k) { s[k] = o.harita[k].al(kayit(k)); });
      s[o.gunluk] = veri[o.kaynak].log.map(o.gunlukOku); return s;
    }
    function fark(k, v) {
      var h = o.harita[k], eski = kayit(k), var_ = {}, son = -1, l = [];
      eski.forEach(function (r) { var_[r.id] = r; son = Math.max(son, r.sort); });
      var yeni = h.ver(v), sira = h.sirali && eski.map(function (r) { return r.id; }).join() !== yeni.filter(function (x) { return var_[x.u]; }).map(function (x) { return x.u; }).join();
      yeni.forEach(function (x, i) {
        var r = var_[x.u], sub = x.sub || null, sort = sira ? i : r ? r.sort : ++son; delete var_[x.u];
        if (!r || r.sort !== sort || r.subject !== sub || sabit(r.data) !== sabit(x.data)) l.push({ kind: h.tur, id: x.u, version: r ? r.version : null, subject: sub, sort: sort, data: x.data });
      });
      Object.keys(var_).forEach(function (id) { var r = var_[id]; l.push({ kind: r.kind, id: id, version: r.version, subject: r.subject, sort: r.sort, data: null }); });
      return l;
    }
    return { oku: oku, mesgul: function () { return kilit; },
      sonra: function (f) { if (kilit) sozler.push(f); else f(); },
      yaz: function (p, cb, temel) {
        if (typeof p === 'function') p = p(T.state);
        if (!p) return;
        var ek = {}, l = [], dokunan = false, g = p[o.gunluk], ozet = ['', ''];
        Object.keys(p).forEach(function (k) { if (o.harita[k]) { if (p[k] !== T.state[k]) { dokunan = true; l = l.concat(fark(k, p[k])); } } else if (k !== o.gunluk) ek[k] = p[k]; });
        if (!dokunan || !l.length) { temel(ek, cb); return; }
        if (kilit) return;
        if (g && g !== T.state[o.gunluk] && g[0]) ozet = o.gunlukYaz(g[0]);
        kilit = true;
        yaz('PUT', '/admin/hr/records/' + o.kaynak, { changes: l, topic: ozet[0], summary: String(ozet[1]).slice(0, 300) }).then(function (j) {
          kilit = false; var s = sozler; sozler = [];
          temel(j._eski ? ek : Object.assign({}, ek, oku()), cb);
          s.forEach(function (f) { f(); });
          if (j._eski) o.hata('Kayıt sunucuya yazıldı ama ekran yenilenemedi. Yeni işlem yapmadan önce sayfayı yenileyin.');
        }, function (e) {
          kilit = false; sozler = [];
          // Neden, ekran sunucudaki hâle döndükten sonra yazılır; silinen kaydın penceresi o sırada bellidir.
          if (e.durum === 409) temel(oku(), function () { o.hata(e.message); }); else o.hata(e.message);
        });
      } };
  }

  /* Şemada gizlenenler: iki şemanın ortak kurum listesi. Ekrandaki pozisyon numarası ile sunucudaki anahtar burada eşlenir. */
  function gizliler(P) { var l = (veri.gizli || { items: [] }).items; return P.filter(function (p) { return l.indexOf(p.anahtar) >= 0; }).map(function (p) { return p.id; }); }
  function gizliYaz(P, idler) { // idler boşsa liste tümüyle boşalır; değilse şemada karşılığı olmayan anahtarlar korunur
    var var_ = {}; P.forEach(function (p) { var_[p.anahtar] = 1; });
    var l = idler.length ? veri.gizli.items.filter(function (k) { return !var_[k]; }).concat(idler.map(function (i) { return P[i].anahtar; })) : [];
    return yaz('PUT', '/admin/org/hidden', { items: l, version: veri.gizli.version });
  }
  /* "Yapı tarihi" seçimi: yapının değiştiği günler. Kayıt başlamadan önceki tarih listede yoktur. */
  function yapiTarihi() {
    var g = veri.gecmis, nk = function (s) { return s.split('-').reverse().join('.'); }, gun = g.days.slice();
    if (gecmisGun && gun.indexOf(gecmisGun) < 0) gun.unshift(gecmisGun);
    return { secili: gecmisGun, ad: gecmisGun ? nk(gecmisGun) : '', baslangic: g.since ? nk(g.since) : '', secenek: [{ v: '', l: ne_zaman().slice(0, 10) + ' (güncel)' }].concat(gun.map(function (d) { return { v: d, l: nk(d) }; })),
      ac: function (d) { location.search = d ? '?tarih=' + d : ''; } };
  }

  /* Portal Yönetimi'nin kaydı (oturum süreleri, denetim): sunucu yalnız portal yöneticisine açar; İK yöneticisi 403 alır. */
  function yonetim(yontem, islem, govde) { return istek(yontem, islem, govde, '/portal-admin-v128/api/'); }

  /* İK tanımı (mesai, vardiya, okuyucu, konum, vekalet kuralı, bileşen): kayıtlar ve yazma. Sürüm denetimi sunucudadır. */
  function tanimlar(tur) { return veri.iktanim.items.filter(function (r) { return r.kind === tur; }); }
  function tanimYaz(tur, kayit, data, active) { return yaz('PUT', '/admin/hr/definitions/' + tur + '/' + (kayit ? kayit.id : kimlik()), { version: kayit ? kayit.version : null, active: active !== false, data: data }); }
  function tanimSil(tur, kayit) { return yaz('DELETE', '/admin/hr/definitions/' + tur + '/' + kayit.id, { version: kayit.version }); }

  /* Bugün: Türkiye günü (yyyy-aa-gg). Bilgisayarın saat dilimi sonucu değiştirmez. */
  function bugun() { return new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Istanbul' }).format(new Date()); }
  /* Düzenlenen kayıt başka oturumda silindiyse pencere bunu yazar; "güncellendi" denmez. */
  var SILINMIS = 'Bu kayıt silinmiş; değişiklik kaydedilemedi.';

  /* ---------- Ekranların kullandığı yüz ---------- */
  window.BKY_GERCEK = { gorCalisan: gorCalisan, okunmamisYaz: okunmamisYaz, KAYITSIZ: KAYITSIZ, bugun: bugun, SILINMIS: SILINMIS, veri: function () { return veri; }, yenile: yenile, yaz: yaz, kimlik: kimlik, ben: ben, harf: harf,
    neZaman: ne_zaman, tanim: tanim, yerler: yerler, kadro: kadro, oGun: oGun, hedefKitle: hedefKitle, defter: defter, sema: sema, gizliler: gizliler, gizliYaz: gizliYaz, yapiTarihi: yapiTarihi, kisiSay: kisiSay, arama: arama,
    oku: oku, gonder: gonder, tanimlar: tanimlar, tanimYaz: tanimYaz, tanimSil: tanimSil, yonetim: yonetim, kisiYolu: kisiYolu, kisiKaydi: kisiKaydi, foto: foto, resim: resim, resimAd: resimAd,
    METIN: METIN, KART0: KART0, calisanTurleri: calisanTurleri, turOf: turOf, temelTur: temelTur, kartL: kartL, kartYaz: kartYaz, degisen: degisen, zimmetler: zimmetler, performansi: performansi, degisiklikler: degisiklikler, kartGunlugu: kartGunlugu, arananBelge: arananBelge, dosyaVer: dosyaVer,
    hassasOzet: hassasOzet, hassasGoster: hassasGoster, hassasYaz: hassasYaz, belgeOku: belgeOku, belgeYukle: belgeYukle, belgeSil: belgeSil, belgeIndir: belgeIndir, dokumanAl: dokumanAl, benimBelgeAl: benimBelgeAl, onayliBelgeAl: onayliBelgeAl, dosyaYukle: dosyaYukle, dosyaYolu: dosyaYolu, pdfAc: pdfAc, pdfYaz: pdfYaz, resimOku: resimOku, tl: tl,
    IZIN_SONUC: IZIN_SONUC, izinBakiye: izinBakiye, izinKurallari: izinKurallari, izinZinciri: izinZinciri, izinIstegi: izinIstegi, gunGecerli: gunGecerli, aileIstegi: aileIstegi, iletisimIstegi: iletisimIstegi, belgeIstegi: belgeIstegi, belgeAcik: belgeAcik,
    kendi: kendi, kisiBul: kisiBul, calisan: calisan, bekleyen: bekleyen, bekleyenAl: bekleyenAl, yaklasan: yaklasan, gunSay: gunSay, gunAy: gunAy, tarih: tarih, ozelGun: ozelGun, aralik: aralik, zaman: zaman, gunEkle: gunEkle, sutunlar: sutunlar };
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
