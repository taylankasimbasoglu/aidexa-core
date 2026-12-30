// Görev detayı: sağdan açılan pencere, ilerleme şeridi (GRV-K19), sıralı aşamalar ve geçmiş. Değişiklikler alan değişince kaydedilir.
import * as V from './veri.js';
import { bildir, dsDugme, h, koru, pencereKapat, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import * as I from './islem.js';
import { yanitDugme } from './onay.js';
import { cember, etiketOku, kisiSec, tarihAlan } from './liste.js';
import { dosyaBol } from './dosyalar.js';
import { grupListe, grupTasi } from './gruplar.js';
import { notDuzenle, notGoster } from './not.js';
import { ekran } from './kopru.js';

const { S, T } = V;
let pencere = null, son = '', gecmis = null, geri = null, emin = false, dosyalar = null, not_ = null;

export async function detayAc(id) {
  if (not_ && not_.id !== id && !await not_.yaz()) return; // kısaltılması gereken not kaybolmasın
  if (S.detay && S.detay !== id && pencere?.querySelector('[data-odak="as-yeni"]')?.value.trim() && !await window.AidexaUI.confirm({ title: 'Yazdığınız öğe silinsin mi?', message: 'Listeye eklenmedi.', confirmText: 'Kaydetmeden geç', danger: true })) return;
  if (!S.gorevler.has(id)) {
    try { V.ayarla(await V.api('GET', '/gorevler/kayit/' + id)); } catch (e) { bildir(e.message, true); if (location.hash) history.replaceState(null, '', location.pathname + location.search); return; }
  }
  if (!pencere) geri = document.activeElement?.dataset?.odak || '';
  S.detay = id; son = ''; gecmis = null; dosyalar = null; not_ = null; emin = false; V.tercih({ son: [id, ...T.son.filter(x => x !== id)].slice(0, 20) }); history.replaceState(null, '', location.pathname + location.search + '#gorev-' + id);
  if (!pencere) {
    pencere = h('dialog', { class: 'detay', 'data-pd': 'sorar', 'data-pd-oto': '', 'aria-label': 'Görev detayı', oncancel: e => { e.preventDefault(); if (e.target === pencere) detayKapat(); }, onclick: e => { if (e.target === pencere && pencere.matches(':modal')) detayKapat(); } });
    pencere.addEventListener('input', e => { if (e.target.matches('input[data-odak],textarea[data-odak]')) e.target.dataset.kirli = '1'; });
    pencere.addEventListener('change', e => { if (e.target.dataset.odak !== 'as-yeni' || !e.target.value.trim()) delete e.target.dataset.kirli; }, true);
    document.body.append(pencere); pencere.showModal();
  }
  ekran.ciz();
}
export function detayKapat() {
  if (!pencere) return; if (not_ && S.gorevler.has(S.detay)) { const n = not_; if (n.kirli()) return void n.yaz().then(oldu => { if (oldu && !n.kirli()) detayKapat(); }); } document.activeElement?.blur?.(); // yazılmakta olan alan kaydedilsin
  const p = pencere; pencere = null; not_ = null; S.detay = ''; pencereKapat(p); history.replaceState(null, '', location.pathname + location.search); ekran.ciz();
  if (geri) document.querySelector(`[data-odak="${CSS.escape(geri)}"]`)?.focus();
}
export function detayCiz(zorla = false) {
  const g = pencere && S.gorevler.get(S.detay); if (!pencere) return; if (!g) return detayKapat();
  if (gecmis?.surum !== g.version && gecmis?.bekle !== g.version) gecmisYukle(g);
  if (dosyalar?.surum !== g.version && dosyalar?.bekle !== g.version) dosyaYukle(g);
  const yeni = JSON.stringify([g, emin, S.sec.gruplar]); if (yeni === son && !zorla) return; son = yeni;
  sakla(() => pencere.replaceChildren(h('div', { class: 'det', 'data-kay': 'det' }, govde(g)), ...pencere.querySelectorAll(':scope>:is(#bildirim-serit,.efekt)')), zorla); // bildirim ve hata yazısı çizimde kaybolmaz
}
/** Kaydedilmemiş yazı ve not imleci, yeniden çizimde korunur. */
function sakla(ciz, zorla = false) {
  const kirli = [...pencere.querySelectorAll('[data-kirli]')].map(e => [e.dataset.odak, e.value]), s = getSelection(), r = not_ && not_.alan === document.activeElement && s.rangeCount && s.getRangeAt(0), yer = r && [r.startContainer, r.startOffset, r.endContainer, r.endOffset];
  koru(pencere, () => { ciz(); if (!zorla) for (const [k, v] of kirli) { const e = pencere.querySelector(`[data-odak="${k}"]`); if (e && e.value !== v) { e.value = v; e.dataset.kirli = '1'; } } });
  if (yer && not_?.alan === document.activeElement && yer[0].isConnected) s.setBaseAndExtent(...yer);
}
/** Geçmiş ve dosyalar gelince yalnız kendi bölümleri yenilenir; basılmakta olan düğme yerinden oynamaz. */
const bolumCiz = (ad, icerik) => { const e = pencere?.querySelector('.' + ad); if (e) sakla(() => e.replaceChildren(...[icerik].flat(3).filter(Boolean))); };
document.addEventListener('visibilitychange', () => { if (document.hidden) not_?.yaz(); }); // sekme kapanırken yazılan not kaybolmasın
async function dosyaYukle(g) {
  const surum = g.version; dosyalar = { ...dosyalar, bekle: surum }; let y;
  try { y = { surum, d: await V.api('GET', `/gorevler/kayit/${g.id}/dosyalar`) }; } catch { y = { surum, d: null, hata: true }; }
  if (S.detay !== g.id || dosyalar?.bekle !== surum) return; dosyalar = y; bolumCiz('b-dosya', dosyaBol(g, y.d, y.hata, V.yapar(g, 'duzenle')));
}
/** Yazılmakta ya da kaydedilmekte olan not, ekran yeniden çizilirken aynı kutuda kalır. */
function notAlan(g) {
  if (!V.yapar(g, 'duzenle')) { not_ = null; return notGoster(g); }
  if (!not_ || not_.id !== g.id || !(not_.mesgul() || not_.kirli() || not_.alan === document.activeElement)) not_ = notDuzenle(g, async l => !!await I.duzenle(g.id, { notlar: l }));
  return not_.el;
}
async function gecmisYukle(g) {
  const surum = g.version; gecmis = { ...gecmis, bekle: surum };
  try { const d = await V.api('GET', `/gorevler/kayit/${g.id}/gecmis`); if (S.detay !== g.id || gecmis.bekle !== surum) return; gecmis = { surum, items: d.items }; }
  catch { if (S.detay !== g.id) return; gecmis = { surum, items: null, hata: true }; }
  bolumCiz('b-gecmis', gecmisBol());
}

/* Kabul, amir onayı, tamamlama onayı ve geri dönüş notları */
function notlar(g) {
  const r = [], serit = (ico, tur, govde_, ...d) => r.push(h('div', { class: 'not-kutu ' + tur }, simge(ico), h('span', { class: 'esne' }, govde_), h('span', { class: 'dugmeler' }, d)));
  if (V.bitti(g) || V.cop(g)) return r;
  const d = g.donus, kapat = V.yapar(g, 'donus_kapat') && dsDugme('ikinci', 'Kapat', 'kapat', () => I.yap(g.id, 'donus_kapat'), { class: 'kucuk' });
  if (d?.tur === 'tamamlama') serit('uyari', 'red', [h('b', {}, 'Onaylanmadı, geri gönderildi'), ` · ${V.ad(d.kim)}: ${d.gerekce}`], kapat);
  else if (d) serit('uyari', 'red', [h('b', {}, d.tur === 'amir' ? 'Amir onayı verilmedi' : 'Geri çevrildi'), ` · ${V.ad(d.kim)}: ${d.gerekce}.${g.benim ? ' Görev size döndü; başka birine atayabilir ya da kendiniz yapabilirsiniz.' : ''}`], kapat);
  if (g.durum === 'review') serit('saat', '', [h('b', {}, 'Onay bekliyor'), ` · ${V.ad(g.sorumlu)} görevi tamamladı. ${g.veren ? V.ad(g.veren) : 'Ekip amiri'} onaylayınca görev kapanır.${V.yapar(g, 'onayla') ? '' : ' Yalnız görevi veren onaylayabilir.'}`], yanitDugme(g, ['onayla']));
  if (g.kabul === 'bekliyor') serit('kisi', '', [h('b', {}, 'Kabul bekliyor'), ` · Başka birimden geldi: ${V.ad(g.veren)} → ${V.ad(g.sorumlu)}. Kabul edilmeden başlatılamaz.${g.benim ? '' : ' Yalnız sorumlu kabul edebilir.'}`], yanitDugme(g, ['kabul']));
  if (g.amir_onay === 'bekliyor') serit('uyari', '', [h('b', {}, 'Amir onayı bekliyor'), ' · Kritik öncelikli ve başka birimden geldiği için sorumlunun ekip amirinin, ekibi yoksa birim yöneticisinin onayı gerekli.'], yanitDugme(g, ['amir_onay']));
  if (g.disaridan && !V.bekliyor(g) && !d) r.push(h('p', { class: 'soluk' }, `Başka birimden geldi (${V.ad(g.veren)})${g.kabul === 'kabul' ? ', kabul edildi' : ''}${g.amir_onay === 'onay' ? ' ve amir onayladı' : ''}.`));
  return r;
}

/* K19 ilerleme şeridi */
function serit(g) {
  const n = g.asamalar.length, t = V.biten(g), p = V.bitti(g) ? 100 : n ? Math.round(t / n * 100) : 0, kalan = n - t, yap = V.yapar(g, 'durum'); let sag;
  if (V.cop(g)) sag = h('b', { class: 'soluk' }, 'Çöp kutusunda');
  else if (V.bitti(g)) sag = [h('b', { class: 'yesil-yazi' }, 'Tamamlandı'), yap && dsDugme('ikinci', 'Yeniden aç', 'geri-al', () => I.tamamla(g), { class: 'kucuk' })];
  else if (g.durum === 'review') sag = h('b', { class: 'turuncu-yazi' }, 'Tamamlandı, görevi verenin onayını bekliyor');
  else if (V.bekliyor(g)) sag = h('span', { class: 'soluk' }, 'Kabul ya da amir onayı bitmeden tamamlanamaz');
  else if (yap && emin && kalan) sag = h('span', { class: 'emin', role: 'group', 'aria-label': 'Tamamlama onayı' }, h('span', {}, `${kalan} aşama bitmedi. Yine de tamamlansın mı?`), h('span', { class: 'dugmeler' }, dsDugme('ana', 'Evet, tamamla', 'tik', () => { emin = false; return I.tamamla(g); }, { class: 'kucuk', 'data-odak': 'd-evet' }), dsDugme('ikinci', 'Vazgeç', 'kapat', () => { emin = false; detayCiz(); }, { class: 'kucuk' })));
  else if (yap) sag = h('button', { type: 'button', class: 'tamamla', 'data-odak': 'd-tamamla', onclick: () => { if (!kalan) return I.tamamla(g); emin = true; detayCiz(); pencere.querySelector('[data-odak="d-evet"]')?.focus(); } }, simge('tik'), 'Görevi tamamla');
  return h('div', { class: 'k19' + (p === 100 ? ' tam' : '') }, cember(p, 44, 5, n ? `${t}/${n}` : String(p)), h('div', { class: 'esne' }, h('b', { class: 'k19-y' }, '%' + p), h('div', { class: 'soluk' }, n ? `${t}/${n} aşama tamamlandı` : 'Kontrol listesi yok')), h('div', { class: 'k19-s' }, sag));
}

/* Aşamalar (sıralı) */
const gonder = (g, l, haber) => I.yap(g.id, 'asamalar', { asamalar: l.map(a => ({ id: a.id, ad: a.ad, kim: a.sorumlu?.key || null })) }, haber);
function asamalar(g) {
  const l = g.asamalar, n = l.length, t = V.biten(g), siradaki = l.find(a => !a.bitti), dz = V.yapar(g, 'asamalar'), acik = V.acikMi(g) && g.durum !== 'review' && !V.bekliyor(g) && !g.arsivde, p = n ? Math.round(t / n * 100) : 0;
  const tasi = (i, y) => { const m = [...l]; [m[i], m[i + y]] = [m[i + y], m[i]]; return gonder(g, m); };
  const yeni = h('input', { type: 'text', maxlength: '160', placeholder: 'Öğe ekleyin', 'aria-label': 'Yeni öğe', 'data-odak': 'as-yeni' }), ekle = async () => {
    const ad = yeni.value.trim(); if (!ad) { bildir('Öğe adı girin', true); return yeni.focus(); }
    delete yeni.dataset.kirli; if (await gonder(S.gorevler.get(g.id), [...S.gorevler.get(g.id).asamalar, { ad }])) pencere?.querySelector('[data-odak="as-yeni"]')?.focus();
  };
  yeni.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); ekle(); } });
  return [h('div', { class: 'kl-h' }, h('h3', {}, 'Aşamalar (sıralı)'), h('span', { class: 'soluk' }, `${t}/${n} tamam`)), h('div', { class: 'cubuk genis', '--p': p + '%', role: 'img', 'aria-label': `Aşamaların yüzde ${p} bölümü tamamlandı` }, h('i', {})),
    siradaki ? h('p', { class: 'soluk' }, 'Sıradaki aşama: ', h('b', {}, siradaki.ad), ` · sorumlu ${V.ad(siradaki.sorumlu || g.sorumlu)}`) : n ? h('div', { class: 'not-kutu yesil' }, simge('tik'), h('span', { class: 'esne' }, h('b', {}, 'Tüm aşamalar tamamlandı.'), acik && V.yapar(g, 'durum') ? ' Görevi tamamlamak ister misiniz?' : g.durum === 'review' ? ' Görev onay bekliyor.' : ''), acik && V.yapar(g, 'durum') && dsDugme('ana', 'Görevi tamamla', 'tik', () => I.tamamla(g), { class: 'kucuk' })) : null,
    h('ul', { class: 'kl' }, l.map((a, i) => {
      const benimki = V.yapar(g, 'asama') || V.benimMi(a.sorumlu), kisi = dz ? kisiSec(a.sorumlu, v => gonder(g, l.map((x, j) => (j === i ? { ...x, sorumlu: v ? { key: v } : null } : x)), 'Aşama sorumlusu değiştirildi'), { bos: `Görev sorumlusu (${V.ad(g.sorumlu)})`, ad: `${a.ad} aşamasının sorumlusu` }) : h('span', { class: 'soluk' }, V.ad(a.sorumlu || g.sorumlu));
      if (dz) kisi.dataset.odak = 'as-k-' + a.id;
      return h('li', { class: 'kl-r' + (a === siradaki ? ' sirada' : '') + (a.bitti ? ' bitti' : '') }, h('button', { type: 'button', class: 'tk', role: 'checkbox', 'aria-checked': String(a.bitti), 'aria-label': a.ad + ' tamamlandı', title: a.bitti ? `${V.ad(a.bitiren)} · ${V.zaman(a.bitti_at)}` : null, disabled: !acik || !benimki, 'data-odak': 'as-t-' + a.id, onclick: () => I.yap(g.id, 'asama', { asama: a.id, bitti: !a.bitti }) }, a.bitti && simge('tik')),
        dz ? h('input', { type: 'text', class: 'kl-n', value: a.ad, maxlength: '160', 'aria-label': 'Öğe adı', 'data-odak': 'as-a-' + a.id, onchange: e => { const v = e.target.value.trim(); if (v) gonder(g, l.map((x, j) => (j === i ? { ...x, ad: v } : x))); else detayCiz(true); } }) : h('span', { class: 'kl-n esne' }, a.ad), h('span', { class: 'kl-k' }, kisi),
        dz && h('span', { class: 'kl-a' }, simgeDugme(a.ad + ': yukarı taşı', 'yukari', () => tasi(i, -1), 'mini', { disabled: !i, 'data-odak': 'as-y-' + a.id }), simgeDugme(a.ad + ': aşağı taşı', 'asagi', () => tasi(i, 1), 'mini', { disabled: i === n - 1, 'data-odak': 'as-s-' + a.id }), simgeDugme(a.ad + ': öğeyi sil', 'cop', () => gonder(g, l.filter((_, j) => j !== i)), 'mini')));
    })),
    h('label', { class: 'secim cipli' }, h('input', { type: 'checkbox', checked: g.panoda, disabled: !V.yapar(g, 'duzenle'), 'data-odak': 'd-panoda', onchange: e => I.duzenle(g.id, { panoda: e.target.checked }) }), simge('igne'), 'Panoda göster'),
    dz && h('div', { class: 'satir-ekle' }, yeni, dsDugme('ikinci', 'Ekle', 'arti', ekle))];
}

/* Geçmiş */
const OLAY = { olusturuldu: 'görevi oluşturdu', durum: 'durumu değiştirdi', duzenle: 'görevi düzenledi', degisti: 'görevi düzenledi', ata: 'sorumluyu değiştirdi', kabul: 'görevi kabul etti', kabul_ret: 'görevi geri çevirdi', amir_onay: 'amir onayı verdi', amir_ret: 'amir onayı vermedi', onaya_gonderildi: 'görevi tamamladı, onaya gönderdi', onayla: 'tamamlamayı onayladı', geri_gonder: 'görevi geri gönderdi', cop: 'çöp kutusuna taşıdı', geri_al: 'çöp kutusundan geri aldı', arsiv: 'arşivledi', arsivden: 'arşivden çıkardı', acil: 'Acil İşler işaretini değiştirdi', asamalar: 'aşama listesini değiştirdi', dosya_eklendi: 'dosya ekledi', dosya_kaldirildi: 'dosyayı kaldırdı', tekrar_acilamadi: 'sıradaki kopyayı açamadı: sorumlu artık çalışmıyor', dosya_kopyalanamadi: 'dosyalardan birini yeni kopyaya taşıyamadı', asama_bitti: 'aşamayı tamamladı', asama_acildi: 'aşamayı yeniden açtı', izleyenler: 'izleyenleri değiştirdi', donus_kapat: 'geri dönüş notunu kapattı', otomasyon: 'otomatik işlem' };
const ALAN = { title: 'Başlık', description: 'Notlar', assignee: 'Sorumlu', atayan: 'Veren', due: 'Son tarih', baslangic: 'Başlangıç', saat: 'Başlangıç saati', bitis_saati: 'Bitiş saati', priority: 'Öncelik', status: 'Durum', birim: 'Birim', modul: 'Modül', kaynak: 'Kaynak', ekip: 'Ekip', etiketler: 'Etiketler', bagli_kayit: 'Bağlı kayıt', gorunurluk: 'Görünürlük', yineleme: 'Yineleme', takvim_rengi: 'Takvim rengi', hedef: 'Hedef' };
const deger = (k, v) => (k === 'yineleme' ? V.yinelemeAd(v || '') : k === 'takvim_rengi' ? V.RENKLER.find(x => x[0] === v)?.[1] || 'modülün rengi' : v == null || v === '' || (Array.isArray(v) && !v.length) ? 'yok' : k === 'due' || k === 'baslangic' ? V.tr(v) : k === 'saat' || k === 'bitis_saati' ? String(v).slice(0, 5) : k === 'priority' ? V.oncelikAd(v === 'high' ? 'urgent' : v) : k === 'status' ? V.durumAd(v) : k === 'modul' ? V.modulAd(v) : k === 'gorunurluk' ? (v === 'ozel' ? 'özel' : 'çalışma alanı') : Array.isArray(v) ? v.join(', ') : String(v));
function gecmisBol() {
  const l = gecmis?.items, satir = x => [V.zaman(x.at), x.kim, (OLAY[x.olay] || 'değişiklik yaptı') + (x.aciklama ? `: ${x.aciklama}` : ''), ...Object.entries(x.degisen).filter(([k, v]) => ALAN[k] && Array.isArray(v) && k !== 'description').map(([k, v]) => `${ALAN[k]}: ${deger(k, v[0])} → ${deger(k, v[1])}`)].join(' · ');
  return [h('div', { class: 'kl-h' }, h('h3', {}, 'Geçmiş'), l && h('span', { class: 'soluk' }, `${l.length} kayıt`)), gecmis?.hata ? h('p', { class: 'hata-yazi' }, 'Geçmiş okunamadı.') : !l ? h('p', { class: 'soluk' }, 'Yükleniyor…') : l.length ? h('ul', { class: 'gecmis', tabindex: '0', 'aria-label': 'Görev geçmişi', 'data-kay': 'gecmis' }, l.map(x => h('li', {}, satir(x)))) : h('p', { class: 'soluk' }, 'Henüz kayıt yok.')];
}

export const gorunurlukSec = () => [['calisma', S.sec.ayar.gorunurluk_kapsam === 'kurum' ? 'Çalışma alanı (herkes)' : 'Çalışma alanı (birimdekiler)'], ['ozel', 'Yalnız ben, sorumlu ve izleyenler']];
function izinYazi(kim) {
  const k = kim && V.S.sec.kisiler.find(x => x.key === kim.key), v = k?.izinli?.vekil && V.S.sec.kisiler.find(x => x.key === k.izinli.vekil);
  return k?.izinli && h('small', { class: 'turuncu-yazi' }, v ? 'Vekili: ' + v.ad : 'Vekil seçilmemiş');
}
function govde(g) {
  const id = g.id, dz = V.yapar(g, 'duzenle'), al = (ad, icerik, tam) => h('label', { class: 'alan' + (tam ? ' tam' : '') }, h('span', {}, ad), icerik), yaz = (alan, v, haber) => I.duzenle(id, { [alan]: v }, haber);
  const sec = (odak, liste, v, degisti, kapali = !dz) => h('select', { 'data-odak': odak, disabled: kapali, value: v ?? '', onchange: e => degisti(e.target.value) }, liste.map(([k, ad]) => h('option', { value: k }, ad)));
  const tarih = (ad, alan, odak) => { const t = tarihAlan(ad, g[alan], v => { if (v !== g[alan]) yaz(alan, v); }, { id: odak, enAz: alan === 'son' && g.son && g.son < V.bugun() ? g.son : alan === 'son' ? V.bugun() : undefined, kapali: !dz }); return t; };
  const saat = (alan, odak) => h('input', { type: 'time', value: g[alan] || '', disabled: !dz, 'data-odak': odak, onchange: e => yaz(alan, e.target.value || null) });
  const sorumlu = kisiSec(g.sorumlu, v => v && I.yap(id, 'ata', { kime: v }, 'Sorumlu değiştirildi'), { ad: 'Sorumlu' }); sorumlu.disabled = !V.yapar(g, 'ata') || V.bitti(g) || g.durum === 'review'; sorumlu.dataset.odak = 'd-sorumlu';
  const izAd = g.izleyenler.map(k => k.key), izYaz = l => I.yap(id, 'izleyenler', { izleyenler: l }), iz = V.yapar(g, 'izleyenler') && kisiSec(null, v => v && izYaz([...izAd, v]), { bos: 'İzleyen ekle…', ad: 'İzleyen ekle', haric: [...izAd, g.sorumlu?.key] }); if (iz) iz.dataset.odak = 'd-izleyen';
  const onceki = V.liste(x => x.id !== id && x.once?.id !== id).sort((a, b) => a.baslik.localeCompare(b.baslik, 'tr')).map(x => [x.id, x.baslik]); if (g.once && !onceki.some(x => x[0] === g.once.id)) onceki.push([g.once.id || 'gizli', g.once.baslik]);
  const renk = V.gorevRenk(g), [yt, yn = '1', yb = 'hafta'] = g.yineleme.split(':'), yOzel = (n, b) => yaz('yineleme', `ozel:${Math.max(1, Math.min(99, parseInt(n, 10) || 1))}:${b}`);
  const yineleme = h('div', { class: 'alan', role: 'group', 'aria-label': 'Yineleme' }, h('label', { class: 'alan' }, h('span', {}, 'Yineleme'), sec('d-yineleme', V.YINELEME, yt, v => (v === 'ozel' ? yOzel(1, 'hafta') : yaz('yineleme', v)))),
    yt === 'haftaici' && h('small', { class: 'soluk' }, 'Pazartesi–Cuma her gün'), yt === 'ozel' && h('div', { class: 'yin' }, 'Her', h('input', { type: 'number', min: '1', max: '99', value: yn, disabled: !dz, 'aria-label': 'Yineleme aralığı', 'data-odak': 'd-yin-n', onchange: e => yOzel(e.target.value, yb) }), h('select', { 'aria-label': 'Yineleme birimi', 'data-odak': 'd-yin-b', disabled: !dz, value: yb, onchange: e => yOzel(yn, e.target.value) }, V.ARALIK.map(([k, ad]) => h('option', { value: k }, ad))), 'bir'), yt && !g.son && h('small', { class: 'turuncu-yazi' }, 'Yineleme için son tarih gerekli.'));
  // Gün ve saat parça parça yazıldığı için alandan çıkınca kaydedilir.
  const hatirlatici = h('input', { type: 'datetime-local', value: g.kisisel.hatirlatici || '', disabled: !V.acikMi(g), 'data-odak': 'd-hatirlatici', onblur: e => { const v = e.target.value || null; if (e.target.validity.badInput || v === g.kisisel.hatirlatici || e.target.dataset.gitti === String(v)) return; e.target.dataset.gitti = String(v); I.kisisel(id, { hatirlatici: v }, v ? 'Hatırlatıcı kuruldu' : 'Hatırlatıcı kaldırıldı'); } });
  const baslik = h('textarea', { class: 'det-t', rows: '1', maxlength: '160', 'aria-label': 'Görev başlığı', 'data-odak': 'd-baslik', disabled: !dz, value: g.baslik, onkeydown: e => { if (e.key === 'Enter') { e.preventDefault(); e.target.blur(); } }, onchange: e => { const v = e.target.value.replace(/\s+/g, ' ').trim(); if (v) yaz('baslik', v); else { bildir('Görev başlığı zorunlu.', true); detayCiz(true); } } });
  return [
    h('div', { class: 'det-h' }, h('span', { class: 'etiket' }, V.kutuAd(g)), h('span', { class: 'dugmeler' }, h('button', { type: 'button', class: 'arac' + (g.kisisel.sabit ? ' on' : ''), 'aria-pressed': String(g.kisisel.sabit), title: g.kisisel.sabit ? 'Sol menüdeki Sabitlenenler bölümünden kaldır' : 'Sol menüdeki Sabitlenenler bölümüne ekle', 'data-odak': 'd-sabit', onclick: () => I.sabitTikle(g) }, simge('igne'), g.kisisel.sabit ? 'Sabitlendi' : 'Sabitle'), simgeDugme('Görev bağlantısını kopyala', 'baglanti', () => I.baglantiKopyala(g), 'cerceve', { 'data-odak': 'd-bag' }), simgeDugme('Kapat', 'kapat', detayKapat, 'cerceve', { 'data-odak': 'd-kapat', 'data-pd-kapat': '' }))),
    notlar(g), g.ise_baslatma && h('p', { class: 'not-serit' }, simge('bilgi'), 'Bu görev İşe Başlatma planına bağlı; değişiklik plan ekranından yapılır.'), baslik, serit(g),
    h('div', { class: 'fg' },
      al('Durum', sec('d-durum', [...V.DURUM.filter(x => x[0] !== 'review' || g.durum === 'review'), ...(V.cop(g) ? [['cancelled', V.durumAd('cancelled')]] : [])], g.durum, v => I.durumYap(g, v), !V.yapar(g, 'durum') && !V.yapar(g, 'onayla'))), al('Öncelik', sec('d-oncelik', V.ONCELIK, V.oncelik(g), v => yaz('oncelik', v))),
      tarih('Başlangıç tarihi', 'baslangic', 'd-baslangic'), tarih('Son tarih', 'son', 'd-son'), al('Başlangıç saati', saat('saat', 'd-saat')), al('Bitiş saati', saat('bitis', 'd-bitis')),
      h('div', { class: 'alan tam', role: 'group', 'aria-label': 'Takvim rengi' }, h('span', {}, 'Takvim rengi'), h('div', { class: 'renkler' }, V.RENKLER.map(([c, ad]) => h('button', { type: 'button', class: 'renk', '--c': c, title: ad, 'aria-label': 'Takvim rengi: ' + ad, 'aria-pressed': String(c === renk), disabled: !dz, 'data-odak': 'd-renk-' + c.slice(1), onclick: () => c !== g.renk && yaz('renk', c) })))),
      yineleme, al('Hatırlatıcı', hatirlatici),
      al('Etiketler (virgülle ayırın)', h('input', { type: 'text', value: g.etiketler.join(', '), disabled: !dz, 'data-odak': 'd-etiket', onchange: e => yaz('etiketler', etiketOku(e.target.value)) }), true),
      al('Sorumlu', [sorumlu, izinYazi(g.sorumlu)]), al('Grup', sec('d-grup', grupListe().map(o => [o.id, o.ad]), g.kisisel.grup || '', v => grupTasi(g, v), false)), al('Planım', sec('d-plan', V.PLAN, g.kisisel.plan, v => I.planYap(g, v), false)), al('Görünürlük', sec('d-gorunurluk', gorunurlukSec(), g.gorunurluk, v => yaz('gorunurluk', v))),
      al('Önce bitmesi gereken görev', [sec('d-once', [['', 'Yok'], ...onceki], g.once ? g.once.id || 'gizli' : '', v => v !== 'gizli' && yaz('once', v || null)), g.once && g.once.bitti === false && h('small', { class: 'turuncu-yazi' }, 'Bağlı görev henüz tamamlanmadı.')]),
      al('Hedef', sec('d-hedef', [['', 'Hedef yok'], ...S.sec.hedefler.map(x => [x.id, x.ad]), ...(g.hedef && !S.sec.hedefler.some(x => x.id === g.hedef.id) ? [[g.hedef.id, g.hedef.ad]] : [])], g.hedef?.id || '', v => yaz('hedef', v || null, v ? 'Görev hedefe bağlandı' : 'Görevin hedefi kaldırıldı'))),
      h('div', { class: 'alan tam', role: 'group', 'aria-label': 'İzleyenler (işbirlikçiler)' }, h('span', {}, 'İzleyenler (işbirlikçiler)'), g.izleyenler.length ? h('div', { class: 'cipler dar' }, g.izleyenler.map(k => h('span', { class: 'cip etiketli' }, V.ad(k), iz && simgeDugme(V.ad(k) + ' izleyeni kaldır', 'kapat', () => izYaz(izAd.filter(x => x !== k.key)), 'mini')))) : h('p', { class: 'soluk' }, 'İzleyen yok. İzleyenler görevi görür ve değişikliklerden haberdar olur.'), iz)),
    h('div', { class: 'b-gecmis' }, gecmisBol()), asamalar(g),
    h('div', { class: 'alan notlar', role: 'group', 'aria-label': 'Notlar' }, h('span', {}, 'Notlar'), notAlan(g)), h('div', { class: 'b-dosya' }, dosyaBol(g, dosyalar?.d, dosyalar?.hata, dz)),
    h('div', { class: 'ayak' }, h('span', { class: 'soluk esne' }, dz ? 'Değişiklikler otomatik kaydedilir.' : 'Bu görevi yalnız görüntüleyebilirsiniz.'),
      (V.yapar(g, 'arsiv') || V.yapar(g, 'arsivden')) && dsDugme('ikinci', g.arsivde ? 'Arşivden çıkar' : 'Arşivle', 'arsiv', () => I.arsivTikle(g)), V.yapar(g, 'geri_al') && dsDugme('ikinci', 'Geri al', 'geri-al', () => I.yap(id, 'geri_al', {}, 'Görev geri alındı')), V.yapar(g, 'cop') && dsDugme('sil', 'Sil', 'cop', () => I.copAt(g)), dsDugme('ana', 'Tamam', 'tik', detayKapat))];
}
