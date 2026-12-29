/* AIDEXA Design System · pencere düğmeleri (KAR-055, kullanıcı kararı, 29.12.2026).
   Sayfaya pencere-dugme.css ve pencere-dugme.js eklenir; başka kod gerekmez. İçinde yazılacak ya da seçilecek alan olan her pencere
   (<dialog>, role="dialog", Bootstrap .modal) açılınca üst şeridini kendiliğinden alır.
   data-pd="yok": bu pencereye ekleme.  data-pd="sorar": kapatırken "kaydedilmedi" sorusunu pencere kendi soruyor.
   data-pd-oto: pencere (ya da tek düğme) değişikliği kendisi kaydeder; düğmeye basmak kaydedilmemiş bilgi sayılmaz.
   data-pd-kapat: pencereyi kapatan düğme (yoksa adı Kapat, Pencereyi kapat ya da Vazgeç olan düğme kullanılır). */
(function () {
  'use strict';
  if (window.AidexaPencere) return;
  var CIZ = {
    tasi: 'M12 3v18M3 12h18M9 6l3-3 3 3M9 18l3 3 3-3M6 9l-3 3 3 3M18 9l3 3-3 3', sola: 'M4 5h16v14H4zM10 5v14M7 9v6', saga: 'M4 5h16v14H4zM14 5v14M17 9v6',
    kucult: 'M5 12h14', buyut: 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5', onceki: 'M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5', kapat: 'M6 6l12 12M18 6L6 18'
  }, NS = 'http://www.w3.org/2000/svg', ALAN = 'input:not([type=hidden]):not([type=search]):not([readonly]):not([type=button]):not([type=submit]),select,textarea:not([readonly]),[contenteditable=true]',
    DIS = '.tarih-pencere,.ss-pop,.pd-kutu .pd-kutu,[data-pd=yok]', KAPAT = /^\s*((pencereyi )?kapat|vazgeç)\s*$/i, kayit = new WeakMap(), acik = [], sira = 0, bizim = false;
  // aria-modal taşımayan role="dialog" kutuları (süzgeç, takvim, menü) pencere değildir.
  var PENCERE = 'dialog[open],[role=dialog][aria-modal],.modal.show';
  function telefon() { return window.innerWidth <= 700; }
  function simge(ad) { var s = document.createElementNS(NS, 'svg'), p = document.createElementNS(NS, 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', CIZ[ad]); s.append(p); return s; }
  function dugme(ad, yazi, is) { var b = document.createElement('button'); b.type = 'button'; b.className = 'pd-b pd-' + ad; b.append(simge(ad)); adla(b, yazi); if (is) b.addEventListener('click', is); return b; }
  function adla(b, yazi, ciz) { if (b.dataset.pdAd !== yazi) { b.dataset.pdAd = yazi; b.setAttribute('aria-label', yazi); } if (ciz && b.dataset.ciz !== ciz) { b.dataset.ciz = ciz; b.replaceChildren(simge(ciz)); } }
  function ayrac() { var a = document.createElement('span'); a.className = 'pd-ay'; return a; }

  /* ---- pencereyi tanı ---- */
  function kutusu(e) {
    if (e.classList.contains('modal')) return e.querySelector('.modal-dialog');
    if (e.tagName === 'DIALOG') return e;
    var c = getComputedStyle(e), perde = (c.position === 'fixed' || c.position === 'absolute') && e.offsetWidth >= window.innerWidth * .9 && e.firstElementChild && c.display === 'flex';
    return perde ? [].slice.call(e.children).find(function (x) { return !x.matches('.pd-cubuk,style,script'); }) : e;
  }
  function perdesi(e, k) { return e !== k ? e : e.tagName === 'DIALOG' ? null : k.parentElement; }
  function gorunur(e) { return e.tagName === 'DIALOG' ? e.open : e.classList.contains('modal') ? e.classList.contains('show') : e.isConnected && getComputedStyle(e).display !== 'none'; }
  function baslikEl(w) {
    var id = w.e.getAttribute('aria-labelledby'), b = id && document.getElementById(id.split(' ')[0]);
    if (b && w.k.contains(b)) return b;
    // Başlık ilk alandan önce gelir; sonraki başlıklar içerik bölümleridir.
    b = [].slice.call(w.k.querySelectorAll('h1,h2,h3,b')).find(function (x) { return !x.closest('.pd-cubuk'); }); var a = w.k.querySelector('input,select,textarea');
    return b && (!a || b.compareDocumentPosition(a) & 4) ? b : null;
  }
  function duzYazi(x) { return (x.textContent || '').replace(/\s+/g, ' ').trim(); }
  // Kapatma düğmesi olmayan pencerede şeritteki Kapat da görünmez; Esc sayfanın kendi koduna kalır.
  function kapanmaz(w) { return w.e.tagName !== 'DIALOG' && !w.e.classList.contains('modal') && ![].slice.call(w.k.querySelectorAll('[data-pd-kapat],button')).some(function (b) { return !b.closest('.pd-cubuk,.pd-soru') && (b.hasAttribute('data-pd-kapat') || KAPAT.test(b.getAttribute('aria-label') || duzYazi(b))); }); }
  function kapatici(w) {
    var L = [].slice.call(w.k.querySelectorAll('[data-pd-kapat],button')).filter(function (b) { return !b.closest('.pd-cubuk,.pd-soru') && !b.disabled; });
    return L.find(function (b) { return b.hasAttribute('data-pd-kapat'); }) || L.find(function (b) { return KAPAT.test(b.getAttribute('aria-label') || duzYazi(b)); });
  }

  /* ---- yazılan bilgi var mı ---- */
  function deger(a) { return a.type === 'checkbox' || a.type === 'radio' ? String(a.checked) : a.isContentEditable ? duzYazi(a) : a.type === 'file' ? String(a.files.length) : a.value; }
  function alanlar(w) { return [].slice.call(w.k.querySelectorAll(ALAN)); }
  function ilkle(w) { alanlar(w).forEach(function (a) { if (!w.ilk.has(a)) { w.ilk.set(a, w.yazildi && w.sonYazan === a ? '' : deger(a)); w.alan.push(a); } }); }
  function dolu(w) {
    return !w.sorar() && kirli(w);
  }
  // Alanlarını kendisi kaydeden pencerede (data-pd-oto) yalnız henüz kaydedilmemiş alan sayılır.
  function kirli(w) {
    if (w.e.hasAttribute('data-pd-oto')) return !!w.e.querySelector('[data-kirli]');
    if (!w.yazildi) return false;
    return w.kopan || w.alan.some(function (a) { return a.isConnected && w.k.contains(a) && deger(a) !== w.ilk.get(a); });
  }
  function say(e) {
    var w = acik.find(function (x) { return x.k.contains(e.target); });
    var o = e.target.closest && e.target.closest('.nwov'); if (o && e.target.matches(ALAN)) o._pdYaz = true;
    if (w && e.target.matches && e.target.matches(ALAN)) { w.yazildi = true; w.sonYazan = e.target; if (e.type === 'input' || e.type === 'change') w.son.set(e.target, deger(e.target)); }
  }

  // Satır silme, sıralama ve seçim düğmeleri de yazmak gibidir: düğmeden sonra alanlar ya da seçili düğmeler değiştiyse bilgi kaydedilmemiştir.
  function iz(w) { return { a: alanlar(w).filter(function (x) { return !x.closest('.pd-cubuk,.pd-soru'); }).map(deger), s: [].slice.call(w.k.querySelectorAll('[aria-pressed=true],[aria-checked=true]')).filter(function (x) { return !x.closest('.pd-cubuk'); }).map(function (x) { return x.getAttribute('aria-label') || duzYazi(x); }).join('|') }; }
  function dugmeSay(e) {
    var b = e.target.closest && e.target.closest('button,[role=switch],[role=radio]'), w = b && acik.find(function (x) { return x.k.contains(b); }), ad, once;
    if (!w || w.yazildi && w.kopan || b.matches('[role=tab]') || b.closest('.pd-cubuk,.pd-soru,.tarih-pencere,.ss,button[data-pd-oto]')) return;
    ad = b.getAttribute('aria-label') || duzYazi(b); if (/kaydet|gönder|onayla|düzenle|kapat|vazgeç/i.test(ad)) return;
    once = iz(w); var kez = w.kez; setTimeout(function () {
      if (w.kez !== kez || acik.indexOf(w) < 0 || !w.k.isConnected) return; var s = iz(w), artti = s.a.length > once.a.length;
      if (s.s === once.s && s.a.join('\u0001') === once.a.join('\u0001') || artti && (b.hasAttribute('aria-pressed') || b.hasAttribute('aria-expanded'))) return;
      w.yazildi = w.kopan = true;
    }, 60);
  }

  /* ---- hâller ---- */
  function serbest(w) { return !telefon() && (w.hal === 'sol' || w.hal === 'sag') || w.hal === 'kucuk'; }
  function kipDegis(w) {
    var s = serbest(w), e = w.e;
    if (w.perde) w.perde.classList.toggle('pd-serbest', s);
    if (e.tagName === 'DIALOG' && e.open && w.modal === s) {
      var o = document.activeElement; bizim = true;
      try { e.close(); if (s) e.show(); else e.showModal(); } finally { setTimeout(function () { bizim = false; }, 0); }
      if (o && o.isConnected && e.contains(o)) o.focus({ preventScroll: true });
    }
    if (e.classList.contains('modal')) {
      var m = window.bootstrap && window.bootstrap.Modal.getInstance(e), t = m && m._focustrap; if (t) { if (s) t.deactivate(); else t.activate(); }
      document.documentElement.classList.toggle('pd-acik', s);
    }
    w.modal = !s; if (e.tagName !== 'DIALOG') e.setAttribute('aria-modal', String(!s));
  }
  function olc(w) {
    if (w.hal === 'kucuk') return;
    var c = getComputedStyle(w.k), p = w.perde && getComputedStyle(w.perde), oto = /auto|scroll/;
    // Şerit, kayan alanın iç boşluğunu da örter (yapışma sınırı iç boşluktan başlar).
    var t = oto.test(c.overflowY) ? c.paddingTop : p && oto.test(p.overflowY) ? p.paddingTop : '0px';
    [['--pd-u', c.paddingTop], ['--pd-y', c.paddingLeft], ['--pd-t', t]].forEach(function (x) { if (w.k.style.getPropertyValue(x[0]) !== x[1]) w.k.style.setProperty(x[0], x[1]); });
  }
  function ciz(w) {
    ['orta', 'sol', 'sag', 'buyuk', 'kucuk'].forEach(function (h) { w.k.classList.toggle('pd-' + h, w.hal === h); });
    w.k.classList.add('pd-kutu'); w.k.classList.toggle('pd-kaymis', !!(w.x || w.y)); w.k.style.setProperty('--pd-dx', w.x + 'px'); w.k.style.setProperty('--pd-dy', w.y + 'px');
    adla(w.b.sola, w.hal === 'sol' ? 'Eski yerine al' : 'Sola yasla'); adla(w.b.saga, w.hal === 'sag' ? 'Eski yerine al' : 'Sağa yasla');
    w.b.sola.setAttribute('aria-pressed', String(w.hal === 'sol')); w.b.saga.setAttribute('aria-pressed', String(w.hal === 'sag'));
    adla(w.b.buyut, w.hal === 'buyuk' ? 'Eski boyuta getir' : 'Büyüt', w.hal === 'buyuk' ? 'onceki' : 'buyut');
    adla(w.b.kucult, w.hal === 'kucuk' ? 'Pencereyi aç' : 'Küçült', w.hal === 'kucuk' ? 'buyut' : 'kucult'); w.b.kucult.setAttribute('aria-expanded', String(w.hal !== 'kucuk'));
  }
  function gec(w, hal) { secimSakla(); if (hal === 'kucuk') w.once = w.hal; w.hal = hal; ciz(w); kipDegis(w); olc(w); }
  function degis(w, hal) { gec(w, w.hal === hal ? 'orta' : hal); }
  function sinirla(w) {
    if (w.hal !== 'orta' || telefon()) return;
    var r = w.k.getBoundingClientRect(), dx = Math.max(140 - r.right, Math.min(0, window.innerWidth - 140 - r.left)), dy = Math.max(-r.top, Math.min(0, window.innerHeight - 60 - r.top));
    if (dx || dy) { if (dx) w.x += dx; if (dy && (w.y || w.x)) w.y += dy; ciz(w); }
  }
  function tut(w, e) {
    if (e.button || telefon() || w.hal === 'kucuk' || e.target.closest('button:not(.pd-tasi)')) return;
    var x0 = e.clientX, y0 = e.clientY, basla = null, c = w.cubuk; e.preventDefault(); if (e.target.closest('.pd-tasi')) w.b.tasi.focus({ preventScroll: true });
    try { c.setPointerCapture(e.pointerId); } catch (h) { /* sentetik olay */ }
    function git(m) {
      if (!basla) {
        if (Math.hypot(m.clientX - x0, m.clientY - y0) < 5) return;
        if (w.hal !== 'orta') { var o = w.k.getBoundingClientRect(), oran = (x0 - o.left) / o.width; w.x = w.y = 0; gec(w, 'orta'); var r = w.k.getBoundingClientRect(); w.x = x0 - r.left - r.width * oran; w.y = o.top - r.top; }
        basla = { x: w.x, y: w.y };
      }
      w.x = basla.x + m.clientX - x0; w.y = basla.y + m.clientY - y0; ciz(w); sinirla(w);
    }
    function bit() { c.removeEventListener('pointermove', git); c.removeEventListener('pointerup', bit); c.removeEventListener('pointercancel', bit); }
    c.addEventListener('pointermove', git); c.addEventListener('pointerup', bit); c.addEventListener('pointercancel', bit);
  }
  var OK = { ArrowLeft: [-30, 0], ArrowRight: [30, 0], ArrowUp: [0, -30], ArrowDown: [0, 30] };
  function okla(w, e) { var d = OK[e.key]; if (!d || telefon()) return; e.preventDefault(); if (w.hal !== 'orta') gec(w, 'orta'); w.x += d[0]; w.y += d[1]; ciz(w); sinirla(w); }

  /* ---- kapatma ---- */
  function bitir(w) {
    var e = w.e, m = e.classList.contains('modal') && window.bootstrap && window.bootstrap.Modal.getInstance(e), b;
    if (m) { m.hide(); return; }
    if (e.tagName === 'DIALOG') { if (e.dispatchEvent(new Event('cancel', { cancelable: true })) && e.open) e.close(); return; }
    b = kapatici(w); if (b) b.click();
  }
  function kapat(w) {
    if (!dolu(w)) return bitir(w);
    if (w.hal === 'kucuk') gec(w, w.once);
    if (w.soru) { w.soru.querySelector('button').focus(); return; }
    soruYaz(w, 'Yazdıklarınız kaydedilmedi. Pencere kapatılsın mı?', 'Kaydetmeden kapat', function () { w.yazildi = false; bitir(w); }, function () { w.b.kapat.focus(); });
  }
  function soruYaz(w, yazi, onay, evet, hayir) {
    soruKaldir(w); var s = w.soru = document.createElement('div'), y = document.createElement('span'), d = document.createElement('button'), k = document.createElement('button');
    s.className = 'pd-soru'; s.setAttribute('role', 'alert'); y.textContent = yazi; d.type = k.type = 'button'; d.textContent = 'Yazmaya devam et'; k.textContent = onay; k.className = 'pd-sil';
    d.addEventListener('click', function () { soruKaldir(w); if (hayir) hayir(); }); k.addEventListener('click', function () { soruKaldir(w); evet(); });
    s.append(y, d, k); w.cubuk.after(s); d.focus();
  }
  /* ---- arkadaki sayfa: yazılan bilgi habersiz silinmesin ---- */
  // Ekranlar aynı anda tek form tutar; arkada başka düğme, satır ya da seçim onu kapatabilir. Kaydedilmemiş bilgi varsa önce sorulur.
  // Kendi formunu ayrı tutan ekran (data-pd="sorar") sorulmadan kullanılır.
  var gecis = false, eskiSecim = new WeakMap();
  function korunan(t) {
    if (gecis || !t || !t.closest || !t.closest('main,#content') || t.closest(PENCERE + ',[role=alertdialog],.nwov,.tarih-pencere,.ss-pop')) return null;
    return acik.find(function (w) { return !w.modal && dolu(w); }) || null;
  }
  function arkaSor(w, evet, hayir) {
    if (w.hal === 'kucuk') gec(w, w.once === 'orta' || w.once === 'buyuk' ? 'sag' : w.once);
    soruYaz(w, 'Bu pencerede kaydedilmemiş bilgi var. Arkadaki sayfada işlem yaparsanız silinebilir.', 'Yine de işlemi yap', function () { gecis = true; try { evet(); } finally { gecis = false; } }, hayir);
  }
  function arkaTik(e) {
    var t = e.target, w = korunan(t), a, o; if (!w) return;
    a = t.closest('a[href]'); if (a && (a.target === '_blank' || a.pathname !== location.pathname)) return;
    o = t.closest('button,[role=button],[role=tab],[role=option],[role=menuitem],summary,a'); if (!o && getComputedStyle(t).cursor !== 'pointer' || t.closest('label,input,select,textarea')) return;
    if (t.closest('.ss')) return; // aranabilir listede soru, seçim değişince çıkar
    e.preventDefault(); e.stopImmediatePropagation(); arkaSor(w, function () { if (t.isConnected) t.click ? t.click() : (o || t.parentElement).click(); });
  }
  function arkaSecim(e) {
    var t = e.target; if (t.tagName !== 'SELECT' || t.multiple) return; var w = korunan(t), yeni = t.value; if (!w) { if (e.type === 'change') eskiSecim.set(t, yeni); return; }
    e.stopImmediatePropagation(); if (e.type === 'input') return;
    if (eskiSecim.has(t)) { t.value = eskiSecim.get(t); t.toggleAttribute('data-pd-yenile'); t.toggleAttribute('data-pd-yenile'); }
    arkaSor(w, function () { t.value = yeni; t.dispatchEvent(new Event('input', { bubbles: true })); t.dispatchEvent(new Event('change', { bubbles: true })); });
  }
  function secimSakla() { document.querySelectorAll('main select,#content select').forEach(function (s) { eskiSecim.set(s, s.value); }); }
  ['focusin', 'pointerdown', 'keydown'].forEach(function (ad) { window.addEventListener(ad, function (e) { var t = e.target, s = t.tagName === 'SELECT' ? t : t.closest && t.closest('.ss') && t.closest('.ss').querySelector('select'); if (s) eskiSecim.set(s, s.value); }, true); });
  function soruKaldir(w) { if (w.soru) { w.soru.remove(); w.soru = null; } }

  /* ---- kurma ve bırakma ---- */
  function kur(e) {
    var k = kutusu(e); if (!k || k.matches('.nwin')) return;
    var w = { e: e, k: k, etiket: etiket(e), perde: perdesi(e, k), hal: 'orta', once: 'orta', x: 0, y: 0, modal: true, ilk: new WeakMap(), son: new WeakMap(), alan: [], yazildi: false, kopan: false, kez: 0, soru: null, no: ++sira, geri: document.activeElement, sorar: function () { return e.dataset.pd === 'sorar'; } };
    w.b = { tasi: dugme('tasi', 'Taşı: tutup sürükleyin'), sola: dugme('sola', 'Sola yasla', function () { degis(w, 'sol'); }), saga: dugme('saga', 'Sağa yasla', function () { degis(w, 'sag'); }),
      kucult: dugme('kucult', 'Küçült', function () { gec(w, w.hal === 'kucuk' ? w.once : 'kucuk'); }), buyut: dugme('buyut', 'Büyüt', function () { degis(w, 'buyuk'); }), kapat: dugme('kapat', 'Kapat', function () { kapat(w); }) };
    w.cubuk = document.createElement('div'); w.cubuk.className = 'pd-cubuk'; w.ad = document.createElement('div'); w.ad.className = 'pd-ad'; w.ad.setAttribute('aria-hidden', 'true');
    w.cubuk.append(w.ad, w.b.tasi, w.b.sola, w.b.saga, ayrac(), w.b.kucult, w.b.buyut, w.b.kapat);
    w.cubuk.addEventListener('pointerdown', function (o) { tut(w, o); }); w.b.tasi.addEventListener('keydown', function (o) { okla(w, o); });
    w.cubuk.addEventListener('dblclick', function (o) { if (!o.target.closest('button') && !telefon()) { if (w.hal === 'kucuk') gec(w, w.once); else degis(w, 'buyuk'); } });
    kayit.set(e, w); acik.push(w); tazele(w); ciz(w); olc(w); ilkle(w); devral(w);
  }
  // Pencerenin kendi başlığı ve çarpısı şeride taşınır; içerik yeniden çizilirse şerit geri gelir.
  function tazele(w) {
    if (w.k.firstElementChild !== w.cubuk) { w.k.prepend(w.cubuk); if (w.soru) w.cubuk.after(w.soru); }
    if (!w.k.classList.contains('pd-kutu')) ciz(w);
    var b = baslikEl(w), ad = b && duzYazi(b) || w.e.getAttribute('aria-label') || '';
    if (w.ad.textContent !== ad) w.ad.textContent = ad;
    if (b) {
      var s = b.parentElement, t = s !== w.k && w.k.contains(s) ? [].slice.call(s.children) : [], hepsi = t.length && t.every(function (x) { return x === b || x.matches('.btn-close') || x.tagName === 'BUTTON' && KAPAT.test(x.getAttribute('aria-label') || duzYazi(x)); });
      (hepsi ? s : b).classList.add('pd-gizli');
      if (!hepsi) t.forEach(function (x) { if (x.tagName === 'BUTTON' && x !== b && KAPAT.test(x.getAttribute('aria-label') || duzYazi(x))) x.classList.add('pd-gizli'); });
    }
    // Başlığı daha derinde duran pencerede de eski çarpı kalmaz: ilk alandan önceki, yalnız simgeden oluşan Kapat düğmesi şerittekinin eşidir.
    var ilkAlan = w.k.querySelector(ALAN);
    w.k.querySelectorAll('button').forEach(function (x) { if (!x.closest('.pd-cubuk,.pd-soru') && KAPAT.test(x.getAttribute('aria-label') || x.title || '') && /^[×✕✖]?$/.test(duzYazi(x)) && (!ilkAlan || x.compareDocumentPosition(ilkAlan) & 4)) x.classList.add('pd-gizli'); });
    w.k.querySelectorAll('[data-pd-kapat]').forEach(function (x) { x.classList.add('pd-gizli'); }); w.b.kapat.hidden = kapanmaz(w);
    w.alan = w.alan.filter(function (a) { if (a.isConnected && w.k.contains(a)) return true; if (w.son.has(a) && w.son.get(a) !== w.ilk.get(a)) w.kopan = true; return false; });
    ilkle(w);
  }
  function birak(w) {
    if (!w.modal && w.e.isConnected && gorunur(w.e)) { w.hal = 'orta'; kipDegis(w); }
    acik.splice(acik.indexOf(w), 1); kayit.delete(w.e); soruKaldir(w); w.cubuk.remove(); if (w.perde) w.perde.classList.remove('pd-serbest');
    ['pd-kutu', 'pd-orta', 'pd-sol', 'pd-sag', 'pd-buyuk', 'pd-kucuk', 'pd-kaymis'].forEach(function (c) { w.k.classList.remove(c); }); ['--pd-dx', '--pd-dy', '--pd-u', '--pd-y', '--pd-t'].forEach(function (c) { w.k.style.removeProperty(c); });
    w.k.querySelectorAll('.pd-gizli').forEach(function (x) { x.classList.remove('pd-gizli'); }); if (w.e.classList.contains('modal')) document.documentElement.classList.remove('pd-acik');
  }

  /* ---- kendi büyütme düğmesi olan personel pencereleri ---- */
  function personel(o) {
    var c = o.querySelector('.nwbar'), ilk = c && c.querySelector('.nwb'); if (!ilk || c.querySelector('.pd-tasi')) { if (c) yaslaCiz(o); return; }
    var t = dugme('tasi', 'Taşı: tutup sürükleyin'), sol = dugme('sola', 'Sola yasla', function () { yasla(o, 'sol'); }), sag = dugme('saga', 'Sağa yasla', function () { yasla(o, 'sag'); }), ay = ayrac();
    c.append(t, sol, sag, ay); [t, sol, sag, ay].forEach(function (x) { c.insertBefore(x, ilk); });
    c.addEventListener('pointerdown', function (e) { if (e.isTrusted && !e.target.closest('button:not(.pd-tasi)')) birakYasla(o); }, true);
    c.addEventListener('click', function (e) { if (e.isTrusted && e.target.closest('.nwb')) birakYasla(o); }, true);
    t.addEventListener('keydown', function (e) {
      var d = OK[e.key]; if (!d) return; e.preventDefault(); birakYasla(o);
      [['pointerdown', 0, 0, t], ['pointermove', d[0], d[1], window], ['pointerup', d[0], d[1], window]].forEach(function (x) { x[3].dispatchEvent(new PointerEvent(x[0], { bubbles: true, cancelable: true, button: 0, clientX: 500 + x[1], clientY: 300 + x[2] })); }); t.focus();
    });
    yaslaCiz(o);
  }
  // Kart kendi alanlarını kaydedince form bölümü kalkar; yeni personel formunda ise önceki adımlar da yazılmış bilgidir.
  function nwKirli(o) { return o._pdYaz && o.getAttribute('aria-modal') === 'false' && (!o.classList.contains('kwov') || !!o.querySelector(ALAN)); }
  function yasla(o, yan) { var ayni = o._pdYan === yan, m = o.classList.contains('max') && o.querySelector('.nwb[aria-label="Eski boyuta getir"]'); if (m) m.click(); o._pdYan = ayni ? '' : yan; yaslaCiz(o); }
  function birakYasla(o) { if (o._pdYan) { o._pdYan = ''; yaslaCiz(o); } }
  function yaslaCiz(o) {
    var y = telefon() || !o.classList.contains('nor') ? '' : o._pdYan || '', sol = o.querySelector('.pd-sola'), sag = o.querySelector('.pd-saga');
    [['pd-sola-yasli', y === 'sol'], ['pd-saga-yasli', y === 'sag']].forEach(function (x) { if (o.classList.contains(x[0]) !== x[1]) o.classList.toggle(x[0], x[1]); });
    if (sol) { adla(sol, y === 'sol' ? 'Eski yerine al' : 'Sola yasla'); adla(sag, y === 'sag' ? 'Eski yerine al' : 'Sağa yasla'); [[sol, y === 'sol'], [sag, y === 'sag']].forEach(function (x) { if (x[0].getAttribute('aria-pressed') !== String(x[1])) x[0].setAttribute('aria-pressed', String(x[1])); }); }
    if (y && o.getAttribute('aria-modal') !== 'false') o.setAttribute('aria-modal', 'false'); else if (!y && o.classList.contains('nor') && o.getAttribute('aria-modal') !== 'true') o.setAttribute('aria-modal', 'true');
  }

  /* ---- tarama ---- */
  function etiket(e) { return e.getAttribute('aria-label') || e.id || ''; }
  // Ekran yeniden çizilirken aynı pencere başka bir öğeye geçebilir; yeri, hâli ve yazılmış olma bilgisi onunla gider.
  var tasinan = [];
  function ayrildi(w) { tasinan.push({ ad: w.etiket, hal: w.hal, once: w.once, x: w.x, y: w.y, yazildi: w.yazildi, kopan: w.kopan || w.alan.some(function (a) { return w.son.has(a) && w.son.get(a) !== w.ilk.get(a); }) }); birak(w); }
  function devral(w) { var o = tasinan.find(function (x) { return x.ad && x.ad === w.etiket; }); if (!o) return; w.once = o.once; w.x = o.x; w.y = o.y; w.yazildi = o.yazildi; w.kopan = o.kopan; if (o.hal !== 'orta' || o.x || o.y) gec(w, o.hal); }
  function tara() {
    tasinan = [];
    acik.slice().forEach(function (w) {
      var ad = etiket(w.e), degisti = ad !== w.etiket && [].slice.call(document.querySelectorAll(PENCERE)).some(function (x) { return x !== w.e && etiket(x) === w.etiket; });
      if (w.e.classList.contains('nwov') || !w.e.isConnected || !w.k.isConnected || w.k !== kutusu(w.e) || degisti) ayrildi(w);
      else if (!gorunur(w.e) || w.e.dataset.pd === 'yok') birak(w);
      // Sayfa aynı pencereyi yeniden açtıysa pencere baştan kurulur.
      else if (w.e.tagName === 'DIALOG' && w.e.matches(':modal') !== w.modal) { w.modal = !w.modal; birak(w); }
      else { w.etiket = ad; tazele(w); }
    });
    document.querySelectorAll('.nwov').forEach(personel);
    document.querySelectorAll(PENCERE).forEach(function (e) {
      if (kayit.has(e) || e.matches(DIS) || e.classList.contains('nwov') || e.closest('.nwbar') || !gorunur(e)) return;
      if (e.querySelector(ALAN) && (!e.parentElement.closest('[role=dialog],dialog,.modal'))) kur(e);
    });
  }
  var bekle = false;
  function iste() { if (bekle) return; bekle = true; queueMicrotask(function () { bekle = false; tara(); goz.takeRecords(); }); }
  var goz = new MutationObserver(iste);
  function basla() { goz.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['open', 'class', 'data-pd', 'aria-label'] }); tara(); goz.takeRecords(); }

  window.addEventListener('click', arkaTik, true); window.addEventListener('input', arkaSecim, true); window.addEventListener('change', arkaSecim, true);
  window.addEventListener('click', dugmeSay, true); window.addEventListener('input', say, true); window.addEventListener('change', say, true);
  // Kip değişirken tarayıcının gönderdiği "kapandı" haberi ekrana ulaşmaz.
  window.addEventListener('close', function (e) { var w = kayit.get(e.target); if (w && (bizim || e.target.open)) e.stopImmediatePropagation(); }, true);
  window.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' || e.defaultPrevented || !acik.length) return;
    if ([].slice.call(document.querySelectorAll('[role=alertdialog]')).some(function (x) { return !kayit.has(x) && x.getClientRects().length; })) return; // önce açık soru kapanır
    var ust = [].slice.call(document.querySelectorAll(PENCERE)).filter(gorunur).pop(), w = kayit.get(ust), o = document.activeElement;
    if (!w) return; if (o && (o.getAttribute('aria-expanded') === 'true' && !o.classList.contains('pd-b') || o.closest('.ss-pop,.tarih-pencere,[role=listbox],[role=menu]'))) return;
    // Arkada başka bir kutu açık değilse Esc, yana yaslı ya da küçük pencereye de sayfanın kendi kapatma koduna da ulaşmaz.
    if (!w.modal && !w.k.contains(o)) { if (!document.querySelector('main [aria-expanded=true]')) e.stopImmediatePropagation(); return; }
    if (!w.soru && kapanmaz(w)) return;
    e.preventDefault(); e.stopImmediatePropagation(); if (w.soru) { soruKaldir(w); w.b.kapat.focus(); } else kapat(w);
  }, true);
  window.addEventListener('beforeunload', function (e) { if (acik.some(function (w) { return !w.modal && kirli(w); }) || [].slice.call(document.querySelectorAll('.nwov')).some(nwKirli)) { e.preventDefault(); e.returnValue = ''; } });
  window.addEventListener('resize', function () { acik.forEach(function (w) { kipDegis(w); olc(w); sinirla(w); }); document.querySelectorAll('.nwov').forEach(yaslaCiz); });
  // Pencere açık kalırken kaydeden ekran bunu söyler: alanın kimliği yalnız o alanı, pencerenin kimliği bütün pencereyi kaydedilmiş sayar.
  function kaydedildi(id) {
    var a = document.getElementById(id), p = a && kayit.get(a), w;
    if (p) { p.kez++; p.yazildi = p.kopan = false; p.ilk = new WeakMap(); p.son = new WeakMap(); p.alan = []; p.sonYazan = null; ilkle(p); soruKaldir(p); return; }
    w = a && acik.find(function (x) { return x.k.contains(a); }); if (w) { w.ilk.set(a, deger(a)); w.son.delete(a); }
  }
  window.AidexaPencere = { tara: tara, kaydedildi: kaydedildi, goster: function (e) { var w = kayit.get(e); if (w && w.hal === 'kucuk') gec(w, w.once); if (w) w.b.kucult.focus(); } };
  if (document.body) basla(); else document.addEventListener('DOMContentLoaded', basla);
}());
