'use strict';
/* A-263 / A-264 / A-265: Admin › Roller ve yetkiler. Roller, unvanların rolleri, kişiye ek rol ve "Kim neyi görür?".
   Kayıtlar personel modülünde tutulur (/panel/people-v1/admin/yetki). Düzen "hazırlık" durumundayken kimsenin erişimi değişmez. */
window.AdminYetki = (() => {
  const API = '/panel/people-v1/admin/';
  const DUZEY = ['Yok', 'Görür', 'İşlem yapar', 'Onaylar'];
  const KAPSAM = {kurum: 'Bütün kurum', kendi_lokasyon: 'Kendi lokasyonu', kendi_birim: 'Kendi birimi ve altı', kendi: 'Yalnız kendisi', birim: 'Atamada seçilen birim'};
  const HASSAS = {ucret: 'Ücret', kimlik: 'TC kimlik no', iban: 'IBAN', saglik: 'Sağlık bilgisi', belge: 'Personel belgeleri'};
  const NEREDEN = {unvan: 'Unvan', ek: 'Ek rol', vekalet: 'Vekalet'};
  const BOLUM = [['roller', 'Roller'], ['unvanlar', 'Unvanlar'], ['kisiler', 'Kişiler ve ek roller'], ['kim', 'Kim neyi görür?']];
  const S = {bolum: 'roller', kisi: '', bak: 'rol', secili: {rol: '', unvan: '', kisi: ''}, ara: '', bos: false};
  let A, V, sira = 0; // A: admin.js yardımcıları, V: son okunan kayıtlar

  async function istek(yol, veri, yontem) {
    const r = await fetch(API + yol, {cache: 'no-store', method: yontem || (veri === undefined ? 'GET' : 'PUT'),
      headers: veri === undefined ? {} : {'Content-Type': 'application/json', 'X-CSRF-Token': A.csrf()}, body: veri === undefined ? undefined : JSON.stringify(veri)});
    if (!r.ok) { let m = 'İşlem tamamlanmadı (' + r.status + ').'; try { m = (await r.json()).error || m; } catch { /* gövde yok */ } throw Error(m); }
    return r.json();
  }
  const el = (...a) => A.el(...a), kucuk = x => String(x || '').toLocaleLowerCase('tr-TR');
  const rol = kod => V.roles.find(r => r.code === kod);
  const tarih = t => t ? t.slice(0, 10).split('-').reverse().join('.') : '';
  const verilir = r => r.active && !r.locked;
  function secim(ad, secenekler, deger, degisti) {
    const s = el('select'); s.setAttribute('aria-label', ad);
    for (const [v, t] of secenekler) { const o = el('option', t); o.value = v; s.append(o); }
    s.value = deger; if (degisti) s.onchange = () => degisti(s.value); return s;
  }
  function alan(ad, g) { const l = el('label', ad); l.append(g); return l; }
  function kutu(ad, isaretli, degisti) {
    const l = el('label', undefined, 'adm-role'), c = el('input'); c.type = 'checkbox'; c.checked = isaretli;
    if (degisti) c.onchange = () => degisti(c.checked); l.append(c, el('span', ad)); return [l, c];
  }
  function ozet(r) {
    if (r.locked) return 'İnsan Kaynakları hassas bilgi görevi; Sistem Ayarları › Görev Yetkileri’nden yönetilir';
    if (r.tour) return 'Bütün ekranlar; formları dener, hiçbir işlem kaydedilmez';
    if (r.all) return 'Bütün ekranlar, salt okunur (DF Project Studio hariç)';
    const v = Object.values(r.screens); if (!v.length) return 'Yalnız Benim Sayfam';
    const D = [3, 2, 1].map(d => [v.filter(x => x === d).length, kucuk(DUZEY[d])]).filter(x => x[0]);
    return v.length + ' ekran: ' + (D.length === 1 ? D[0][1] : D.map(x => x[1] + ' (' + x[0] + ')').join(', '));
  }
  const hassasYaz = r => r.sensitive.map(h => HASSAS[h]).join(', ') || 'Kapalı';
  const duzeyler = r => r.all ? Object.fromEntries(V.screens.filter(e => !e.noReadOnly).map(e => [e.key, 1])) : r.screens;
  const moduller = ekranlar => [...new Set(V.screens.filter(e => ekranlar[e.key]).map(e => e.module))];

  async function yenile(mesaj) { V = null; await ciz(); if (mesaj) A.message(mesaj); }
  async function ciz() {
    const no = ++sira;
    if (!V) { const v = await istek('yetki'); if (no !== sira || !A.acik()) return; V = v; }
    A.heading('Roller ve yetkiler', 'Unvan rolü getirir, ek rol öteki modülleri açar. Kimin hangi ekranı gördüğü buradan belirlenir.');
    if (V.state === 'hazirlik') A.panel.append(el('p', 'Hazırlık aşaması: buradaki seçimler kaydedilir, kimsenin bugünkü erişimi değişmez. Geçiş ayrıca onaylanır.', 'adm-note yet-durum'));
    const sekme = el('div', undefined, 'yet-sekme'); sekme.setAttribute('role', 'tablist'); sekme.setAttribute('aria-label', 'Roller ve yetkiler');
    for (const [k, ad] of BOLUM) {
      const b = el('button', ad, 'btn'); b.type = 'button'; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', String(S.bolum === k));
      b.onclick = () => { S.bolum = k; S.ara = ''; ciz().catch(e => A.message(e.message)); }; sekme.append(b);
    }
    const govde = el('div', undefined, 'yet-govde'); A.panel.append(sekme, govde);
    await ({roller, unvanlar, kisiler, kim})[S.bolum](govde, no);
  }

  // ---- Roller
  function roller(g) {
    const bar = el('div', undefined, 'adm-toolbar'), bekleyen = V.titles.filter(t => !t.role && t.suggested).length;
    bar.append(el('p', V.roles.filter(verilir).length + ' rol · ' + V.titles.filter(t => !t.role).length + ' unvanın rolü seçilmemiş', 'muted'));
    if (V.suggestedRoles.length || bekleyen) bar.append(A.btn('Önerileri incele', onerilerPenceresi));
    bar.append(A.btn('Yeni rol', () => rolPenceresi(null))); g.append(bar);
    g.append(A.table(['Rol', 'Ne görür?', 'Kapsam', 'Hassas bilgi', 'Unvan', 'Ek rol verilen', 'İşlem'], V.roles.map(r => {
      const ad = el('div'); ad.append(el('strong', r.name), el('small', (r.active ? '' : 'Kapalı · ') + (r.description || ''), 'yet-alt'));
      const ne = el('div'); if (!r.locked && !r.all && Object.keys(r.screens).length) ne.append(el('span', modulYaz(r)), el('small', ozet(r), 'yet-alt')); else ne.append(ozet(r));
      return [ad, ne, KAPSAM[r.scope], r.locked ? 'Tümü (sağlık ayrıca açılır)' : hassasYaz(r), r.titles, r.people, r.locked ? '' : A.btn('Düzenle', () => rolPenceresi(r))];
    })));
  }
  function kodUret(ad) {
    const k = kucuk(ad).replace(/[çğıöşü]/g, h => ({ç: 'c', ğ: 'g', ı: 'i', ö: 'o', ş: 's', ü: 'u'})[h]).normalize('NFD').replace(/[^a-z0-9]+/g, '_').replace(/^[^a-z]+|_+$/g, '').slice(0, 34) || 'rol';
    let x = k.length < 2 ? 'rol_' + k : k; for (let i = 2; rol(x) || V.suggestedRoles.some(r => r.code === x); i++) x = k + '_' + i; return x;
  }
  function rolPenceresi(r) {
    const f = el('form', undefined, 'adm-user-form yet-form'), ekran = {...(r?.screens || {})}, hassas = new Set(r?.sensitive || []);
    const ad = el('input'); ad.required = true; ad.maxLength = 120; ad.value = r?.name || '';
    const ack = el('input'); ack.maxLength = 300; ack.value = r?.description || '';
    const tur = secim('Rolün türü', [['secili', 'Seçilen ekranları açar'], ['hepsi', 'Salt okunur: bütün ekranları görür, işlem yapamaz'], ['tanitim', 'Tanıtım: bütün ekranları görür, formları dener, kaydedemez']], r?.tour ? 'tanitim' : r?.all ? 'hepsi' : 'secili', v => { liste.hidden = v !== 'secili'; });
    const kap = secim('Kapsam', Object.entries(KAPSAM), r?.scope || 'kurum');
    const ust = el('div', undefined, 'adm-fields'); ust.style.setProperty('--adm-cols', 2); ust.append(alan('Rol adı', ad), alan('Açıklama', ack), alan('Rolün türü', tur), alan('Kapsam (hangi personelin kayıtları)', kap));
    const hs = el('fieldset', undefined, 'adm-apps yet-hassas'); hs.append(el('legend', 'Görebileceği hassas bilgiler', 'adm-apps-legend'));
    for (const [k, t] of Object.entries(HASSAS)) hs.append(kutu(t, hassas.has(k), c => c ? hassas.add(k) : hassas.delete(k))[0]);
    hs.append(el('small', 'Seçilmeyen bilgi bu rolde kapalıdır. Seçilen bilgi yalnız rolün kapsamındaki personel için açılır ve her görüntüleme kayda geçer.', 'yet-alt'));
    const liste = el('fieldset', undefined, 'adm-apps yet-ekranlar'); liste.append(el('legend', 'Ekranlar', 'adm-apps-legend')); liste.hidden = tur.value !== 'secili';
    const ara = el('input'); ara.type = 'search'; ara.placeholder = 'Modül veya ekran ara'; ara.setAttribute('aria-label', 'Modül veya ekran ara'); ara.className = 'yet-ara'; liste.append(ara);
    const moduller = el('div', undefined, 'yet-moduller'), secenek = DUZEY.map((t, i) => [String(i), t]), bloklar = [];
    for (const m of [...new Set(V.screens.map(e => e.module))]) {
      const E = V.screens.filter(e => e.module === m), d = el('details'), s = el('summary'), say = el('small', '', 'yet-alt'), secimler = [];
      const guncelle = () => { const n = E.filter(e => ekran[e.key]).length; say.textContent = n ? n + '/' + E.length + ' ekran açık' : 'kapalı'; };
      s.append(el('strong', m), say); d.append(s);
      const hep = secim(m + ': bütün ekranlar', [['', 'Hepsine uygula…'], ...secenek], '', v => { if (v === '') return; for (const [e, x] of secimler) { x.value = v; if (+v) ekran[e.key] = +v; else delete ekran[e.key]; } hep.value = ''; guncelle(); });
      d.append(hep);
      for (const e of E) {
        const x = secim(m + ': ' + e.name, secenek, String(ekran[e.key] || 0), v => { if (+v) ekran[e.key] = +v; else delete ekran[e.key]; guncelle(); });
        const satir = el('div', undefined, 'yet-ekran'); satir.append(el('span', e.name), x); d.append(satir); secimler.push([e, x]);
      }
      guncelle(); d.open = E.some(e => ekran[e.key]) && !!r; moduller.append(d); bloklar.push([d, kucuk(m + ' ' + E.map(e => e.name).join(' '))]);
    }
    ara.oninput = () => { const t = kucuk(ara.value.trim()); for (const [d, y] of bloklar) d.hidden = !!t && !y.includes(t); };
    liste.append(moduller);
    const [akt, aktif] = kutu('Rol kullanımda', r ? r.active : true);
    const alt = el('div', undefined, 'adm-dlg-foot'), kaydet = AidexaUI.button('save', {type: 'submit'}), hata = el('p', '', 'adm-note adm-warn'); hata.hidden = true; hata.setAttribute('role', 'alert');
    alt.append(AidexaUI.button('cancel', {onClick: () => A.kapat()}), kaydet); f.append(ust, hs, liste, akt, hata, alt);
    f.onsubmit = async e => {
      e.preventDefault(); kaydet.disabled = true; hata.hidden = true; const hepsi = tur.value !== 'secili';
      try {
        await istek('yetki/rol/' + (r ? r.code : kodUret(ad.value)), {name: ad.value.trim(), description: ack.value.trim(), scope: kap.value, screens: hepsi ? {} : ekran, sensitive: [...hassas], all: hepsi, tour: tur.value === 'tanitim', active: aktif.checked, version: r ? r.version : null});
        A.kapat(); await yenile('Rol kaydedildi.');
      } catch (x) { hata.textContent = x.message; hata.hidden = false; } finally { kaydet.disabled = false; }
    };
    A.dialog(r ? 'Rolü düzenle' : 'Yeni rol', f, true);
  }
  function onerilerPenceresi() {
    const f = el('form', undefined, 'adm-user-form yet-form'), sec = new Set(), aday = V.titles.filter(t => !t.role && t.suggested), rolAdi = k => (rol(k) || V.suggestedRoles.find(r => r.code === k))?.name || k;
    f.append(el('p', 'Öneriler unvanın adından hazırlandı. İşaretini kaldırdığınız unvana rol verilmez. Var olan roller ve seçimler değişmez.', 'adm-note'));
    const kutular = el('div', undefined, 'yet-moduller');
    for (const k of [...new Set(aday.map(t => t.suggested))].sort((a, b) => rolAdi(a).localeCompare(rolAdi(b), 'tr'))) {
      const T = aday.filter(t => t.suggested === k), d = el('details'), s = el('summary'), r = rol(k) || V.suggestedRoles.find(x => x.code === k); d.open = true;
      s.append(el('strong', rolAdi(k)), el('small', T.length + ' unvan', 'yet-alt')); d.append(s, el('small', r.description + ' ' + ozet(r) + '. Kapsam: ' + KAPSAM[r.scope] + '. Hassas bilgi: ' + hassasYaz(r) + '.', 'yet-alt'));
      const L = el('div', undefined, 'yet-onay'); for (const t of T) { sec.add(t.id); L.append(kutu(t.name, true, c => c ? sec.add(t.id) : sec.delete(t.id))[0]); } d.append(L); kutular.append(d);
    }
    const ekrol = V.suggestedRoles.filter(r => !aday.some(t => t.suggested === r.code)), bos = V.titles.filter(t => !t.role && !t.suggested);
    f.append(kutular);
    if (ekrol.length) f.append(el('p', 'Unvana bağlanmadan hazırlanacak roller: ' + ekrol.map(r => r.name).join(', ') + '. Bunlar kişiye ek rol olarak verilir.', 'adm-note'));
    if (bos.length) f.append(el('p', 'Öneri yapılmayan ' + bos.length + ' unvan: ' + bos.map(t => t.name).join(', ') + '. Hangi işi yaptıkları unvandan anlaşılmıyor; rollerini siz seçin.', 'adm-note'));
    const alt = el('div', undefined, 'adm-dlg-foot'), uygula = A.btn('Önerileri uygula', async () => {
      try { const s = await istek('yetki/oneri', {titleIds: [...sec]}); A.kapat(); await yenile(s.roles + ' rol hazırlandı, ' + s.titles + ' unvana rol verildi.'); } catch (x) { A.kapat(); throw x; }
    }, 'btn primary');
    alt.append(AidexaUI.button('cancel', {onClick: () => A.kapat()}), uygula); f.append(alt); f.onsubmit = e => e.preventDefault();
    A.dialog('Rol önerileri', f, true);
  }

  // ---- Unvanlar
  function unvanlar(g) {
    const sec = new Set(), bar = el('div', undefined, 'adm-toolbar'), q = el('input'); q.type = 'search'; q.placeholder = 'Unvan ara'; q.setAttribute('aria-label', 'Unvan ara'); q.value = S.ara;
    const suz = kutu('Yalnız rolü seçilmemiş olanlar', S.bos, c => { S.bos = c; tablo(); })[0]; bar.append(q, suz); g.append(bar);
    const ver = el('div', undefined, 'adm-toolbar yet-toplu'), say = el('span', '0 unvan seçili', 'muted'); say.setAttribute('aria-live', 'polite');
    const hedef = secim('Verilecek rol', [['', 'Rol seçin'], ...V.roles.filter(r => verilir(r) && r.scope !== 'birim').map(r => [r.code, r.name])], '');
    const yaz = async kod => {
      if (!sec.size) { A.message('Önce unvan seçin.'); return; }
      const L = V.titles.filter(t => sec.has(t.id)); await istek('yetki/unvanlar', {items: L.map(t => ({titleId: t.id, role: kod, from: t.role}))});
      await yenile(L.length + ' unvanın rolü ' + (kod ? 'kaydedildi.' : 'kaldırıldı.'));
    };
    ver.append(say, hedef, A.btn('Seçilenlere ver', () => { if (!hedef.value) { A.message('Verilecek rolü seçin.'); return; } return yaz(hedef.value); }, 'btn primary'), A.btn('Rolü kaldır', () => yaz(null))); g.append(ver);
    const yer = el('div'); g.append(yer);
    const tablo = () => {
      S.ara = q.value; const t = kucuk(q.value.trim()), L = V.titles.filter(x => (!S.bos || !x.role) && (!t || kucuk(x.name + ' ' + x.group + ' ' + (rol(x.role)?.name || '')).includes(t)));
      yer.replaceChildren(A.table(['Seç', 'Unvan', 'Grup', 'Bu unvandaki kişi', 'Rolü'], L.map(x => {
        const c = el('input'); c.type = 'checkbox'; c.checked = sec.has(x.id); c.setAttribute('aria-label', x.name + ' seç'); c.onchange = () => { if (c.checked) sec.add(x.id); else sec.delete(x.id); say.textContent = sec.size + ' unvan seçili'; };
        const r = el('div'); if (x.role) r.append(el('span', rol(x.role)?.name || x.role)); else r.append(el('span', 'Rolü seçilmemiş', 'yet-bos'), el('small', 'Yalnız Benim Sayfam’ı görür', 'yet-alt'));
        return [c, x.name, x.group, x.people, r];
      })));
    };
    q.oninput = tablo; tablo();
  }

  // ---- Kişiler ve ek roller
  const kisiSecimi = (deger, degisti) => secim('Personel', [['', 'Personel seçin'], ...V.people.map(p => [p.subject, p.name + ' · ' + (p.title || 'Unvanı yok') + (p.unit ? ' · ' + p.unit : '')])], deger, degisti);
  function kisiler(g) {
    const bar = el('div', undefined, 'adm-toolbar'); bar.append(el('p', 'Ek rol yalnız seçilen kişiye başka modülleri açar; unvanı değişmez.', 'muted'), A.btn('Ek rol ver', ekRolPenceresi)); g.append(bar);
    g.append(A.table(['Personel', 'Unvan', 'Ek rol', 'Birim', 'Başlangıç', 'Bitiş', 'Neden', 'İşlem'], V.assignments.map(a => [a.name, a.title, rol(a.role)?.name || a.role, a.unit || '—', tarih(a.starts), a.ends ? tarih(a.ends) : 'Süresiz', a.reason,
      A.btn('Bitir', async () => { if (!confirm(a.name + ' için “' + (rol(a.role)?.name || a.role) + '” ek rolü bitirilsin mi?')) return; await istek('duty-assignments/' + a.id, {version: a.version}, 'PATCH'); await yenile('Ek rol bitirildi.'); })])));
  }
  function ekRolPenceresi() {
    const f = el('form', undefined, 'adm-user-form yet-form'), kisi = kisiSecimi(S.kisi), r = secim('Ek rol', [['', 'Rol seçin'], ...V.roles.filter(x => x.active).map(x => [x.code, x.name])], '', v => { ba.hidden = rol(v)?.scope !== 'birim'; b.required = !ba.hidden; bilgi.textContent = rol(v) ? ozet(rol(v)) + '. Kapsam: ' + KAPSAM[rol(v).scope] + '.' : ''; });
    const b = secim('Birim', [['', 'Birim seçin'], ...V.units.map(u => [u.id, u.name])], ''), ba = alan('Birim', b), bilgi = el('small', '', 'yet-alt'); ba.hidden = true; kisi.required = r.required = true;
    const bas = el('input'); bas.type = 'date'; bas.required = true; bas.value = V.today; const bit = el('input'); bit.type = 'date'; bit.min = V.today; const neden = el('input'); neden.required = true; neden.maxLength = 300;
    const hata = el('p', '', 'adm-note adm-warn'); hata.hidden = true; hata.setAttribute('role', 'alert'); const kaydet = AidexaUI.button('save', {type: 'submit'}), alt = el('div', undefined, 'adm-dlg-foot');
    f.append(alan('Personel', kisi), alan('Ek rol', r), bilgi, ba, alan('Başlangıç', bas), alan('Bitiş (boşsa süresiz)', bit), alan('Neden veriliyor?', neden), hata, alt); alt.append(AidexaUI.button('cancel', {onClick: () => A.kapat()}), kaydet);
    f.onsubmit = async e => {
      e.preventDefault(); kaydet.disabled = true; hata.hidden = true;
      try { S.kisi = kisi.value; await istek('duty-assignments/' + crypto.randomUUID(), {subject: kisi.value, dutyCode: r.value, unitId: ba.hidden ? null : b.value, starts: bas.value, ends: bit.value || null, reason: neden.value.trim()}); A.kapat(); await yenile('Ek rol verildi.'); }
      catch (x) { hata.textContent = x.message; hata.hidden = false; } finally { kaydet.disabled = false; }
    };
    A.dialog('Ek rol ver', f, true);
  }

  // ---- Kim neyi görür?
  function ekranTablosu(ekranlar, nereden) {
    const L = V.screens.filter(e => ekranlar[e.key]); if (!L.length) return el('p', 'Modül ekranı görmez; yalnız Benim Sayfam açıktır.', 'adm-note');
    return A.table(['Modül', 'Ekran', 'Yetki', ...(nereden ? ['Nereden geliyor?'] : [])], L.map((e, i) => [i && L[i - 1].module === e.module ? '' : e.module, e.name, DUZEY[ekranlar[e.key]], ...(nereden ? [nereden(e.key)] : [])]));
  }
  const satir = (ad, deger) => { const p = el('p'); p.append(el('strong', ad + ': '), deger); return p; };
  async function kim(g, no) {
    const bar = el('div', undefined, 'adm-toolbar yet-bak');
    bar.append(alan('Bakış', secim('Bakış', [['rol', 'Role göre'], ['unvan', 'Unvana göre'], ['kisi', 'Kişiye göre'], ['ekran', 'Ekrana göre']], S.bak, v => { S.bak = v; ciz().catch(e => A.message(e.message)); })));
    const git = v => { S.secili[S.bak] = v; return ciz().catch(e => A.message(e.message)); };
    const yaz = r => { g.append(satir('Rol', r.name), satir('Kapsam', KAPSAM[r.scope]), satir('Hassas bilgi', hassasYaz(r)), ekranTablosu(duzeyler(r))); };
    const kaynakYaz = f => NEREDEN[f.kind] + (f.name ? ' (' + f.name + ')' : '') + ': ' + f.role + (f.ends ? ', ' + tarih(f.ends) + ' tarihine kadar' : '');
    g.append(bar);
    if (S.bak === 'rol') {
      const r = rol(S.secili.rol); bar.append(alan('Rol', secim('Rol', [['', 'Bütün roller'], ...V.roles.filter(x => !x.locked).map(x => [x.code, x.name])], r ? r.code : '', git)));
      if (r) yaz(r); else g.append(A.table(['Rol', 'Gördüğü modüller', 'Kapsam', 'Hassas bilgi', ''], V.roles.filter(x => !x.locked).map(x => [x.name, modulYaz(x), KAPSAM[x.scope], hassasYaz(x), A.btn('Ekranları göster', () => git(x.code))])));
    } else if (S.bak === 'unvan') {
      const t = V.titles.find(x => x.id === S.secili.unvan); bar.append(alan('Unvan', secim('Unvan', [['', 'Bütün unvanlar'], ...V.titles.map(x => [x.id, x.name])], t ? t.id : '', git)));
      if (t) { g.append(satir('Unvan', t.name)); if (rol(t.role)) yaz(rol(t.role)); else g.append(el('p', 'Bu unvanın rolü seçilmemiş; yalnız Benim Sayfam’ı görür.', 'adm-note adm-warn')); }
      else g.append(A.table(['Unvan', 'Rolü', 'Gördüğü modüller', ''], V.titles.map(x => { const r = rol(x.role); return [x.name, r ? r.name : el('span', 'Rolü seçilmemiş', 'yet-bos'), r ? modulYaz(r) : 'Yalnız Benim Sayfam', r ? A.btn('Ekranları göster', () => git(x.id)) : '']; })));
    } else if (S.bak === 'kisi') {
      bar.append(alan('Personel', kisiSecimi(S.secili.kisi, git))); if (!S.secili.kisi) { g.append(el('p', 'Personel seçin.', 'adm-note')); return; }
      const k = await istek('yetki/kisi/' + encodeURIComponent(S.secili.kisi)); if (no !== sira || !A.acik()) return;
      if (k.titlesWithoutRole.length) g.append(el('p', 'Rolü seçilmemiş unvan: ' + k.titlesWithoutRole.join(', '), 'adm-note adm-warn'));
      g.append(satir('Rolleri', k.roles.map(kaynakYaz).join(' · ') || 'Rolü yok'), satir('Hassas bilgi', Object.entries(k.sensitive).map(([h, F]) => HASSAS[h] + ' (' + F.map(f => f.role + ', ' + KAPSAM[f.scope].toLocaleLowerCase('tr-TR')).join('; ') + ')').join(' · ') || 'Kapalı'),
        ekranTablosu(Object.fromEntries(Object.entries(k.screens).map(([e, x]) => [e, x.level])), e => k.screens[e].from.map(f => kaynakYaz(f) + ' · ' + KAPSAM[f.scope].toLocaleLowerCase('tr-TR')).join('; ')));
    } else {
      g.append(A.table(['Modül', 'Ekran', 'Gören roller', 'Gören unvan sayısı'], V.screens.map((e, i) => {
        const R = V.roles.filter(r => r.active && !r.locked && duzeyler(r)[e.key]); return [i && V.screens[i - 1].module === e.module ? '' : e.module, e.name, R.map(r => r.name + ' (' + DUZEY[duzeyler(r)[e.key]].toLocaleLowerCase('tr-TR') + ')').join(', ') || el('span', 'Hiçbir rolde açık değil', 'yet-bos'), V.titles.filter(t => R.some(r => r.code === t.role)).length];
      })));
    }
  }
  const modulYaz = r => r.tour ? 'Bütün modüller (deneme), DF Project Studio hariç' : r.all ? 'Bütün modüller (salt okunur), DF Project Studio hariç' : moduller(r.screens).join(', ') || 'Yalnız Benim Sayfam';

  return {ac(yardim) { A = yardim; V = null; return ciz(); }};
})();
