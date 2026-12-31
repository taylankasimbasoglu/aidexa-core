// EXA-130: Giyim Performans ekranının başlangıcı, geçişler ve kaydetme.
import { AY, tatilListesi } from './motor.js';
import { $, h, ik, dugme, tam, K, G, Y, H, yilNo, yukle, haftaYaz, tatilYaz, ayarYaz, renkYaz, yilAc, bildir, sor } from './temel.js';
import { tabloSifirla } from './tablo.js';
import { EKRAN, SAYFA } from './ekranlar.js';
import { aramaKur } from './arama.js';

const YOL = { hedefler: 'giris', gerceklesme: 'hafta', performans: 'panel' };  // katalogdaki alt menü adresleri
const icerik = $('#icerik'); let hazir = false, ciziliyor = false;

const degisti = e => e.type === 'checkbox' ? e.checked !== e.defaultChecked : e.value !== e.defaultValue;
/* temiz: yazılmakta olan alanlar korunmaz (ekran, yıl ya da satır değişti). Diğer çizimlerde kaydı süren alanın yazısı kaybolmaz. */
function ciz(odak, temiz) {
  const y = Y(); if (!y && G.sayfa !== 'ayarlar') G.sayfa = 'yillar';
  const yazili = temiz ? [] : [...icerik.querySelectorAll('input[id]')].filter(degisti).map(e => [e.id, e.type === 'checkbox' ? e.checked : e.value]);
  document.querySelectorAll('#menu .sh-mi').forEach(b => { const sec = b.dataset.sayfa === G.sayfa; b.classList.toggle('sel', sec); sec ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'); });
  $('#baslik').textContent = SAYFA[G.sayfa];
  $('#secim').hidden = !y || G.sayfa === 'tatil' || G.sayfa === 'ayarlar'; $('#aysec').hidden = G.sayfa !== 'hafta';
  $('#yil').replaceChildren(...yilNo().map(n => h('option', { selected: n === G.yil }, n)));
  $('#ay').replaceChildren(...AY.map((ad, i) => h('option', { value: i, selected: i === G.ay }, ad)));
  $('#salt').hidden = K.yaz; $('#salt').textContent = K.neden || 'Bu ekranı yalnız görüntüleyebilirsiniz.';
  const yeni = EKRAN[G.sayfa](y && H(G.yil), is).flat(4).filter(Boolean);
  ciziliyor = true; try { icerik.replaceChildren(...yeni); } finally { ciziliyor = false; }
  icerik.setAttribute('aria-busy', 'false');
  for (const [id, v] of yazili) { const e = document.getElementById(id); if (e && !e.disabled) e.type === 'checkbox' ? (e.checked = v) : (e.value = v); }
  $('#ipucu').hidden = true;
  $('#yazalt').textContent = [SAYFA[G.sayfa], y && G.sayfa !== 'ayarlar' && ((G.sayfa === 'giris' || G.sayfa === 'hafta' ? AY[G.ay] + ' ' : '') + G.yil)].filter(Boolean).join(' · ');
  const o = odak && document.getElementById(odak); if (o) o.focus();
}
function git(sayfa, ay, iz = true) {
  tabloSifirla(); G.duz = null; G.aySuz = ''; G.hatali.clear(); G.sayfa = sayfa; if (ay !== undefined) G.ay = ay;
  if (iz && location.hash !== '#' + sayfa) history.pushState(null, '', '#' + sayfa);
  ciz(null, true); scrollTo(0, 0);
}
function yilSec(yil, odak, sayfa) { G.yil = yil; tabloSifirla(); G.duz = null; G.hatali.clear(); if (sayfa) git(sayfa); else ciz(odak, true); }

/* Süren kayıtlar kuyrukta izlenir; Yazdır hepsinin bitmesini bekler. İzlenen iş hatasını kendi gösterir, reddetmez. */
let kuyruk = Promise.resolve(), hataSayisi = 0;
const izle = p => { kuyruk = Promise.all([kuyruk, p]); return p; };

/* Başka biri değiştirdiyse güncel kayıt alınır ve kullanıcıya söylenir. */
async function hataGoster(e) {
  hataSayisi++;
  if (e.kod === 409) { try { await yukle(); G.duz = null; ciz(null, true); bildir(e.message + '. Güncel kayıt gösteriliyor.', true); return; } catch { /* aşağıdaki ileti yeterli */ } }
  bildir('Kaydedilemedi. ' + e.message, true);
}
const dene = fn => izle((async () => { try { await fn(); } catch (e) { await hataGoster(e); } })());
async function mesgul(b, fn) { if (b.disabled) return; b.disabled = true; await dene(fn); b.disabled = false; }

const liste = id => (id === 'kapali' ? Y().kapali : Y().resmi || tatilListesi(Y())).map(x => ({ ...x }));
async function listeYaz(id, l, ileti, odak) { const y = Y(); l.sort((a, b) => a.t < b.t ? -1 : a.t > b.t ? 1 : 0); await tatilYaz(y, id === 'resmi' ? l : y.resmi, id === 'kapali' ? l : y.kapali); G.duz = null; ciz(odak, true); bildir(ileti); }
function gecerli(t, ad) { if (t.startsWith(G.yil + '-') && ad) return true; bildir(ad ? `Tarih ${G.yil} yılında olmalı.` : 'Açıklama yazın.', true); return false; }
const tamSayi = (v, enAz) => /^\d+$/.test(v) && Number(v) >= enAz;

const is = {
  ciz, git, yil: yilSec, mesgul, ara: () => araAc(),
  async tatilEkle(id) { const t = $(`#${id}-t`).value, ad = $(`#${id}-a`).value.trim(); if (!gecerli(t, ad)) return; await listeYaz(id, [...liste(id), { t, ad, ...(id === 'resmi' ? { yarim: $('#resmi-s').value === '1' } : {}) }], 'Tatil eklendi, hedef yeniden hesaplandı.', id + '-t'); },
  async tatilKaydet() { const { id, i } = G.duz, t = $('#dt').value, ad = $('#da').value.trim(), l = liste(id); if (!gecerli(t, ad)) return; Object.assign(l[i], { t, ad }); if (id === 'resmi') l[i].yarim = $('#ds').value === '1'; await listeYaz(id, l, 'Tatil değişti, hedef yeniden hesaplandı.'); },
  async tatilSil(x) { if (!await sor('Tatil silinsin mi?', `${tam(x.t)}, ${x.ad}. Silinince hedef yeniden hesaplanır.`, 'Sil')) return; const l = liste(x.id); l.splice(x.i, 1); await dene(() => listeYaz(x.id, l, 'Tatil silindi, hedef yeniden hesaplandı.')); },
  async resmiSifirla() { if (!await sor('İlk listeye dönülsün mü?', `${G.yil} resmî ve dini tatillerinde yaptığınız değişiklikler silinir.`, 'İlk listeye dön')) return; const y = Y(); await dene(async () => { await tatilYaz(y, null, y.kapali); G.duz = null; ciz(null, true); bildir('İlk tatil listesine dönüldü.'); }); },
  renk: (yeni, odak) => dene(async () => { try { await renkYaz(yeni); } catch (e) { ciz(odak, true); throw e; } ciz(odak, true); bildir('Grafik rengi kaydedildi.'); }),
  async yilAc(yil) {
    const g = $('#yg').value.trim(); if (!tamSayi(g, 1)) { bildir('Günlük hedefi tam sayı yazın.', true); return; }
    await yilAc(yil, { hedef: Number(g), arefe: true, ramazan: $('#yr').value, kurban: $('#yk').value }); G.ay = 0; yilSec(yil, null, 'panel'); bildir(yil + ' takip yılı açıldı.');
  }
};

/* Haftalık girişler sırayla yazılır: aynı hafta hızlıca iki kez değişirse ikinci yazma birincinin sonucunu görür. Kayıt sürerken geçilen ekran da yeni toplamı gösterir. */
function haftaKaydet(e) {
  const kod = e.dataset.hafta, n = e.value.trim();
  if (n && !tamSayi(n, 0)) { G.hatali.add(kod); e.setAttribute('aria-invalid', 'true'); bildir('Yalnız tam sayı yazın.', true); return; }
  kuyruk = kuyruk.then(async () => {
    try { await haftaYaz(kod, n === '' ? null : Number(n)); G.hatali.delete(kod); if (['giris', 'panel', 'hafta', 'yillar'].includes(G.sayfa)) ciz(document.activeElement && document.activeElement.id); }
    catch (x) { if (x.kod !== 409) { G.hatali.add(kod); const k = document.getElementById('g-' + kod); if (k) k.setAttribute('aria-invalid', 'true'); } await hataGoster(x); }
  });
}
icerik.addEventListener('change', e => {
  const t = e.target, d = t.dataset; if (ciziliyor) return;
  if (d.renk) is.renk({ [d.renk]: t.value }, t.id);
  else if (d.ya) ayar(t, d.ya, { arefe: t.value === '1' });
});
function hedefKaydet(t) { if (tamSayi(t.value.trim(), 1)) ayar(t, t.dataset.yh, { hedef: Number(t.value) }); else { t.setAttribute('aria-invalid', 'true'); bildir('Günlük hedefi tam sayı yazın.', true); } }
/* Haftalık sayı ve günlük hedef kutudan çıkınca yazılır. Yeniden çizimde kutunun kalkması çıkış sayılmaz: yarım yazılmış sayı kaydedilmez. Hatalı kutu eski sayıya döndürülse de yeniden yazılır, uyarı böyle kalkar. */
icerik.addEventListener('focusout', e => { const t = e.target, d = t.dataset; if (ciziliyor || !(d.hafta || d.yh) || t.disabled || !degisti(t) && t.getAttribute('aria-invalid') !== 'true') return; d.yh ? hedefKaydet(t) : haftaKaydet(t); });
function ayar(t, yil, yeni) { t.disabled = true; return dene(async () => { try { await ayarYaz(K.yillar[yil], yeni); } catch (e) { ciz(t.id, true); throw e; } ciz(t.id, true); bildir(`${yil} ayarı kaydedildi, hedef yeniden hesaplandı.`); }); }
icerik.addEventListener('keydown', e => {
  if (e.key !== 'Enter') return;
  if (e.target.id === 'da' || e.target.id === 'dt') { e.preventDefault(); $('#dk').click(); }
  else if (e.target.dataset.yh) e.target.blur();
  else if (e.target.dataset.hafta) { const l = [...icerik.querySelectorAll('[data-hafta]')], s = l[l.indexOf(e.target) + 1]; s ? s.focus() : e.target.blur(); }
});
/* Kaydedilmemiş sayı çıktıya girmez: son kayıt başarısızsa ya da ekranda hatalı kutu varsa yazdırılmaz. */
$('#yazdir').addEventListener('click', async () => {
  if (!hazir) return; const once = hataSayisi; await kuyruk;
  if (once !== hataSayisi) bildir($('#bildirim').textContent + ' Yazdırılmadı.', true);
  else if (icerik.querySelector('[aria-invalid=true]')) bildir('Yazdırılmadı. Önce kaydedilemeyen bilgiyi düzeltin.', true);
  else window.print();
});
$('#yil').addEventListener('change', e => yilSec(Number(e.target.value), 'yil'));
$('#ay').addEventListener('change', e => { G.ay = Number(e.target.value); tabloSifirla(); ciz('ay', true); });

/* Grafik ipucu */
const ip = $('#ipucu');
function ipucu(e) {
  const b = e.target.closest && e.target.closest('[data-ipucu]'); if (!b) { ip.hidden = true; return; }
  ip.replaceChildren(...b.dataset.ipucu.split('|').map((x, i) => h(i ? 'div' : 'b', null, x))); ip.hidden = false;
  const r = b.getBoundingClientRect(); ip.style.left = Math.max(8, Math.min(innerWidth - ip.offsetWidth - 8, r.left + r.width / 2 - ip.offsetWidth / 2)) + 'px'; ip.style.top = Math.max(8, r.top - ip.offsetHeight - 6) + 'px';
}
document.addEventListener('pointerover', ipucu); document.addEventListener('focusin', ipucu);

for (const [k, ad] of Object.entries(SAYFA)) $('#menu').append(h('button', { type: 'button', class: 'sh-mi', 'data-sayfa': k, onclick: () => { if (hazir) git(k); } }, ik(k), h('span', null, ad)));
const adresten = () => { const k = location.hash.slice(1); return SAYFA[k] ? k : YOL[location.pathname.split('/')[2]] || 'panel'; };
addEventListener('popstate', () => { if (hazir) git(adresten(), undefined, false); });
let araAc = () => {};
async function basla() {
  icerik.setAttribute('aria-busy', 'true'); icerik.replaceChildren(h('div', { class: 'iskelet' }), h('div', { class: 'iskelet' }));
  try { await yukle(); } catch (e) {
    icerik.setAttribute('aria-busy', 'false');
    icerik.replaceChildren(h('div', { class: 'ax-kart durum', role: 'alert' }, h('p', null, 'Kayıtlar açılamadı. ' + e.message), e.kod === 401 ? h('a', { class: 'ax-dugme ana', href: '/giris' }, ik('ok'), 'Giriş yap') : e.kod !== 403 && dugme('ana', 'geri', 'Tekrar dene', { onclick: basla })));
    return;
  }
  const b = new Date(), l = yilNo(), y = b.getFullYear(); G.yil = l.includes(y) ? y : l.filter(n => n < y).pop() || l[0] || 0; G.ay = G.yil === y ? b.getMonth() : 0;
  if (!hazir) { hazir = true; araAc = aramaKur(is); }
  git(adresten(), undefined, false);
}
basla();
