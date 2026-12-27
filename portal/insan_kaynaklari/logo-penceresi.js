/* EXA-121 (kullanıcı kararı, 27.12.2026): "Logomuzun anlamı" penceresi. menu.js logoya ilk basışta yükler. Kişisel veri içermez, sunucuya istek göndermez. */
(function () {
  'use strict';
  var V = document.documentElement.getAttribute('data-bky-varlik') + 'gorsel/', LAFZ = 'اللَّهُ', SEVER = 'يُحِبُّ', IYILER = 'الْمُحْسِنِينَ', acan;
  var ar = function (y) { return '<span class="ar" lang="ar" dir="rtl">' + y + '</span>'; };
  var svg = function (d) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + d + '</svg>'; };
  var tik = '<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="10"/><path fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="m5.500 10.300 3 3 6-6.300"/></svg>';
  var p = document.createElement('dialog');
  p.id = 'logo-pencere';
  p.setAttribute('aria-labelledby', 'lp-s1');
  p.innerHTML = '<div class="lp-ust"><div class="lp-sek" role="tablist" aria-label="Logomuz">'
    + '<button type="button" role="tab" id="lp-s1" aria-controls="lp-b1" aria-selected="true">Logomuzun anlamı</button>'
    + '<button type="button" role="tab" id="lp-s2" aria-controls="lp-b2" aria-selected="false" tabindex="-1">Tasarımın açılımı</button></div>'
    + '<button type="button" class="lp-kapat" aria-label="Kapat"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>'
    + '<div class="lp-b lp-1" role="tabpanel" id="lp-b1" aria-labelledby="lp-s1"><div class="lp-marka"><h2>AIDEXA <span>CORE</span></h2><p class="lp-alt">Dijital İyilik Platformu</p>'
    + '<img src="' + V + 'logo-marka.png" width="760" height="671" alt="AIDEXA CORE logosu"><p class="lp-slogan">İyiliği veriye, veriyi güvene dönüştürür.</p><ul class="lp-uc">'
    + '<li>' + svg('<path d="M12 20.500s-8.500-5.200-8.500-11.200A4.700 4.700 0 0 1 12 6.500a4.700 4.700 0 0 1 8.500 2.800c0 6-8.500 11.200-8.500 11.200z"/>') + 'İyilik</li>'
    + '<li>' + svg('<path d="M12 5v14M12 9 8 6.500H5.500M12 9l4-2.500h2.500M4.500 12h15M12 15l-4 2.500H5.500M12 15l4 2.500h2.500"/><circle cx="12" cy="3.5" r="1.3"/><circle cx="12" cy="20.5" r="1.3"/><circle cx="4.2" cy="6.5" r="1.3"/><circle cx="19.8" cy="6.5" r="1.3"/><circle cx="3.2" cy="12" r="1.3"/><circle cx="20.8" cy="12" r="1.3"/><circle cx="4.2" cy="17.5" r="1.3"/><circle cx="19.8" cy="17.5" r="1.3"/>') + 'Veri</li>'
    + '<li>' + svg('<path d="M12 2.500 4 5.500v6c0 5 3.400 8.500 8 10 4.600-1.500 8-5 8-10v-6zM8.500 12l2.500 2.500 4.500-5"/>') + 'Güven</li></ul></div>'
    + '<div class="lp-sag"><div class="lp-ayet"><p class="ar" lang="ar" dir="rtl">وَ' + LAFZ + ' ' + SEVER + ' ' + IYILER + '</p><p class="lp-meal">“Allah iyilik yapanları sever.”</p><p class="lp-kaynak">Âl-i İmrân Suresi, 134. ayet</p></div>'
    + '<div class="lp-iki"><figure><img src="' + V + 'logo-kufi.png" width="620" height="469" alt="Kalp içinde kûfî yazı tasarımı"><figcaption>Dışarıda kalp, içeride tek anlam</figcaption></figure>'
    + '<div><h3>Nasıl okunur?</h3><ol class="lp-oku"><li><i>1</i>Allah' + ar(LAFZ) + '</li><li><i>2</i>Sever' + ar(SEVER) + '</li><li><i>3</i>İyilik yapanları' + ar(IYILER) + '</li></ol></div></div></div></div>'
    + '<div class="lp-b lp-2" role="tabpanel" id="lp-b2" aria-labelledby="lp-s2" hidden>'
    + '<div class="lp-izgara"><img src="' + V + 'logo-izgara.png" width="456" height="360" alt="Kûfî yazının kareler üzerindeki çizimi"><ul><li>Allah' + ar(LAFZ) + '</li><li class="k2">Sever' + ar(SEVER) + '</li><li class="k3">İyilik yapanları' + ar(IYILER) + '</li></ul></div>'
    + '<div class="lp-orta"><h2>DERİN VE GİZLİ KÛFÎ TASARIM</h2><p class="ar" lang="ar" dir="rtl">' + LAFZ + ' ' + SEVER + ' ' + IYILER + '</p><p class="lp-tr">“ALLAH İYİLİK YAPANLARI SEVER”</p>'
    + '<svg class="lp-kalpler" viewBox="0 0 26 74" aria-hidden="true"><path d="M13 0v74" stroke="#f0a58f" stroke-width="1.500"/>' + [0, 18, 36].map(function (y) { return '<path fill="#ee7f68" transform="translate(0 ' + y + ')" d="M13 24s-8-5-8-10a4.200 4.200 0 0 1 8-1.800A4.200 4.200 0 0 1 21 14c0 5-8 10-8 10z"/>'; }).join('') + '</svg>'
    + '<img src="' + V + 'logo-kufi.png" width="620" height="469" alt="Kalp içinde kûfî yazı tasarımı"><p class="lp-son">DIŞARIDA <b>KALP</b>, İÇERİDE <b>TEK ANLAM</b></p><p class="lp-son2">“Allah iyilik yapanları sever.”</p></div>'
    + '<div class="lp-kutular"><div class="lp-kutu"><h3>OKUNUŞ ŞEMASI</h3><ol class="lp-sema"><li><i>1</i>' + ar(LAFZ) + '<span>ALLAH</span></li><li><i>2</i>' + ar(SEVER) + '<span>SEVER</span></li><li><i>3</i>' + ar(IYILER) + '<span>İYİLİK YAPANLARI</span></li></ol></div>'
    + '<div class="lp-kutu lp-ozet"><h3>ÖZET</h3><ul>' + ['Gizli anlamla dolu', 'Kûfî hat ile geometrik olarak kalbe yansıtılmıştır', 'Kilitli, modern yapı ve akan form', 'Dışarıdan kalp sembolü, içeriden anlam görünür'].map(function (y) { return '<li>' + tik + '<span>' + y + '</span></li>'; }).join('') + '</ul></div></div></div>';
  document.body.appendChild(p);
  var S = [].slice.call(p.querySelectorAll('[role=tab]'));
  function sec(n, odak) {
    S.forEach(function (s, i) { s.setAttribute('aria-selected', String(i === n)); s.tabIndex = i === n ? 0 : -1; document.getElementById(s.getAttribute('aria-controls')).hidden = i !== n; });
    p.scrollTop = 0;
    if (odak) S[n].focus();
  }
  S.forEach(function (s, i) {
    s.addEventListener('click', function () { sec(i); });
    s.addEventListener('keydown', function (e) { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); sec(1 - i, true); } });
  });
  p.querySelector('.lp-kapat').addEventListener('click', function () { p.close(); });
  p.addEventListener('click', function (e) { if (e.target === p) { var k = p.getBoundingClientRect(); if (e.clientX < k.left || e.clientX > k.right || e.clientY < k.top || e.clientY > k.bottom) p.close(); } });
  p.addEventListener('close', function () { if (acan && acan.isConnected) acan.focus(); });
  window.AidexaLogo = { ac: function (kimden) { acan = kimden; sec(0); if (!p.open) p.showModal(); S[0].focus(); } };
})();
