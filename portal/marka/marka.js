/* KAR-051 (kullanıcı kararı, 27.12.2026): sabit logo. Her modülün sol menüsünde aynı logo, altında "Anlamı ?" ve "Ana Sayfaya dön" düğmesi.
   Logoya basınca her yerden ana sayfaya geçilir. Kişisel veri içermez; yalnız kendi resim, stil ve pencere dosyalarını ister. */
(function () {
  'use strict';
  var T = '/portal-v127/marka/', EV = '/panel', ANA = { '/panel': 1, '/anasayfa': 1, '/bildirim': 1 };
  var LOGO = ':is(.sh-side,#side,.sidebar,.adm-side,.mrk-ust)>:is(.sh-brand,.brand)', yuk = false, us = false;
  function anaSayfada() { return ANA[location.pathname.replace(/\/+$/, '').toLowerCase()] === 1; }
  // KAR-052: üst şerit (Yenilikler, Kullanım kılavuzu, Görev ekle ve simge adları) yalnız şeridi olan ekranlarda yüklenir.
  function serit() {
    if (us || !document.querySelector('.topactions,.sh-top .sh-actions')) return;
    us = true;
    var c = document.createElement('link'), j = document.createElement('script');
    c.rel = 'stylesheet'; c.href = T + 'ust.css'; j.src = T + 'ust.js';
    document.head.appendChild(c); document.head.appendChild(j);
    // KAR-062: aynı şeritlerde ortak bildirim zili
    c = document.createElement('link'); j = document.createElement('script');
    c.rel = 'stylesheet'; c.href = T + 'zil.css'; j.src = T + 'zil.js';
    document.head.appendChild(c); document.head.appendChild(j);
  }
  function hazirla() {
    serit();
    var L = document.querySelectorAll(LOGO);
    for (var i = 0; i < L.length; i++) {
      var b = L[i], s = b.nextElementSibling;
      if (!b.classList.contains('mrk')) {
        b.classList.add('mrk');
        b.setAttribute('role', 'link'); b.tabIndex = 0; b.title = 'Ana sayfa';
        b.setAttribute('aria-label', 'AIDEXA CORE: ana sayfaya git');
        var r = b.querySelector('img');
        if (!r) { r = document.createElement('img'); b.querySelector('.sh-mark').replaceChildren(r); }
        r.src = T + 'logo.png'; r.alt = '';
      }
      if (!s || !s.classList.contains('mrk-alt')) {
        s = document.createElement('div'); s.className = 'mrk-alt';
        s.innerHTML = '<button type="button" class="mrk-anlam" aria-haspopup="dialog" aria-label="Logomuzun anlamı" title="Logomuzun anlamı"><span>Anlamı</span><i aria-hidden="true">?</i></button>'
          + (anaSayfada() ? '' : '<a class="mrk-don" href="' + EV + '" title="Ana Sayfaya dön"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3 11 9-8 9 8M5 9.500V20h5v-6h4v6h5V9.500"/></svg><span>Ana Sayfaya dön</span></a>');
        b.after(s);
      }
    }
  }
  function anlam(kimden) {
    if (window.AidexaLogo) { window.AidexaLogo.ac(kimden); return; }
    if (yuk) return;
    yuk = true;
    var c = document.createElement('link'), j = document.createElement('script'), kalan = 2;
    var bitti = function () { kalan -= 1; if (!kalan) { yuk = false; window.AidexaLogo.ac(kimden); } }, olmadi = function () { yuk = false; c.remove(); j.remove(); };
    c.rel = 'stylesheet'; c.href = T + 'pencere.css'; j.src = T + 'pencere.js';
    c.onload = j.onload = bitti; c.onerror = j.onerror = olmadi;
    document.head.appendChild(c); document.head.appendChild(j);
  }
  // Sol menüsü olmayan ayar ekranları (ortak üst şerit): aynı logo üst şeridin başına gelir.
  var ust = document.querySelector('body>header');
  if (ust && !document.querySelector(LOGO) && !ust.querySelector('.brand') && ust.querySelector('h1')) {
    var u = document.createElement('div'); u.className = 'mrk-ust';
    u.innerHTML = '<div class="brand"><span class="brandmark"><img alt=""></span><div><b>AIDEXA <span>CORE</span></b><small>Dijital İyilik Merkezi</small></div></div>';
    ust.prepend(u);
  }
  // KAR-055: veri girilen her pencerenin üst şeridi (Taşı, yasla, Küçült, Büyüt, Kapat). marka.js yükleyen her ekran, sonradan yapılanlar da, kendiliğinden alır. DF Project Studio ayrı uygulamadır.
  if (!document.querySelector('script[src*="studio-shell"]')) {
    var pc = document.createElement('link'), pj = document.createElement('script');
    pc.rel = 'stylesheet'; pc.href = T + 'pencere-dugme.css'; pj.src = T + 'pencere-dugme.js';
    document.head.appendChild(pc); document.head.appendChild(pj);
  }
  hazirla(); new MutationObserver(hazirla).observe(document.body, { childList: true, subtree: true });
  document.addEventListener('click', function (e) {
    var h = e.target.closest; if (!h) return;
    var a = e.target.closest('.mrk-anlam'); if (a) { anlam(a); return; }
    if (e.target.closest(LOGO)) { if (e.ctrlKey || e.metaKey || e.shiftKey) window.open(EV); else location.assign(EV); }
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.matches && e.target.matches(LOGO)) { e.preventDefault(); location.assign(EV); } });
})();
