/* Şablon çizici: sayfa.py'nin ağaca çevirdiği şablonu Preact ile çizer. {{alan}} değerleri parçanın renderVals() sonucundan gelir. */
'use strict';
window.BO = { SABLON: {}, PARCA: {} };
(() => {
  const { h, Component, Fragment } = preact;
  const deger = (yol, k) => yol.trim().split('.').reduce((o, p) => o == null ? undefined : o[p], k);
  const coz = (m, k) => {
    const t = m.match(/^\{\{([^}]+)\}\}$/);
    return t ? deger(t[1], k) : m.includes('{{') ? m.replace(/\{\{([^}]+)\}\}/g, (_, y) => deger(y, k) ?? '') : m;
  };
  const deve = s => s.replace(/-(\w)/g, (_, c) => c.toUpperCase());
  const ciz = (l, k) => l.map(n => {
    if (typeof n === 'string') { const v = coz(n, k); return typeof v === 'boolean' ? null : v; }
    const [ad, a, c] = n;
    if (ad === 'sc-if') return coz(a.value, k) ? h(Fragment, null, ...ciz(c, k)) : null;
    if (ad === 'sc-for') return h(Fragment, null, ...(coz(a.list, k) || []).map(x => h(Fragment, null, ...ciz(c, { ...k, [a.as]: x }))));
    const o = {};
    for (const y in a) {
      if (ad === 'dc-import' && y === 'name') continue;
      const v = coz(a[y], k);
      if (ad === 'dc-import') o[deve(y)] = v;
      else if (y === 'onchange') o[ad === 'select' || /checkbox|radio|file/.test(a.type || '') ? 'onChange' : 'onInput'] = v;
      else o[y] = v;
    }
    return h(ad === 'dc-import' ? BO.PARCA[a.name] : ad, o, ...ciz(c, k));
  });
  /** Parça: durumu ve renderVals() işlevi olan sınıf; görünümü BO.SABLON[sablon]. */
  BO.parca = (ad, sablon, Sinif) => { Sinif.prototype.render = function () { return h(Fragment, null, ...ciz(BO.SABLON[sablon], this.renderVals())); }; BO.PARCA[ad] = Sinif; };
  BO.Taban = Component;
  BO.goster = (ad, ozellik) => preact.render(h(BO.PARCA[ad], ozellik), document.getElementById('kok'));
})();
