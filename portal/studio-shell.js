'use strict';
/* EXA-99 / DS-08: Proje ve Öneri Stüdyosu V10 sol menüsü.
   Stüdyo sayfası bu dosyayı /portal-v127/studio-shell.js'ten yükler; menü verisi /portal-v127/context'ten gelir.
   Menü bağlantıları /proje-studyosu/projeler, /oneriler, /sablonlar ve Merkezi Arşiv adreslerine gider; stüdyo bu yolları kendi rotası olarak karşılar.
   Simgeler /portal-v127/aidx-icons.js (AIDX_ICONS) üzerinden gelir; bu dosyada ayrı sözlük yoktur (KAR-014). */
(function () {
  var MODULE_ID = 'proje-studyosu';
  var GROUP_TITLE = 'Proje ve Öneri Yönetim Platformu';
  var ITEMS = [
    { key: 'projeler', label: 'Projeler', icon: 'folder', href: '/proje-studyosu/projeler' },
    { key: 'oneriler', label: 'Öneriler', icon: 'file', href: '/proje-studyosu/oneriler' },
    { key: 'sablonlar', label: 'Şablonlar', icon: 'book', href: '/proje-studyosu/sablonlar' },
    { key: 'arsiv', label: 'Merkezi Arşiv', icon: 'archive', href: '/proje-studyosu' },
    { key: 'yerel', label: 'Yerel Stüdyo', icon: 'layers', href: '/proje-studyosu/yerel' }
  ];

  function esc(v) {
    return String(v).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function svg(name) {
    return window.AIDX_ICONS && window.AIDX_ICONS.icon ? window.AIDX_ICONS.icon(name) : '';
  }
  function isActive(item) {
    // Yol adresinden görünüm: /proje-studyosu/projeler vb. Stüdyo Next rotaları bu adresleri karşılar.
    var path = location.pathname.replace(/\/+$/, '');
    var last = path.split('/').pop();
    if (path === '/proje-studyosu') return item.key === 'arsiv';
    if (path.indexOf('/proje-studyosu/') !== 0) return false;
    if (path === '/proje-studyosu/yerel') return item.key === 'yerel';
    return last === item.key;
  }
  function render(mount) {
    var links = ITEMS.map(function (item) {
      var on = isActive(item);
      return '<a class="navbutton' + (on ? ' active' : '') + '" href="' + esc(item.href) + '"' +
        (on ? ' aria-current="page"' : '') + '>' + svg(item.icon) +
        '<span class="navtext">' + esc(item.label) + '</span></a>';
    }).join('');
    mount.innerHTML =
      '<div class="navhead"><span class="navlabel">' + esc(GROUP_TITLE) + '</span></div>' +
      '<nav class="navscroll" aria-label="' + esc(GROUP_TITLE) + '">' + links + '</nav>' +
      '<div class="navbottom"><a class="navbutton" href="/panel">' + svg('home') +
      '<span class="navtext">Portal ana sayfası</span></a></div>';
  }
  function allowed(ctx) {
    return (ctx.catalog || []).some(function (g) {
      return (g.apps || []).some(function (a) {
        return a.id === MODULE_ID && a.access_granted === true && !!a.workspace;
      });
    });
  }

  var mount = document.getElementById('studio-shell-nav');
  if (!mount) return;
  function hide() {
    // .sidebar kendi display kuralını taşıdığı için yalnız satır içi stil yeterlidir; ızgara tek sütuna iner.
    mount.style.display = 'none';
    if (mount.parentNode) mount.parentNode.style.gridTemplateColumns = '1fr';
  }
  fetch('/portal-v127/context', { credentials: 'same-origin', cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error('context'); return r.json(); })
    .then(function (ctx) {
      if (!allowed(ctx)) { hide(); return; }
      render(mount);
      // KAR-051: sabit logo; stil yüklenemezse (stüdyonun güvenlik kuralı izin vermezse) menü eskisi gibi kalır.
      var c = document.createElement('link');
      c.rel = 'stylesheet'; c.href = '/portal-v127/marka/marka.css';
      c.onload = function () {
        mount.insertAdjacentHTML('afterbegin', '<div class="brand"><span class="brandmark"><img src="/portal-v127/marka/logo.png" alt=""></span><div><b>AIDEXA <span>CORE</span></b><small>DF Project Studio</small></div></div>');
        var j = document.createElement('script'); j.src = '/portal-v127/marka/marka.js'; document.head.appendChild(j);
      };
      document.head.appendChild(c);
    })
    .catch(function () { hide(); });
})();
