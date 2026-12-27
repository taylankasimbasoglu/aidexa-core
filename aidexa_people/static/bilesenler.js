/* AIDEXA İnsan Kaynakları bileşenlerinin davranışı (KAR-050). */
/* sekme baş */
document.querySelectorAll('.ax-sekmeler').forEach(function (cubuk) {
  var hepsi = [].slice.call(cubuk.querySelectorAll('[role=tab]'));
  function sec(s, odak) {
    hepsi.forEach(function (x) {
      var acik = x === s, bolum = document.getElementById(x.getAttribute('aria-controls'));
      x.setAttribute('aria-selected', String(acik));
      x.tabIndex = acik ? 0 : -1;
      if (bolum) bolum.hidden = !acik;
    });
    if (odak) s.focus();
  }
  hepsi.forEach(function (s, i) {
    s.addEventListener('click', function () { sec(s); });
    s.addEventListener('keydown', function (e) {
      var son = hepsi.length - 1, y = { ArrowRight: i === son ? 0 : i + 1, ArrowLeft: i ? i - 1 : son, Home: 0, End: son }[e.key];
      if (y === undefined) return;
      e.preventDefault();
      sec(hepsi[y], true);
    });
  });
});
/* sekme son */
/* süzme baş */
document.querySelectorAll('.ax-suzme').forEach(function (grup) {
  grup.addEventListener('click', function (e) {
    var d = e.target.closest('.ax-suz');
    if (!d) return;
    grup.querySelectorAll('.ax-suz').forEach(function (x) { x.setAttribute('aria-pressed', String(x === d)); });
    grup.dispatchEvent(new CustomEvent('ax-suz', { detail: d.value, bubbles: true }));
  });
});
/* süzme son */
/* pencere baş */
document.querySelectorAll('[data-pencere]').forEach(function (d) {
  var p = document.getElementById(d.getAttribute('data-pencere'));
  d.addEventListener('click', function () { p.showModal(); });
  p.querySelectorAll('[data-kapat]').forEach(function (k) { k.addEventListener('click', function () { p.close(k.value); }); });
});
/* pencere son */
