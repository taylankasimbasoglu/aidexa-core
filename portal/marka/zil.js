/* KAR-062 (kullanıcı kararı, 01.01.2027): ortak bildirim zili. Her modülün üst şeridinde aynı zil, aynı pencere ve aynı haber kartı.
   Zil şeridi olan her ekranda kendiliğinden çıkar; ana sayfayı portal.js başlatır. Metinler textContent ile yazılır; veri yalnız kendi sunucumuzdan okunur.
   Simgeler shared/design-system/icons/src/ui içindeki çizimlerdir. */
(function () {
  'use strict';
  if (window.AidexaZil) return;
  var API = '/panel/people-v1', UC = '/me/bildirimler', YOKLA = 180000, SERIT = '.topactions,.sh-top .sh-actions';
  var CIZIM = {
    bell: '<path d="M5 17h14l-2-3V9a5 5 0 0 0-10 0v5zM10 21h4"/>',
    check: '<path d="m5 12 4 4L19 6"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18"/>',
    heart: '<path d="M20 5a5 5 0 0 0-8 2 5 5 0 0 0-8-2C-1 10 5 15 12 21c7-6 13-11 8-16Z"/>',
    shield: '<path d="m12 3 8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6zM8 12l3 3 5-6"/>',
    users: '<circle cx="9" cy="7" r="3"/><path d="M3 20v-3a6 6 0 0 1 12 0v3M16 4a3 3 0 0 1 0 6m2 3a5 5 0 0 1 3 5v2"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/>',
    alert: '<path d="M12 3 2 21h20zM12 9v5m0 3h.01"/>',
    gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h0a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51h0a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v0a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    layers: '<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
    archive: '<rect x="3" y="3" width="18" height="5" rx="1"/><path d="M5 8v13h14V8M10 12h4"/>',
    'chevron-left': '<path d="m15 5-7 7 7 7"/>'
  };
  var SIMGE = { atama: 'users', onay: 'shield', yaklasan: 'calendar', gecikme: 'alert', takili: 'alert', asama: 'layers', hatirlatici: 'clock', davet: 'calendar', otomasyon: 'gear', takvim: 'calendar', sosyal: 'heart', yonetim: 'shield', arsiv: 'archive', dokuman: 'archive', 'belge-kocan': 'layers' };
  var NOT = { gorevler: 'Yeni görev, kabul ve hatırlatma', takvim: 'Toplantı, eğitim ve değişiklikler', sosyal: 'Doğum günü, teşekkür ve haberler', arsiv: 'Onay, talep, iade ve paketleme haberleri', dokuman: 'Onay, yetki ve talep haberleri', 'belge-kocan': 'Stok, talep, transfer ve iade haberleri' };
  var SUS = [['saat', '1 saat'], ['bugun', 'Bugün'], ['yarin', 'Yarın 08.00’e kadar']];
  var MODUL = [['/arsiv', 'Arşiv Yönetimi'], ['/insan-kaynaklari', 'İnsan Kaynakları'], ['/idari-isler/isg', 'İş Sağlığı ve Güvenliği'], ['/benim-sayfam', 'Benim Sayfam'], ['/filo', 'Araç ve Filo'], ['/belge-kocan', 'Belge Koçan Yönetimi']];
  if (document.querySelector('script[src^="/portal-v127/dokumantasyon/"]')) MODUL.push(['/kalite', 'Dokümantasyon Yönetimi']);  /* EXA-16: modül kapalıyken Kalite sayfası eskisi gibi kalır */
  var SAAT = { timeZone: 'Europe/Istanbul' };

  function el(t, c, m) { var e = document.createElement(t); if (c) e.className = c; if (m !== undefined && m !== null) e.textContent = m; return e; }
  function dugme(c, m, k, is) { var b = el('button', c, m); b.type = 'button'; b.dataset.k = k; if (is) b.addEventListener('click', is); return b; }
  function simge(ad) { var d = el('span', 'zl-sim'); d.setAttribute('aria-hidden', 'true'); d.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">' + (CIZIM[ad] || CIZIM.bell) + '</svg>'; return d; }
  function gun(t) { return new Date(t).toLocaleDateString('tr-TR', { timeZone: SAAT.timeZone, day: '2-digit', month: '2-digit', year: 'numeric' }); }
  function saat(t) { return new Date(t).toLocaleTimeString('tr-TR', { timeZone: SAAT.timeZone, hour: '2-digit', minute: '2-digit' }).replace(':', '.'); }
  function gunAdi(t) { var g = gun(t); return g === gun(Date.now()) ? 'Bugün' : g === gun(Date.now() - 864e5) ? 'Dün' : g; }
  function cok(n) { return n > 99 ? '99+' : String(n); }
  function buModul() {
    var y = location.pathname.toLowerCase(), i;
    if (y.indexOf('/benim-sayfam') === 0 && new URLSearchParams(location.search).get('ekran') === 'gorevler') return 'Görevler';
    for (i = 0; i < MODUL.length; i++) if (y === MODUL[i][0] || y.indexOf(MODUL[i][0] + '/') === 0) return MODUL[i][1];
    return '';
  }

  /* o.gonder(yontem, yol, veri) -> Promise<bildirim listesi>. Canlı zil sunucuya gider; katalogdaki örnek kendi verisini verir. */
  function zil(o) {
    var V = null, hata = '', acikDugme = null, pen = null, hal = '', dugmeler = [], gorunumler = [], modul = o.modul === undefined ? buModul() : o.modul, kartKap = null, kartSaat = 0, sira = 0;

    /* ---- zil düğmesi ---- */
    function dugmeCiz(b, cal) {
      var n = V ? V.okunmamis : 0, h = !V ? 'bos' : V.ayar.sus ? 'sus' : n ? 'var' : 'tam', yeni = h !== b._hal; b._hal = h;
      b.className = (b.dataset.ek ? b.dataset.ek + ' ' : '') + 'zl ' + h + (cal && h !== 'sus' ? ' cal' : '') + (h === 'tam' && (!yeni || b._ilk === undefined) ? ' sakin' : ''); b._ilk = 1;
      var c = simge('bell'); c.className = 'zl-can'; b.replaceChildren(c);
      c = el('span', 'zl-halka'); c.setAttribute('aria-hidden', 'true'); c.innerHTML = '<svg viewBox="0 0 34 34"><circle class="iz" cx="17" cy="17" r="16"/><circle class="cizgi" cx="17" cy="17" r="16" pathLength="100"/></svg>'; b.append(c);
      if (n) { c = el('b', 'zl-say', cok(n)); c.setAttribute('aria-hidden', 'true'); b.append(c); } else if (h === 'tam') { c = simge('check'); c.className = 'zl-tik'; b.append(c); }
      b.setAttribute('aria-label', 'Bildirimler' + (!V ? '' : n ? ', ' + n + ' okunmamış' : ', hepsi okundu') + (h === 'sus' ? ', susturuldu' : '')); b.setAttribute('aria-expanded', String(acikDugme === b));
    }
    function zilEkle(b) {
      b.type = 'button'; b.setAttribute('aria-haspopup', 'dialog'); b.removeAttribute('title'); dugmeler.push(b); dugmeCiz(b);
      b.addEventListener('click', function () { if (acikDugme === b) kapat(true); else ac(b); });
      b.addEventListener('animationend', function (e) { if (e.animationName === 'zl-cal') b.classList.remove('cal'); });
    }

    /* ---- pencere ---- */
    function yerles() {
      if (!pen || o.yerinde) return;
      var r = acikDugme.getBoundingClientRect(), dar = innerWidth <= 560;
      pen.style.top = Math.round(r.bottom + 10) + 'px'; pen.style.maxHeight = Math.max(260, Math.round(innerHeight - r.bottom - 22)) + 'px';
      pen.style.left = Math.round(dar ? 8 : Math.max(10, Math.min(innerWidth - pen.offsetWidth - 10, r.right - pen.offsetWidth + 40))) + 'px';
    }
    function ac(b) {
      kapat(); acikDugme = b; kartSil(); var ip = document.querySelector('.us-ad'); if (ip) ip.hidden = true;
      pen = el('section', 'zl-pen'); pen.setAttribute('role', 'dialog'); pen.setAttribute('aria-label', 'Bildirimler'); pen.tabIndex = -1;
      (o.yerinde || document.body).append(pen); pen._g = gorunum(pen, { pencere: true }); dugmeler.forEach(function (x) { dugmeCiz(x); }); yerles(); pen.focus({ preventScroll: true });
      if (o.canli) oku();
    }
    function kapat(odak) {
      if (!pen) return;
      var b = acikDugme; gorunumler.splice(gorunumler.indexOf(pen._g), 1); pen.remove(); pen = null; acikDugme = null; dugmeler.forEach(function (x) { dugmeCiz(x); }); if (odak) b.focus();
    }

    /* ---- bildirim listesi: zil penceresi, ana sayfadaki "Bildirimler" penceresi ve katalog aynı görünümü kullanır ---- */
    function gorunum(kap, s) {
      var g = { grup: s.grup || '', yalniz: false, modul: false, ayar: false, ertele: '', acik: {}, hal: '' };
      function satirlar() {
        var L = [];
        V.gruplar.forEach(function (x) { if (!g.grup || x.id === g.grup) x.satirlar.forEach(function (r) { if ((!g.yalniz || !r.okundu) && (!g.modul || r.modul === modul)) L.push({ grup: x.id, r: r, k: x.id + '/' + r.anahtar }); }); });
        return L.sort(function (a, b) { return new Date(b.r.zaman) - new Date(a.r.zaman); });
      }
      function anahtar(ad, deger, k, is) { var b = dugme('zl-anahtar', null, k, is); b.setAttribute('role', 'switch'); b.setAttribute('aria-checked', String(deger)); b.setAttribute('aria-label', ad); return b; }
      function suzgec(ad, n, secili, k, is) { var b = dugme('zl-suz', ad, k, is); b.setAttribute('aria-pressed', String(secili)); if (n) b.append(' ', el('small', '', cok(n))); return b; }
      function bas(metin, alt, geri) {
        var h = el('header');
        if (geri) { var d = dugme('zl-im', null, 'geri', function () { g.ayar = false; ciz('ayar'); }); d.append(simge('chevron-left')); d.setAttribute('aria-label', 'Bildirimlere dön'); h.append(d); }
        var b = el('div', 'zl-bas'); if (s.pencere || geri) b.append(el('h2', '', metin)); b.append(el('small', '', alt)); h.append(b);
        if (!geri && V) { var a = dugme('zl-im', null, 'ayar', function () { g.ayar = true; ciz('geri'); }); a.append(simge('gear')); a.setAttribute('aria-label', 'Bildirim ayarları'); a.title = 'Bildirim ayarları'; h.append(a); }
        return h;
      }
      function ayarCiz() {
        var i = el('div', 'zl-ayar'), d = el('div', 'zl-sus'), u = el('ul');
        function sat(ad, not, sag) { var l = el('li'), m = el('span', '', ad); m.append(el('small', '', not)); l.append(m, sag); u.append(l); }
        SUS.forEach(function (x) { var on = V.ayar.susTur === x[0]; d.append(suzgec(x[1], 0, on, 'sus-' + x[0], function () { yaz('PUT', '/ayar', { sus: on ? null : x[0] }); })); });
        sat('Onay bekleyen ve geciken işler', 'Kapatılamaz; iş aksamasın', el('em', 'zl-rozet', 'Her zaman açık'));
        V.gruplar.forEach(function (x) {
          if (x.id === 'yonetim') return;
          var on = V.ayar.kapali.indexOf(x.id) < 0;
          sat(x.ad, NOT[x.id] || 'Bu modülün bildirimleri', anahtar(x.ad, on, 'grup-' + x.id, function () { yaz('PUT', '/ayar', { kapali: on ? V.ayar.kapali.concat(x.id) : V.ayar.kapali.filter(function (y) { return y !== x.id; }) }); }));
        });
        sat('Haber kartı', 'Yeni bildirim gelince köşede kısa kart', anahtar('Haber kartı', V.ayar.kart, 'kart', function () { yaz('PUT', '/ayar', { kart: !V.ayar.kart }); }));
        i.append(el('h3', '', 'Zili sustur'), d, el('h3', '', 'Hangi bildirimler gelsin?'), u); return i;
      }
      function satirCiz(x) {
        var r = x.r, d = el('div', 'zl-sat' + (r.okundu ? '' : ' yeni') + (r.simge === 'gecikme' || r.simge === 'takili' ? ' gec' : '')), i = simge(SIMGE[r.simge]), o2 = el('div', 'zl-ic'), e = el('div', 'zl-ert');
        d.dataset.bildirim = x.k; i.className = 'zl-ik';
        var a = dugme('zl-ana', null, 'ana-' + x.k, function () {
          if (r.ek) g.acik[x.k] = !g.acik[x.k];
          var is = r.okundu || x.grup === 'yonetim' ? Promise.resolve(true) : yaz('PUT', '', { grup: x.grup, anahtar: r.anahtar });
          is.then(function (ok) { if (ok && r.adres) { if (!r.ek) kapat(); (o.git || function (u) { location.assign(u); })(r.adres); } }); if (r.okundu && r.ek) ciz();
        });
        if (!r.okundu) a.append(el('span', 'zl-gizli', 'Okunmadı: '));
        a.append(el('p', '', r.metin)); if (r.ek) a.append(el('span', 'zl-ek' + (g.acik[x.k] ? ' acik' : ''), r.ek)); a.append(el('small', '', (r.modul || r.tur) + ' · ' + (r.acil && gunAdi(r.zaman) !== 'Bugün' ? gunAdi(r.zaman) + ' ' : '') + saat(r.zaman)));
        if (r.gorev === 'eklendi') e.append(el('em', 'zl-rozet tamam', 'Görevlere eklendi'));
        else if (r.gorev === 'yok') e.append(dugme('zl-dg', 'Görevlere ekle', 'ekle-' + x.k, function () { if (s.ekle) s.ekle(x.grup, r); else ekle(x.grup, r); }));
        if (!r.okundu) { var s2 = dugme('zl-dg', null, 'ertele-' + x.k, function () { g.ertele = g.ertele === x.k ? '' : x.k; ciz(); }); s2.append(simge('clock'), 'Sonra hatırlat'); s2.setAttribute('aria-expanded', String(g.ertele === x.k)); e.append(s2); }
        o2.append(a); if (e.firstChild) o2.append(e);
        if (g.ertele === x.k && !r.okundu) {
          var z = el('div', 'zl-zaman'); z.append(el('span', '', 'Ne zaman?'));
          [['saat', '1 saat sonra'], ['yarin', 'Yarın 08.00']].forEach(function (q) { z.append(dugme('zl-dg', q[1], 'zaman-' + q[0], function () {
            g.ertele = ''; yaz('POST', '/ertele', { grup: x.grup, anahtar: r.anahtar, sure: q[0] }).then(function (ok) { if (ok) kart('Sonra hatırlatılacak', r.metin + ' · ' + q[1], 'clock', 'Geri al', function () { yaz('POST', '/ertele', { grup: x.grup, anahtar: r.anahtar, sure: null }); }); });
          })); }); o2.append(z);
        }
        d.append(i, o2);
        if (x.grup === 'yonetim') d.append(el('span', 'zl-nok'));
        else { var n = dugme('zl-nok', null, 'nok-' + x.k, function () { yaz('PUT', '', { grup: x.grup, anahtar: r.anahtar, okundu: !r.okundu }); }), ad = r.okundu ? 'Okunmadı yap' : 'Okundu say'; n.title = ad; n.setAttribute('aria-label', ad + ': ' + r.metin); d.append(n); }
        return d;
      }
      function listeCiz(kok) {
        var n = V.okunmamis, L = satirlar(), gs = V.gruplar, sz = el('div', 'zl-suzler'), ar = el('div', 'zl-arac'), li = el('div', 'zl-liste'), al = el('footer'), once = '', yeniHal = !n && g.hal !== '' && g.hal !== 'tam';
        g.hal = n ? 'var' : 'tam'; sz.setAttribute('role', 'group'); sz.setAttribute('aria-label', 'Bildirim grubu');
        sz.append(suzgec('Tümü', n, !g.grup, 'suz-', function () { g.grup = ''; ciz(); })); gs.forEach(function (x) { sz.append(suzgec(x.ad, x.okunmamis, g.grup === x.id, 'suz-' + x.id, function () { g.grup = x.id; ciz(); })); });
        function ac2(ad, alan) { var l = el('label', '', null); l.append(anahtar(ad, g[alan], alan, function () { g[alan] = !g[alan]; ciz(); }), ad); ar.append(l); }
        ac2('Yalnız okunmamışlar', 'yalniz'); if (modul) ac2('Yalnız bu modül', 'modul');
        li.tabIndex = 0; li.dataset.k = 'liste'; li.setAttribute('aria-label', 'Bildirim listesi'); li.setAttribute('role', 'region');
        if (!n) { var t = el('div', 'zl-hepsi' + (yeniHal ? '' : ' sakin')), y = simge('check'); y.className = 'zl-hepsi-tik'; t.setAttribute('role', 'status'); t.append(y, el('b', '', 'Bildirimler okundu'), el('span', '', 'Okunmamış bildiriminiz yok.')); li.append(t); }
        L.filter(function (x) { return x.r.acil; }).concat(L.filter(function (x) { return !x.r.acil; })).forEach(function (x) {
          var b = x.r.acil ? 'Hemen bakılacaklar' : gunAdi(x.r.zaman); if (b !== once) { li.append(el('h3', x.r.acil ? 'acil' : '', b)); once = b; } li.append(satirCiz(x));
        });
        if (!L.length && n) li.append(el('p', 'zl-bos', 'Gösterilecek bildirim yok.'));
        if (s.pencere) { var h = el('a', 'zl-yaz', 'Bütün bildirimleri gör'); h.href = '/bildirim'; h.dataset.k = 'hepsi'; if (o.tam) h.addEventListener('click', function (e) { e.preventDefault(); kapat(); o.tam(); }); al.append(h); } else al.append(el('span'));
        if (gs.some(function (x) { return x.id !== 'yonetim' && x.okunmamis && (!g.grup || g.grup === x.id); })) al.append(dugme('zl-yaz', 'Tümünü okundu say', 'okut', function () { yaz('PUT', '', { grup: g.grup || null, anahtar: null }); }));
        kok.append(sz, ar, li, al);
      }
      function ciz(odak) {
        var e = document.activeElement, k = odak || (kap.contains(e) && e !== kap && e.dataset.k), L = kap.querySelector('.zl-liste'), y = L ? L.scrollTop : 0, kok = document.createDocumentFragment();
        if (!V) kok.append(bas('Bildirimler', ''), el('p', 'zl-bos', hata || 'Yükleniyor…'));
        else if (g.ayar) kok.append(bas('Bildirim ayarları', 'Yalnız sizin için geçerlidir', true), ayarCiz());
        else {
          if (g.grup && !V.gruplar.some(function (x) { return x.id === g.grup; })) g.grup = '';
          var su = SUS.filter(function (x) { return x[0] === V.ayar.susTur; })[0]; kok.append(bas('Bildirimler', (V.okunmamis ? V.okunmamis + ' okunmamış' : 'Hepsi okundu') + (su ? ' · susturuldu: ' + su[1] : ''))); listeCiz(kok);
        }
        kap.replaceChildren(kok); L = kap.querySelector('.zl-liste'); if (L) L.scrollTop = y;
        if (k) { var h = Array.prototype.filter.call(kap.querySelectorAll('[data-k]'), function (x) { return x.dataset.k === k; })[0] || kap.querySelector('.zl-suz[aria-pressed=true]') || kap.querySelector('.zl-liste'); if (h) h.focus({ preventScroll: true }); }
      }
      g.ciz = ciz; gorunumler.push(g); ciz(); return g;
    }

    /* ---- haber kartı ---- */
    function kartSil() { clearTimeout(kartSaat); if (kartKap) kartKap.replaceChildren(); }
    function kart(ust, alt, ik, dug, is, uyari) {
      if (!kartKap) { kartKap = el('div', 'zl-kartlar'); (o.yerinde || document.body).append(kartKap); } kartSil();
      var k = el('div', 'zl-kart' + (uyari ? ' uyari' : '')), m = el('div'), i = simge(ik); i.className = 'zl-ik'; k.setAttribute('role', uyari ? 'alert' : 'status'); m.append(el('b', '', ust), el('p', '', alt));
      if (dug) m.append(dugme('zl-yaz', dug, 'kart', function () { kartSil(); is(); })); k.append(i, m); kartKap.append(k); kartSaat = setTimeout(kartSil, 5000);
    }

    /* ---- veri ---- */
    function yenileri(elle) {
      var ad = 'aidexa-zil-' + V.kisi, once = null, simdi = [], ilk = null, n = 0;
      V.gruplar.forEach(function (x) { x.satirlar.forEach(function (r) { if (!r.okundu) simdi.push([x.id[0] + String(r.anahtar).slice(-16), r]); }); });
      try { once = JSON.parse(localStorage.getItem(ad)); localStorage.setItem(ad, JSON.stringify(simdi.map(function (x) { return x[0]; }))); } catch (e) { return false; }
      if (elle || !Array.isArray(once)) return false;
      simdi.forEach(function (x) { if (once.indexOf(x[0]) < 0) { n++; if (!ilk || x[1].zaman > ilk.zaman) ilk = x[1]; } });
      if (n && V.ayar.kart && !V.ayar.sus && !pen) kart(n > 1 ? n + ' yeni bildirim' : 'Yeni bildirim', ilk.metin, SIMGE[ilk.simge]);
      return n > 0;
    }
    function uygula(v, elle) {
      V = v; hata = ''; var cal = o.canli ? yenileri(elle) : !!v.cal; dugmeler.forEach(function (b) { dugmeCiz(b, cal); }); gorunumler.forEach(function (g) { g.ciz(); });
      if (o.canli) { baslik(); window.AidexaBildirim = V; dispatchEvent(new CustomEvent('aidexa:bildirim', { detail: V })); }
    }
    function baslik() { var t = document.title.replace(/^\(\d+\+?\) /, ''), y = (V && V.okunmamis ? '(' + cok(V.okunmamis) + ') ' : '') + t; if (document.title !== y) document.title = y; }
    function oku() { var s = ++sira; return o.gonder('GET', '').then(function (v) { if (s === sira) uygula(v); }, function () { if (s !== sira) return; hata = 'Bildirimler alınamadı. Biraz sonra yeniden deneyin.'; if (!V) gorunumler.forEach(function (g) { g.ciz(); }); }); }
    function yaz(yontem, yol, veri) { ++sira; return o.gonder(yontem, yol, veri).then(function (v) { ++sira; uygula(v, true); return v; }, function (e) { kart('İşlem yapılamadı', e.message || 'Biraz sonra yeniden deneyin.', 'alert', null, null, true); if (o.canli) oku(); return false; }); }
    function ekle(grup, r) {
      var b = new Date().toLocaleDateString('sv-SE', SAAT), son = r.son ? String(r.son).slice(0, 10) : ''; if (son < b) son = b;
      yaz('POST', '/gorev', { grup: grup, anahtar: r.anahtar, baslik: r.baslik.slice(0, 160), son: son, oncelik: 'normal' }).then(function (v) { if (v) kart('Görevlere eklendi', r.metin + ' · son tarih ' + gun(son), 'check', v.adres && 'Görevi aç', function () { location.assign(v.adres); }); });
    }
    return { ekle: zilEkle, ac: ac, kapat: kapat, oku: oku, yaz: yaz, uygula: function (v, elle) { ++sira; uygula(v, elle); }, baslik: baslik, yerles: yerles, gom: function (kap, s) { var g = gorunum(kap, s || {}); return { kaldir: function () { var i = gorunumler.indexOf(g); if (i >= 0) gorunumler.splice(i, 1); }, secili: function () { return g.grup; }, grup: function (x) { g.grup = x; g.ayar = false; g.ciz(); }, ciz: g.ciz }; }, icinde: function (e) { return !!pen && (pen.contains(e) || acikDugme.contains(e)) || !!kartKap && kartKap.contains(e); }, acik: function () { return !!pen; }, veri: function () { return V; } };
  }

  /* ---- canlı zil ---- */
  var Z = null, csrf = null, sonBakis = 0, hareket = Date.now();
  function istek(u, s) { s = s || {}; s.credentials = 'same-origin'; s.cache = 'no-store'; return fetch(API + u, s).then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { if (!r.ok) throw Error(d.error || 'Bildirimler alınamadı. Biraz sonra yeniden deneyin.'); return d; }); }); }
  function gonder(yontem, yol, veri) {
    if (yontem === 'GET') { sonBakis = Date.now(); return istek(UC).then(function (v) { if (!v || !Array.isArray(v.gruplar) || !v.ayar) throw Error('Bildirimler alınamadı. Biraz sonra yeniden deneyin.'); return v; }); }
    return (csrf ? Promise.resolve(csrf) : istek('/context').then(function (c) { return (csrf = c.csrf); })).then(function (j) { return istek(UC + yol, { method: yontem, headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': j }, body: JSON.stringify(veri) }); });
  }
  function hazirla() {
    var L = document.querySelectorAll(SERIT), i, s, b;
    for (i = 0; i < L.length; i++) { s = L[i]; if (!s.firstElementChild || s.querySelector('.zl,.bellbutton')) continue; b = el('button'); Z.ekle(b); s.insertBefore(b, s.querySelector(':scope>:is(.sh-user,.profilebutton,#kisi)')); }
  }
  function basla(s) {
    if (Z) return Z;
    s = s || {}; csrf = s.csrf || null; Z = zil({ canli: true, gonder: gonder, tam: s.tam, git: s.git });
    if (s.dugme) { s.dugme.dataset.ek = 'bellbutton'; delete s.dugme.dataset.action; Z.ekle(s.dugme); }
    hazirla(); new MutationObserver(hazirla).observe(document.body, { childList: true, subtree: true });
    var t = document.querySelector('title'); if (t) new MutationObserver(Z.baslik).observe(t, { childList: true, characterData: true, subtree: true });
    document.addEventListener('click', function (e) { if (Z.acik() && e.isConnected !== false && e.target.isConnected && !Z.icinde(e.target)) Z.kapat(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && Z.acik()) { e.stopPropagation(); Z.kapat(true); } }, true);
    addEventListener('resize', Z.yerles);
    ['pointermove', 'pointerdown', 'keydown', 'wheel'].forEach(function (x) { document.addEventListener(x, function () { hareket = Date.now(); }, { passive: true }); });
    setInterval(function () { if (!document.hidden && Date.now() - hareket < YOKLA) Z.oku(); }, YOKLA);
    document.addEventListener('visibilitychange', function () { if (!document.hidden && Date.now() - sonBakis > 30000) Z.oku(); });
    addEventListener('aidexa:bildirim-yenile', function () { Z.oku(); });
    Z.hazir = Z.oku(); return Z;
  }
  window.AidexaZil = { basla: basla, kur: zil };
  // Ana sayfada kişinin bilgisi portal.js ile gelir; zili orası başlatır.
  if (document.querySelector('.topactions .bellbutton')) dispatchEvent(new Event('aidexa:zil-hazir')); else if (document.querySelector(SERIT)) basla();
})();
