// Görevler ekranının verisi: sunucu bağlantısı, sabitler, süzme, sıralama ve gruplama. Kuralların kendisi sunucudadır.
export const P = '/panel/people-v1';

export class Hata extends Error { constructor(kod, ileti, ad = '') { super(ileti); this.kod = kod; this.ad = ad; } }
let csrf = '';
export async function api(yontem, yol, govde, kapanis = false) {
  let r;
  try { r = await fetch(P + yol, { method: yontem, credentials: 'same-origin', headers: { Accept: 'application/json', ...(govde ? { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf } : {}) }, body: govde && JSON.stringify(govde), keepalive: kapanis }); }
  catch { throw new Hata(0, 'Bağlantı kurulamadı. İnternetinizi denetleyip tekrar deneyin.'); }
  const d = await r.json().catch(() => null);
  if (r.ok && d) return d;
  if (d?.code === 'hazir_degil') throw new Hata(r.status, d.error, d.code);
  throw new Hata(r.status, r.status === 401 ? 'Oturumunuz kapandı. Yeniden giriş yapın.' : (r.status < 500 && d && (d.error || d.message)) || 'İşlem tamamlanamadı. Biraz sonra tekrar deneyin.');
}

export const DURUM = [['new', 'Başlatılmadı', '#8a94a3'], ['doing', 'Devam ediyor', '#e0962b'], ['blocked', 'Takılı', '#d33b3b'], ['review', 'Onay bekliyor', '#c98a00'], ['done', 'Tamamlandı', '#2e9e5b']];
export const durumAd = k => (DURUM.find(x => x[0] === k) || ['', 'Çöp kutusu'])[1];
export const ONCELIK = [['critical', 'Kritik', 'uyari'], ['urgent', 'Acil', 'bilgi'], ['normal', 'Normal', 'nokta'], ['low', 'Düşük', 'asagi-ok']];
export const oncelik = g => (g.oncelik === 'high' ? 'urgent' : g.oncelik); // eski "Yüksek öncelik" kaydı Acil görünür
export const oncelikAd = k => ONCELIK.find(x => x[0] === k)[1];
export const PLAN = [['', 'Yeni atanan', '#8a94a3'], ['bugun', 'Bugün yap', '#1d63ed'], ['hafta', 'Gelecek hafta yap', '#6b4fbb'], ['sonra', 'Sonra yap', '#b26a00']];
export const SIRA = [['son', 'Son tarih'], ['oncelik', 'Öncelik'], ['baslik', 'Başlık'], ['ekleme', 'Eklenme sırası']];
export const GRUPLA = [['durum', 'Durum'], ['sorumlu', 'Sorumlu'], ['birim', 'Birim'], ['modul', 'Modül'], ['oncelik', 'Öncelik'], ['gun', 'Gün'], ['plan', 'Planım'], ['ozel', 'Kendi gruplarım']];
export const TAKVIM = [['yil', 'Yıl'], ['ay', 'Ay'], ['hafta', 'Hafta'], ['gun', 'Gün'], ['gundem', 'Gündem'], ['cokgun', 'Çok günlü'], ['cokhafta', 'Çok haftalık']];
// Takvim rengi: seçilmemişse modülün sırasına göre gelir. Aynı liste kurallar.py'dedir.
export const RENKLER = [['#c7d2fe', 'Lacivert'], ['#fbcfe8', 'Pembe'], ['#bae6fd', 'Mavi'], ['#fde68a', 'Sarı'], ['#ddd6fe', 'Mor'], ['#bbf7d0', 'Yeşil'], ['#fed7aa', 'Turuncu'], ['#e2e8f0', 'Gri']];
export const YINELEME = [['', 'Yinelenmez'], ['gun', 'Günde bir'], ['haftaici', 'Hafta içi'], ['hafta', 'Haftada bir'], ['ay', 'Ayda bir'], ['yil', 'Yılda bir'], ['ozel', 'Özel']], ARALIK = [['gun', 'gün'], ['hafta', 'hafta'], ['ay', 'ay'], ['yil', 'yıl']];
export const yinelemeAd = v => { const [t, n, b] = v.split(':'); return n ? `Her ${n} ${ARALIK.find(x => x[0] === b)[1]} bir` : YINELEME.find(x => x[0] === t)[1]; };
export const DONEM = [['', 'Tümü'], ['bugun', 'Bugün'], ['hafta', 'Bu hafta'], ['ay', 'Bu ay'], ['ileri', 'İlerleyen aylar']];
export const TARIH = [['yok', 'Tarih yok'], ['gec', 'Süresi geçmiş'], ['bugun', 'Bugün'], ['hafta', 'Önümüzdeki 7 gün'], ['ay', 'Bu ay'], ['ileri', 'İlerleyen aylar']];
export const GELEN = ['Genel Merkez', 'Şube', 'Temsilcilik'];
// Süzgeç ölçütleri: [anahtar, ad, simge]
export const SUZGEC = [['atama', 'Atama', 'kisi'], ['oncelik', 'Öncelik', 'uyari'], ['durum', 'Durum', 'tik'], ['son', 'Son tarih', 'takvim'], ['bas', 'Başlangıç tarihi', 'takvim'], ['kutu', 'Birim / modül', 'birim'], ['etiket', 'Etiket', 'etiket'], ['ekip', 'Ekip', 'kisiler'], ['atayan', 'Atayan kişi', 'kisi']];
// KAR-044 modül renkleri; listede olmayan modül sıradaki rengi alır.
const RENK = { 'insan-kaynaklari': '#1d4ed8', 'egitim-ve-kurumsal-yetkinlik-gelistirme': '#be185d', 'isg-yonetimi': '#15803d', 'sosyal-yardim-hizmetleri': '#c2410c', 'giyim-yardimi-ve-magaza-operasyonlari': '#6d28d9', 'mali-isler-bagis-ve-finansal-kontrol': '#0e7490', 'belge-kocan-yonetimi': '#a16207', 'arsiv-yonetimi': '#92400e', 'idari-isler-ve-kurumsal-varlik-yonetimi': '#b91c1c', 'kurumsal-uyum-kalite-ve-denetim': '#475569', 'afet-acil-durum-ve-saglik-operasyonlari': '#4d7c0f' };

const VARSAYILAN = { gorunum: 'liste', sort: 'son', grupla: 'durum', gizliKol: [], ekKol: [], ayir: {}, sekme: {}, sabitListe: [], son: [], kapaliGrup: [], menu: {}, takvim: 'ay', takvimRenk: 'gorev', altKapali: false, tanimSekme: 'ekip', matSekme: '', matSira: {}, panelKart: ['stat', 'yuzde', 'birim', 'yak', 'trend', 'bolum', 'disgelen'], panelSira: ['stat', 'yuzde', 'birim', 'yak', 'gec', 'bana', 'buhafta', 'takili', 'durum', 'oncelik', 'trend', 'bolum', 'disgelen'], panelSekme: '', panelKapali: [], ekipSekme: '' };
// Görünüm seçimleri, son kullanılanlar ve sabitlenen listeler kişinin hesabında saklanır (yalnız kendisi görür); tarayıcıya yazılmaz.
export const T = { ...VARSAYILAN }, SABIT_LISTE_SINIR = 30;
let bekleyen = {}, zamanlayici, yaziliyor = false;
const KIRP = { son: 20, sabitListe: SABIT_LISTE_SINIR, kapaliGrup: -100 };
export function tercih(d) {
  for (const [k, n] of Object.entries(KIRP)) if (d[k]?.length > Math.abs(n)) d[k] = n < 0 ? d[k].slice(n) : d[k].slice(0, n);
  Object.assign(T, d); Object.assign(bekleyen, d); clearTimeout(zamanlayici); zamanlayici = setTimeout(tercihYaz, 400);
}
async function tercihYaz(kapanis = false) {
  if (yaziliyor || !Object.keys(bekleyen).length || !csrf) return; const d = bekleyen; bekleyen = {}; yaziliyor = true;
  try { await api('PATCH', '/gorevler/tercih', d, kapanis); } catch (e) { if (e.kod < 500 && e.kod) console.warn('Görünüm seçimi kaydedilemedi'); else bekleyen = { ...d, ...bekleyen }; } // bağlantı gelince bir sonraki seçimle yeniden gönderilir
  yaziliyor = false; if (!kapanis && Object.keys(bekleyen).some(k => !(k in d))) zamanlayici = setTimeout(tercihYaz, 400);
}
addEventListener('pagehide', () => tercihYaz(true));

const bosSuzgec = () => Object.fromEntries(SUZGEC.map(x => [x[0], []]));
// Ekran prototipteki gibi Panel ile açılır.
export const S = { ekran: 'panel', fil: 'hepsi', tur: '', birim: '', modul: '', lsek: '', donem: '', ara: '', gizle: false, kolSira: null, flt: bosSuzgec(), sec: null, gorevler: new Map(), devami: false, bildirimler: [], ekip: null, rapor: null, rp: { donem: 'ay', bas: null, son: null, kutu: '', kisi: '', hazir: 'faaliyet' }, tanim: null, hedefler: [], etkinlikler: [], odak: null, okunmamis: 0, bFil: '', detay: '', takGun: '', takSec: '', yuklu: {}, ozet: null, toplu: new Set() };
export const suzgecSil = () => { S.flt = bosSuzgec(); };

const gunYaz = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Istanbul' });
export const bugun = () => gunYaz.format(new Date());
export const gunu = t => gunYaz.format(new Date(t)); // zaman damgasının İstanbul günü
export const gunEkle = (t, n) => new Date(Date.parse(t) + n * 864e5).toISOString().slice(0, 10);
export const aySonu = (t = bugun()) => { const [y, m] = t.split('-').map(Number); return new Date(Date.UTC(y, m, 0)).toISOString().slice(0, 10); };
/** Rapor döneminin ilk ve son günü. */
export function aralik(donem, bas, son) {
  const b = bugun(), g = (new Date(Date.parse(b)).getUTCDay() + 6) % 7;
  return donem === 'hafta' ? [gunEkle(b, -g), gunEkle(b, 6 - g)] : donem === '3ay' ? [gunEkle(b, -90), b] : donem === 'ozel' && bas && son ? [bas, son].sort() : [b.slice(0, 7) + '-01', aySonu()];
}
export const tr = t => (t ? t.slice(0, 10).split('-').reverse().join('.') : 'Tarih yok');
export const zaman = t => new Date(t).toLocaleString('tr-TR', { timeZone: 'Europe/Istanbul', dateStyle: 'short', timeStyle: 'short' });
export const gunOnce = t => Math.round((Date.parse(bugun()) - Date.parse(t)) / 864e5) + ' gün önce';
const GUN = ['Pazar', 'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi'], AY = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];
const KISA = ['Paz', 'Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt'];
export const gunKisa = t => KISA[new Date(Date.parse(t)).getUTCDay()];
export const gunAd = t => GUN[new Date(Date.parse(t)).getUTCDay()], ayAd = t => AY[+t.slice(5, 7) - 1];

export const cop = g => g.durum === 'cancelled', bitti = g => g.durum === 'done', acikMi = g => !cop(g) && !bitti(g);
export const gec = g => acikMi(g) && !!g.son && g.son < bugun();
export const acilMi = g => acikMi(g) && (['critical', 'urgent'].includes(oncelik(g)) || g.acil);
export const bekliyor = g => g.kabul === 'bekliyor' || g.amir_onay === 'bekliyor';
export const bugunde = g => g.son === bugun() || g.kisisel.bugun;
export const yapar = (g, islem) => g.yapabilir.includes(islem);
export const biten = g => g.asamalar.filter(a => a.bitti).length;
export const benimMi = k => !!k && k.key === S.sec.ben;
export const verenBen = g => benimMi(g.veren);

const bul = (l, id) => (S.sec[l] || []).find(x => x.id === id);
export const birimAd = id => (id ? bul('birimler', id)?.ad || 'Kapalı birim' : 'Birimi yok');
export const modulAd = id => (id ? bul('moduller', id)?.ad || id : 'Modülü yok');
const YEDEK = Object.values(RENK);
export const modulRenk = id => S.sec.renkler.moduller[id] || modulVarsayilan(id);
export const modulVarsayilan = id => RENK[id] || (id ? YEDEK[moduldeki(id) % YEDEK.length] : '#8a94a3');
const moduldeki = id => Math.max(0, S.sec.moduller.findIndex(x => x.id === id));
export const gorevRenk = g => g.renk || RENKLER[moduldeki(g.modul) % RENKLER.length][0];
export const birimRenk = id => YEDEK[Math.max(0, S.sec.birimler.findIndex(x => x.id === id)) % YEDEK.length];
export const kaynakTur = id => { const t = bul('birimler', id)?.tur || ''; return GELEN.includes(t) ? t : ''; };
export const kutuAd = g => `${birimAd(g.birim)} · ${modulAd(g.modul)}`;
export const ad = k => k?.ad || 'Kayıt yok';
export const ayarla = g => { S.gorevler.set(g.id, g); return g; };
/** İşlem yanıtı: güncel görev ve varsa yinelenen görevin yeni kopyası. */
export const islendi = ({ tekrar, ...g }) => { if (tekrar) ayarla(tekrar); return ayarla(g); };
export const hepsi = () => [...S.gorevler.values()];
export const liste = f => hepsi().filter(g => !cop(g) && !g.arsivde && f(g));

/** Takvim ve matris: arama ve süzgece uyan, arşivde ve çöpte olmayan görevler. */
export const suzulen = () => { const ara = S.ara.trim().toLocaleLowerCase('tr'); return liste(g => suzgecUygun(g) && (!ara || g.baslik.toLocaleLowerCase('tr').includes(ara))); };

export async function yukle(...gorunum) {
  const d = await Promise.all(gorunum.map(x => api('GET', '/gorevler?gorunum=' + x)));
  const ait = { acik: g => acikMi(g) && !g.arsivde, biten: g => bitti(g) && !g.arsivde, arsiv: g => g.arsivde && !cop(g), cop };
  gorunum.forEach((x, i) => { for (const g of hepsi()) if (ait[x](g)) S.gorevler.delete(g.id); S.yuklu[x] = d[i].devami ? 'devami' : 'tam'; });
  d.forEach(x => { x.items.forEach(ayarla); S.okunmamis = x.okunmamis; });
  S.ozet = ['acik', 'biten'].some(x => S.yuklu[x] === 'devami') ? (await api('GET', '/gorevler/ozet')).items : null;
}
/** Birim ve modüle göre sayılar: {kutu, birim, modul, kisa, ad, c, acik, acil, gecikmis, tamam}. Liste 1000 kayıtla kesildiyse tam sayılar sunucudan gelir; süzgeç varken eldeki liste sayılır. */
export function sayim(l) {
  const n = (gs, f) => gs.filter(f).length;
  return S.ozet && !S.ara.trim() && !suzgecSayi() ? modulGrup(S.ozet).map(({ gs: [o], ...x }) => ({ ...x, ...o })) : modulGrup(l).map(({ gs, ...x }) => ({ ...x, acik: n(gs, acikMi), acil: n(gs, acilMi), gecikmis: n(gs, gec), tamam: n(gs, bitti) }));
}
/** Sayımların toplamı ve tamamlanma yüzdesi (p). */
export function topla(l) { const t = { acik: 0, acil: 0, gecikmis: 0, tamam: 0 }; for (const x of l) for (const k in t) t[k] += x[k]; const hepsi_ = t.acik + t.tamam; return { ...t, n: hepsi_, p: hepsi_ ? Math.round(t.tamam / hepsi_ * 100) : 0 }; }
/** Kurum seçenekleri; yüzde renkleri bütün halka ve çubuklara buradan geçer. */
export async function secenekYukle() { S.sec = await api('GET', '/gorevler/secenekler'); S.sec.renkler.yuzde.forEach((c, i) => document.documentElement.style.setProperty('--y' + (5 - i), c)); }
export async function baslat() { csrf = (await api('GET', '/context')).csrf; await secenekYukle(); Object.assign(T, S.sec.tercih); await Promise.all([yukle('acik', 'biten'), etkinlikYukle()]); }
export async function bildirimYukle() { const d = await api('GET', '/gorevler/bildirimler'); S.bildirimler = d.items; S.okunmamis = d.okunmamis; }
export async function etkinlikYukle() { S.etkinlikler = (await api('GET', '/gorevler/etkinlikler')).items; }
// Verisi ayrı uçtan gelen ekranlar: açılırken, yenilenirken ve bir görev değişince okunur.
const EKRAN_VERI = {
  bildirim: bildirimYukle, davet: etkinlikYukle, ekip: async () => { S.ekip = await api('GET', '/gorevler/ekip'); },
  // Yönetici ayarları: yetkiyi sunucu denetler. 403: yetki yok ya da doğrulama kodunun süresi doldu.
  tanim: async () => { if (!S.sec.yonetici) return; try { S.tanim = await api('GET', '/admin/gorevler/tanimlar'); } catch (e) { if (e.kod !== 403) throw e; S.tanim = null; } },
  odak: async () => { S.odak = await api('GET', '/gorevler/odak'); },
  rapor: async () => { const { donem, bas, son, kutu, kisi } = S.rp, [a, b] = aralik(donem, bas, son); S.rapor = await api('GET', '/gorevler/rapor?' + new URLSearchParams({ bas: a, son: b, kutu, kisi })); },
  hedef: async () => { S.hedefler = (await api('GET', '/gorevler/hedefler')).items; S.sec.hedefler = S.hedefler.map(({ id, ad: a }) => ({ id, ad: a })); },
};
export const ekranVerisi = () => S.ekran in EKRAN_VERI, ekranYukle = async () => EKRAN_VERI[S.ekran]?.();

function tarihUygun(t, v) {
  if (v === 'yok') return !t;
  if (!t) return false;
  const b = bugun(); return { gec: t < b, bugun: t === b, hafta: t >= b && t <= gunEkle(b, 7), ay: t >= b && t <= aySonu(), ileri: t > aySonu() }[v];
}
const OLCUT = {
  atama: (g, v) => g.sorumlu?.key === v, oncelik: (g, v) => oncelik(g) === v, durum: (g, v) => g.durum === v, son: (g, v) => tarihUygun(g.son, v), bas: (g, v) => tarihUygun(g.baslangic, v),
  kutu: (g, v) => kutuKey(g) === v, etiket: (g, v) => g.etiketler.includes(v), ekip: (g, v) => g.ekip === v, atayan: (g, v) => g.veren?.key === v,
};
export const kutuKey = g => `${g.birim || ''}/${g.modul}`;
export const suzgecUygun = g => SUZGEC.every(([k]) => !S.flt[k].length || S.flt[k].some(v => OLCUT[k](g, v)));
export const suzgecSayi = () => SUZGEC.reduce((n, [k]) => n + S.flt[k].length, 0);
const tekil = (l, k, a) => [...new Map(l.map(x => [k(x), a(x)])).entries()].sort((x, y) => x[1].localeCompare(y[1], 'tr'));
export function suzgecSecenek(k) {
  const l = hepsi();
  if (k === 'atama') return tekil(l.filter(g => g.sorumlu), g => g.sorumlu.key, g => ad(g.sorumlu));
  if (k === 'atayan') return tekil(l.filter(g => g.veren), g => g.veren.key, g => ad(g.veren));
  if (k === 'oncelik') return ONCELIK; if (k === 'durum') return DURUM; if (k === 'son' || k === 'bas') return TARIH;
  if (k === 'etiket') return [...new Set(l.flatMap(g => g.etiketler))].sort((a, b) => a.localeCompare(b, 'tr')).map(x => [x, x]);
  if (k === 'ekip') return S.sec.ekipler.map(e => [e.id, e.ad]);
  return tekil(l, kutuKey, kutuAd);
}
export const suzgecAd = (k, v) => ({ son: 'Son tarih: ', bas: 'Başlangıç: ' }[k] || '') + (suzgecSecenek(k).find(x => x[0] === v)?.[1] || v);

// Sol menüdeki hazır listeler
export const LISTE = {
  hepsi: ['Tüm görevler', () => true], bugun: ['Bugün', bugunde], acil: ['Acil İşler', acilMi], gecikmis: ['Süresi geçmiş', gec], gelen: ['Gelen görevler', g => !!g.kaynak && (!S.tur || kaynakTur(g.kaynak) === S.tur)],
  onemli: ['Önemli', g => g.acil], planli: ['Planlanan', g => !!g.son], bu: ['Sonraki 7 gün', g => tarihUygun(g.son, 'hafta')], plansiz: ['Planlanmamış', g => !g.son && acikMi(g)], tamam: ['Tamamlananlar', bitti],
  bana: ['Bana atanan', g => g.benim], acik: ['Tamamlanmamış', acikMi], arsiv: ['Arşiv', () => true], cop: ['Çöp kutusu', () => true],
};
const SIRALA = {
  son: (a, b) => (a.son || '9').localeCompare(b.son || '9'), oncelik: (a, b) => onSira(a) - onSira(b), baslik: (a, b) => a.baslik.localeCompare(b.baslik, 'tr'), ekleme: (a, b) => b.olusturma.localeCompare(a.olusturma),
  sorumlu: (a, b) => ad(a.sorumlu).localeCompare(ad(b.sorumlu), 'tr'), durum: (a, b) => duSira(a) - duSira(b), kutu: (a, b) => kutuAd(a).localeCompare(kutuAd(b), 'tr'), etiket: (a, b) => a.etiketler.join().localeCompare(b.etiketler.join(), 'tr'),
};
const onSira = g => ONCELIK.findIndex(x => x[0] === oncelik(g)), duSira = g => DURUM.findIndex(x => x[0] === g.durum);
export const ayirVar = () => ['bugun', 'hepsi', 'acil'].includes(S.fil) && !S.birim;
export const ayirAcik = () => ayirVar() && !!T.ayir[S.fil];

/** Birim sekmesi uygulanmadan önceki liste ve ekranda görünen liste. */
export function gorunen() {
  const ara = S.ara.trim().toLocaleLowerCase('tr'), ait = S.fil === 'arsiv' ? g => g.arsivde && !cop(g) : S.fil === 'cop' ? cop : g => !g.arsivde && !cop(g);
  let l = hepsi().filter(g => ait(g) && LISTE[S.fil][1](g) && suzgecUygun(g) && (!ara || g.baslik.toLocaleLowerCase('tr').includes(ara)) && (!S.birim || (g.birim || '') === S.birim) && (!S.modul || g.modul === S.modul));
  if (S.donem && S.fil === 'hepsi' && !S.birim) l = l.filter(g => tarihUygun(g.son, S.donem));
  if (S.lsek === 'son') l = l.filter(g => T.son.includes(g.id));
  if (S.lsek === 'paylasilan') l = l.filter(g => g.benim && !verenBen(g));
  if (S.lsek === 'kisisel') l = l.filter(g => g.benim && verenBen(g));
  if (S.gizle) l = l.filter(acikMi);
  const k = S.kolSira, f = SIRALA[k ? k.k : T.sort];
  if (S.lsek === 'son' && !k) l.sort((a, b) => T.son.indexOf(a.id) - T.son.indexOf(b.id));
  else l.sort((a, b) => (k ? 0 : (b.acil ? 1 : 0) - (a.acil ? 1 : 0)) || f(a, b) * (k?.yon === 'azalan' ? -1 : 1));
  const s = T.sekme[S.fil] || ''; return { kaynak: l, liste: s && !S.birim ? l.filter(g => kutuKey(g) === s) : l };
}

export function modulGrup(l) {
  const m = new Map(); for (const g of l) { const k = kutuKey(g); if (!m.has(k)) m.set(k, []); m.get(k).push(g); }
  const sira = x => [S.sec.birimler.findIndex(b => b.id === x.birim) >>> 0, S.sec.moduller.findIndex(y => y.id === x.modul) >>> 0], cok = new Set(l.map(g => g.birim)).size > 1;
  return [...m].map(([k, gs]) => ({ k: 'm:' + k, kutu: k, birim: gs[0].birim, modul: gs[0].modul, kisa: gs[0].modul ? modulAd(gs[0].modul) : 'Modülü olmayanlar', ad: cok ? kutuAd(gs[0]) : gs[0].modul ? modulAd(gs[0].modul) : 'Modülü olmayanlar', c: modulRenk(gs[0].modul), gs }))
    .sort((a, b) => { const x = sira(a), y = sira(b); return x[0] - y[0] || x[1] - y[1]; });
}
/** Listedeki gruplar: {k, ad, c, gs}. */
export function gruplar(l, g = T.grupla) {
  if (g === 'durum') return DURUM.map(([k, a, c]) => ({ k: 'd:' + k, ad: a, c, gs: l.filter(x => x.durum === k) }));
  if (g === 'plan') return PLAN.map(([k, a, c]) => ({ k: 'p:' + (k || 'yeni'), ad: a, c, gs: l.filter(x => x.kisisel.plan === k) }));
  if (g === 'modul') return modulGrup(l);
  if (g === 'ozel') return [...S.sec.gruplar.map(o => ({ k: 'ozel:' + o.id, ad: o.ad, c: o.renk, grup: o, gs: l.filter(x => x.kisisel.grup === o.id) })), { k: 'ozel:', ad: 'Grupsuz', c: '#8a94a3', gs: l.filter(x => !S.sec.gruplar.some(o => o.id === x.kisisel.grup)) }];
  const F = { sorumlu: [x => x.sorumlu?.key || '', x => ad(x.sorumlu)], birim: [x => x.birim || '', x => birimAd(x.birim)], oncelik: [oncelik, x => oncelikAd(oncelik(x))], gun: [x => x.son || '', null] }[g], m = new Map();
  for (const x of l) { const k = F[0](x); if (!m.has(k)) m.set(k, []); m.get(k).push(x); }
  let r = [...m];
  if (g === 'oncelik') r.sort((a, b) => onSira(a[1][0]) - onSira(b[1][0]));
  if (g === 'gun') {
    const b = bugun(); r.sort((x, y) => (x[0] || '9').localeCompare(y[0] || '9'));
    return r.map(([d, gs]) => ({ k: 'g:' + d, ad: !d ? 'Tarih yok' : (d === b ? 'Bugün' : d === gunEkle(b, 1) ? 'Yarın' : gunAd(d)) + ' · ' + tr(d), c: d && d < b ? '#dc2626' : '#1d63ed', gs }));
  }
  return r.map(([k, gs]) => ({ k: g + ':' + k, ad: F[1](gs[0]), c: '#1d63ed', gs }));
}
export const yuzde = l => (l.length ? Math.round(l.filter(bitti).length / l.length * 100) : 0);
