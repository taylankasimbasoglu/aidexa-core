/* KAR-042 (kullanıcı kararı, 27.12.2026): İnsan Kaynakları ve Benim Sayfam ekranlarındaki tarih kutuları AIDEXA tarih seçiciyi kullanır.
   Ekran dosyaları <input type="date"> yazmayı sürdürür. Kutu gg.aa.yyyy gösterir; .value ekrana yine YYYY-AA-GG verir ve 'input' olayı
   yalnız tarih tamamlanınca ya da silinince ulaşır (tarayıcının tarih kutusu gibi).
   data-aralik="bas" / "bit": başlangıç ve bitiş kutuları tek takvimden seçilir. data-tatil: hafta sonu ve sabit tatiller işaretlenir. */
(function () {
  'use strict';
  var NV = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value'), NT = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'type'),
    EK = ['inputmode', 'autocomplete', 'placeholder', 'maxlength', 'aria-haspopup', 'aria-expanded', 'aria-description'], ISO = /^\d{4}-\d{2}-\d{2}$/, acik = null, bizden = false, son = {}, basili = false, bekleyen = null;
  function metin(g) { return NV.get.call(g); }
  function gosterim(v) { return ISO.test(v) ? v.split('-').reverse().join('.') : ''; }
  function oku(m) {
    m = m.trim();
    var p = ISO.test(m) ? m.split('-').reverse() : (/^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(m) || []).slice(1); if (p.length < 3) return '';
    var d = new Date(+p[2], p[1] - 1, +p[0], 12);
    return +p[2] > 999 && d.getDate() === +p[0] && d.getMonth() === p[1] - 1 ? p[2] + '-' + ('0' + +p[1]).slice(-2) + '-' + ('0' + +p[0]).slice(-2) : '';
  }
  function sorun(g) {
    var v = g.value;
    if (!v) return metin(g).trim() ? 'Tarih gün.ay.yıl olmalı. Örnek: 25.12.2026' : '';
    return g.min && v < g.min ? 'En erken ' + gosterim(g.min) + ' seçilebilir.' : g.max && v > g.max ? 'En geç ' + gosterim(g.max) + ' seçilebilir.' : '';
  }
  function duyur(g) {
    g.setCustomValidity(sorun(g));
    if (g.value === g._son) return;
    g._son = g.value; bizden = true;
    try { g.dispatchEvent(new Event('input', { bubbles: true })); } finally { bizden = false; }
  }
  function uyar(g, m) {
    var u = g.nextElementSibling; u = u && u.classList.contains('tarih-uyari') ? u : null;
    g.classList.toggle('tarih-hatali', !!m);
    if (!m) { if (u) u.remove(); return; }
    if (!u) { u = document.createElement('span'); u.className = 'tarih-uyari'; u.setAttribute('role', 'alert'); g.after(u); }
    u.textContent = m;
  }
  function cevir(g) {
    var v = g.value; g._tarih = true; g._eski = EK.map(function (a) { return g.getAttribute(a); }); g.type = 'text'; g.classList.add('tarih-g');
    g.inputMode = 'numeric'; g.autocomplete = 'off'; g.placeholder = 'gg.aa.yyyy'; g.maxLength = 10;
    g.setAttribute('aria-haspopup', 'dialog'); g.setAttribute('aria-expanded', 'false'); g.setAttribute('aria-description', 'Gün.ay.yıl yazın ya da aşağı okla takvimi açın.');
    Object.defineProperty(g, 'value', {
      configurable: true, get: function () { return oku(metin(g)); },
      set: function (y) { y = String(y == null ? '' : y); NV.set.call(g, gosterim(y)); g._son = g.value; g.setCustomValidity(sorun(g)); uyar(g, ''); }
    });
    // Ekran aynı kutuyu başka türe çevirirse (tarih yerine yazı) kutu eski hâline döner.
    Object.defineProperty(g, 'type', { configurable: true, get: function () { return 'date'; }, set: function (t) { if (t !== 'date') birak(g, t); } });
    g.value = v;
  }
  function birak(g, t) {
    var v = g.value; if (acik && acik.kutular.indexOf(g) >= 0) kapat();
    delete g.value; delete g.type; g._tarih = false; uyar(g, ''); g.setCustomValidity(''); g.classList.remove('tarih-g', 'tarih-simgede');
    EK.forEach(function (a, i) { if (g._eski[i] === null) g.removeAttribute(a); else g.setAttribute(a, g._eski[i]); });
    NT.set.call(g, t); NV.set.call(g, v);
  }
  function tara() {
    document.querySelectorAll('input[type=date]').forEach(cevir);
    document.querySelectorAll('.tarih-uyari').forEach(function (u) { if (!u.previousElementSibling || !u.previousElementSibling._tarih) u.remove(); });
    if (acik && !acik.g.isConnected) kapat();
  }

  /* ---- yazarak giriş ---- */
  window.addEventListener('input', function (e) {
    var g = e.target; if (!g._tarih || bizden) return;
    e.stopImmediatePropagation();
    var m = metin(g);
    if (ISO.test(m)) NV.set.call(g, gosterim(m));
    else if (!/^delete/.test(e.inputType || '') && g.selectionStart === m.length) {  // noktalar kendiliğinden gelir; silerken karışmaz
      if (/^\d{2}$/.test(m) || /^\d{1,2}\.\d{2}$/.test(m)) NV.set.call(g, m + '.');
      else if (/\.\.$/.test(m)) NV.set.call(g, m.slice(0, -1));  // nokta kendiliğinden geldikten sonra elle de yazıldı
      else if (/^\d{8}$/.test(m)) NV.set.call(g, m.slice(0, 2) + '.' + m.slice(2, 4) + '.' + m.slice(4));
    }
    uyar(g, ''); duyur(g);
  }, true);
  window.addEventListener('change', function (e) { if (e.target._tarih && !bizden) e.stopImmediatePropagation(); }, true);
  window.addEventListener('focusout', function (e) {
    var g = e.target; if (!g._tarih) return;
    var m = metin(g).trim(); if (m && g.value) NV.set.call(g, gosterim(g.value));
    // Fare basılıyken uyarı eklenirse alttaki düğme kayar ve basış boşa gider: uyarı, basış bitince yazılır.
    var yaz = function () { if (g._tarih && g.isConnected && document.activeElement !== g) uyar(g, sorun(g)); };
    if (basili) bekleyen = yaz; else yaz();
  }, true);
  window.addEventListener('pointerdown', function () { basili = true; }, true);
  ['pointerup', 'pointercancel'].forEach(function (o) { window.addEventListener(o, function () { basili = false; var y = bekleyen; bekleyen = null; if (y) setTimeout(y, 0); }, true); });
  // Form gönderilirken de YYYY-AA-GG gider.
  window.addEventListener('formdata', function (e) {
    [].forEach.call(e.target.elements, function (g) { if (g._tarih && g.name && !g.disabled) e.formData.set(g.name, g.value); });
  }, true);

  /* ---- takvim ---- */
  function es(g) {
    var y = g.dataset.aralik; if (!y) return null;
    var L = [].slice.call(document.querySelectorAll('input[data-aralik]')), o = L[L.indexOf(g) + (y === 'bas' ? 1 : -1)];
    return o && o.dataset.aralik !== y && !o.disabled ? o : null;
  }
  function ad(g) { return g.getAttribute('aria-label') || (g.labels[0] ? g.labels[0].textContent.trim() : 'Tarih'); }
  function kapat(odak) {
    if (!acik) return;
    var a = acik; acik = null; son = { g: a.g, t: Date.now() };
    a.kutular.forEach(function (g) { g.setAttribute('aria-expanded', 'false'); });
    var d = [].concat(a.s.deger()); a.s.kaldir(); a.kok.remove();
    if (odak && a.g.isConnected) a.g.focus();
    // Ekranlar her değişiklikte yeniden çizilir: ikinci kutu, ilk değişiklik yerleşince yazılır.
    (function yaz(i) {
      var g = a.kutular[i]; if (!g) return;
      var ilk = a.ilk[i];
      if (g.isConnected && d[i] !== ilk) { NV.set.call(g, gosterim(d[i])); uyar(g, ''); duyur(g); setTimeout(yaz, 40, i + 1); } else yaz(i + 1);
    })(0);
  }
  function yerlestir() {
    var p = acik.kok.querySelector('.tarih-pencere'), r = acik.g.getBoundingClientRect(), k = p.getBoundingClientRect(), W = document.documentElement.clientWidth, H = innerHeight;
    var alt = r.bottom + 6, ust = r.top - 6 - k.height;
    p.style.left = Math.max(8, Math.min(r.left, W - k.width - 8)) + 'px';
    p.style.top = Math.max(8, alt + k.height <= H - 8 ? alt : ust >= 8 ? ust : H - k.height - 8) + 'px';
  }
  function ac(g) {
    if (g.disabled || g.readOnly) return;
    kapat();
    var o = es(g), kutular = !o ? [g] : g.dataset.aralik === 'bas' ? [g, o] : [o, g], kok = document.createElement('div');
    kok.className = 'tarih tarih-yuzen'; kok.id = 'tarih-yuzen';
    // Açık <dialog> sayfanın kalanını kilitler: takvim pencerenin içine, en üst katmana konur.
    var pen = g.closest('dialog'); (pen || document.body).append(kok); if (pen && kok.showPopover) { kok.popover = 'manual'; kok.showPopover(); }
    var ilk = kutular.map(function (k) { return k.value; });
    var s = window.aidexaTarih(kok, {
      etiketler: kutular.map(ad), enAz: kutular[0].min || undefined, enCok: kutular[kutular.length - 1].max || undefined, tatil: g.hasAttribute('data-tatil'),
      baslangicYili: /do[gğ]um/i.test(g.id + ' ' + ad(g)) ? 1990 : undefined, kapaninca: function (odak) { kapat(odak); }
    });
    acik = { g: g, kok: kok, s: s, kutular: kutular, ilk: ilk };
    s.yaz(ilk[0], ilk[1]); g.setAttribute('aria-expanded', 'true'); s.ac(kutular.indexOf(g)); yerlestir();
  }
  window.addEventListener('click', function (e) {
    var g = e.target; if (!g._tarih || !e.isTrusted && !e.detail) return;
    if (e.clientX >= g.getBoundingClientRect().right - 36) { e.preventDefault(); if (son.g !== g || Date.now() - son.t > 400) ac(g); }  // açık takvimin simgesine basmak kapatır
  }, true);
  window.addEventListener('mousemove', function (e) { var g = e.target; if (g._tarih) g.classList.toggle('tarih-simgede', e.clientX >= g.getBoundingClientRect().right - 36); }, { passive: true });
  window.addEventListener('keydown', function (e) {
    if (acik && e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); acik.s.yaz(acik.ilk[0], acik.ilk[1]); kapat(true); }
    else if (e.target._tarih && (e.key === 'ArrowDown' || e.key === 'F4')) { e.preventDefault(); ac(e.target); }
  }, true);
  window.addEventListener('scroll', function (e) { if (acik && !acik.kok.contains(e.target)) yerlestir(); }, true);
  window.addEventListener('resize', function () { if (acik) yerlestir(); });
  new MutationObserver(tara).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['type'] });
  tara();
})();
