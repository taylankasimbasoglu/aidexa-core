/* KAR-038: sol menünün kalp biçimli daraltma düğmesi. Tarayıcıda yalnız menünün açık/dar tercihi tutulur; kişisel veri yazılmaz. */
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
  // Dar menüde simgenin üzerinde bekleyince adı görünür.
  document.addEventListener('mouseover', function (e) {
    var m = e.target.closest && e.target.closest('.sh-mi');
    if (!m) return;
    var y = m.querySelector('span');
    if (kok.classList.contains('menu-dar') && y) m.title = y.textContent.trim(); else m.removeAttribute('title');
  });
})();
