/* DS-05 (EXA-62) — ilk dilim: DS-03'te kullanılan bileşenlerin canlı örneği ve kullanım notu.
   Yalnız sentetik veri kullanır; ağ çağrısı yoktur. Bileşenler ui-kit.js (AidexaUI) üzerinden kurulur. */
(function () {
  'use strict';
  var U = window.AidexaUI;
  var st = document.getElementById('st');
  function say(t) { st.textContent = t; }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  // Simge: ortak sözlük (aidx-icons.js) öncelikli. Sözlükte olmayan sayfalama okları satır içi SVG.
  function svgNode(markup) {
    // EXA-100: ad alani (xmlns) olmayan SVG metni XML olarak ayristirilinca SVG ogesi olmaz ve cizilmez; ad alani eklenir.
    if (!/\sxmlns=/.test(markup)) markup = markup.replace('<svg', '<svg xmlns="http://www.w3.org/2000/svg"');
    var doc = new DOMParser().parseFromString(markup, 'image/svg+xml');
    var el = document.importNode(doc.documentElement, true);
    el.setAttribute('class', 'ui-ico');
    el.setAttribute('focusable', 'false');
    return el;
  }
  function sharedIcon(name) { return svgNode(window.AIDX_ICONS.icon(name)); }

  // Sentetik örnek kayıtlar (gerçek kişi değildir).
  var ROWS = [
    { ad: 'Örnek Kişi A', birim: 'Birim 1', tarih: '2026-01-10', tutar: 1250 },
    { ad: 'Örnek Kişi B', birim: 'Birim 3', tarih: '2026-02-03', tutar: 980 },
    { ad: 'Örnek Kişi C', birim: 'Birim 2', tarih: '2026-03-21', tutar: 4300 }
  ];

  // 1) Eylem düğmeleri: DS-03 ACTIONS sırası; her düğmede simge vardır.
  var eylemler = document.getElementById('eylemler');
  ['save', 'delete', 'cancel', 'approve', 'reject', 'export', 'refresh', 'filter'].forEach(function (k) {
    eylemler.append(U.button(k, {
      onClick: async function () { say('Örnek işlem: ' + k + ' (veri değişmedi).'); await wait(300); }
    }));
  });

  // 1b) Bölünmüş düğme (EXA-120): ana işlem + ok menüsü.
  function ornek(ad) { return async function () { say('Örnek seçim: ' + ad + ' (veri değişmedi).'); await wait(200); }; }
  document.getElementById('bolunmus-alani').append(U.splitButton({
    label: 'Talep', menuLabel: 'Diğer talep türleri', onClick: ornek('Talep'),
    items: [
      { group: 'Örnek seçenekler' },
      { label: 'Zimmet talebi', icon: 'save', onClick: ornek('Zimmet talebi') },
      { label: 'Bordro talebi', icon: 'download', onClick: ornek('Bordro talebi') },
      { label: 'Diğer talep', icon: 'pencil', onClick: ornek('Diğer talep') }
    ]
  }));

  // 2) Durumlar: yükleniyor, boş, hata, temiz.
  var kontrol = document.getElementById('durum-kontrol');
  var alan = document.getElementById('durum-alani');
  [['loading', 'Yükleniyor', 'clock'], ['empty', 'Boş', 'archive'], ['error', 'Hata', 'alert'], ['clear', 'Temizle', 'trash']].forEach(function (p) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'ui-btn btn-secondary';  // EXA-100: ui-kit dugme stili (cıplak tarayici dugmesi degil)
    b.append(sharedIcon(p[2]), document.createTextNode(p[1]));
    b.addEventListener('click', function () {
      U.state(alan, p[0], { onRetry: function () { say('Tekrar dene (örnek).'); } });
    });
    kontrol.append(b);
  });

  // 3) Tablo: sıralanabilir sütunlar, sayısal sütun sağa yaslı.
  var tablo = U.table({
    caption: 'Örnek kayıt listesi',
    rowKey: 'ad',
    rows: ROWS,
    columns: [
      { key: 'ad', label: 'Ad', sortable: true },
      { key: 'birim', label: 'Birim', sortable: true },
      { key: 'tarih', label: 'Tarih', sortable: true },
      { key: 'tutar', label: 'Tutar', numeric: true, sortable: true,
        format: function (v) { return Number(v).toLocaleString('tr-TR'); } }
    ]
  });
  document.getElementById('tablo-alani').append(tablo);
  // Sıralama düğmelerinin SVG simgesi ui-kit tablosundan gelir (KAR-032).

  // 4) Form alanları: metin, sayı, tarih, seçim, onay kutusu. Gönderim örnektir.
  var form = document.getElementById('ornek-form');
  [
    U.field({ label: 'Ad soyad', name: 'ad', required: true, id: 'f-ad', hint: 'Örnek veri girin.' }),
    U.field({ label: 'Tutar', name: 'tutar', type: 'number', id: 'f-tutar', attrs: { min: 0 } }),
    U.field({ label: 'Tarih', name: 'tarih', type: 'date', id: 'f-tarih' }),
    U.field({ label: 'Birim', name: 'birim', type: 'select', id: 'f-birim', placeholder: 'Seçin',
      options: [['1', 'Birim 1'], ['2', 'Birim 2'], ['3', 'Birim 3']] }),
    U.field({ label: 'Onay', name: 'onay', type: 'checkbox', id: 'f-onay', checked: false })
  ].forEach(function (f) { form.append(f); });
  form.append(U.button('save', { type: 'submit', label: 'Kaydet' }));
  U.requiredNote(form);
  U.bindForm(form, async function () {
    await wait(300);
    say('Form örnek olarak gönderildi; veri kaydedilmedi.');
  });

  // 5) Sayfalama.
  var pager = U.pager({
    page: 2, hasMore: true, total: 5,
    onChange: async function (p) { await wait(200); say('Sayfa ' + p + ' (örnek).'); }
  });
  // Önceki/Sonraki: ortak sözlükte chevron-left / chevron-right; düğmede simge zaten varsa ikinci kez eklenmez.
  var pagerButtons = pager.querySelectorAll('button');
  if (!pagerButtons[0].querySelector('svg')) pagerButtons[0].prepend(sharedIcon('chevron-left'));
  if (!pagerButtons[1].querySelector('svg')) pagerButtons[1].append(sharedIcon('chevron-right'));
  document.getElementById('sayfalama-alani').append(pager);

  // 6) KPI kartları.
  var kpis = document.getElementById('kpi-alani');
  kpis.append(U.kpi({ label: 'Örnek toplam', value: '128', hint: 'Sentetik veri' }));
  kpis.append(U.kpi({ label: 'Örnek bekleyen', value: '7', hint: 'Sentetik veri' }));

  // 8) KAR-040: aç/kapat düğmesi; menü satırının sağ ucunda. Alt menüsü olmayan satırda düğme yoktur.
  function menuSatiri(ad, simge) {
    var a = document.createElement('a'), y = document.createElement('span');
    a.href = '#sec-ac-kapat';
    y.textContent = ad;
    if (simge) a.append(sharedIcon(simge));
    a.append(y);
    a.addEventListener('click', function (e) { e.preventDefault(); say('Örnek sayfa açılır: ' + ad); });
    return a;
  }
  [['Takvim', 'calendar', []], ['Personel', 'users', ['Personel Listesi', 'Çalışan Karnesi']], ['İzin', 'calendar', ['İzin Takvimi']]].forEach(function (x, i) {
    var satir = document.createElement('div'), alt = document.createElement('div');
    satir.className = 'ui-toggle-row';
    satir.append(menuSatiri(x[0], x[1]));
    document.getElementById('ac-kapat-alani').append(satir);
    if (!x[2].length) return;
    alt.className = 'alt';
    x[2].forEach(function (a) { alt.append(menuSatiri(a)); });
    satir.append(U.treeToggle({ label: x[0], target: alt, remember: 'aidexa-katalog-alt-' + i }));
    satir.after(alt);
  });

  // 11) KAR-043: ayar aç/kapat düğmesi.
  [['Bildirimler açık olsun', '', true], ['Haftalık özet gönderilsin', 'Her pazartesi sabahı gönderilir.', false], ['Güvenlik uyarıları', '', true, true]].forEach(function (x) {
    document.getElementById('ayar-dugmesi-alani').append(U.switchRow({ label: x[0], note: x[1], checked: x[2], disabled: !!x[3], reason: x[3] ? 'Bu ayar kapatılamaz' : '', onChange: function (v) { say(x[0] + ': ' + (v ? 'açık' : 'kapalı')); } }));
  });

  // 10) KAR-042: tarih seçici; tek tarih, geçmiş tarih ve aralık.
  function tarihSoyle(t) { say('Seçilen tarih: ' + ([].concat(t).filter(Boolean).join(' – ') || 'yok')); }
  var g = new Date(), bugun = g.getFullYear() + '-' + String(g.getMonth() + 1).padStart(2, '0') + '-' + String(g.getDate()).padStart(2, '0');
  [['ornek-tarih', { etiketler: ['Son tarih'], tatil: true }], ['ornek-dogum', { etiketler: ['Doğum tarihi'], enCok: bugun, baslangicYili: 1990 }], ['ornek-aralik', { etiketler: ['İzin başlangıcı', 'İzin bitişi'], tatil: true }]].forEach(function (x) {
    x[1].degisince = tarihSoyle;
    window.aidexaTarih(document.getElementById(x[0]), x[1]);
  });

  // 8) KAR-058: Excel'den aktar örneği; katalogda dosya inmez, kayıt yazılmaz.
  document.querySelector('#sec-excel-aktar .ax-aktar').addEventListener('ax-aktar', function (e) {
    say({ indir: 'Örnek sayfa: şablon, modülün kendi ekranından iner.', sec: 'Seçilen dosya: ' + (e.detail.dosya ? e.detail.dosya.name : ''), ornek: 'Örnek sayfa: denetim sonucu modülün kendi ekranında görünür.' }[e.detail.is]);
  });

  // 10) KAR-062: ortak bildirim zili; örnek veri yalnız bu sayfadadır, sunucuya gitmez.
  function zilOrnegi(kap, hal) {
    function t(gunOnce, saat) { return new Date(Date.now() - gunOnce * 864e5).toLocaleDateString('sv-SE', { timeZone: 'Europe/Istanbul' }) + 'T' + saat + ':00+03:00'; }
    function s(a, metin, simge, modul, zaman, ek) { return Object.assign({ anahtar: a, metin: metin, baslik: metin, tur: modul, simge: simge, zaman: zaman, okundu: hal === 'tam', acil: false, modul: modul, gorev: 'yok' }, ek); }
    var ayar = { sus: null, susTur: hal === 'sus' ? 'bugun' : null, kapali: [], kart: true }, sonra = [];
    if (hal === 'sus') ayar.sus = t(-1, '00:00');
    var G = [['gorevler', 'Görevler', [s('1', 'Haruto Sato size “Arşiv sayımı” görevini verdi · kabulünüz bekleniyor', 'onay', 'Görevler', t(0, '09:12'), { acil: true, gorev: 'gorevim' }), s('2', '“Aylık rapor” görevinin süresi doldu', 'gecikme', 'Görevler', t(0, '08:00'), { acil: true, gorev: 'gorevim' })]],
      ['takvim', 'Takvim', [s('3', 'Yangın tatbikatı yarın 14.00’te', 'takvim', 'İnsan Kaynakları', t(0, '08:30'))]], ['sosyal', 'Sosyal', [s('4', 'Mei Nakamura yaşam haberinizi kutladı', 'sosyal', 'Benim Sayfam', t(1, '16:40'))]]];
    function liste() {
      var L = G.map(function (g) { var r = g[2].filter(function (x) { return sonra.indexOf(x.anahtar) < 0 && (ayar.kapali.indexOf(g[0]) < 0 || x.acil); }); return { id: g[0], ad: g[1], satirlar: r, okunmamis: r.filter(function (x) { return !x.okundu; }).length }; });
      return { okunmamis: L.reduce(function (n, g) { return n + g.okunmamis; }, 0), gorevlereEkle: true, ayar: ayar, gruplar: L };
    }
    function gonder(yontem, yol, d) {
      if (yol === '/ayar') { Object.keys(d).forEach(function (k) { if (k === 'sus') { ayar.susTur = d.sus; ayar.sus = d.sus && t(-1, '00:00'); } else ayar[k] = d[k]; }); }
      else if (yol === '/ertele') { if (d.sure) sonra.push(d.anahtar); else sonra.splice(sonra.indexOf(d.anahtar), 1); }
      else G.forEach(function (g) { if (!d.grup || g[0] === d.grup) g[2].forEach(function (x) { if (d.anahtar === null || x.anahtar === d.anahtar) { x.okundu = d.okundu !== false; if (yol === '/gorev') x.gorev = 'eklendi'; } }); });
      return Promise.resolve(liste());
    }
    var z = window.AidexaZil.kur({ gonder: gonder, yerinde: kap, modul: 'İnsan Kaynakları', tam: function () { say('Örnek sayfa: bütün bildirimler ana sayfada açılır.'); }, git: function () {} }), b = document.createElement('button');
    kap.prepend(b); z.ekle(b); z.uygula(liste(), true);
  }
  zilOrnegi(document.getElementById('ornek-zil'), 'var');
  [['var', 'Okunmamış var'], ['tam', 'Hepsi okundu'], ['sus', 'Susturuldu']].forEach(function (x) { var k = document.createElement('span'); k.append(x[1]); document.getElementById('ornek-zil-haller').append(k); zilOrnegi(k, x[0]); });

  // 9) KAR-041: kodu kopyala.
  document.querySelectorAll('.dugme-kod').forEach(function (d) {
    var kod = d.querySelector('code'), b = document.createElement('button');
    b.type = 'button';
    b.className = 'ui-btn btn-secondary';
    b.append(sharedIcon('file'), 'Kodu kopyala');
    b.addEventListener('click', function () {
      function sec() { var s = window.getSelection(); s.removeAllRanges(); s.selectAllChildren(kod); say('Kod seçildi. Ctrl + C ile kopyalayın.'); }
      if (!navigator.clipboard) return sec();
      navigator.clipboard.writeText(kod.textContent).then(function () { say('Kod kopyalandı.'); }, sec);
    });
    d.querySelector('.ui-actions').append(b);
  });

  // 7) KAR-039: menü daraltma düğmesi (AIDEXA'ya özel).
  var dar = document.getElementById('ornek-menu-dar');
  dar.addEventListener('click', function () {
    var kapali = dar.parentNode.classList.toggle('dar');
    dar.setAttribute('aria-expanded', String(!kapali));
    dar.setAttribute('aria-label', kapali ? 'Örnek menüyü aç' : 'Örnek menüyü daralt');
    dar.querySelector('.ok').setAttribute('d', kapali ? 'm10.750 8.500 3 3-3 3' : 'm13.250 8.500-3 3 3 3');
  });
})();
