// Görev oluşturma penceresi (GRV-K16).
import * as V from './veri.js';
import { bildir, dsDugme, h, pencereKapat, simgeDugme, pencereGoster } from './dom.js';
import { simge } from './simge.js';
import * as I from './islem.js';
import { kisiSec, tarihAlan } from './liste.js';

const { S } = V;
export function formAc({ birim = S.birim, modul = S.modul, son = null, oncelik = 'normal' } = {}) {
  if (pencereGoster()) return;
  const ben = S.sec.kisiler.find(k => k.key === S.sec.ben), f = { baslik: '', kime: '', birim: birim || ben?.birim || '', modul: modul || '', ekip: '', son, saat: '', bitis: '', aciklama: '', liste: [], panoda: false, oncelik, kaynak: '', kayit: '' }, geri = document.activeElement;
  const kapat = () => { pencereKapat(d); if (geri?.isConnected) geri.focus(); };
  const dolu = () => f.baslik.trim() || f.aciklama.trim() || f.liste.length || f.kime;
  const vazgec = async () => { if (dolu() && !await window.AidexaUI.confirm({ title: 'Yazdıklarınız silinsin mi?', message: 'Görev kaydedilmedi.', confirmText: 'Kaydetmeden kapat', danger: true })) return; kapat(); };
  const al = (ad, icerik, tam) => h('label', { class: 'alan' + (tam ? ' tam' : '') }, h('span', {}, ad), icerik), gir = (alan, oz) => h('input', { value: f[alan], oninput: e => { f[alan] = e.target.value; }, id: 'f-' + alan, ...oz });
  const sec = (alan, l, degisti) => h('select', { id: 'f-' + alan, value: f[alan], onchange: e => { f[alan] = e.target.value; degisti?.(); } }, l.map(([k, ad]) => h('option', { value: k }, ad)));
  const birimler = S.sec.birimler.map(b => [b.id, b.ad]), hata = h('p', { class: 'hata-yazi', role: 'alert' }), kisiYer = h('div', { class: 'alan' }), listeYer = h('ul', { class: 'kl' }), notYer = h('div', { class: 'tam not-yer', 'aria-live': 'polite' }), izinYer = h('div', { class: 'tam not-yer', 'aria-live': 'polite', hidden: true });
  const zorunlu = S.sec.ayar.son_tarih, tarih = tarihAlan('Son tarih', son, v => { f.son = v; }, { id: 'f-son', enAz: V.bugun() });
  const yildizla = () => { tarih.classList.toggle('zorunlu', zorunlu === 'hepsi' || (zorunlu === 'baskasi' && f.kime !== S.sec.ben)); };
  const kisiCiz = () => {
    const ekip = S.sec.ekipler.find(e => e.id === f.ekip), uyeler = ekip?.uyeler.length ? ekip.uyeler.map(u => u.key) : null; if (uyeler && !uyeler.includes(f.kime)) f.kime = '';
    const s = kisiSec(f.kime ? S.sec.kisiler.find(k => k.key === f.kime) : null, v => { f.kime = v; notCiz(); yildizla(); }, { bos: 'Seçin', uyeler }); s.id = 'f-kime'; kisiYer.replaceChildren(h('label', { class: 'alan' }, h('span', {}, 'Sorumlu'), s));
  };
  let d;
  const notCiz = () => {
    const k = S.sec.kisiler.find(x => x.key === f.kime), a = S.sec.ayar, r = [], ekip = S.sec.ekipler.find(e => e.id === f.ekip);
    if (ekip && a.ekip_amir && !ekip.uyeler.some(u => u.key === S.sec.ben && u.rol === 'sahip')) r.push('Ekibe görevi yalnız ekip amiri atayabilir. Ekip seçimini kaldırıp görevi doğrudan bir kişiye verebilirsiniz.');
    if (k && k.key !== S.sec.ben && (!k.birim || !ben?.birim || k.birim !== ben.birim) && (a.kabul || (a.kritik_onay && f.oncelik === 'critical'))) r.push(`${k.ad} başka birimden.${a.kabul ? ' Görev “Kabul bekliyor” olarak gider' : ''}${a.kritik_onay && f.oncelik === 'critical' ? `${a.kabul ? ';' : ''} Kritik olduğu için ekip amirinin, ekibi yoksa birim yöneticisinin onayı da istenir` : ''}.`);
    const vekil = k?.izinli && k.izinli.vekil && S.sec.kisiler.find(x => x.key === k.izinli.vekil), uygun = vekil && (!ekip?.uyeler.length || ekip.uyeler.some(u => u.key === vekil.key));
    izinYer.replaceChildren(...(k?.izinli ? [h('p', { class: 'not-serit izinli' }, simge('takvim'), h('span', { class: 'esne' }, `${k.ad} bugün izinli. ${vekil ? 'Vekili: ' + vekil.ad : 'Vekil seçilmemiş'}.`), uygun && dsDugme('ikinci', 'Vekiline ver', null, () => { f.kime = vekil.key; kisiCiz(); window.AidexaSelect?.sweep(); notCiz(); yildizla(); }))] : [])); izinYer.hidden = !k?.izinli;
    notYer.replaceChildren(...r.map(m => h('p', { class: 'not-serit' }, simge('bilgi'), m)));
  };
  const asamaKim = (x, i) => { const s = kisiSec(S.sec.kisiler.find(k => k.key === x.kim) || null, v => { x.kim = v || null; }, { bos: 'Görev sorumlusu', ad: 'Aşama sorumlusu' }); s.id = 'f-ak-' + i; return s; };
  const listeCiz = () => { listeYer.replaceChildren(...f.liste.map((x, i) => h('li', { class: 'kl-r' }, h('input', { type: 'text', class: 'kl-n', value: x.ad, maxlength: '160', 'aria-label': 'Öğe adı', onchange: e => { const v = e.target.value.trim(); if (v) x.ad = v; else listeCiz(); } }), asamaKim(x, i), simgeDugme(x.ad + ': öğeyi sil', 'cop', () => { f.liste.splice(i, 1); listeCiz(); yeni.focus(); }, 'mini')))); if (d?.isConnected) window.AidexaSelect?.sweep(); };
  const yeni = h('input', { type: 'text', id: 'f-yeni', maxlength: '160', placeholder: 'Öğe ekleyin', 'aria-label': 'Yeni öğe', onkeydown: e => { if (e.key === 'Enter') { e.preventDefault(); ekle(); } } });
  const ekle = () => { const v = yeni.value.trim(); if (!v) { bildir('Öğe adı girin', true); return yeni.focus(); } f.liste.push({ ad: v, kim: null }); yeni.value = ''; listeCiz(); yeni.focus(); };
  const yanlis = (m, alan) => { hata.textContent = m; const e = d.querySelector('#f-' + alan); (e?.closest('.ss')?.querySelector('.ss-trigger') || e)?.focus(); };
  const kaydet = async () => {
    hata.textContent = ''; if (yeni.value.trim()) { f.liste.push({ ad: yeni.value.trim(), kim: null }); yeni.value = ''; listeCiz(); }
    if (!f.baslik.trim()) return yanlis('Görev başlığı zorunlu.', 'baslik'); if (!f.birim) return yanlis('Birim seçin.', 'birim'); if (!f.modul) return yanlis('Kategori seçin.', 'modul'); if (!f.kime) return yanlis('Sorumlu kişi seçin.', 'kime');
    if (d.querySelector('#f-son .hatali')) return yanlis('Son tarihi düzeltin.', 'son-0'); if (!f.son && tarih.classList.contains('zorunlu')) return yanlis('Son tarih zorunlu.', 'son-0');
    try {
      await I.olustur({ baslik: f.baslik, kime: f.kime === S.sec.ben ? null : f.kime, aciklama: f.aciklama, birim: f.birim, modul: f.modul, ekip: f.ekip || null, oncelik: f.oncelik, son: f.son, saat: f.saat || null, bitis: f.bitis || null, kaynak: f.kaynak || null, kayit: f.kayit, panoda: f.panoda, asamalar: f.liste.map(({ ad, kim }) => (kim ? { ad, kim } : { ad })) }); kapat();
    } catch (e) { hata.textContent = e.message; }
  };
  const sablon = S.sec.sablonlar.length > 0 && al('Aşama şablonu', h('select', { id: 'f-sablon', onchange: e => { const x = S.sec.sablonlar.find(y => y.id === e.target.value); f.liste = x ? x.adimlar.map(a => ({ ...a })) : []; listeCiz(); } }, h('option', { value: '' }, 'Yok'), S.sec.sablonlar.map(x => h('option', { value: x.id }, x.ad))), true);
  d = h('dialog', { class: 'form', 'data-pd': 'sorar', 'aria-labelledby': 'f-ad', oncancel: e => { e.preventDefault(); if (e.target === d) vazgec(); } }, h('div', { class: 'form-g' }, h('h2', { id: 'f-ad' }, 'Yeni görev'), h('div', { class: 'fg' },
    al('Birim', sec('birim', [...(f.birim ? [] : [['', 'Seçin']]), ...birimler])), al('Kategori (modül)', sec('modul', [['', 'Seçin'], ...S.sec.moduller.map(m => [m.id, m.ad])])),
    al('Ekip (isteğe bağlı)', sec('ekip', [['', 'Tüm personel'], ...S.sec.ekipler.map(e => [e.id, e.ad])], () => { kisiCiz(); notCiz(); })), kisiYer, izinYer, tarih, al('Başlangıç saati', gir('saat', { type: 'time' })), al('Bitiş saati', gir('bitis', { type: 'time' })),
    al('Görev başlığı', gir('baslik', { type: 'text', maxlength: '160' }), true), al('Açıklama', h('textarea', { rows: '3', maxlength: '1000', id: 'f-aciklama', oninput: e => { f.aciklama = e.target.value; } }), true),
    sablon, h('div', { class: 'alan tam', role: 'group', 'aria-label': 'Kontrol listesi' }, h('span', {}, 'Kontrol listesi'), listeYer, h('div', { class: 'satir-ekle' }, yeni, dsDugme('ikinci', 'Ekle', 'arti', ekle))),
    h('label', { class: 'secim cipli tam' }, h('input', { type: 'checkbox', onchange: e => { f.panoda = e.target.checked; } }), simge('igne'), 'Panoda göster (kontrol listesi görev kartlarında görünsün)'),
    al('Öncelik', sec('oncelik', V.ONCELIK, notCiz)), al('Kaynak', sec('kaynak', [['', 'Kendi birimimiz'], ...birimler])), al('Bağlı kayıt', gir('kayit', { type: 'text', maxlength: '60', placeholder: 'Yok' })), notYer), hata,
  h('div', { class: 'ayak' }, dsDugme('ikinci', 'Vazgeç', 'kapat', vazgec), dsDugme('ana', 'Kaydet', 'tik', kaydet))));
  kisiCiz(); yildizla(); document.body.append(d); d.showModal(); window.AidexaSelect?.sweep(); d.querySelector('#f-baslik').focus();
}
