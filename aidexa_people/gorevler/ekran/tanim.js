// Ayarlar ve Tanımlar: kurum ayarları. Yalnız portal yöneticisi açar ve değiştirir; yetkiyi sunucu denetler. Gizlilik kurallarını herkes okur.
import * as V from './veri.js';
import { bildir, bosDurum, dsDugme, h, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import { hataGoster } from './islem.js';
import { basHarf, kisiSec } from './liste.js';
import { TUR } from './onay.js';
import { otoPanel } from './otomasyon.js';
import { ekran } from './kopru.js';

const { S, T } = V, ORG = '/organizasyon-yonetimi';
const ROL = [['sahip', 'Sahip (ekip amiri)'], ['icerik', 'İçerik düzenleyici'], ['salt', 'Salt okunur'], ['ozel', 'Özel izinler']];
const ST = [['hepsi', 'Her görevde zorunlu'], ['baskasi', 'Yalnız başkasına verilen görevde zorunlu'], ['istege', 'İsteğe bağlı']];
const KURAL = ['ekip_amir', 'kabul', 'kritik_onay', 'tam_onay'], BANT = ['%100', '%90 – 99', '%80 – 89', '%50 – 79', '%0 – 49'];
const YUZDE = ['#4caf50', '#26c6da', '#7e57c2', '#ef5b3a', '#f2b33d'];
let ara = '', yeniEkip = { ad: '', birim: '' }, yeniSablon = { ad: '', asamalar: '' }, uyeSec = {};

/** Kaydeder ve güncel tanımları okur. ist: () => [yöntem, yol, gövde]; sıradaki istek öncekinin sürümünü görsün diye gövde o anda kurulur. */
let sira = Promise.resolve();
export function yaz(ist, haber = '') {
  const is = async () => {
    try { const [y, yol, g] = ist(); await V.api(y, '/admin/gorevler' + yol, g); await Promise.all([V.ekranYukle(), V.secenekYukle()]); ekran.ciz(); if (haber) bildir(haber); return true; }
    catch (e) { if (e.kod === 403) S.tanim = null; else if (e.kod === 409 || e.kod === 404) await V.ekranYukle().catch(() => {}); ekran.ciz(); if (e.kod !== 403) await hataGoster(e); return false; }
  };
  return (sira = sira.then(is, is));
}
const ayarYaz = (alan, haber) => yaz(() => { const a = S.tanim.ayar; return ['PUT', '/ayarlar', { ...Object.fromEntries(['version', ...KURAL, 'son_tarih', 'gorunurluk_kapsam', 'bitti_oto', 'kapali_bildirim'].map(k => [k, a[k]])), ...alan(a) }]; }, haber);
const onayKutu = (id, ad, acik, degisti) => h('label', { class: 'secim cipli ta-sec' }, h('input', { type: 'checkbox', id: 'ta-' + id, checked: acik, onchange: e => degisti(e.target.checked) }), h('span', {}, ad));
const giris = (metin) => h('p', { class: 'soluk ta-giris' }, metin);
const git = (ad, adres) => h('a', { class: 'ui-btn btn-secondary dg', href: adres }, ad);

/* Organizasyon */
const birimPanel = () => [giris('Birimler, birim türleri, unvanlar ve personel AIDEXA’nın kendi kaydındadır; Görevler bu kaydı okur, kopyasını tutmaz. Ekleme ve değiştirme Organizasyon yönetimi ekranından yapılır. Modüller portal menüsünden gelir.'), h('div', { class: 'dugmeler' }, git('Organizasyon yönetimini aç', ORG))];
function kaynakPanel() {
  const l = S.sec.birimler.filter(b => V.GELEN.includes(b.tur));
  return [giris('“Gelen görevler” listesi, kaynağı Genel Merkez, Şube ya da Temsilcilik olan görevleri gösterir. Bir birimin kaynak sayılması için birim türü bunlardan biri olmalıdır.'),
    l.length ? h('ul', { class: 'ta-liste' }, l.map(b => h('li', {}, h('span', { class: 'esne' }, b.ad), h('span', { class: 'rozet mavi' }, b.tur)))) : h('p', { class: 'soluk' }, 'Kaynak birimi yok.'), h('div', { class: 'dugmeler ta-ust-bosluk' }, git('Birim türlerini düzenle', ORG))];
}
const ekipYaz = (e, alan, haber) => yaz(() => { const g = S.tanim.ekipler.find(x => x.id === e.id) || e, x = { ...g, ...alan(g) }; return ['PUT', '/ekipler/' + x.id, { version: x.version, ad: x.ad, birim: x.birim, aktif: x.aktif, uyeler: x.uyeler.map(u => ({ kim: u.key, rol: u.rol, duzenle: !!u.duzenle })) }]; }, haber);
function ekipKart(e) {
  const uye = u => h('div', { class: 'ta-uye' }, h('span', { class: 'avatar', 'aria-hidden': 'true' }, basHarf(u.ad)), h('span', { class: 'esne' }, u.ad),
    h('select', { id: `ta-r-${e.id}-${u.key.slice(0, 12)}`, 'aria-label': `${u.ad}: ekip rolü`, value: u.rol, onchange: v => ekipYaz(e, g => ({ uyeler: g.uyeler.map(x => (x.key === u.key ? { ...x, rol: v.target.value } : x)) }), 'Rol kaydedildi') }, ROL.map(([k, a]) => h('option', { value: k }, a))),
    u.rol === 'ozel' && h('label', { class: 'secim' }, h('input', { type: 'checkbox', id: `ta-d-${e.id}-${u.key.slice(0, 12)}`, checked: u.duzenle, onchange: v => ekipYaz(e, g => ({ uyeler: g.uyeler.map(x => (x.key === u.key ? { ...x, duzenle: v.target.checked } : x)) }), 'İzin kaydedildi') }), 'Düzenleyebilir'),
    simgeDugme(`${u.ad}: üyeyi çıkar`, 'kapat', () => ekipYaz(e, g => ({ uyeler: g.uyeler.filter(x => x.key !== u.key) }), 'Üye çıkarıldı'), 'mini', { title: 'Üyeyi çıkar', 'data-odak': `ta-x-${e.id}-${u.key.slice(0, 12)}` }));
  const sec = kisiSec(S.sec.kisiler.find(k => k.key === uyeSec[e.id]) || null, v => { uyeSec[e.id] = v; }, { bos: 'Üye seçin', ad: `${e.ad}: eklenecek üye`, haric: e.uyeler.map(u => u.key) }); sec.id = 'ta-u-' + e.id;
  return h('section', { class: 'ta-ekip', 'aria-label': e.ad }, h('div', { class: 'ta-bas' }, h('h3', { class: 'esne' }, e.ad + (e.birim ? ' · ' + V.birimAd(e.birim) : '')), simgeDugme(`${e.ad} ekibini sil`, 'cop', async () => {
    if (await window.AidexaUI.confirm({ title: 'Ekip silinsin mi?', message: `“${e.ad}” listelerden kalkar. Ekibin görevleri ve geçmişi durur.`, confirmText: 'Sil', danger: true })) ekipYaz(e, () => ({ aktif: false }), 'Ekip silindi');
  })), e.uyeler.length ? e.uyeler.map(uye) : h('p', { class: 'soluk' }, 'Üye yok.'), h('div', { class: 'satir-ekle' }, h('div', { class: 'esne' }, sec), dsDugme('ikinci', 'Üye ekle', 'arti', async () => {
    const k = uyeSec[e.id]; if (!k) return bildir('Üye seçin', true); if (await ekipYaz(e, g => ({ uyeler: [...g.uyeler, { key: k, rol: 'salt' }] }), 'Üye eklendi')) { uyeSec[e.id] = ''; ekran.ciz(); }
  })));
}
function ekipPanel() {
  const l = S.tanim.ekipler.filter(e => e.aktif);
  return [giris('Ekip amiri (Sahip) ekibine görev atar, Kritik görevleri onaylar ve ekibin iş yükünün tamamını görür. İçerik düzenleyici ekibin görevlerini düzenler, Salt okunur yalnız görür.'),
    l.length ? l.map(ekipKart) : h('p', { class: 'soluk' }, 'Ekip yok.'),
    h('div', { class: 'ta-yeni' }, h('h3', {}, 'Yeni ekip'), h('div', { class: 'fg' }, h('label', { class: 'alan' }, h('span', {}, 'Ekip adı'), h('input', { type: 'text', id: 'ta-ekip-ad', maxlength: '80', value: yeniEkip.ad, oninput: e => { yeniEkip.ad = e.target.value; } })),
      h('label', { class: 'alan' }, h('span', {}, 'Birim'), h('select', { id: 'ta-ekip-birim', value: yeniEkip.birim, onchange: e => { yeniEkip.birim = e.target.value; } }, [['', 'Birimi yok'], ...S.sec.birimler.map(b => [b.id, b.ad])].map(([k, a]) => h('option', { value: k }, a))))),
    dsDugme('ana', 'Ekip oluştur', 'arti', async () => {
      if (!yeniEkip.ad.trim()) { bildir('Ekip adı girin', true); return document.getElementById('ta-ekip-ad').focus(); }
      if (await ekipYaz({ id: crypto.randomUUID(), version: null, ad: yeniEkip.ad.trim(), birim: yeniEkip.birim || null, aktif: true, uyeler: [] }, () => ({}), 'Ekip oluşturuldu')) { yeniEkip = { ad: '', birim: '' }; ekran.ciz(); }
    }))];
}
const sablonYaz = (s, haber) => yaz(() => ['PUT', '/sablonlar/' + s.id, { version: s.version, ad: s.ad, adimlar: s.adimlar }], haber);
function sablonPanel() {
  const l = S.tanim.sablonlar;
  return [giris('Sık kullanılan aşama dizileri. Her aşamaya bir sorumlu seçebilirsiniz; seçilmezse görevin sorumlusu yapar. Yeni görevde şablon seçilince aşamalar ve sorumluları kendiliğinden eklenir.'),
    l.length ? l.map(s => h('section', { class: 'ta-ekip', 'aria-label': s.ad }, h('div', { class: 'ta-bas' }, h('h3', { class: 'esne' }, s.ad), simgeDugme(`${s.ad} şablonunu sil`, 'cop', async () => {
      if (await window.AidexaUI.confirm({ title: 'Şablon silinsin mi?', message: `“${s.ad}” yeni görevlerde seçilemez. Açılmış görevlerin aşamaları değişmez.`, confirmText: 'Sil', danger: true })) yaz(() => ['DELETE', '/sablonlar/' + s.id, { version: s.version }], 'Şablon silindi');
    })), h('ol', { class: 'ta-asama' }, s.adimlar.map((a, i) => { const sec = kisiSec(S.sec.kisiler.find(k => k.key === a.kim) || null, v => sablonYaz({ ...s, adimlar: s.adimlar.map((x, j) => (j === i ? { ...x, kim: v || null } : x)) }, `Aşama sorumlusu kaydedildi: ${S.sec.kisiler.find(k => k.key === v)?.ad || 'Görev sorumlusu'}`), { bos: 'Görev sorumlusu', ad: `${a.ad} aşamasının sorumlusu` }); sec.id = `ta-s-${s.id}-${i}`; return h('li', {}, h('span', { class: 'soluk' }, `${i + 1}.`), h('span', { class: 'esne' }, a.ad), sec); })))) : h('p', { class: 'soluk' }, 'Şablon yok.'),
    h('div', { class: 'ta-yeni' }, h('label', { class: 'alan' }, h('span', {}, 'Şablon adı'), h('input', { type: 'text', id: 'ta-sb-ad', maxlength: '80', value: yeniSablon.ad, oninput: e => { yeniSablon.ad = e.target.value; } })),
      h('label', { class: 'alan' }, h('span', {}, 'Aşamalar'), h('textarea', { id: 'ta-sb-as', rows: '4', placeholder: 'Her satıra bir aşama yazın', value: yeniSablon.asamalar, oninput: e => { yeniSablon.asamalar = e.target.value; } })),
      dsDugme('ana', 'Şablon ekle', 'arti', async () => {
        const as = yeniSablon.asamalar.split('\n').map(x => x.trim()).filter(Boolean), uyar = (m, id) => { bildir(m, true); document.getElementById(id).focus(); };
        if (!yeniSablon.ad.trim()) return uyar('Şablon adı girin', 'ta-sb-ad'); if (!as.length) return uyar('En az bir aşama girin', 'ta-sb-as');
        if (await sablonYaz({ id: crypto.randomUUID(), version: null, ad: yeniSablon.ad.trim(), adimlar: as.map(ad => ({ ad, kim: null })) }, 'Şablon eklendi')) { yeniSablon = { ad: '', asamalar: '' }; ekran.ciz(); }
      }))];
}

/* Kurallar */
function atamaPanel() {
  const a = S.tanim.ayar, kutu = (k, ad) => onayKutu(k, ad, a[k], v => ayarYaz(() => ({ [k]: v }), 'Kural kaydedildi'));
  return [giris('Ekibe görevi yalnız ekip amiri (ekip rolü “Sahip (ekip amiri)”) atar. Ekip dışında her personel her personele görev verebilir. Aynı birim içinde atama serbesttir.'),
    kutu('ekip_amir', 'Ekibe atamayı yalnız ekip amiri yapabilsin'), kutu('kabul', 'Başka birimden gelen görev “Kabul bekliyor” olarak gitsin; sorumlu kabul etsin ya da gerekçeyle geri çevirsin'),
    kutu('kritik_onay', 'Başka birimden gelen Kritik görev için alıcının ekip amiri, ekibi yoksa birim yöneticisi de onay versin'), kutu('tam_onay', 'Tamamlanan görev, görevi verenin onayından sonra kapansın (“Onay bekliyor”). Kişinin kendine yazdığı görevde onay adımı yoktur.'),
    h('label', { class: 'alan ta-dar' }, h('span', {}, 'Son tarih'), h('select', { id: 'ta-son', value: a.son_tarih, onchange: e => { const v = e.target.value; ayarYaz(() => ({ son_tarih: v }), 'Son tarih kuralı: ' + ST.find(x => x[0] === v)[1]); } }, ST.map(([k, ad]) => h('option', { value: k }, ad)))),
    giris('“Her görevde zorunlu” seçiliyken hızlı eklemede tarih yazılmazsa son tarih bugün olur.')];
}
const bildirimPanel = () => [giris('Hangi olaylarda bildirim gideceğini seçin. Atama ve onay bildirimleri ilgili kişiye; son tarih, gecikme ve Takılı bildirimleri sorumluya ve görevi verene gider. Bildirimler yalnız AIDEXA içindedir.'),
  Object.entries(TUR).map(([k, [ad]]) => onayKutu('b-' + k, ad, !S.tanim.ayar.kapali_bildirim.includes(k), v => ayarYaz(a => ({ kapali_bildirim: v ? a.kapali_bildirim.filter(x => x !== k) : [...a.kapali_bildirim, k] }), v ? `${ad}: açıldı` : `${ad}: kapatıldı`)))];
const bittiPanel = () => [onayKutu('bitti', 'Tamamlanan görev “Bitti” grubuna kendiliğinden geçsin; yeniden açılınca eski grubuna dönsün', S.tanim.ayar.bitti_oto, v => ayarYaz(() => ({ bitti_oto: v }), 'Kural kaydedildi')), giris('Görev “Bitti” grubuna elle taşınırsa tamamlandı sayılır (onay adımı açıksa önce onaya gider).')];
const KVKK = [['Görev görünürlüğü', '“Yalnız ben, sorumlu ve izleyenler” seçilen görevi başkaları görmez.', 'Görev detayı › Görünürlük'], ['Odak kayıtları', 'Pomodoro, alışkanlık ve geri sayım kişiye özeldir; amir ve yönetici göremez, görev geçmişine ve raporlara yazılmaz.', 'Odak ve alışkanlık'],
  ['Kişi başına iş yükü', 'Tablonun tamamını yalnız ekip amiri ekibi için görür; diğer personel yalnız kendi satırını görür.', 'Raporlar, Ekip görevleri'], ['Görev geçmişi', 'Silinmeyen kayıttır; değiştirilemez. Bir görevin geçmişini yalnız o görevi görebilenler okur.', 'Görev detayı › Geçmiş']];
const kvkkPanel = () => [giris('Görevler modülünde kişisel verinin kimlere göründüğünü belirleyen kurallar. Bu kurallar her ekranda geçerlidir.'),
  h('div', { class: 'tablo-kap', tabindex: '0', role: 'region', 'aria-label': 'Gizlilik kuralları', 'data-kay': 'kvkk' }, h('table', { class: 'tablo ta-kvkk' }, h('thead', {}, h('tr', {}, ['Kural', 'Ne yapar', 'Nerede'].map(x => h('th', { scope: 'col' }, x)))), h('tbody', {}, KVKK.map(([a, b, c]) => h('tr', {}, h('th', { scope: 'row' }, a), h('td', {}, b), h('td', { class: 'soluk' }, c))))))];

/* Görünüm */
const renkYaz = (alan, haber) => yaz(() => { const a = S.tanim.ayar, x = { moduller: a.modul_renk, yuzde: a.yuzde_renk }; return ['PUT', '/renkler', { version: a.version, ...x, ...alan(x) }]; }, haber);
const kontrast = c => { const [r, g, b] = [1, 3, 5].map(i => { const v = parseInt(c.slice(i, i + 2), 16) / 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return Math.round(1.05 / (.2126 * r + .7152 * g + .0722 * b + .05) * 10) / 10; };
const renkGir = (id, ad, c, degisti) => { const al = e => { const v = e.target.value.trim().toLowerCase(); if (!/^#[0-9a-f]{6}$/.test(v)) { bildir('Renk #RRGGBB biçiminde olmalı', true); e.target.value = c; return; } if (v !== c) degisti(v); };
  return [h('input', { type: 'color', id: 'ta-c-' + id, value: c, 'aria-label': ad + ' rengi', onchange: al }), h('input', { type: 'text', class: 'ta-kod', id: 'ta-k-' + id, value: c, maxlength: '7', spellcheck: 'false', 'aria-label': ad + ' renk kodu', onchange: al })]; };
const yuzdePanel = () => [giris('Halkanın yüzdesine göre renk seçilir. Pembe kullanılmaz.'), h('ul', { class: 'ta-renk' }, S.tanim.ayar.yuzde_renk.map((c, i) => h('li', {}, h('i', { class: 'ta-halka', '--c': c, 'aria-hidden': 'true' }), h('span', { class: 'esne' }, BANT[i]), renkGir('y' + i, BANT[i], c, v => renkYaz(x => ({ yuzde: x.yuzde.map((y, j) => (j === i ? v : y)) }), `${BANT[i]} rengi değişti`)),
  c === YUZDE[i] ? h('span', { class: 'soluk' }, 'Varsayılan') : dsDugme('ikinci', 'Varsayılan', 'yenile', () => renkYaz(x => ({ yuzde: x.yuzde.map((y, j) => (j === i ? YUZDE[i] : y)) }), `${BANT[i]} rengi varsayılana döndü`), { class: 'kucuk', 'aria-label': `${BANT[i]}: varsayılan renge dön` }))))];
function modulPanel() {
  const say = {}; for (const m of S.sec.moduller) { const c = V.modulRenk(m.id); say[c] = (say[c] || 0) + 1; }
  return [giris('Her modülün rengi sekmelerde, başlıklarda, pano şeritlerinde, matriste ve panelde kullanılır. Renk değişince herkesin ekranında geçerli olur.'),
    h('div', { class: 'dugmeler' }, dsDugme('ikinci', 'Tümünü varsayılana döndür', 'yenile', async () => { if (await window.AidexaUI.confirm({ title: 'Tüm modül renkleri varsayılana dönsün mü?', confirmText: 'Varsayılana döndür' })) renkYaz(() => ({ moduller: {} }), 'Modül renkleri varsayılana döndü'); }, { class: 'kucuk', disabled: !Object.keys(S.tanim.ayar.modul_renk).length })),
    h('ul', { class: 'ta-renk' }, S.sec.moduller.map((m, i) => { const c = V.modulRenk(m.id), k = kontrast(c); return h('li', {}, h('span', { class: 'ta-yuvar', '--c': c, 'aria-hidden': 'true' }, basHarf(m.ad)), h('span', { class: 'esne' }, m.ad, say[c] > 1 && h('small', { class: 'turuncu-yazi' }, 'Aynı renk başka modülde'), k < 4.5 && h('small', { class: 'turuncu-yazi' }, `Düşük kontrast ${String(k).replace('.', ',')}:1`)),
      renkGir('m' + i, m.ad, c, v => renkYaz(x => ({ moduller: { ...x.moduller, [m.id]: v } }), `${m.ad} rengi değişti`)),
      S.tanim.ayar.modul_renk[m.id] ? dsDugme('ikinci', 'Varsayılan', 'yenile', () => renkYaz(x => { const { [m.id]: _, ...kalan } = x.moduller; return { moduller: kalan }; }, `${m.ad} rengi varsayılana döndü`), { class: 'kucuk', 'aria-label': `${m.ad}: varsayılan renge dön` }) : h('span', { class: 'soluk' }, 'Varsayılan')); }))];
}

// [anahtar, grup, ad, simge, açıklama, özet, içerik]
const KUTU = [
  ['birim', 'Organizasyon', 'Birim, modül ve personel', 'birim', 'Birim ve personel kayıtları Organizasyon yönetimi ekranındadır.', () => `${S.sec.birimler.length} birim · ${S.sec.moduller.length} modül · ${S.sec.kisiler.length} kişi`, birimPanel],
  ['kaynak', 'Organizasyon', 'Görev kaynakları', 'gelen', 'Genel Merkez ve temsilciliklerden gelen görevlerin kaynakları.', () => `${S.sec.birimler.filter(b => V.GELEN.includes(b.tur)).length} kaynak`, kaynakPanel],
  ['ekip', 'Organizasyon', 'Ekipler ve roller', 'kisiler', 'Ekip kurun, üyelere rol verin (Sahip, Düzenleyici, Salt okunur).', () => `${S.tanim.ekipler.filter(e => e.aktif).length} ekip`, ekipPanel],
  ['sablon', 'Organizasyon', 'Aşama şablonları', 'gorevler', 'Sık kullanılan aşama dizileri; adım başına sorumlu.', () => `${S.tanim.sablonlar.length} şablon`, sablonPanel],
  ['atama', 'Kurallar', 'Görev atama kuralları', 'kalkan', 'Ekip ataması, kabul ve onay adımları, son tarih kuralı.', () => `${KURAL.filter(k => S.tanim.ayar[k]).length} kural açık`, atamaPanel],
  ['bildirim', 'Kurallar', 'Bildirimler', 'zil', 'Hangi olaylarda bildirim gideceğini seçin.', () => `${Object.keys(TUR).length - S.tanim.ayar.kapali_bildirim.length} tür açık`, bildirimPanel],
  ['bitti', 'Kurallar', 'Bitti grubu', 'tik', 'Tamamlanan görev Bitti grubuna kendiliğinden geçer.', () => (S.tanim.ayar.bitti_oto ? 'Açık' : 'Kapalı'), bittiPanel],
  ['oto', 'Kurallar', 'Otomasyon akışları', 'simsek', 'Tetikleyici, koşul ve işlem kuralları.', () => `${S.tanim.otomasyon.length} kural`, otoPanel],
  ['kvkk', 'Kurallar', 'Gizlilik ve KVKK', 'kilit', 'Görünürlük, kişiye özel kayıtlar ve rapor erişimi.', () => `${KVKK.length} kural`, kvkkPanel],
  ['yuzde', 'Görünüm', 'Yüzde renkleri', 'yuzde', 'Halka grafiklerin yüzdeye göre renkleri.', () => `${BANT.length} aralık`, yuzdePanel],
  ['renk', 'Görünüm', 'Modül renkleri', 'palet', 'Her modülün rengini değiştirin ya da varsayılana döndürün.', () => `${S.sec.moduller.length} renk`, modulPanel],
];
/** Bölümü açar; menü, "Ekipleri yönet" ve kılavuz buradan geçer. */
export const tanimAc = k => { ara = ''; V.tercih({ tanimSekme: k }); return ekran.git({ ekran: 'tanim' }); };
export const tanimSecili = () => (KUTU.some(x => x[0] === T.tanimSekme) ? T.tanimSekme : 'ekip');

export function tanimCiz(kok) {
  if (!S.sec.yonetici) return kok.replaceChildren(h('div', { class: 'baslik' }, h('h1', {}, 'Gizlilik ve KVKK')), h('section', { class: 'kart', 'aria-label': 'Gizlilik kuralları' }, kvkkPanel()));
  const bas = h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Ayarlar ve Tanımlar'), h('p', { class: 'alt-yazi' }, 'Kurum ayarları. Yaptığınız değişiklik herkes için geçerli olur ve kaydı tutulur.')));
  if (!S.tanim) return kok.replaceChildren(bas, h('div', { class: 'kart' }, bosDurum('Yönetici doğrulaması gerekiyor', 'Bu ekran için doğrulama kodunuzla yeniden giriş yapmanız istenir. Doğrulama sayfası yeni sekmede açılır; bitince buraya dönüp yeniden deneyin.'),
    h('div', { class: 'dugmeler orta' }, h('a', { class: 'ui-btn btn-primary dg', href: ORG, target: '_blank', rel: 'noopener' }, 'Doğrulamayı aç'), dsDugme('ikinci', 'Tekrar dene', 'yenile', () => ekran.git({ ekran: 'tanim' })))));
  const q = ara.trim().toLocaleLowerCase('tr'), l = KUTU.filter(x => !q || `${x[1]} ${x[2]} ${x[4]}`.toLocaleLowerCase('tr').includes(q)), s = l.find(x => x[0] === tanimSecili()) || l[0];
  const kutu = ([k, , ad, ico, ac, oz]) => h('button', { type: 'button', class: 'ta-k', 'aria-pressed': String(s?.[0] === k), 'data-odak': 'ta-' + k, onclick: () => { V.tercih({ tanimSekme: k }); ekran.ciz(); const d = document.getElementById('ta-detay'); if (d.getBoundingClientRect().top > innerHeight - 120) d.scrollIntoView({ block: 'start' }); } },
    h('span', { class: 'ta-s', 'aria-hidden': 'true' }, simge(ico)), h('span', { class: 'ta-m' }, h('b', {}, ad), h('span', { class: 'ta-oz' }, oz()), h('span', { class: 'ta-ac' }, ac)));
  kok.replaceChildren(bas, h('div', { class: 'ust-arac' }, h('label', { class: 'arama ta-ara' }, simge('ara'), h('input', { type: 'search', id: 'ta-ara', value: ara, placeholder: 'Ayar ara: renk, onay, ekip…', 'aria-label': 'Ayar ara', oninput: e => { ara = e.target.value; ekran.ciz(); } }))),
    h('div', { role: 'group', 'aria-label': 'Tanım ve ayar bölümleri' }, ['Organizasyon', 'Kurallar', 'Görünüm'].map(g => { const x = l.filter(y => y[1] === g); return x.length ? [h('div', { class: 'ta-grp' }, g), h('div', { class: 'ta-izg' }, x.map(kutu))] : null; })),
    s ? h('section', { class: 'kart ta-detay', id: 'ta-detay', 'aria-label': s[2] }, h('p', { class: 'ta-yol' }, simge(s[3]), s[1], simge('yol'), s[2]), h('h2', {}, s[2]), s[6]()) : h('p', { class: 'soluk bosluk', role: 'status' }, 'Aradığınız ayar bulunamadı.'));
}
