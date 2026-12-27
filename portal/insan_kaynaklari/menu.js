/* KAR-039: sol menünün kalp biçimli daraltma düğmesi. Tarayıcıda yalnız menünün açık/dar tercihi tutulur; kişisel veri yazılmaz. */
(function () {
  'use strict';
  var ANAHTAR = 'aidexa-ik-menu-dar', kok = document.documentElement, dugme;
  function oku() { try { return localStorage.getItem(ANAHTAR) === '1'; } catch (e) { return false; } }
  function yaz(dar) { try { localStorage.setItem(ANAHTAR, dar ? '1' : '0'); } catch (e) { /* tercih yalnız bu sayfada kalır */ } }
  function uygula(dar) {
    var ad = dar ? 'Menüyü aç' : 'Menüyü daralt';
    kok.classList.toggle('menu-dar', dar);
    dugme.title = ad;
    dugme.setAttribute('aria-label', ad);
    dugme.setAttribute('aria-expanded', String(!dar));
    dugme.querySelector('.ok').setAttribute('d', dar ? 'm10.750 8.500 3 3-3 3' : 'm13.250 8.500-3 3 3 3');
  }
  dugme = document.createElement('button');
  dugme.type = 'button';
  dugme.id = 'menu-dar';
  dugme.innerHTML = '<svg width="42" height="42" viewBox="0 0 24 24" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    + '<path class="dis" stroke-width="1" d="M12 21.500 2.500 12V7L6 3.500h3.500L12 6l2.500-2.500H18L21.500 7v5z"/><path class="ok" stroke-width="1.700" d=""/></svg>';
  uygula(oku());
  dugme.addEventListener('click', function () { var dar = !kok.classList.contains('menu-dar'); yaz(dar); uygula(dar); });
  document.body.appendChild(dugme);
  /* Yetki düzeni (A-263): kişiye açık olmayan ekranların satırı görünmez; altında satır kalmayan başlık da gizlenir. Asıl denetim sunucudadır. */
  var acik = kok.getAttribute('data-izin');
  if (acik !== null) {
    var A = acik.split(' '), ekran = function (a) { var m = /^([A-Za-z]+)\.dc\.html/.exec(a.getAttribute('href') || ''), k = m && m[1], D = window.BKY_ADRES || {}; if (!k) for (var d in D) if (a.pathname === D[d] || a.pathname === '/insan-kaynaklari/' + D[d]) k = d; return k; };
    var suz = function () {
      var L = document.querySelectorAll('.sh-nav .sh-gh, .sh-nav .sh-mi'), bas = null, var_ = false, gizle = function (e, g) { if (e.hidden !== g) e.hidden = g; };
      for (var i = 0; i < L.length; i++) {
        if (L[i].classList.contains('sh-gh')) { if (bas) gizle(bas, !var_); bas = L[i]; var_ = false; continue; }
        var k = ekran(L[i]), g = !!k && A.indexOf(k) < 0; gizle(L[i], g); if (!g) var_ = true;
      }
      if (bas) gizle(bas, !var_);
    };
    suz(); new MutationObserver(suz).observe(document.body, { childList: true, subtree: true });
  }
  /* EXA-121 (27.12.2026): sol menünün en üstündeki logoya basınca "Logomuzun anlamı" penceresi açılır; dosyaları ilk basışta gelir. */
  var V = kok.getAttribute('data-bky-varlik'), yuk = false, LOGO = '.sh-side .sh-brand';
  function logoHazirla() {
    var L = document.querySelectorAll(LOGO);
    for (var i = 0; i < L.length; i++) if (L[i].getAttribute('role') !== 'button') { L[i].setAttribute('role', 'button'); L[i].tabIndex = 0; L[i].setAttribute('aria-haspopup', 'dialog'); L[i].setAttribute('aria-label', 'AIDEXA CORE: logomuzun anlamını aç'); L[i].title = 'Logomuzun anlamı'; }
  }
  function logoAc(kimden) {
    if (window.AidexaLogo) { window.AidexaLogo.ac(kimden); return; }
    if (yuk) return;
    yuk = true;
    var c = document.createElement('link'), j = document.createElement('script'), kalan = 2;
    var bitti = function () { kalan -= 1; if (!kalan) { yuk = false; window.AidexaLogo.ac(kimden); } }, olmadi = function () { yuk = false; c.remove(); j.remove(); };
    c.rel = 'stylesheet'; c.href = V + 'logo-penceresi.css'; j.src = V + 'logo-penceresi.js';
    c.onload = j.onload = bitti; c.onerror = j.onerror = olmadi;
    document.head.appendChild(c); document.head.appendChild(j);
  }
  logoHazirla(); new MutationObserver(logoHazirla).observe(document.body, { childList: true, subtree: true });
  document.addEventListener('click', function (e) { var b = e.target.closest && e.target.closest(LOGO); if (b) logoAc(b); });
  document.addEventListener('keydown', function (e) { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches(LOGO)) { e.preventDefault(); logoAc(e.target); } });
  // Dar menüde simgenin üzerinde bekleyince adı görünür.
  document.addEventListener('mouseover', function (e) {
    var m = e.target.closest && e.target.closest('.sh-mi');
    if (!m) return;
    var y = m.querySelector('span');
    if (kok.classList.contains('menu-dar') && y) m.title = y.textContent.trim(); else m.removeAttribute('title');
  });
})();
