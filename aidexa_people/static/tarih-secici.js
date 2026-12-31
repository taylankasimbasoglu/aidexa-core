/* AIDEXA tarih seçici (KAR-042).
   Kullanım: <div class="tarih" id="dogum"></div>  ve  aidexaTarih(document.getElementById('dogum'), { etiketler: ['Doğum tarihi'] });
   Dönen nesne: deger() -> 'YYYY-AA-GG' (aralıkta [başlangıç, bitiş]), yaz(tarih) ya da yaz(başlangıç, bitiş). */
(function () {
  'use strict';
  var AY = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];
  var GUN = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar'], KISA = ['Pt', 'Sa', 'Ça', 'Pe', 'Cu', 'Ct', 'Pz'];
  // Tarihi her yıl aynı olan resmî tatiller. Dinî bayramlar her yıl değiştiği için burada yoktur.
  var TATIL = { '01-01': 'Yılbaşı', '04-23': 'Ulusal Egemenlik ve Çocuk Bayramı', '05-01': 'Emek ve Dayanışma Günü', '05-19': "Atatürk'ü Anma, Gençlik ve Spor Bayramı", '07-15': 'Demokrasi ve Millî Birlik Günü', '08-30': 'Zafer Bayramı', '10-29': 'Cumhuriyet Bayramı' };
  var IKON = { takvim: 'M5 5h14v15H5zM5 10h14M9 3v4M15 3v4', yukari: 'M6 15l6-6 6 6', asagi: 'M6 9l6 6 6-6', sil: 'M6 6l12 12M18 6L6 18' };
  var iki = function (n) { return String(n).padStart(2, '0'); };
  var iso = function (y, a, g) { return y + '-' + iki(a + 1) + '-' + iki(g); };
  var tarihten = function (d) { return iso(d.getFullYear(), d.getMonth(), d.getDate()); };
  var tarihe = function (s) { var p = s.split('-'); return new Date(+p[0], p[1] - 1, +p[2], 12); };
  var yaz = function (s) { return s ? s.split('-').reverse().join('.') : ''; };
  var uzun = function (s) { var d = tarihe(s); return d.getDate() + ' ' + AY[d.getMonth()] + ' ' + d.getFullYear() + ', ' + GUN[(d.getDay() + 6) % 7]; };
  function oku(m) {
    var p = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(m); if (!p) return '';
    var d = new Date(+p[3], p[2] - 1, +p[1], 12);
    return d.getDate() === +p[1] && d.getMonth() === p[2] - 1 && d.getFullYear() === +p[3] ? tarihten(d) : '';
  }
  function el(ad, o, cocuk) {
    var e = document.createElement(ad), k;
    for (k in o || {}) if (k in e && k.indexOf('aria') !== 0) e[k] = o[k]; else e.setAttribute(k, o[k]);
    (cocuk || []).forEach(function (c) { e.append(c); });
    return e;
  }
  function ikon(ad) { var s = el('span'); s.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + IKON[ad] + '"/></svg>'; return s.firstChild; }
  function dugme(o, cocuk) { o.type = 'button'; o['data-ui'] = 'tarih'; return el('button', o, cocuk); }

  /* secenek: etiketler [bir ya da iki ad; iki ad aralık seçtirir], enAz, enCok ('YYYY-AA-GG'), tatil (true: hafta sonu ve tatil işaretli),
     baslangicYili (yıl listesi bu yılda açılır), degisince(deger), kapaninca(odakla): takvim kapandı (kutusu başka yerde duran kullanım) */
  window.aidexaTarih = function (kok, secenek) {
    var aralik = secenek.etiketler.length === 2, bugun = tarihten(new Date()), deger = ['', ''], aktif = 0, yilAcik = false, uzerinde = '';
    var enAz = secenek.enAz || '1930-01-01', enCok = secenek.enCok || (new Date().getFullYear() + 10) + '-12-31';
    var bas = tarihe(bugun < enAz ? enAz : bugun > enCok ? enCok : bugun), yil = secenek.baslangicYili || bas.getFullYear(), ay = bas.getMonth();
    var not = el('p', { className: 'tarih-not', role: 'status' }), pencere = el('div', { className: 'tarih-pencere', hidden: true, role: 'dialog', 'aria-label': 'Tarih seç' });
    var kutular = secenek.etiketler.map(function (ad, i) {
      var id = kok.id + '-' + i, g = el('input', { id: id, type: 'text', inputMode: 'numeric', autocomplete: 'off', placeholder: 'gg.aa.yyyy', maxLength: 10 });
      var ac = dugme({ className: 'tarih-ac', 'aria-label': ad + ': takvimi aç', 'aria-expanded': 'false' }, [ikon('takvim')]);
      var kutu = el('div', { className: 'tarih-kutu' }, [g, ac]);
      g.addEventListener('input', function (e) {
        // Noktalar kendiliğinden gelir; silerken karışmaz.
        if (!/^delete/.test(e.inputType || '') && g.selectionStart === g.value.length) {
          var v = g.value;
          if (/^\d{2}$/.test(v) || /^\d{1,2}\.\d{2}$/.test(v)) g.value = v + '.';
          else if (/^\d{8}$/.test(v)) g.value = v.slice(0, 2) + '.' + v.slice(2, 4) + '.' + v.slice(4);
        }
        if (g.value.length >= 8 && oku(g.value)) yazilan(i); else { hata(i, ''); }
      });
      g.addEventListener('change', function () { yazilan(i); });
      g.addEventListener('focus', function () { aktif = i; });
      ac.addEventListener('click', function () { if (!pencere.hidden && aktif === i) kapat(true); else { aktif = i; ac_(); } });
      kutu.g = g; kutu.ac = ac;
      return kutu;
    });
    kok.append(el('div', { className: 'tarih-kutular' }, kutular.map(function (k, i) { return el('div', {}, [el('label', { htmlFor: kok.id + '-' + i, textContent: secenek.etiketler[i] }), k]); })), not, pencere);

    function hata(i, m) { kutular[i].classList.toggle('hatali', !!m); kutular[i].g.setAttribute('aria-invalid', String(!!m)); not.classList.toggle('hata', !!m); not.textContent = m || ozet(); bildir(); }
    function ozet() {
      if (!aralik) return deger[0] ? uzun(deger[0]) : '';
      if (deger[0] && deger[1]) return Math.round((tarihe(deger[1]) - tarihe(deger[0])) / 864e5) + 1 + ' takvim günü';
      return deger[0] ? 'Şimdi bitiş gününü seçin.' : '';
    }
    function yazilan(i) {
      var m = kutular[i].g.value.trim(), t = oku(m);
      if (!m) { deger[i] = ''; hata(i, ''); }
      else if (!t) return hata(i, 'Tarih gün.ay.yıl olmalı. Örnek: 25.12.2026');
      else if (t < enAz || t > enCok) return hata(i, t > enCok ? 'En son ' + yaz(enCok) + ' seçilebilir.' : 'En erken ' + yaz(enAz) + ' seçilebilir.');
      else if (aralik && (i ? deger[0] && t < deger[0] : deger[1] && t > deger[1])) return hata(i, 'Bitiş, başlangıçtan önce olamaz.');
      else { deger[i] = t; kutular[i].g.value = yaz(t); hata(i, ''); git(t); }
      if (!pencere.hidden) ciz();
    }
    function deger_() { return aralik ? deger.slice() : deger[0]; }
    var onceki = String(deger_());
    function bildir() { var y = String(deger_()); if (y !== onceki) { onceki = y; if (secenek.degisince) secenek.degisince(deger_()); } }
    function git(t) { var d = tarihe(t); yil = d.getFullYear(); ay = d.getMonth(); }
    function sec(t) {
      if (!aralik) { deger[0] = t; kutular[0].g.value = yaz(t); hata(0, ''); return kapat(true); }
      if (!deger[0] || deger[1] || t < deger[0]) { deger = [t, '']; aktif = 1; } else { deger[1] = t; }
      kutular.forEach(function (k, i) { k.g.value = yaz(deger[i]); hata(i, ''); });
      if (deger[1]) return kapat(true);
      ciz(t);
    }
    function kaydir(n) { var d = new Date(yil, ay + n, 1); if (sinirda(d.getFullYear(), d.getMonth())) { yil = d.getFullYear(); ay = d.getMonth(); return true; } return false; }
    function sinirda(y, a) { return iso(y, a, 31) >= enAz && iso(y, a, 1) <= enCok; }
    function ok(ad, yon, n) {
      var d = new Date(yil, ay + n, 1), b = dugme({ className: 'tarih-ok', 'aria-label': ad, title: ad, disabled: !sinirda(d.getFullYear(), d.getMonth()), 'data-ok': ad }, [ikon(yon)]);
      b.addEventListener('click', function () { kaydir(n); ciz(null, '[data-ok="' + ad + '"]'); });
      return b;
    }
    function boya() {
      var son = deger[1] || (aralik && deger[0] && uzerinde > deger[0] ? uzerinde : '');
      pencere.querySelectorAll('.tarih-gun').forEach(function (b) { b.classList.toggle('arada', !!(aralik && deger[0] && son && b.dataset.t > deger[0] && b.dataset.t < son)); });
    }
    function ciz(odak, secici) {
      var ilk = (new Date(yil, ay, 1).getDay() + 6) % 7, adet = new Date(yil, ay + 1, 0).getDate(), i, bilgi = [];
      var gunler = el('div', { className: 'tarih-gunler' }, KISA.map(function (k, n) { return el('span', { textContent: k, title: GUN[n] }); }));
      var durak = odak || [deger[aktif], deger[0], bugun].find(function (t) { return t && t.slice(0, 7) === iso(yil, ay, 1).slice(0, 7); }) || iso(yil, ay, 1);
      for (i = 1; i <= adet; i++) (function (g) {
        var t = iso(yil, ay, g), ad = secenek.tatil && TATIL[t.slice(5)], b = dugme({ className: 'tarih-gun', textContent: g, disabled: t < enAz || t > enCok, tabIndex: t === durak ? 0 : -1, 'data-t': t, 'aria-label': uzun(t) + (ad ? ', ' + ad : '') + (t === bugun ? ', bugün' : '') });
        if (g === 1) b.style.gridColumnStart = ilk + 1;
        if (secenek.tatil && (ilk + g - 1) % 7 > 4) b.classList.add('hafta-sonu');
        if (ad) { b.classList.add('tatil'); b.title = ad; bilgi.push(g + ' ' + AY[ay] + ': ' + ad); }
        if (t === bugun) b.classList.add('bugun');
        if (deger.indexOf(t) > -1) { b.classList.add('secili'); b.setAttribute('aria-pressed', 'true'); }
        b.addEventListener('click', function () { sec(t); });
        b.addEventListener('mouseenter', function () { uzerinde = t; boya(); });
        gunler.append(b);
      })(i);
      gunler.addEventListener('mouseleave', function () { uzerinde = ''; boya(); });
      gunler.addEventListener('keydown', function (e) {
        var n = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key], t = e.target.dataset.t; if (!t) return;
        var d = tarihe(t);
        if (n) d.setDate(d.getDate() + n); else if (e.key === 'PageUp' || e.key === 'PageDown') d.setMonth(d.getMonth() + (e.key === 'PageUp' ? -1 : 1)); else return;
        e.preventDefault(); t = tarihten(d);
        if (t < enAz || t > enCok) return;
        git(t); uzerinde = t; ciz(t);
      });
      var yilD = dugme({ className: 'tarih-yil', 'aria-expanded': String(yilAcik), title: 'Yıl seç', 'aria-label': yil + ', yıl seç' }, [String(yil), ikon('asagi')]);
      yilD.addEventListener('click', function () { yilAcik = !yilAcik; ciz(null, '.tarih-yil'); });
      var sag = el('div', { className: yilAcik ? 'tarih-yillar' : 'tarih-aylar' });
      if (yilAcik) for (i = +enAz.slice(0, 4); i <= +enCok.slice(0, 4); i++) (function (y) {
        var b = dugme({ textContent: y, className: y === yil ? 'secili' : '' });
        b.addEventListener('click', function () { yil = y; while (!sinirda(yil, ay)) ay += iso(yil, ay, 1) > enCok ? -1 : 1; yilAcik = false; ciz(null, '.tarih-aylar .secili'); });
        sag.append(b);
      })(i);
      else AY.forEach(function (a, n) {
        var b = dugme({ textContent: a.slice(0, 3), title: a, 'aria-label': a, className: n === ay ? 'secili' : '', disabled: !sinirda(yil, n) });
        b.addEventListener('click', function () { ay = n; ciz(null, '.tarih-aylar .secili'); });
        sag.append(b);
      });
      var temizle = dugme({}, [ikon('sil'), 'Temizle']), don = dugme({}, [ikon('takvim'), 'Bugüne git']);
      temizle.addEventListener('click', function () { deger = ['', '']; aktif = 0; kutular.forEach(function (k, n) { k.g.value = ''; hata(n, ''); }); ciz(); kutular[0].g.focus(); });
      don.addEventListener('click', function () { yilAcik = false; git(bugun); ciz(bugun); });
      don.hidden = bugun < enAz || bugun > enCok;
      pencere.replaceChildren(el('div', { className: 'tarih-bolumler' }, [
        el('div', {}, [el('div', { className: 'tarih-bas' }, [el('span', { textContent: AY[ay] + ' ' + yil, 'aria-live': 'polite' }), el('span', {}, [ok('Önceki ay', 'yukari', -1), ok('Sonraki ay', 'asagi', 1)])]), gunler]),
        el('div', {}, [el('div', { className: 'tarih-bas' }, [yilD, el('span', {}, [ok('Önceki yıl', 'yukari', -12), ok('Sonraki yıl', 'asagi', 12)])]), sag])
      ]));
      if (secenek.tatil) pencere.append(el('p', { className: 'tarih-bilgi', textContent: bilgi.join(' · ') }));
      pencere.append(el('div', { className: 'tarih-alt' }, [el('span', { className: 'tarih-ozet', textContent: ozet() }), temizle, don]));
      boya();
      if (yilAcik) { var s = sag.querySelector('.secili'); if (s) sag.scrollTop = s.offsetTop - sag.offsetTop - 90; }
      var o = odak ? pencere.querySelector('[data-t="' + odak + '"]') : secici ? pencere.querySelector(secici) : null;
      if (o) o.focus();
    }
    function ac_() {
      if (deger[aktif] || deger[0]) git(deger[aktif] || deger[0]);
      yilAcik = !!secenek.baslangicYili && !deger[0];
      pencere.hidden = false; pencere.classList.remove('sagdan');
      ciz();
      if (pencere.getBoundingClientRect().right > document.documentElement.clientWidth - 8) pencere.classList.add('sagdan');
      kutular.forEach(function (k, i) { k.ac.setAttribute('aria-expanded', String(i === aktif)); });
      var o = pencere.querySelector(yilAcik ? '.tarih-yillar .secili' : '.tarih-gun[tabindex="0"]'); if (o) o.focus({ preventScroll: true });
    }
    function kapat(odakla) { if (pencere.hidden) return; pencere.hidden = true; if (secenek.kapaninca) return secenek.kapaninca(odakla); kutular.forEach(function (k) { k.ac.setAttribute('aria-expanded', 'false'); }); if (odakla) kutular[aktif].ac.focus(); }
    kok.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !pencere.hidden) { e.stopPropagation(); kapat(true); } });
    function disari(e) { if (!kok.contains(e.target)) kapat(false); }
    document.addEventListener('pointerdown', disari, true);
    kok.addEventListener('focusout', function (e) { if (e.relatedTarget && !kok.contains(e.relatedTarget)) kapat(false); });
    return { ac: function (i) { aktif = i || 0; ac_(); }, kaldir: function () { document.removeEventListener('pointerdown', disari, true); }, deger: deger_, yaz: function (b, s) { deger = [b || '', s || '']; onceki = String(deger_()); kutular.forEach(function (k, i) { k.g.value = yaz(deger[i]); hata(i, ''); }); } };
  };
})();
