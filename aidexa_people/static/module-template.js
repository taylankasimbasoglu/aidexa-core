/* DS-05 (EXA-62) — yeni modül şablonu. Vanilla (KAR-024 B seçimi): ui-kit.js (AidexaUI) üzerinden kurulur.
   Yalnız sentetik veri kullanır; ağ çağrısı yoktur. Dört zorunlu durum: yükleniyor, boş, hata, yetkisiz (ayrı ekran). */
(function () {
  'use strict';
  var U = window.AidexaUI;
  var st = document.getElementById('st');
  function say(t) { st.textContent = t; }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  // Simge: ortak sözlük (aidx-icons.js, KAR-014). Sözlükte yoksa boş bırakılır; metinsiz simge yok.
  function ico(name) {
    var s = window.AIDX_ICONS && window.AIDX_ICONS.icon(name);
    if (!s) return document.createTextNode('');
    var doc = new DOMParser().parseFromString(s, 'image/svg+xml');
    var el = document.importNode(doc.documentElement, true);
    el.setAttribute('class', 'ui-ico');
    el.setAttribute('focusable', 'false');
    el.setAttribute('aria-hidden', 'true');
    return el;
  }

  // Sentetik kayıtlar (gerçek kişi değildir).
  var ROWS = [
    { ad: 'Örnek Kayıt A', birim: 'Birim 1', tarih: '2026-01-10', tutar: 1250 },
    { ad: 'Örnek Kayıt B', birim: 'Birim 3', tarih: '2026-02-03', tutar: 980 },
    { ad: 'Örnek Kayıt C', birim: 'Birim 2', tarih: '2026-03-21', tutar: 4300 }
  ];
  var BEKLEYEN = [
    { metin: 'Örnek onay talebi 1', tarih: '2026-03-02' },
    { metin: 'Örnek onay talebi 2', tarih: '2026-03-05' }
  ];

  // Durum: normal | loading | empty | error | forbidden. Rota: panel | liste | kayit | detay.
  var mode = 'normal';
  var route = 'panel';
  var TITLES = { panel: 'Rol paneli', liste: 'Kayıt listesi', kayit: 'Yeni kayıt', detay: 'Kayıt detayı' };

  function viewEl(name) { return document.getElementById('view-' + name); }

  // Dört durumdan biri: yükleniyor/boş/hata alan içinde; yetkisiz ayrı ekrandır (aşağıda).
  function statePanel(target, onRetry, normalRender) {
    if (mode === 'loading') return U.state(target, 'loading');
    if (mode === 'empty') return U.state(target, 'empty');
    if (mode === 'error') return U.state(target, 'error', { onRetry: onRetry });
    normalRender();
  }

  function renderPanel() {
    var k = document.getElementById('kpi-alani');
    k.replaceChildren();
    k.append(U.kpi({ label: 'Örnek toplam kayıt', value: '128', hint: 'Sentetik veri' }));
    k.append(U.kpi({ label: 'Örnek bekleyen', value: '7', hint: 'Sentetik veri' }));
    var target = document.getElementById('panel-liste');
    target.replaceChildren();
    statePanel(target, renderPanel, function () {
      var ul = document.createElement('ul');
      ul.className = 'pending-list';
      BEKLEYEN.forEach(function (b) {
        var li = document.createElement('li');
        li.append(document.createTextNode(b.metin), document.createTextNode(b.tarih));
        ul.append(li);
      });
      target.append(ul);
    });
  }

  function renderListe() {
    var araclar = document.getElementById('liste-araclar');
    araclar.replaceChildren();
    araclar.append(U.button('filter', { label: 'Filtrele', onClick: async function () { say('Örnek filtre uygulandı (veri değişmedi).'); await wait(200); } }));
    araclar.append(U.button('export', { label: 'Dışa aktar', onClick: async function () { say('Örnek dışa aktarma (dosya oluşturulmadı).'); await wait(200); } }));
    var alan = document.getElementById('liste-alani');
    var sayfa = document.getElementById('liste-sayfa');
    alan.replaceChildren();
    sayfa.replaceChildren();
    statePanel(alan, renderListe, function () {
      var t = U.table({
        caption: 'Örnek kayıt listesi',
        rowKey: 'ad',
        rows: ROWS,
        columns: [
          { key: 'ad', label: 'Ad', sortable: true },
          { key: 'birim', label: 'Birim', sortable: true },
          { key: 'tarih', label: 'Tarih', sortable: true },
          { key: 'tutar', label: 'Tutar', sortable: true, numeric: true }
        ]
      });
      // Sıralama düğmeleri: başlık metni korunur, önüne ortak 'sort' simgesi eklenir.
      t.querySelectorAll('th button').forEach(function (b) { b.prepend(ico('sort')); });
      alan.append(t);
      sayfa.append(U.pager({ page: 1, hasMore: false, total: 1, onChange: async function (p) { say('Sayfa ' + p + ' (örnek).'); await wait(150); } }));
    });
  }

  // Kayıt formu: gönderim sırasında düğme pasif; her istek benzersiz anahtar taşır, sunucu aynı anahtarı ikinci kez işlemez.
  function renderKayit() {
    var form = document.getElementById('kayit-form');
    form.replaceChildren();
    document.getElementById('kayit-sonuc').textContent = '';
    if (mode === 'loading') { U.state(form, 'loading'); return; }
    if (mode === 'empty') { U.state(form, 'empty'); return; }
    if (mode === 'error') { U.state(form, 'error', { onRetry: renderKayit }); return; }
    form.append(
      U.field({ label: 'Ad soyad', name: 'ad', required: true, id: 'k-ad', hint: 'Örnek veri girin.' }),
      U.field({ label: 'Birim', name: 'birim', type: 'select', id: 'k-birim', placeholder: 'Seçin',
        options: [['1', 'Birim 1'], ['2', 'Birim 2'], ['3', 'Birim 3']] }),
      U.field({ label: 'Tarih', name: 'tarih', type: 'date', id: 'k-tarih' }),
      U.field({ label: 'Tutar', name: 'tutar', type: 'number', id: 'k-tutar', attrs: { min: 0 } })
    );
    form.append(U.button('save', { type: 'submit', label: 'Kaydet' }));
    U.requiredNote(form);
    U.bindForm(form, async function () {
      // İstek anahtarı: yeniden denemelerde aynı anahtar gönderilir; burada yalnız üretilir, kayıt yazılmaz.
      var anahtar = (window.crypto && window.crypto.randomUUID) ? window.crypto.randomUUID() : String(Date.now());
      await wait(300);
      document.getElementById('kayit-sonuc').textContent = 'Form örnek olarak gönderildi; veri kaydedilmedi. (İstek anahtarı üretildi: ' + anahtar.slice(0, 8) + ')';
    });
  }

  function renderDetay() {
    var dl = document.getElementById('detay-liste');
    var eylem = document.getElementById('detay-eylem');
    var alan = document.getElementById('detay-alani');
    dl.replaceChildren();
    eylem.replaceChildren();
    alan.replaceChildren();
    if (mode === 'loading') { dl.hidden = true; U.state(alan, 'loading'); return; }
    if (mode === 'empty') { dl.hidden = true; U.state(alan, 'empty'); return; }
    if (mode === 'error') { dl.hidden = true; U.state(alan, 'error', { onRetry: renderDetay }); return; }
    dl.hidden = false;
    var kayit = ROWS[0];
    [['Ad', kayit.ad], ['Birim', kayit.birim], ['Tarih', kayit.tarih], ['Tutar', String(kayit.tutar)]].forEach(function (p) {
      var dt = document.createElement('dt'); dt.textContent = p[0];
      var dd = document.createElement('dd'); dd.textContent = p[1];
      dl.append(dt, dd);
    });
    // 'edit' türü ui-kit sözlüğünde yok (DS-03/04 alanı); geçici olarak 'save' simgesiyle. Rehberde not var.
    eylem.append(U.button('save', { label: 'Düzenle', onClick: async function () { go('kayit'); } }));
    eylem.append(U.button('delete', { label: 'Sil', onClick: async function () { say('Örnek silme (veri değişmedi).'); await wait(200); } }));
  }

  function setActive() {
    document.querySelectorAll('.side nav a').forEach(function (a) {
      if (a.dataset.route === route) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    document.querySelectorAll('.state-pick button').forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.dataset.mode === mode));
    });
  }

  function render() {
    ['panel', 'liste', 'kayit', 'detay', 'yetkisiz'].forEach(function (n) { viewEl(n).hidden = true; });
    setActive();
    document.getElementById('title').textContent = TITLES[route];
    document.getElementById('crumb').textContent = 'AIDEXA CORE / Örnek modül / ' + TITLES[route];
    document.title = TITLES[route] + ' · Yeni modül şablonu';
    if (mode === 'forbidden') { viewEl('yetkisiz').hidden = false; say('Yetkisiz durum: ayrı ekran gösteriliyor.'); return; }
    viewEl(route).hidden = false;
    if (route === 'panel') renderPanel();
    else if (route === 'liste') renderListe();
    else if (route === 'kayit') renderKayit();
    else if (route === 'detay') renderDetay();
    say('');
  }

  function go(r) { location.hash = '#/' + r; }
  function fromHash() {
    var r = (location.hash || '#/panel').replace(/^#\//, '');
    route = TITLES[r] ? r : 'panel';
    render();
  }

  // Menü simgeleri: ortak sözlük (KAR-014).
  document.querySelectorAll('.side-ico').forEach(function (el) { el.replaceChildren(ico(el.dataset.ico)); });
  document.querySelectorAll('.state-pick button[data-ico]').forEach(function (b) { b.prepend(ico(b.dataset.ico)); });

  document.querySelectorAll('.state-pick button').forEach(function (b) {
    b.addEventListener('click', function () { mode = b.dataset.mode; render(); });
  });
  window.addEventListener('hashchange', fromHash);
  fromHash();
})();
