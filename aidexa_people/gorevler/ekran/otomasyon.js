// Otomasyon akışları (Tanımlar ve ayarlar içinde). Kurallar sunucuda çalışır: ekrandan yapılan durum değişikliği ya da yeni görev tetikler.
import * as V from './veri.js';
import { bildir, dsDugme, h, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import { kisiSec } from './liste.js';
import { yaz } from './tanim.js';
import { ekran } from './kopru.js';

const { S } = V;
const KURAL = { bildir: 'Sorumluya bildirim gönder', kritik: 'Önceliği Kritik yap', acil: 'Acil İşler listesine ekle' };
const ISLEM = { bildir: 'Sorumluya bildir', izleyen: 'İzleyenleri bildir', kritik: 'Önceliği Kritik yap', acil: 'Acil İşler’e ekle', bugun: 'Sorumlunun Bugün listesine ekle', takip: 'Takip görevi oluştur' };
const TETIK = [['durum', 'Durum değiştiğinde'], ['olustur', 'Görev oluşturulduğunda']], KOSUL = [['', 'Koşul yok'], ['oncelik', 'Öncelik'], ['modul', 'Modül'], ['sorumlu', 'Sorumlu']];
const bos = () => ({ ad: '', tetik: 'durum', durum: 'done', kosul: '', deger: '', dogru: 'bildir', yanlis: '' });
let f = bos(), k = { durum: 'blocked', dogru: 'bildir' };

const ac = o => h('span', { class: 'ta-ac-kap' }, h('button', { type: 'button', role: 'switch', class: 'ui-switch', 'aria-checked': String(o.aktif), 'aria-label': `${o.ad || 'Kural'} açık`, 'data-odak': 'ot-' + o.id, onclick: () => yaz(() => ['PATCH', '/otomasyon/' + o.id, { version: S.tanim.otomasyon.find(x => x.id === o.id).version, aktif: !o.aktif }], o.aktif ? 'Kapatıldı' : 'Açıldı') }), h('span', { class: 'soluk' }, o.aktif ? 'Açık' : 'Kapalı'));
const silDugme = (o, ad, soru) => simgeDugme(ad, 'cop', async () => { if (await window.AidexaUI.confirm({ title: soru, message: 'Kural bundan sonra çalışmaz. Önceden yaptığı değişiklikler durur.', confirmText: 'Sil', danger: true })) yaz(() => ['DELETE', '/otomasyon/' + o.id, { version: o.version }], 'Silindi'); });
const ekle = (x, haber) => yaz(() => ['PUT', '/otomasyon/' + crypto.randomUUID(), { tur: 'akis', ad: '', tetik: 'durum', durum: null, kosul: null, deger: null, yanlis: null, ...x }], haber);
const kuran = o => h('small', { class: 'soluk' }, o.kuran ? `Kuran: ${o.kuran}` : 'Kuranın kaydı yok; kural çalışmaz');
const sec = (id, ad, l, deger, degisti) => h('label', { class: 'alan' }, h('span', {}, ad), h('select', { id, value: deger, onchange: e => degisti(e.target.value) }, l.map(([v, a]) => h('option', { value: v }, a))));
const kosulYazi = o => `Eğer ${KOSUL.find(x => x[0] === o.kosul)[1]} = ${o.kosul === 'oncelik' ? V.oncelikAd(o.deger) : o.kosul === 'modul' ? V.modulAd(o.deger) : S.sec.kisiler.find(x => x.key === o.deger)?.ad || 'Kayıt yok'}`;

function kart(o) {
  const adim = (no, ico, yazi, sinif) => h('div', { class: 'ot-adim' }, h('span', { class: 'ot-s ' + sinif, 'aria-hidden': 'true' }, simge(ico)), h('span', {}, h('b', {}, no), ' ', yazi)), islem = x => (x ? ISLEM[x] : 'İşlem yok');
  return h('section', { class: 'ot-kart', 'aria-label': o.ad }, h('div', { class: 'ta-bas' }, h('div', { class: 'esne' }, h('h3', {}, o.ad), kuran(o)), ac(o), silDugme(o, `${o.ad} akışını sil`, 'Akış silinsin mi?')),
    h('div', { class: 'ot-akis' }, adim('1.', 'yenile', o.tetik === 'durum' ? `Durum değiştiğinde: ${V.durumAd(o.durum)}` : 'Görev oluşturulduğunda', 'tetik'),
      o.kosul ? [adim('2.', 'suzgec', kosulYazi(o), 'kosul'), h('div', { class: 'ot-dal' }, h('span', { class: 'yesil-yazi' }, 'Doğru'), adim('2.1', 'zil', islem(o.dogru), 'dogru'), h('span', { class: 'kirmizi' }, 'Yanlış'), adim('2.2', 'zil', islem(o.yanlis), 'yanlis'))] : adim('2.', 'zil', islem(o.dogru), 'dogru')));
}
function yeniAkis() {
  const al = alan => v => { f[alan] = v; if (alan === 'kosul') f.deger = ''; ekran.ciz(); }, hata = h('p', { class: 'hata-yazi', role: 'alert' }), islem = Object.entries(ISLEM);
  const deger = f.kosul === 'sorumlu' ? h('label', { class: 'alan' }, h('span', {}, 'eşittir'), kisiSec(S.sec.kisiler.find(x => x.key === f.deger) || null, v => { f.deger = v; }, { bos: 'Seçin…' })) : f.kosul && sec('ot-kd', 'eşittir', [['', 'Seçin…'], ...(f.kosul === 'oncelik' ? V.ONCELIK : S.sec.moduller.map(m => [m.id, m.ad]))], f.deger, v => { f.deger = v; });
  return h('div', { class: 'ta-yeni' }, h('h3', {}, 'Yeni akış'), h('div', { class: 'fg' }, h('label', { class: 'alan tam' }, h('span', {}, 'Akış adı'), h('input', { type: 'text', id: 'ot-ad', maxlength: '80', value: f.ad, oninput: e => { f.ad = e.target.value; } })),
    sec('ot-t', '1. Tetikleyici', TETIK, f.tetik, al('tetik')), f.tetik === 'durum' ? sec('ot-td', 'Hangi duruma geçince', V.DURUM, f.durum, al('durum')) : h('div', {}), sec('ot-ka', '2. Eğer (koşul)', KOSUL, f.kosul, al('kosul')), deger || h('div', {}),
    sec('ot-d', f.kosul ? '2.1 Doğruysa işlem' : '2. İşlem', islem, f.dogru, al('dogru')), f.kosul && sec('ot-y', '2.2 Yanlışsa işlem', [['', 'İşlem yok'], ...islem], f.yanlis, al('yanlis'))), hata,
  dsDugme('ana', 'Akışı kaydet', 'arti', async () => {
    if (!f.ad.trim()) { hata.textContent = 'Akış adı girin'; return document.getElementById('ot-ad').focus(); } if (f.kosul && !f.deger) { hata.textContent = 'Koşul değerini seçin'; return; }
    if (await ekle({ ad: f.ad.trim(), tetik: f.tetik, durum: f.tetik === 'durum' ? f.durum : null, kosul: f.kosul || null, deger: f.kosul ? f.deger : null, dogru: f.dogru, yanlis: f.kosul && f.yanlis ? f.yanlis : null }, 'Akış kaydedildi')) { f = bos(); ekran.ciz(); }
  }));
}
export function otoPanel() {
  const kurallar = S.tanim.otomasyon.filter(o => o.tur === 'kural'), akislar = S.tanim.otomasyon.filter(o => o.tur === 'akis');
  return [h('p', { class: 'not-serit' }, simge('bilgi'), 'Kural, kuran kişinin yetkisiyle çalışır: yalnız onun görebildiği görevlerde bildirim gönderir, yalnız düzenleyebildiği görevleri değiştirir. Bir kuralın yaptığı değişiklik başka kuralı çalıştırmaz.'),
    h('h3', {}, 'Otomasyon kuralları'), h('p', { class: 'soluk ta-giris' }, 'Bir görevin durumu değişince kurala göre otomatik işlem yapılır.'),
    kurallar.length ? h('ul', { class: 'ta-liste' }, kurallar.map(o => h('li', {}, h('span', { class: 'esne' }, 'Durum ', h('b', {}, V.durumAd(o.durum)), ` olunca → ${KURAL[o.dogru]} `, kuran(o)), ac(o), silDugme(o, 'Kuralı sil', 'Kural silinsin mi?')))) : h('p', { class: 'soluk' }, 'Kural yok.'),
    h('div', { class: 'satir-ekle ot-kural' }, h('div', { class: 'fg esne' }, sec('ot-kural-d', 'Durum', V.DURUM.map(([v, a]) => [v, a + ' olunca']), k.durum, v => { k.durum = v; }), sec('ot-kural-e', 'İşlem', Object.entries(KURAL), k.dogru, v => { k.dogru = v; })),
      dsDugme('ana', 'Kural ekle', 'arti', () => (S.tanim.otomasyon.some(o => o.tur === 'kural' && o.durum === k.durum && o.dogru === k.dogru && o.kuran === S.sec.kisiler.find(x => x.key === S.sec.ben)?.ad) ? bildir('Bu kural zaten var', true) : ekle({ tur: 'kural', ...k }, 'Kural eklendi')))),
    h('h3', { class: 'ot-h' }, 'Otomasyon akışları (tetikleyici → koşul → işlem)'), h('p', { class: 'soluk ta-giris' }, 'Tetikleyici olunca koşul denetlenir; koşul doğruysa 2.1, yanlışsa 2.2 işlemi yapılır.'), akislar.length ? akislar.map(kart) : h('p', { class: 'soluk' }, 'Akış yok.'), yeniAkis()];
}
