'use strict';
/* A-272: Admin › Şifreli bilgiler. Anahtarın durumu, kilitli yedeği ve denetimi; kimlerin gördüğü ve kimin baktığı.
   Anahtar bu ekrana hiç gelmez. Yedek parolası yalnız istek gövdesinde gider; tarayıcıda saklanmaz (yönlendirmede yalnız "yedek penceresini aç" işareti kalır). */
window.AdminSifreli = (() => {
  const API = '/panel/people-v1/admin/', DONUS = 'aidexa-sifreli-yedek', ILK = 20;
  let A, V, sira = 0;
  const el = (...a) => A.el(...a), ikon = ad => { const s = document.createElement('span'); s.innerHTML = window.AIDX_ICONS ? window.AIDX_ICONS.icon(ad) : ''; const i = s.firstElementChild || s; i.setAttribute('aria-hidden', 'true'); return i; }; // merkezi sözlük, sabit adlar
  const tarih = t => t ? t.slice(0, 10).split('-').reverse().join('.') : '';
  const an = t => new Date(t).toLocaleString('tr-TR', {timeZone: 'Europe/Istanbul', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit'}).replace(',', '');
  const depo = {yaz() { try { sessionStorage.setItem(DONUS, String(Date.now())); } catch { /* kapalı */ } }, al() { try { const v = Number(sessionStorage.getItem(DONUS)); sessionStorage.removeItem(DONUS); return Date.now() - v < 600000; } catch { return false; } },
    var() { try { return sessionStorage.getItem(DONUS) !== null; } catch { return false; } }};

  async function istek(yol, veri, yontem, dosya) {
    const r = await fetch(API + yol, {cache: 'no-store', method: yontem || (veri === undefined ? 'GET' : 'POST'),
      headers: veri === undefined ? {} : {'Content-Type': 'application/json', 'X-CSRF-Token': A.csrf()}, body: veri === undefined ? undefined : JSON.stringify(veri)});
    if (!r.ok) { let m = 'İşlem tamamlanmadı (' + r.status + ').', kod; try { const g = await r.json(); m = g.error || m; kod = g.code; } catch { /* gövde yok */ } throw Object.assign(Error(m), {kod}); }
    return dosya ? {ad: (/filename="?([^";]+)/.exec(r.headers.get('Content-Disposition') || '') || [])[1] || 'aidexa-anahtar-yedegi.yedek', icerik: await r.blob()} : r.json();
  }
  function dugme(ad, simge, fn, ana) {
    const b = A.btn(ad, fn, ana ? 'adm-btn-primary sif-d' : 'btn sif-d'); if (simge) b.prepend(ikon(simge)); return b;
  }
  const etiket = (ad, tur) => el('span', ad, 'sif-e sif-' + tur);
  function kart(baslik, tam) { const k = el('section', undefined, 'sif-k' + (tam ? ' sif-tam' : '')); k.append(el('h3', baslik)); return k; }
  function satir(ad, deger) { const s = el('div', undefined, 'sif-r'); s.append(el('span', ad), deger); return s; }
  function alan(ad, g, not) { const l = el('label', ad); l.append(g); if (not) l.append(el('small', not, 'sif-not')); return l; }
  function girdi(tur, ozellik) { return Object.assign(el('input'), {type: tur, required: true}, ozellik); }

  async function yenile(mesaj) { V = null; await ciz(); if (mesaj) A.message(mesaj); }
  async function ciz() {
    const no = ++sira;
    if (!V) { const v = await istek('sifreli'); if (no !== sira || !A.acik()) return; V = v; }
    const D = V.durum;
    A.heading('Şifreli bilgiler', 'Ücret, IBAN, TC kimlik no, sağlık bilgisi ve belgeler veritabanına şifreli yazılır. Şifreyi açan anahtar yalnız sunucudadır; bu ekranda gösterilmez.');
    if (D.calisiyor && !D.yedek) uyari(D.eskiYedek ? 'Anahtar değişti, yeni anahtarın yedeği yok. Yedek alınana kadar ücret, IBAN, TC kimlik no, sağlık bilgisi ve belge girilmemeli.' : 'Anahtarın yedeği yok. Yedek alınana kadar ücret, IBAN, TC kimlik no, sağlık bilgisi ve belge girilmemeli.');
    if (!D.calisiyor) uyari(D.neden + '.');
    const bild = V.bildirimler.filter(b => !(b.kind === 'hassas.yedek_yok' && !D.yedek)); // aynı uyarı yukarıda duruyor
    if (bild.length) A.panel.append(bildirimler(bild));
    const g = el('div', undefined, 'sif-g'); A.panel.append(g);
    const k = kart('Durum'), y = kart('Anahtarın yedeği');
    k.append(satir('Anahtar', D.calisiyor ? etiket('Kurulu ve çalışıyor', 'iyi') : etiket('Çalışmıyor', 'kotu')),
      satir('Son yedek', D.yedek ? el('b', an(D.yedek)) : D.calisiyor ? etiket('Hiç alınmadı', 'kotu') : el('span', '—')),
      satir('Yedek denetimi', D.denetim ? etiket(D.denetim.dogru ? 'Yedek doğru' : 'Yedek sunucudakiyle aynı değil', D.denetim.dogru ? 'iyi' : 'kotu') : el('span', '—')));
    y.append(el('p', 'Yedek, belirlediğiniz parolayla kilitli bir dosya olarak bilgisayarınıza iner. Dosyayı ve parolasını ayrı yerlerde saklayın.'));
    if (D.yedek && !D.denetim) y.append(saklama());
    const dd = el('div', undefined, 'sif-dd'), al = dugme('Yedek al', 'download', yedekBasla, true), de = dugme('Yedeği denetle', 'check', denetlePenceresi); al.disabled = de.disabled = !D.calisiyor;
    if (D.calisiyor) dd.append(al, de); else dd.append(el('p', 'Anahtar çalışmadan yedek alınamaz.')); y.append(dd);
    g.append(k, y, kimler(), kayit(no));
  }
  function uyari(metin) { const u = el('div', undefined, 'sif-u'); u.setAttribute('role', 'alert'); u.append(ikon('alert'), el('span', metin)); A.panel.append(u); }
  function saklama() {
    const u = el('ul', undefined, 'sif-liste'); u.setAttribute('aria-label', 'Yedekten sonra yapılacaklar');
    u.append(el('li', 'Dosyayı iki ayrı yerde saklayın.'), el('li', 'Parolayı dosyanın yanına koymayın.'), el('li', '“Yedeği denetle” ile dosyanın açıldığını kontrol edin.')); return u;
  }
  function bildirimler(L) {
    const b = el('div', undefined, 'sif-b'); b.setAttribute('aria-label', 'Okunmamış bildirimler'); b.setAttribute('role', 'region');
    for (const x of L) {
      const s = el('div', undefined, 'sif-bs'), m = el('div'); m.append(el('span', x.message), el('small', an(x.created_at), 'sif-not'));
      const o = A.btn('Okundu', async () => { await istek('theme/notifications/' + x.id + '/read', {}); V.bildirimler = V.bildirimler.filter(y => y.id !== x.id); s.remove(); if (!b.childElementCount) b.remove(); }); o.setAttribute('aria-label', 'Okundu: ' + x.message);
      s.append(ikon('bell'), m, o); b.append(s);
    }
    return b;
  }

  // ---- Kimler görür
  function kimler() {
    const k = kart('Kimler görür', true), bas = el('div', undefined, 'sif-bas'); bas.append(k.firstChild, dugme('Kişi ekle', 'plus', kisiPenceresi)); k.append(bas);
    const pasif = V.gorev && !V.gorev.etkin, yazar = V.gorev && V.gorev.yaz, izin = y => etiket(y ? 'Görür ve değiştirir' : 'Görür', 'iyi');
    if (pasif) k.append(el('p', 'İK görev yetkisi pasif: listedeki kişiler şu an göremez. Sistem Ayarları › Görev Yetkileri’nden etkinleştirin.', 'adm-note adm-warn'));
    const ad = (x, not) => { const d = el('div'); d.append(el('b', x.name || x.subject)); if (not) d.append(el('small', not, 'sif-not')); return d; };
    k.append(A.table(['Kişi', 'Unvan', 'Ücret, IBAN, TC, belge', 'Sağlık bilgisi', 'Başlangıç', ''], [...V.kisiler.map(x => {
      const kal = A.btn('Kaldır', () => kaldir(x), 'btn btn-sil'); kal.setAttribute('aria-label', 'Kaldır: ' + x.name);
      return [ad(x, [x.unit && 'Yalnız ' + x.unit, x.ends && tarih(x.ends) + ' tarihine kadar'].filter(Boolean).join(' · ')), x.title || 'Unvanı yok', izin(yazar), x.health ? izin(yazar) : el('span', 'Görmez', 'sif-not'), tarih(x.starts) + (x.starts > V.bugun ? ' (başlamadı)' : ''), kal];
    }), ...V.vekiller.map(x => [ad(x, x.principal_name + ' yerine vekil'), x.title || 'Unvanı yok', izin(x.yaz), el('span', 'Görmez', 'sif-not'), tarih(x.ends) + ' tarihine kadar', ''])]));
    if (V.rolden) k.append(el('p', 'Rolüyle gören kişiler Roller ve yetkiler › Kim neyi görür? bölümündedir.', 'sif-not'));
    return k;
  }
  async function kaldir(x) {
    if (!await AidexaUI.confirm({title: x.name + ' kaldırılsın mı?', message: 'Şifreli bilgileri artık göremez. Eski görüntüleme kayıtları silinmez.', confirmText: 'Kaldır', danger: true})) return;
    await istek('duty-assignments/' + x.id, {version: x.version}, 'PATCH'); await yenile(x.name + ' kaldırıldı.');
  }
  async function kisiPenceresi() {
    const Y = await istek('yetki'), var_ = new Set(V.kisiler.filter(x => !x.unit).map(x => x.subject)), hep = !!(V.gorev && V.gorev.saglik);
    const s = el('select'); s.setAttribute('aria-label', 'Kişi'); s.required = true;
    for (const [v, t] of [['', 'Kişi seçin'], ...Y.people.filter(p => !var_.has(p.subject)).map(p => [p.subject, p.name + ' · ' + (p.title || 'Unvanı yok') + (p.unit ? ' · ' + p.unit : '')])]) { const o = el('option', t); o.value = v; s.append(o); }
    const bas = girdi('date', {value: V.bugun}), sag = AidexaUI.switchRow({label: 'Sağlık bilgisini de görsün', note: hep ? 'İK görev yetkisinde bütün kişiler için açık.' : 'Kapalıysa kan grubu, muayene ve sağlık raporu gösterilmez.', checked: hep, disabled: hep});
    pencere('Kişi ekle', 'Seçilen kişi ücret, IBAN, TC kimlik no ve belgeleri görür ve değiştirir. Bakması için İnsan Kaynakları ekranlarına da erişimi olmalıdır.', [alan('Kişi', s), alan('Başlangıç', bas), sag], 'Kişiyi ekle', async () => {
      await istek('sifreli/kisi/' + crypto.randomUUID(), {subject: s.value, saglik: !hep && sag.on(), baslangic: bas.value}, 'PUT'); A.kapat(); await yenile('Kişi eklendi.');
    });
  }

  // ---- Görüntüleme kaydı
  function kayit(no) {
    const k = kart('Görüntüleme kaydı', true), yer = el('div'); let L = [], n = ILK, son = false; k.append(yer);
    const cizKayit = () => {
      yer.replaceChildren(A.table(['Tarih', 'Kim baktı', 'Kimin bilgisi', 'Hangi bilgi'], L.slice(0, n).map(x => [an(x.at), x.actor_ad || 'Kaydı olmayan kişi', x.subject_ad || 'Kaydı olmayan kişi', x.alan_ad || x.alan])));
      if (L.length > n || !son) yer.append(A.btn('Daha eskiler', async () => { if (L.length <= n) await oku(L[L.length - 1].id); n += ILK; cizKayit(); }));
    };
    const oku = async once => { const r = await istek('hassas/goruntulemeler' + (once ? '?once=' + once : '')); L = L.concat(r.items); son = r.items.length < 200; };
    yer.append(el('p', 'Yükleniyor…', 'sif-not')); oku().then(() => { if (no === sira) cizKayit(); }).catch(e => { if (no === sira) yer.replaceChildren(el('p', e.message, 'adm-note adm-warn')); });
    return k;
  }

  // ---- Pencereler
  function pencere(baslik, metin, alanlar, ana, fn, kapatAd = 'Vazgeç') {
    const f = el('form', undefined, 'sif-form'), hata = el('p', '', 'adm-note adm-warn'), git = el('button', ana, 'adm-btn-primary'), alt = el('div', undefined, 'sif-alt'), kapat = el('button', kapatAd, 'btn');
    hata.hidden = true; hata.setAttribute('role', 'alert'); git.type = 'submit'; kapat.type = 'button'; kapat.onclick = () => A.kapat(); alt.append(kapat, git); f.append(el('p', metin), ...alanlar, hata, alt);
    f.onsubmit = async e => { e.preventDefault(); git.disabled = true; hata.hidden = true; try { await fn(); } catch (x) { hata.textContent = x.message; hata.hidden = false; } finally { git.disabled = false; } };
    A.dialog(baslik, f); return {f, git, hata};
  }
  const gozle = i => { i.autocomplete = 'new-password'; i.maxLength = 256; return i; };
  function temizle(...L) { for (const i of L) i.value = ''; }
  // close olayı gecikmeli gelir: önceki pencerenin olayı, hemen ardından açılan pencerenin temizliğini tüketmesin
  function kapaninca(f, fn) { const d = f.closest('dialog'), k = () => { if (d.open && f.isConnected) return; d.removeEventListener('close', k); fn(); }; d.addEventListener('close', k); }
  async function yedekBasla() {
    V = await istek('sifreli'); if (V.taze) return yedekPenceresi();
    pencere('Yedek al', 'Önce giriş ekranı parolanızı ve telefonunuzdaki tek kullanımlık şifreyi yeniden sorar. Ardından bu ekrana dönersiniz ve yedek için parola belirlersiniz.', [], 'Devam et', async () => { depo.yaz(); location.assign('/giris/yeniden-dogrula?next=/admin'); });
  }
  function yedekPenceresi() {
    const a = gozle(girdi('password', {minLength: 12})), b = gozle(girdi('password', {minLength: 12}));
    const p = pencere('Yedek al', 'Bu parola unutulursa yedek açılamaz.', [alan('Yedek parolası', a, 'En az 12 karakter'), alan('Yedek parolası (yeniden)', b)], 'Yedeği indir', async () => {
      if (a.value !== b.value) { b.focus(); throw Error('İki parola aynı değil.'); }
      let d; try { d = await istek('sifreli/yedek', {parola: a.value}, 'POST', true); }
      catch (e) { if (e.kod === 'yeniden_dogrula') { temizle(a, b); A.kapat(); return yedekBasla(); } throw e; }
      temizle(a, b); const u = URL.createObjectURL(d.icerik), l = el('a'); l.href = u; l.download = d.ad; document.body.append(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000);
      A.kapat(); await yenile('Yedek indi: ' + d.ad); indi(d.ad);
    });
    kapaninca(p.f, () => temizle(a, b));
  }
  function indi(ad) { pencere('Yedek indi', ad + ' bilgisayarınıza indi. Şimdi yapılacaklar:', [saklama()], 'Yedeği denetle', async () => { A.kapat(); denetlePenceresi(); }, 'Tamam'); }
  function denetlePenceresi() {
    const d = girdi('file', {accept: '.yedek'}), a = girdi('password', {maxLength: 256, autocomplete: 'off'}), s = el('p', '', 'sif-sonuc'); s.hidden = true; s.setAttribute('role', 'status');
    d.onchange = a.oninput = () => { s.hidden = true; };
    const p = pencere('Yedeği denetle', 'Dosya sunucudaki anahtarla karşılaştırılır; hiçbir şey değişmez.', [alan('Yedek dosyası', d), alan('Yedek parolası', a), s], 'Denetle', async () => {
      s.hidden = true; const f = d.files[0]; if (!f || f.size > 32768) throw Error('Bu dosya AIDEXA anahtar yedeği değil.');
      const b = new Uint8Array(await f.arrayBuffer()); let m = ''; for (const x of b) m += String.fromCharCode(x);
      const r = await istek('sifreli/denetle', {dosya: btoa(m), parola: a.value}); s.textContent = r.ileti; s.className = 'sif-sonuc ' + (r.dogru ? 'sif-iyi' : 'sif-kotu'); s.hidden = false; await yenile();
    }, 'Kapat');
    kapaninca(p.f, () => temizle(a));
  }

  return {bekliyor: () => location.hash === '#sifreli' || depo.var(), async ac(yardim) { A = yardim; V = null; const don = depo.al(); await ciz(); if (don && A.acik() && V) { if (V.taze) yedekPenceresi(); else A.message('Doğrulama tamamlanmadı; yedek alınmadı. “Yedek al” ile yeniden deneyin.'); } }};
})();
