// Kabul ve onay ekranı ile Bildirimler ekranı.
import * as V from './veri.js';
import { bildir, bosDurum, dsDugme, h, kutuKapat, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import * as I from './islem.js';
import { ekran } from './kopru.js';

const { S } = V;
export const rozet = g => {
  const [ad, tur] = V.cop(g) || V.bitti(g) ? [] : g.kabul === 'bekliyor' ? ['Kabul bekliyor', 'bekler'] : g.amir_onay === 'bekliyor' ? ['Amir onayı bekliyor', 'bekler'] : g.durum === 'review' ? ['Onay bekliyor', 'bekler'] : g.donus?.tur === 'tamamlama' ? ['Geri gönderildi', 'red'] : g.donus ? ['Geri çevrildi', 'red'] : [];
  return ad ? h('span', { class: 'rozet ' + tur }, ad) : null;
};
/** Kişinin bu görevde verebileceği yanıt düğmeleri; sunucunun izin verdiği işlemlerden gelir. */
export function yanitDugme(g, yalniz = null) {
  const r = [], var_ = k => V.yapar(g, k) && (!yalniz || yalniz.includes(k));
  if (var_('kabul')) r.push(dsDugme('ana', 'Kabul et', 'tik', () => I.yap(g.id, 'kabul', {}, g.amir_onay === 'bekliyor' ? 'Kabul edildi. Amir onayı bekleniyor' : 'Görev kabul edildi'), { class: 'kucuk' }), dsDugme('ikinci', 'Geri çevir', 'kapat', () => I.kabulRet(g), { class: 'kucuk' }));
  if (var_('amir_onay')) r.push(dsDugme('ana', 'Amir onayı ver', 'tik', () => I.yap(g.id, 'amir_onay', {}, 'Amir onayı verildi'), { class: 'kucuk' }), dsDugme('ikinci', 'Onay verme', 'kapat', () => I.amirRet(g), { class: 'kucuk' }));
  if (var_('onayla')) r.push(dsDugme('ana', 'Onayla ve kapat', 'tik', () => I.onayla(g), { class: 'kucuk' }), dsDugme('ikinci', 'Geri gönder', 'geri', () => I.geriGonder(g), { class: 'kucuk' }));
  return r;
}
const YANIT = ['kabul', 'amir_onay', 'onayla'];
export const onaySayi = () => V.liste(g => YANIT.some(k => V.yapar(g, k))).length;

export function onayCiz(kok) {
  const l = V.liste(() => true), ekibim = g => !g.benim && V.acikMi(g) && g.disaridan && g.amirim;
  const bolumler = [
    ['Tamamlama onayımı bekleyenler', g => V.yapar(g, 'onayla'), 'Onayınızı bekleyen tamamlanmış görev yok.', ['onayla']],
    ['Onaya gönderdiklerim', g => g.durum === 'review' && g.benim && !V.verenBen(g), 'Onay bekleyen göreviniz yok.', []],
    ['Kabulümü bekleyenler', g => V.yapar(g, 'kabul'), 'Kabulünüzü bekleyen görev yok.', ['kabul']],
    ['Amir onayımı bekleyenler', g => V.yapar(g, 'amir_onay'), 'Onayınızı bekleyen görev yok.', ['amir_onay']],
    ['Ekibime başka birimden gelenler', ekibim, 'Ekibinize dışarıdan gelen açık görev yok.', []],
    ['Verdiğim, yanıt bekleyenler', g => V.verenBen(g) && !g.benim && V.bekliyor(g), 'Yanıt bekleyen göreviniz yok.', []],
    ['Geri çevrilenler', g => g.benim && g.donus && g.donus.tur !== 'tamamlama' && V.acikMi(g), 'Geri çevrilen görev yok.', []],
  ];
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Kabul ve onay'), h('p', { class: 'alt-yazi' }, 'Başka birimden gelen görevler kabul adımından geçer. Kritik olanlar alanın ekip amirinin, ekibi yoksa birim yöneticisinin onayını da bekler.'))),
    ...bolumler.map(([ad, f, bos, d]) => {
      const a = l.filter(f);
      return h('section', { class: 'kart', 'aria-label': ad }, h('h2', {}, ad, ' ', h('span', { class: 'soluk' }, String(a.length))), a.length ? a.map(g => h('div', { class: 'onay-satir' }, h('div', { class: 'esne' },
        h('button', { type: 'button', class: 'gorev-ad', 'data-odak': 'o-' + g.id, onclick: () => ekran.detayAc(g.id) }, g.baslik), ' ', rozet(g), h('div', { class: 'soluk' }, `${V.ad(g.veren)} → ${V.ad(g.sorumlu)} · ${V.oncelikAd(V.oncelik(g))} · Son tarih ${V.tr(g.son)}`)), h('span', { class: 'dugmeler' }, yanitDugme(g, d)))) : h('p', { class: 'soluk' }, bos));
    }));
}

/* Bildirimler */
const OLAY_TUR = { tekrar_acilamadi: ['Yinelenen görev', 'yenile'] }; // türünden ayrı ad ve simgeyle görünen bildirim
export const TUR = { atama: ['Görev atandı', 'kisi'], onay: ['Kabul ve onay', 'tik'], yaklasan: ['Son tarihe 1 gün kaldı', 'takvim'], gecikme: ['Süresi geçti', 'saat'], takili: ['Takılı', 'uyari'], asama: ['Aşama sırası', 'katman'], hatirlatici: ['Hatırlatıcı', 'saat'], davet: ['Etkinlik daveti', 'takvim'], otomasyon: ['Otomasyon', 'simsek'] };
function davetMetin(b) {
  const x = `“${b.baslik}”`, k = b.kim || 'Kayıt yok', z = V.tr(b.gun) + (b.saat ? ' ' + b.saat : '');
  return ({ davet: `${k} sizi ${x} etkinliğine davet etti · ${z}`, davet_zaman: `${x} etkinliğinin zamanı değişti: ${z} · yanıtınız yeniden bekleniyor`, davet_yer: `${x} etkinliğinin yeri değişti · ${z}`, davet_iptal: `${x} etkinliği iptal edildi (${k})`, davet_cikarildi: `${x} etkinliğinin katılımcı listesinden çıkarıldınız (${k})` })[b.olay] || `${x} etkinliğinde değişiklik var`;
}
// Adı görülemeyen görevde "görev görevini" yerine "bir görevi" yazılır.
const GIZLI = 'Görme yetkiniz olmayan bir görev', GIZLI_EK = { ni: 'i', nde: 'de', nin: 'in', ne: 'e', '': '' };
function metin(b) {
  const m = tamMetin(b).replace(new RegExp(GIZLI + ' görevi(nin|nde|ni|ne|)'), (_, e) => GIZLI + GIZLI_EK[e]);
  return m.slice(0, 1) + m.slice(1).replace('Görme yetkiniz', 'görme yetkiniz');
}
function tamMetin(b) {
  if (b.tur === 'davet') return davetMetin(b);
  const g = S.gorevler.get(b.gorev), x = b.gorev ? `“${b.baslik}”`  : GIZLI, k = b.kim || 'Kayıt yok', neden = g?.donus ? `: ${g.donus.gerekce}` : '', sorumlu = g && !g.benim ? ` · sorumlu ${V.ad(g.sorumlu)}` : '';
  return ({
    kabul_bekliyor: `${k} size ${x} görevini verdi · kabulünüz bekleniyor`, atandi: `${k} size ${x} görevini verdi`, amir_onayi_bekliyor: `${x} Kritik görevi ${g ? V.ad(g.sorumlu) + ' kişisine' : 'size bağlı birine'} geldi · amir onayınız bekleniyor`,
    tamamlama_onayi_bekliyor: `${k} ${x} görevini tamamladı · onayınız bekleniyor`, tamamlandi: `${k} ${x} görevini tamamladı`, tamamlama_onaylandi: `${x} tamamlama onayı verildi, görev kapandı`, verdigin_kapandi: `Verdiğiniz ${x} görevi tamamlandı${sorumlu}`, geri_gonderildi: `${x} onaylanmadı, geri gönderildi${neden}`,
    kabul_edildi: `${k} ${x} görevini kabul etti`, amir_onayladi: `${x} için amir onayı verildi`, geri_cevrildi: `${x} geri çevrildi (${k})${neden}`, amir_onaylamadi: `${x} için amir onayı verilmedi (${k})${neden}`,
    tekrar_acilamadi: `${x} yinelenen görevinin sıradaki kopyası açılamadı: sorumlusu artık çalışmıyor. Sürmesi gerekiyorsa başka birine yeni görev verin`,
    sira_sizde: `${x} görevinde aşama sırası sizde`, asamalar_bitti: `${x} görevinin tüm aşamaları tamamlandı`, izleyen_eklendi: `${k} sizi ${x} görevine izleyen olarak ekledi`,
    ...Object.fromEntries(V.DURUM.map(([k2, ad]) => ['oto_' + k2, `${x} “${ad}” durumuna geçti`])), oto_yeni: `${x} görevi oluşturuldu`,
    yaklasan: `${x} görevinin son tarihi yarın (${V.tr(b.gun)})`, gecikme: `${x} görevinin süresi doldu (${b.gun ? V.gunOnce(b.gun) : ''})${sorumlu}`, takildi: `${x} Takılı durumda${sorumlu}`, hatirlatici: `Hatırlatıcı: ${b.gorev ? b.baslik : x}`,
  })[b.olay] || `${x} görevinde değişiklik var`;
}
export async function okundu(idler, evet = true) {
  try { S.okunmamis = (await V.api('PUT', '/gorevler/bildirimler', { idler, okundu: evet })).okunmamis; for (const b of S.bildirimler) if (!idler || idler.includes(b.id)) b.okundu = evet; ekran.ciz(); }
  catch (e) { await I.hataGoster(e); }
}
async function bildirimAc(b) { kutuKapat(); if (!b.okundu) await okundu([b.id]); if (b.gorev) return ekran.detayAc(b.gorev); if (b.etkinlik) { if (!S.etkinlikler.some(o => o.id === b.etkinlik)) await V.etkinlikYukle().catch(() => {}); ekran.etkinlikAc(b.etkinlik); } }
export function bildirimSatir(b, kisa = false) {
  const [ad, ico] = OLAY_TUR[b.olay] || TUR[b.tur], govde = [h('span', { class: 'b-ik t-' + b.tur }, simge(ico)), h('span', { class: 'esne' }, h('span', { class: 'b-metin' }, !b.okundu && h('i', { class: 'yeni-nokta', role: 'img', 'aria-label': 'Okunmadı' }), metin(b)), h('small', { class: 'soluk' }, `${ad} · ${V.zaman(b.at)}`))];
  if (kisa) return h('button', { type: 'button', class: 'b-satir' + (b.okundu ? '' : ' okunmadi'), onclick: () => bildirimAc(b) }, govde);
  return h('div', { class: 'b-satir' + (b.okundu ? '' : ' okunmadi') }, govde, h('span', { class: 'dugmeler' }, (b.gorev || b.etkinlik) && dsDugme('ikinci', b.gorev ? 'Göreve git' : 'Etkinliği aç', 'sag', () => bildirimAc(b), { class: 'kucuk', 'data-odak': 'bg-' + b.id }),
    simgeDugme(b.okundu ? 'Okunmadı yap' : 'Okundu say', b.okundu ? 'yenile' : 'tik', () => okundu([b.id], !b.okundu), 'cerceve', { 'data-odak': 'bo-' + b.id })));
}
export function bildirimCiz(kok) {
  const l = S.bildirimler.filter(b => !S.bFil || b.tur === S.bFil), n = S.okunmamis;
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Bildirimler'), h('p', { class: 'alt-yazi' }, `${n} okunmamış bildirim.`)), dsDugme('ikinci', 'Tümünü okundu say', 'tik', async () => { await okundu(null); bildir('Tüm bildirimler okundu sayıldı'); }, { disabled: !n })),
    h('div', { class: 'cipler' }, [['', 'Tümü'], ...Object.entries(TUR).map(([k, v]) => [k, v[0]])].map(([k, ad]) => h('button', { type: 'button', class: 'cip' + (S.bFil === k ? ' on' : ''), 'aria-pressed': String(S.bFil === k), 'data-odak': 'bf-' + k, onclick: () => { S.bFil = k; ekran.ciz(); } }, ad, h('span', { class: 'say' }, String(S.bildirimler.filter(b => !k || b.tur === k).length))))),
    h('div', { class: 'kart sifir' }, l.length ? l.map(b => bildirimSatir(b)) : bosDurum('Bildirim yok')));
}
