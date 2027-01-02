/* EXA-16, 2. aşama: doküman düğmeleri, dosya yükleme ve dosya açma. */
'use strict';
const UZANTI = { doc: 'word', docx: 'word', xls: 'excel', xlsx: 'excel', ppt: 'sunum', pptx: 'sunum', pdf: 'pdf', jpg: 'tarama', jpeg: 'tarama', png: 'tarama', tif: 'tarama', tiff: 'tarama', dwg: 'cizim', dxf: 'cizim' };
const uzanti = f => UZANTI[f.name.split('.').pop().toLowerCase()];
const dosyaAlani = z => `<div class="tam"><span class="ax-etiket">Dosya${z ? '' : ' (isteğe bağlı; seçmezseniz içerik aynı kalır)'}</span><div class="dos">${R('arsiv-gelen')}<div><b id="dosya-ad">Dosya seçin veya buraya bırakın</b><small class="ax-not">Word, Excel, PowerPoint, PDF, taranmış resim veya çizim. En fazla ${D.dosyaMb} MB</small></div><input type="file" name="dosya" aria-label="Dosya seç" accept="${Object.keys(UZANTI).map(x => '.' + x).join(',')}"></div></div>`;
const dosyaHata = f => !uzanti(f) ? 'Bu dosya türü eklenemez.' : !f.size ? 'Dosya boş.' : f.size > D.dosyaMb * 1048576 ? `Dosya ${D.dosyaMb} MB sınırını aşıyor.` : '';
const secilen = () => P().querySelector('[name=dosya]').files[0];
const yarin = () => { const t = new Date(D.bugun + 'T12:00:00Z'); t.setUTCDate(t.getUTCDate() + 1); return t.toISOString().slice(0, 10); };
const tarih = (n, v = '') => `<input class="ax-kutu" name="${n}" type="date" min="${yarin()}" value="${esc(v)}">`;
const belgeIslem = (tur, v, ek = {}, simge) => gonder(tur, { dokuman: +v, surum: surumNo(v), ...ek }, simge);
const surumNo = v => (belge(v) || D.yetki.birimler.flatMap(b => b.kilitli).find(x => x.id === +v)).surum;

/* Parça parça yükler; başlayınca düğmeler kapanır. Dosya değişmediyse yüklenen kopya yeniden kullanılır. */
let yuklenen = null, yarim = null;
const oku64 = b => new Promise((ok, red) => { const r = new FileReader(); r.onerror = () => red(new Error('Dosya okunamadı.')); r.onload = () => ok(String(r.result).split(',')[1] || ''); r.readAsDataURL(b); });
async function yukle(f) {
  if (yuklenen && yuklenen.f === f) return yuklenen.id;
  const p = P(), y = p.querySelector('#dosya-ad'), e0 = yarim && yarim.f === f ? yarim : { f, id: crypto.randomUUID(), i: 0 }, id = e0.id; yarim = e0; mesgul = true; document.body.classList.add('mesgul'); p.querySelectorAll('.alt .ana').forEach(b => { b.disabled = true; });
  try {
    const { parca, parcaBoyu } = await iste(UC + '/dosya', { id, ad: f.name, boyut: f.size });
    for (let i = e0.i; i < parca; i++) {
      e0.i = i; y.textContent = i === parca - 1 && parca > 1 ? 'Virüs taraması yapılıyor…' : `Yükleniyor: %${Math.round(i * 100 / parca)}`; const g = { icerik: await oku64(f.slice(i * parcaBoyu, (i + 1) * parcaBoyu)) };
      for (let n = 0; ; n++) { if (!p.isConnected) throw new Error('Yükleme bırakıldı.'); try { await iste(`${UC}/dosya/${id}/${i}`, g); break; } catch (e) { if (e.kod || n > 1) throw e; } }
    }
    yuklenen = { f, id }; yarim = null; return id;
  } catch (e) { if (e.kod && e.kod < 500) yarim = null; throw e; /* sunucu meşgulse aynı dosya kaldığı parçadan sürer */ } finally { mesgul = false; document.body.classList.remove('mesgul'); if (p.isConnected) { y.textContent = f.name; p.querySelectorAll('.alt .ana').forEach(b => { b.disabled = false; }); } }
}
/* Dosyalı pencerenin kaydı: önce dosya, sonra kayıt. */
async function dosyali(tur, veri, f, simge) {
  if (mesgul) return; const p = P();
  if (f) { const h = dosyaHata(f); if (h) { hata(h); return; } try { veri.dosya = await yukle(f); } catch (e) { if (p.isConnected) hata(e.message); return; } if (!p.isConnected) return; }
  await gonder(tur, veri, simge);
}

/* ---- dosyayı açma: PDF ve resim tuvale çizilir; belgedeki betik çalışmaz, metin seçilemez */
let pdfjs = null, acik = null;
async function pdfAc(veri) {
  const V = '/portal-v127/dokumantasyon/'; pdfjs = pdfjs || import(V + 'pdf.min.mjs').then(m => { m.GlobalWorkerOptions.workerSrc = V + 'pdf.worker.min.mjs'; return m; }); let m; try { m = await pdfjs; } catch { pdfjs = null; throw new Error('PDF görüntüleyici yüklenemedi. Sayfayı yenileyin.'); }
  try { return await m.getDocument({ data: veri, useWasm: false, wasmUrl: V, enableXfa: false }).promise; } catch (e) { throw new Error(e && e.name === 'PasswordException' ? 'PDF parolalı; burada açılamaz.' : 'PDF açılamadı. Dosya bozuk olabilir.'); }
}
async function pdfCiz(k, d, ad) {
  const goz = new IntersectionObserver(L => L.forEach(x => { if (!x.isIntersecting || !x.target.sayfa) return; const p = x.target.sayfa, c = document.createElement('canvas'), v0 = p.getViewport({ scale: 1 }), v = p.getViewport({ scale: Math.min(3, x.target.clientWidth / v0.width * (devicePixelRatio || 1)) }); x.target.sayfa = null; c.width = Math.ceil(v.width); c.height = Math.ceil(v.height); x.target.replaceChildren(c); p.render({ canvas: c, viewport: v }).promise.catch(() => { if (k.isConnected) hata('Sayfa çizilemedi.'); }); }), { root: k, rootMargin: '600px 0px' });
  acik = () => { goz.disconnect(); d.loadingTask.destroy(); }; k.replaceChildren();
  for (let i = 1; i <= d.numPages; i++) { const p = await d.getPage(i); if (!k.isConnected) return; const v = p.getViewport({ scale: 1 }), e = document.createElement('div'); e.style.aspectRatio = `${v.width} / ${v.height}`; e.setAttribute('role', 'img'); e.setAttribute('aria-label', `${ad}, sayfa ${i} / ${d.numPages}`); e.sayfa = p; k.append(e); goz.observe(e); }
}
async function goster(no) {
  const d = D.dokuman, s = d.surumler.find(x => x.id === +no), g = d.surumler.find(x => x.durum === 'yayinda'), dam = { eski: 'ESKİ SÜRÜM', calisma: 'ÇALIŞMA KOPYASI', yayinda: '' }[s.durum] ?? 'TASLAK';
  const p = pencere(`${esc(d.ad)} R${s.no}`, (s.durum === 'eski' && g ? `<div class="uy sari">${R('dokuman-surum')}<div>Bu eski bir sürümdür. Yürürlükteki sürüm R${g.no}.</div></div>` : '') + (d.hassas ? `<div class="uy">${R('arsiv-kalkan')}<div>Hassas doküman: kopyalama, indirme ve yazdırma kapalıdır. Ekran görüntüsü tamamen engellenemez.</div></div>` : '') + `<div class="kagit ${d.hassas ? 'kapali' : ''}">${dam ? `<div class="dam" aria-hidden="true">${dam}</div>` : ''}<div class="sayfalar" tabindex="0" role="region" aria-label="Doküman" aria-busy="true">Doküman açılıyor…</div></div>`, s.iner ? dug('İndir', 'download-tray', 'indir', s.id) : '', 'genis');
  const k = p.querySelector('.sayfalar'); if (d.hassas) p.addEventListener('contextmenu', e => e.preventDefault()); p.addEventListener('close', () => { if (acik) acik(); acik = null; });
  try {
    const b = await dosyaAl(s.id, 'gor'); if (!p.isConnected) return;
    if (b.type === 'application/pdf') { const belgesi = await pdfAc(new Uint8Array(await b.arrayBuffer())); if (!p.isConnected) { belgesi.loadingTask.destroy(); return; } await pdfCiz(k, belgesi, d.ad); }
    else { let r; try { r = await createImageBitmap(b); } catch { throw new Error('Görüntü açılamadı. Dosya bozuk olabilir.'); } const c = document.createElement('canvas'); c.width = r.width; c.height = r.height; c.getContext('2d').drawImage(r, 0, 0); c.setAttribute('role', 'img'); c.setAttribute('aria-label', d.ad); k.replaceChildren(c); }
  } catch (e) { if (p.isConnected) { k.textContent = ''; hata(e.message); } } finally { k.removeAttribute('aria-busy'); }
}

Object.assign(I, {
  ac(v) { belgeAc(+v); },
  sek(v) { S.sek = v; ciz(); },
  sirala(k) { const a = tabloAdi(), s = S.sira[a]; S.sira[a] = s && s.k === k ? s.y === 1 ? { k, y: -1 } : null : { k, y: 1 }; ciz(); odakla('sirala', k); },
  suztemiz() { S.suz = {}; ciz(); },
  suzac(k) {
    const a = tabloAdi(), b = document.querySelector(`[data-a=suzac][data-v=${k}]`), once = $('suzac'); if (once) { const ayni = once.dataset.k === k; once.remove(); if (ayni) return; }
    const z = (S.suz[a] = S.suz[a] || {})[k] || [], r = b.getBoundingClientRect(), p = document.createElement('div'); p.className = 'suzac'; p.id = 'suzac'; p.dataset.k = k; p.setAttribute('role', 'group'); p.setAttribute('aria-label', SUT[k][0] + ' süzmesi'); p.style.left = Math.max(8, Math.min(r.left, innerWidth - 256)) + 'px'; p.style.top = r.bottom + 6 + 'px';
    koy(p, [...new Set(tablodaki().map(SUT[k][1]))].sort((x, y) => x.localeCompare(y, 'tr')).map(x => `<label><input type="checkbox" value="${esc(x)}" ${z.includes(x) ? 'checked' : ''}>${esc(x || 'Yok')}</label>`).join(''));
    p.addEventListener('change', e => { e.stopPropagation(); S.suz[a][k] = [...p.querySelectorAll(':checked')].map(x => x.value); ciz(); }); document.body.append(p); p.querySelector('input').focus();
  },
  gor(v) { return goster(v); },
  async indir(v) {
    try { const b = await dosyaAl(v, 'indir'), u = URL.createObjectURL(b), a = document.createElement('a'); a.href = u; a.download = b.ad; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); if (!P()) tost('Dosya indirildi; hareketlere yazıldı.', 'arsiv-gelen'); } catch (e) { if (P()) hata(e.message); else tost(e.message, 'arsiv-geciken'); }
  },
  yeni() {
    const L = D.dolaplar.filter(d => d.duzey === 'tam'), d = L.find(x => x.id === S.dolap) || L[0]; if (!d) return; yuklenen = null;
    const p = pencere('Yeni doküman', (D.yukleme ? '' : `<div class="uy sari">${R('arsiv-geciken')}<div>Sunucuda virüs taraması kurulu değil; kurulana kadar dosya eklenemez.</div></div>`) + `<div class="alanlar">${dosyaAlani(1)}${alan('Doküman adı', met('ad'), 'tam')}${alan('Dosya dolabı', sec('dolap', L.map(x => [x.id, oda(x.oda).ad + ', ' + x.ad]), d.id))}${alan('Klasör', sec('klasor', d.klasorler.map(k => [k.id, k.ad]), S.klasor))}${alan('Doküman tipi', sec('tip', d.tipSec))}${alan('Geçerlilik tarihi (boşsa süresiz)', tarih('gecer'))}${alan('Sorumlu (dolabın tam yetkilisi)', sec('sorumlu', d.tamlar, D.benKisi))}${alan('İlgili firma (isteğe bağlı)', met('firma'))}<div class="tam" id="arsiv-alani" hidden>${alan('Arşiv belge numarası', met('arsiv_no', '', 40))}<p class="ax-not">Kâğıt aslın Arşiv Yönetimi'ndeki numarası. Henüz yoksa boş bırakın; numara yazılana kadar doküman taslak kalır.</p></div><div class="secim tam">${kutu('hassas', 'Hassas: kopyalama ve yazdırma kapalı')}${kutu('ozel', 'Kişiye özel: yalnız ben ve sorumlu görür')}</div></div>`, dug('Taslak olarak kaydet', 'save-disk', 'yenikaydet', '', 'ana'));
    p.querySelector('[name=dolap]').addEventListener('change', e => { const x = dolap(e.target.value); for (const [n, l, s] of [['klasor', x.klasorler.map(k => [k.id, k.ad])], ['tip', x.tipSec], ['sorumlu', x.tamlar, D.benKisi]]) koy(p.querySelector(`[name=${n}]`), l.map(([a, b]) => `<option value="${esc(a)}" ${a === s ? 'selected' : ''}>${esc(b)}</option>`).join('')); });
  },
  yenikaydet() {
    const f = secilen(); if (!f) return hata('Bir dosya seçin.'); const ad = al('ad'); if (ad.length < 3) return hata('Doküman adı en az 3 karakter olmalı.'); if (!al('klasor')) return hata('Klasör seçin.');
    return dosyali('dok_yeni', { ad, dolap: +al('dolap'), klasor: +al('klasor'), tip: +al('tip'), sorumlu: al('sorumlu'), gecer: al('gecer') || null, firma: al('firma'), arsiv_no: uzanti(f) === 'tarama' ? al('arsiv_no') : '', hassas: al('hassas'), ozel: al('ozel') }, f, 'dokuman-calisma');
  },
  al(v) { return belgeIslem('dok_al', v, {}, 'arsiv-kilit'); },
  ver(v) { const d = belge(v), c = D.dokuman && D.dokuman.id === d.id ? D.dokuman.calis : null; if (!c) return belgeAc(d.id).then(() => { if (D.dokuman && D.dokuman.id === d.id) I.ver(v); }); yuklenen = null; pencere('Geri ver: ' + esc(d.ad), `<div class="alanlar">${dosyaAlani(0)}${alan('Ne değişti?', yazi('aciklama'), 'tam')}${alan('Yeni geçerlilik tarihi (boşsa süresiz)', tarih('gecer', c.gecer || ''))}</div><p class="ax-not">Kilit açılır ve R${c.no} taslağı oluşur. Yayındaki sürüm onaya kadar değişmez.</p>`, dug('Geri ver', 'upload', 'verkaydet', v, 'ana')); return null; },
  verkaydet(v) { const n = al('aciklama'); if (n.length < 5) return hata('Ne değiştiğini en az 5 karakterle yazın.'); return dosyali('dok_ver', { dokuman: +v, surum: surumNo(v), aciklama: n, gecer: al('gecer') || null }, secilen(), 'dokuman-calisma'); },
  gonder(v) { return belgeIslem('dok_gonder', v, {}, 'arsiv-saat'); },
  onayla(v) { return belgeIslem('dok_onayla', v); },
  yayinla(v) { return belgeIslem('dok_yayinla', v, {}, 'dokuman-yayin'); },
  geri(v) { pencere('Yazara geri gönder', alan('Neyin değişmesi gerekiyor?', yazi('neden')), dug('Geri gönder', 'reply', 'gerikaydet', v, 'ana')); },
  gerikaydet(v) { const neden = al('neden'); if (neden.length < 5) return hata('Gerekçeyi en az 5 karakterle yazın.'); return belgeIslem('dok_geri', v, { neden }, 'arsiv-ret'); },
  kilit(v) { const k = D.yetki && D.yetki.birimler.flatMap(b => b.kilitli).find(x => x.id === +v), d = belge(v), t = k ? k.taslak : d.durum === 'taslak'; if (t) { pencere('Taslağı düzeltmeye aç', `<div class="uy sari">${R('arsiv-kilit')}<div><b>${esc(k ? k.kisi : d.calisan)}</b> bu taslağı onaya göndermedi. Açarsanız taslak saklanır ve dolabın başka bir tam yetkilisi düzeltmeye alabilir.</div></div>`, dug('Taslağı aç', 'lock-open', 'kilitkaydet', v, 'ana')); return; } pencere('Kilidi aç', `<div class="uy sari">${R('arsiv-kilit')}<div><b>${esc(k ? k.kisi : d.calisan)}</b> bu dokümanı düzeltiyor. Kilit açılırsa çalışma kopyası taslaklarda saklanır ve dokümanı başkası düzeltmeye alabilir. Bilgisayarında duran, geri verilmemiş değişiklikler burada yoktur.</div></div>`, dug('Kilidi aç', 'lock-open', 'kilitkaydet', v, 'ana')); },
  kilitkaydet(v) { return belgeIslem('dok_kilit', v); },
  arsivno(v) { pencere('Arşiv belge numarası', `${alan('Arşiv Yönetimi belge numarası', met('arsiv_no', (D.dokuman && D.dokuman.id === +v && D.dokuman.arsivNo) || '', 40))}<p class="ax-not">Numarayı, kâğıt aslın Arşiv Yönetimi'ndeki kaydında yazdığı gibi yazın. Örnek: 2026-000415</p>`, dug('Kaydet', 'save-disk', 'arsivnokaydet', v, 'ana')); },
  arsivduzelt(v) { I.arsivno(v); },
  arsivnokaydet(v) { const n = al('arsiv_no'); if (!n) return hata('Arşiv belge numarasını yazın.'); return belgeIslem('dok_arsivno', v, { arsiv_no: n }); },
  sorumlu(v) { const d = D.dokuman; pencere('Sorumluyu değiştir', `${alan('Yeni sorumlu', sec('kisi', [['', 'Seçin'], ...d.tamlar.map(k => [k.kisi, unvanli(k)])], d.sorumluKisi))}<p class="ax-not">Yalnız dolabın tam yetkilileri seçilebilir.</p>`, dug('Kaydet', 'save-disk', 'sorumlukaydet', v, 'ana')); },
  sorumlukaydet(v) { const kisi = al('kisi'); if (!kisi) return hata('Yeni sorumluyu seçin.'); return belgeIslem('dok_sorumlu', v, { kisi }, 'arsiv-kisi'); },
  dokyetki(v) { const d = D.dokuman; pencere('Yetkiyi daralt', `<p class="ax-not">Dolabı görebilen kişilerden hangileri bu dokümanı görsün? Burada yetki daraltılır, genişletilmez.</p><div class="secim">${d.daralt.map(k => kutu('kim', k.ad, k.secili, k.kisi)).join('')}</div><div class="secim ayrik">${kutu('hassas', 'Hassas: kopyalama ve yazdırma kapalı', d.hassas)}</div>`, dug('Kaydet', 'save-disk', 'dokyetkikaydet', v, 'ana')); },
  dokyetkikaydet(v) { return belgeIslem('dok_yetki', v, { kisiler: secili('kim'), hassas: al('hassas') }, 'arsiv-kalkan'); },
  tipduz(v) {
    const t = v ? D.yapi.tipler.find(x => x.id === +v) : { ad: '', kod: '', kalite: false, onay_tur: 'Sıralı', onaylayanlar: [], onay_gun: 5 }, sira = t.onaylayanlar.map(k => k.kisi);
    const K = [...sira.map(k => D.yapi.yoneticiler.find(x => x.kisi === k)).filter(Boolean), ...D.yapi.yoneticiler.filter(k => !sira.includes(k.kisi))];
    const p = pencere(v ? 'Tipi düzenle' : 'Tip ekle', `<div class="alanlar">${alan('Tip adı', v ? `<input class="ax-kutu" name="ad" value="${esc(t.ad)}" disabled>` : met('ad', '', 80))}${alan('Numara kodu', met('kod', t.kod, 4))}${alan('Onay sırası', sec('onay_tur', ['Sıralı', 'Aynı anda', 'Karışık'], t.onay_tur))}${alan('Onay süresi (gün)', `<input class="ax-kutu" name="onay_gun" type="number" min="1" max="90" value="${t.onay_gun}">`)}<div class="tam"><span class="ax-etiket">Onaylayanlar</span><p class="ax-not" id="onay-sirasi"></p><div class="secim">${K.map(k => kutu('onay', unvanli(k), sira.includes(k.kisi), k.kisi)).join('')}</div></div><div class="secim tam">${kutu('kalite', 'Kalite dokümanı: son onay genel müdürde, sonra yayınlayan adımı', t.kalite)}</div></div>`, dug('Kaydet', 'save-disk', 'tipkaydet', v, 'ana'));
    p.sira = K.filter(k => sira.includes(k.kisi)).map(k => k.kisi); const yaz = () => { p.querySelector('#onay-sirasi').textContent = p.sira.length ? 'Seçim sırası: ' + p.sira.map((k, i) => `${i + 1}. ${D.yapi.yoneticiler.find(x => x.kisi === k).ad}`).join(', ') : 'Onay sırası, seçtiğiniz sıradır.'; }; yaz();
    p.addEventListener('change', e => { if (e.target.name !== 'onay') return; p.sira = p.sira.filter(k => k !== e.target.value); if (e.target.checked) p.sira.push(e.target.value); yaz(); });
  },
  tipkaydet(v) {
    const t = v && D.yapi.tipler.find(x => x.id === +v), ad = al('ad'), kod = al('kod').toLocaleUpperCase('tr'), gun = +al('onay_gun'), onaylayanlar = P().sira; if (ad.length < 3) return hata('Tip adı en az 3 karakter olmalı.');
    if (!/^[A-ZÇĞİÖŞÜ]{2,4}$/.test(kod)) return hata('Numara kodu 2 ile 4 harf olmalı. Örnek: PRO'); if (!onaylayanlar.length) return hata('En az bir onaylayan seçin.'); if (!(Number.isInteger(gun) && gun >= 1 && gun <= 90)) return hata('Onay süresi 1 ile 90 gün arasında olmalı.');
    return gonder('tip', { ...(t ? { tip: t.id, surum: t.surum } : { ad }), kod, kalite: al('kalite'), onay_tur: al('onay_tur'), onaylayanlar, onay_gun: gun }, 'dokuman-sablon');
  },
  ayarcevir(k) { S.ayar[k] = !S.ayar[k]; ciz(); odakla('ayarcevir', k); },
  ayargeri(k) { S.ayar[k] = D.yapi.ayar[k]; ciz(); },
  async ayarkaydet() { const m = S.ayar.dosya_mb; if (!(Number.isInteger(m) && m >= 1 && m <= 200)) return tost('Dosya sınırı 1 ile 200 MB arasında olmalı.', 'arsiv-geciken'); const h = await yap('ayar', { ...S.ayar }); if (h) return tost(h, 'arsiv-geciken'); S.ayar = null; return ciz(); },
});
const odakla = (a, v) => { const e = document.querySelector(`[data-a=${a}][data-v=${v}]`); if (e) e.focus(); };
document.addEventListener('change', e => {
  const t = e.target; if (t.dataset.sayi) { S.ayar[t.dataset.sayi] = Math.round(+t.value) || 0; ciz(); return; } if (t.name !== 'dosya' || !t.files[0]) return;
  const f = t.files[0], p = P(), ad = p.querySelector('[name=ad]'), a = p.querySelector('#arsiv-alani'); p.querySelector('#dosya-ad').textContent = f.name; hata(dosyaHata(f)); if (ad && !ad.value) ad.value = f.name.replace(/\.[^.]+$/, '').slice(0, 120); if (a) a.hidden = uzanti(f) !== 'tarama';
});
document.addEventListener('click', e => { const s = $('suzac'); if (s && !s.contains(e.target) && !e.target.closest('[data-a=suzac]')) s.remove(); });
document.addEventListener('keydown', e => { const s = $('suzac'); if (e.key === 'Escape' && s) { const k = s.dataset.k; s.remove(); odakla('suzac', k); } });
