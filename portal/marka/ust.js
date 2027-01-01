/* KAR-052 (kullanıcı kararı, 27.12.2026): ortak üst şerit. Yardım'dan sonra Yenilikler, Kullanım kılavuzu ve Görev ekle; her simgenin üzerine gelince adı.
   Veri yalnız kendi sunucumuzdan okunur; metinler textContent ile yazılır. Kılavuzlar kilavuz.json dosyasına eklenir. */
(function () {
  'use strict';
  if (window.AidexaUst) return;
  var API = '/panel/people-v1', SERIT = ':is(.topactions,.sh-top .sh-actions)', DUGME = SERIT + ' :is(button,a)[aria-label]:not(.profilebutton)';
  var CIZIM = {
    yenilik: '<path d="m12 3 1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8zM19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
    kilavuz: '<path d="M4 4h7l1 2 1-2h7v16h-7l-1 1-1-1H4zM12 6v15"/>',
    gorev: '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 9 2 2 3-4m2 3h3m-10 5 2 2 3-4m2 3h3"/>'
  };
  var MODUL = [['/insan-kaynaklari', 'İnsan Kaynakları'], ['/benim-sayfam', 'Benim Sayfam'], ['/idari-isler/isg', 'İş Sağlığı ve Güvenliği'], ['/giyim-yardimi/beden-olcu', 'Beden Ölçü Talep Yönetimi']];
  var okunmamis = 0, pen = null, penKim = null, ip = null, sira = 0;
  function el(t, c, m) { var e = document.createElement(t); if (c) e.className = c; if (m !== undefined) e.textContent = m; return e; }
  function yol() { return location.pathname.replace(/\/+$/, '').toLowerCase(); }
  function altinda(y, k) { return y === k || y.indexOf(k + '/') === 0; }
  function modulAdi() {
    var y = yol(), i, b = document.getElementById('crumbTitle');
    for (i = 0; i < MODUL.length; i++) if (altinda(y, MODUL[i][0])) return MODUL[i][1];
    return b ? b.textContent : 'AIDEXA CORE';
  }
  function kendiAdresi(a) { return typeof a === 'string' && /^\/(?![\/\\])/.test(a); }

  /* ---- düğmeler ---- */
  function dugme(tur, ad, adres) {
    var e = el(adres ? 'a' : 'button', 'us-d');
    if (adres) e.href = adres; else { e.type = 'button'; e.setAttribute('aria-haspopup', 'dialog'); e.setAttribute('aria-expanded', 'false'); }
    e.dataset.us = tur; e.setAttribute('aria-label', ad);
    e.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + CIZIM[tur] + '</svg>';
    if (tur === 'yenilik') { var n = el('b', 'us-nokta'); n.setAttribute('role', 'img'); n.setAttribute('aria-label', 'Okunmamış yenilik var'); n.hidden = !okunmamis; e.append(n); }
    return e;
  }
  function hazirla() {
    var L = document.querySelectorAll(SERIT);
    for (var i = 0; i < L.length; i++) {
      var s = L[i], son = s.firstElementChild;
      if (!son || s.querySelector('[data-us=kilavuz]')) continue;
      var y = s.querySelector('[data-us=yenilik]');
      // Ana sayfada Yenilikler ve Görev ekle zaten vardır; orada yalnız kılavuz eklenir.
      if (!y && !s.classList.contains('topactions')) { y = dugme('yenilik', 'Yenilikler'); son.after(y); }
      var k = dugme('kilavuz', 'Kullanım kılavuzu'); (y || son).after(k);
      if (!s.classList.contains('topactions')) k.after(dugme('gorev', 'Görev ekle', '/benim-sayfam?ekran=gorevler&yeni=1'));
    }
  }
  function nokta(n) { okunmamis = n; var L = document.querySelectorAll('.us-nokta'); for (var i = 0; i < L.length; i++) L[i].hidden = !n; }

  /* ---- simge adı ---- */
  function adGizle() { if (ip) ip.hidden = true; }
  function adGoster(b) {
    if (b.getAttribute('aria-expanded') === 'true') return; // kendi penceresi açıkken ad kutusu üstüne binmez
    if (b.title) b.removeAttribute('title');
    if (!ip) { ip = el('div', 'us-ad'); ip.setAttribute('aria-hidden', 'true'); document.body.append(ip); }
    ip.textContent = b.getAttribute('aria-label'); ip.hidden = false;
    var r = b.getBoundingClientRect(), g = ip.offsetWidth, o = r.left + r.width / 2, x = Math.max(6, Math.min(innerWidth - g - 6, o - g / 2));
    ip.style.left = Math.round(x) + 'px'; ip.style.top = Math.round(r.bottom + 8) + 'px'; ip.style.setProperty('--ok', Math.round(o - x) + 'px');
  }
  document.addEventListener('pointerover', function (e) {
    if (e.pointerType === 'touch') return;
    var b = e.target.closest && e.target.closest(DUGME); if (b) adGoster(b); else adGizle();
  });
  document.addEventListener('focusin', function (e) { var b = e.target.closest && e.target.closest(DUGME); if (b && b.matches(':focus-visible')) adGoster(b); else adGizle(); });
  document.addEventListener('focusout', adGizle);
  addEventListener('scroll', adGizle, true);

  /* ---- pencere ---- */
  function kapat(odak) {
    if (!pen) return;
    pen.remove(); pen = null; sira += 1; penKim.setAttribute('aria-expanded', 'false'); if (odak) penKim.focus(); penKim = null;
  }
  function ac(b, baslik, alt) {
    kapat(); adGizle(); penKim = b; b.setAttribute('aria-expanded', 'true');
    pen = el('section', 'us-pen'); pen.setAttribute('role', 'dialog'); pen.setAttribute('aria-label', baslik); pen.tabIndex = -1;
    var h = el('header'); h.append(el('b', '', baslik), el('small', '', alt)); var g = el('div', 'us-ic'); g.append(el('p', 'us-bos', 'Yükleniyor…')); pen.append(h, g);
    var r = b.getBoundingClientRect(); document.body.append(pen);
    pen.style.top = Math.round(r.bottom + 8) + 'px'; pen.style.left = Math.round(Math.max(10, Math.min(innerWidth - pen.offsetWidth - 10, r.right - pen.offsetWidth))) + 'px';
    pen.focus(); return g;
  }
  function bos(g, ana, alt) { var p = el('p', 'us-bos'); p.append(el('b', '', ana)); if (alt) p.append(el('small', '', alt)); g.replaceChildren(p); }
  function oku(u) { return fetch(u, { credentials: 'same-origin', cache: 'no-store' }).then(function (r) { if (!r.ok) throw Error(r.status); return r.json(); }); }
  function alt(g, ad, adres) { var a = el('a', 'us-alt', ad + ' '); a.href = adres; a.insertAdjacentHTML('beforeend', '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'); g.append(a); }
  function okundu(L) {
    var ids = L.filter(function (n) { return !n.read; }).map(function (n) { return n.id; }); if (!ids.length) return;
    oku(API + '/context').then(function (c) {
      return fetch(API + '/me/releases/read', { method: 'POST', credentials: 'same-origin', cache: 'no-store', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': c.csrf }, body: JSON.stringify({ scope: 'list', ids: ids }) });
    }).then(function (r) { if (r.ok) dispatchEvent(new CustomEvent('aidexa:release-status', { detail: { unread: Math.max(0, okunmamis - ids.length) } })); }).catch(function () {});
  }
  function yenilikler(b) {
    var g = ac(b, 'Yenilikler', 'Son yenilikler'), s = sira;
    oku(API + '/me/releases').then(function (d) {
      if (s !== sira) return;
      okunmamis = Number(d.unread) || 0;
      var L = d.items.slice(0, 5); g.replaceChildren();
      if (!L.length) { bos(g, 'Henüz yayınlanmış bir yenilik yok.'); return; }
      L.forEach(function (n) {
        var k = el('div', 'us-sat'), i = n.items[0], m = n.items.map(function (x) { return x.moduleTitle; }).filter(function (x, j, a) { return a.indexOf(x) === j; });
        k.append(el('span', 'us-tur us-' + i.kind, i.kindLabel), el('b', '', n.title));
        k.append(el('small', '', new Date(n.publishedAt).toLocaleDateString('tr-TR', { timeZone: 'Europe/Istanbul' }) + ' · ' + (m.length > 1 ? 'Birden çok modül' : m[0])));
        g.append(k);
      });
      alt(g, 'Bütün yenilikleri gör', '/yenilikler'); okundu(L);
    }).catch(function () { if (s === sira) bos(g, 'Yenilikler şu anda alınamadı.', 'Biraz sonra yeniden deneyin.'); });
  }
  function kilavuz(b) {
    var g = ac(b, 'Kullanım kılavuzu', modulAdi()), s = sira;
    oku('/portal-v127/marka/kilavuz.json').then(function (d) {
      if (s !== sira) return;
      var y = yol(), k = Object.keys(d).filter(function (x) { return altinda(y, x); }).sort(function (a, c) { return c.length - a.length; })[0], m = d[k];
      if (!m || !kendiAdresi(m.adres)) { bos(g, 'Bu modülün kılavuzu hazırlanıyor', 'Hazır olunca burada açılacak.'); return; }
      g.replaceChildren();
      var L = (m.bolumler || []).slice(), e = (m.ekranlar || {})[y];
      if (e) L.unshift({ ad: 'Bu ekran nasıl kullanılır?', not: e.ad + ' bölümünü açar', adres: e.adres });
      L.forEach(function (x) { if (!kendiAdresi(x.adres)) return; var a = el('a', 'us-sat'); a.href = x.adres; a.append(el('b', '', x.ad)); if (x.not) a.append(el('small', '', x.not)); g.append(a); });
      alt(g, 'Kılavuzun tamamını aç', m.adres);
    }).catch(function () { if (s === sira) bos(g, 'Kılavuz şu anda açılamadı.', 'Biraz sonra yeniden deneyin.'); });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('button[data-us]'); adGizle();
    if (b) { if (penKim === b) kapat(true); else (b.dataset.us === 'yenilik' ? yenilikler : kilavuz)(b); return; }
    if (pen && !pen.contains(e.target)) kapat();
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { adGizle(); if (pen) { e.stopPropagation(); kapat(true); } } }, true);
  addEventListener('resize', function () { kapat(); adGizle(); });
  addEventListener('aidexa:release-status', function (e) { nokta(Number(e.detail && e.detail.unread) || 0); });

  window.AidexaUst = { hazirla: hazirla };
  if (typeof window.AidexaReleaseUnread === 'number') okunmamis = window.AidexaReleaseUnread;
  hazirla(); new MutationObserver(hazirla).observe(document.body, { childList: true, subtree: true });
  // Ana sayfada okunmamış sayısını güncelleme bildirimi verir; öteki modüllerde bir kez sorulur.
  if (!document.getElementById('navReleases') && typeof window.AidexaReleaseUnread !== 'number') oku(API + '/me/releases/status').then(function (d) { nokta(Number(d.unread) || 0); }).catch(function () {});
})();
