/* EXA-16: ekranlar. Yalnız sunucunun verdiği kayıtlar çizilir; yetkisiz dolap yanıtta hiç yoktur. */
'use strict';
const S = { ekran: '', dolap: 0, klasor: 0, asek: 'yapi', talep: null };
const DUZEY = { oku: 'Salt okunur', tam: 'Tam yetkili' };
const dolap = id => D.dolaplar.find(d => d.id === +id), oda = id => D.odalar.find(o => o.id === +id), talep = id => D.talepler.find(t => t.id === +id);
const yetkisiz = () => bos('arsiv-kilit', 'Bu ekran size açık değil', D.kalite ? 'Dolaba kimin gireceğini o birimin yöneticisi belirler.' : 'Dolap veya oda talebini, birim yöneticisinin talep rolü verdiği kişi açar.', D.kalite ? dug('Kütüphaneye git', 'arrow-right', 'git', 'kutuphane') : '');
const vekilUyari = () => D.vekil.map(v => `<div class="uy">${R('arsiv-kisi')}<div><b>${esc(v.ad)} ${v.izinli ? `${tar(v.bitis)} tarihine kadar izinde.` : `görevini ${tar(v.bitis)} tarihine kadar size devretti.`}</b> Onaylarını vekili olarak siz de verebilirsiniz. Kayıtta ikinizin adı yazar.</div></div>`).join('');
const DURUM = { birim: ['Birim yöneticisinde', 'bekleyen', 'arsiv-saat'], gm: ['Genel müdürde', 'bekleyen', 'arsiv-saat'], dy: ['Doküman yöneticisinde', 'yeni', 'arsiv-saat'], acildi: ['Açıldı', 'tamam', 'arsiv-onay'], ret: ['Reddedildi', 'ret', 'arsiv-ret'] };
const bekNot = s => s.izinli ? s.vekil ? 'bekliyor, izinde; vekili ' + s.vekil : 'bekliyor, izinde; vekili yok' : 'bekliyor';
const onayAdi = o => o.vekil ? `${o.yapan}, ${o.unvan || 'Onaylayan'} vekili (asıl: ${o.asil})` : o.asil;

function talepListe(L) {
  return L.length ? `<ul class="liste">${L.map(t => {
    const [y, c, s] = DURUM[t.durum], b = D.bekleyen.includes(t.id), dy = t.durum === 'dy';
    return `<li>${R(t.tur === 'Oda' ? 'dokuman-oda' : 'arsiv-dolap')}<div><b>${t.tur}: ${esc(t.ad)}</b><small>${esc(t.birim)} · ${esc(t.kisi)} · ${tar(t.tarih)}</small><small>${esc(t.neden)}</small>`
      + t.onaylar.map(o => `<small>${esc(onayAdi(o))}: onayladı, ${tar(o.tarih)}</small>`).join('')
      + (t.sira ? `<small>${t.sira.ad ? `${esc(t.sira.ad)}: ${esc(bekNot(t.sira))}` : 'Onaylayacak kişi İnsan Kaynakları\'nda tanımlı değil'}</small>` : '')
      + (t.ret ? `<small>${esc(t.reddeden)} reddetti. Gerekçe: ${esc(t.ret)}</small>` : '')
      + `</div><div class="dz"><span class="ax-rozet ${c}">${R(s)}${y}</span>${b ? dug(dy ? t.tur + ' aç' : 'Onayla', dy ? 'plus' : 'check', dy ? 'talepac' : 'taleponay', t.id, 'kucuk ana') + dug('Reddet', 'close', 'talepret', t.id, 'kucuk') : ''}</div></li>`;
  }).join('')}</ul>` : bos('arsiv-gelen', 'Talep yok', 'Yeni talepler burada görünür.');
}

const E = {
  genel() {
    if (!D.kalite) return yetkisiz();
    const L = D.talepler.filter(t => D.bekleyen.includes(t.id));
    return bas(R('dokuman-genel-durum'), 'Genel Durum', 'Sizi bekleyen işler ve size açık dolaplar.')
      + `<div class="iki">${kart('Önce bakılacaklar', L.length ? `<ul class="liste">${L.map(t => `<li>${R('arsiv-gelen')}<div><button type="button" class="bag" data-a="git" data-v="talep">${esc(t.ad)}</button><small>${t.tur} talebi ${t.durum === 'dy' ? 'açılmayı' : 'onayınızı'} bekliyor</small></div></li>`).join('')}</ul>` : bos('arsiv-onay', 'Bekleyen iş yok', 'Onayınızı bekleyen talep geldiğinde burada görünür.'))}`
      + kart('Dolaplarınız', D.dolaplar.length ? `<ul class="liste">${D.dolaplar.map(d => `<li>${R('arsiv-dolap')}<div><button type="button" class="bag" data-a="dolap" data-v="${d.id}">${esc(d.ad)}</button><small>${esc(d.birim)} · ${DUZEY[d.duzey]}</small></div></li>`).join('')}</ul>` : bos('arsiv-kilit', 'Size açık dolap yok', 'Dolaba kimin gireceğini o birimin yöneticisi belirler.')) + '</div>';
  },
  kutuphane() {
    if (!D.kalite) return yetkisiz();
    if (S.dolap) return dolapEkrani();
    const b = (p, ic) => bas(R('dokuman-kutuphane'), 'Kütüphane', p) + ic;
    if (!D.dolaplar.length) return b('Yalnız yetkili olduğunuz dolaplar görünür.', bos('arsiv-kilit', 'Size açık dolap yok', 'Dolaba kimin gireceğini o birimin yöneticisi belirler.'));
    return b('Oda, dolap ve klasör sırasıyla ilerleyin. Yalnız yetkili olduğunuz dolaplar görünür.', D.odalar.filter(o => D.dolaplar.some(d => d.oda === o.id)).map(o => `<section class="oda"><div class="bel">${R('dokuman-oda')}<div><h2>${esc(o.ad)}</h2><small>${esc(o.aciklama)}</small></div></div><div class="izgara">${D.dolaplar.filter(d => d.oda === o.id).map(d => `<button type="button" class="kutu" data-a="dolap" data-v="${d.id}">${R('arsiv-dolap')}<span><b>${esc(d.ad)}</b><small>${d.klasorler.length} klasör</small><small>${esc(d.birim)} · ${DUZEY[d.duzey]}</small></span></button>`).join('')}</div></section>`).join(''));
  },
  yetki() {
    if (!D.yetki) return yetkisiz();
    const B = D.yetki.birimler;
    return bas(R('arsiv-kalkan'), 'Birim Yetkileri', 'Biriminizin dolaplarına kimin gireceğini siz belirlersiniz. Yetki yalnız yöneticilere verilir.')
      + (B.map(b => (B.length > 1 ? `<h2>${esc(b.ad)}</h2>` : '')
        + kart('Dolaplar', b.dolaplar.length ? `<ul class="liste">${b.dolaplar.map(d => `<li>${R('arsiv-dolap')}<div><b>${esc(d.ad)}</b>${d.yetkili.map(k => `<small>${esc(k.ad)}: ${DUZEY[k.duzey]}</small>`).join('') || '<small>Henüz kimseye açılmadı</small>'}</div>${dug('Yetkileri düzenle', 'shield-check', 'yetki', d.id, 'kucuk')}</li>`).join('')}</ul>` : bos('arsiv-dolap', 'Biriminizin dolabı yok', 'Yeni dolabı, talep rolü verdiğiniz kişi Benim Sayfam\'dan ister.'))
        + kart('Talep rolü', `<p class="ax-not">Yeni dolap veya oda talebini ${esc(b.ad)} biriminde yalnız bu kişi, Benim Sayfam'dan açar. Talep önce size gelir.</p><div class="alanlar">${alan('Talep rolü olan kişi', sec('talepci', [['', 'Seçilmedi'], ...b.adaylar.map(k => [k.kisi, unvanli(k)])], b.talepci, `data-birim="${b.id}"`))}</div>`)).join('') || bos('arsiv-kalkan', 'Biriminizde dolap ve personel yok', 'Dolap açılınca yetkileri burada belirlersiniz.'));
  },
  talep() {
    if (!D.talepGorur) return yetkisiz();
    const L = D.talepler.filter(t => !t.benim || D.bekleyen.includes(t.id));
    return bas(R('arsiv-gelen'), 'Dolap Talepleri', 'Önce birim yöneticisi, sonra genel müdür onaylar; doküman yöneticisi açar.') + vekilUyari() + kart(`${L.length} talep`, talepListe(L));
  },
  taleplerim() {
    const L = D.talepler.filter(t => t.benim);
    if (!D.talepci.length && !L.length) return yetkisiz();
    return bas(R('arsiv-gelen'), 'Dolap ve Oda Talebi', `${D.talepci.length ? esc(D.talepci.map(b => b.ad).join(', ')) + ' birimi için yeni dolap veya oda isteyin. ' : ''}Önce birim yöneticisi, sonra genel müdür onaylar; doküman yöneticisi açar.`, D.talepci.length ? dug('Yeni talep', 'plus', 'talepyeni', '', 'ana') : '') + kart(`${L.length} talep`, talepListe(L));
  },
  ayar() {
    if (!D.yapi) return yetkisiz();
    return bas(C('gear', 'ayar-simge'), 'Ayarlar ve Tanımlar', 'Oda ve dolaplar, doküman yöneticisi ve onay vekilleri.')
      + `<div class="ax-sekmeler" role="tablist">${[['yapi', 'Oda, dolap ve klasörler', 'folder-outline'], ['vekil', 'Görevliler ve onay vekilleri', 'user-check']].map(t => `<button type="button" role="tab" class="ax-sekme" aria-selected="${S.asek === t[0]}" data-a="asek" data-v="${t[0]}">${C(t[2])}${t[1]}</button>`).join('')}</div>` + AYAR[S.asek]();
  },
};
const AYAR = {
  yapi: () => (D.odalar.map(o => kart(`<span class="bel">${R('dokuman-oda')}<span>${esc(o.ad)}</span></span>`, `<ul class="liste">${D.yapi.dolaplar.filter(d => d.oda === o.id).map(d => `<li>${R('arsiv-dolap')}<div><b>${esc(d.ad)}</b><small>Klasörler: ${d.klasorler.map(k => esc(k.ad)).join(', ')}</small><small>Tipler: ${d.tipler.map(esc).join(', ')}</small><small>Birim: ${esc(d.birim)} · ${d.yoneten ? `Yetkileri ${esc(d.yoneten)} belirler` : 'Birimin yöneticisi tanımlı değil'}</small></div>${dug('Düzenle', 'pencil', 'dolapduz', d.id, 'kucuk')}</li>`).join('') || `<li>${R('arsiv-dolap')}<div>Bu odada dolap yok.</div></li>`}</ul>`, dug('Dolap ekle', 'plus', 'dolapyeni', o.id, 'kucuk'))).join('')
    || kart('Odalar', bos('dokuman-oda', 'Henüz oda yok', 'Önce bir oda ekleyin, sonra dolapları açın.'))) + `<div>${dug('Oda ekle', 'plus', 'odayeni', '', 'ana')}</div>`,
  vekil: () => {
    const y = D.yapi, L = y.izinde;
    return kart('Görevliler', `<ul class="liste"><li>${R('arsiv-kisi')}<div><b>Genel müdür</b><small>${y.gm ? esc(y.gm) : 'İnsan Kaynakları\'nda Genel Müdürlük biriminin yöneticisi tanımlı değil. Talepler bu adımda bekler.'}</small></div></li></ul>`
      + (y.dokyAday ? `<div class="alanlar">${alan('Doküman yöneticisi', sec('doky', [['', 'Seçilmedi'], ...y.dokyAday.map(k => [k.kisi, unvanli(k)])], y.doky))}</div><p class="ax-not">Seçtiğiniz kişinin Kalite yetkisi olmalıdır; yoksa modüle giremez.</p>` : ''))
      + kart('İzindeki onay sahipleri', L.length ? `<ul class="liste">${L.map(k => `<li><span class="ax-avatar">${esc(harf(k.ad))}</span><div><b>${esc(k.ad)}</b><small>${k.unvan ? esc(k.unvan) + ' · ' : ''}${tar(k.bitis)} tarihine kadar izinde</small>${k.vekil ? `<small>Vekili: ${esc(unvanli(k.vekil))}</small>` : ''}</div><span class="ax-rozet ${k.vekil ? 'tamam' : 'ret'}">${R(k.vekil ? 'arsiv-onay' : 'arsiv-geciken')}${k.vekil ? 'Vekili var' : 'Vekili yok'}</span></li>`).join('')}</ul>` : bos('arsiv-onay', 'İzinde onay sahibi yok', 'İzin başlayınca burada görünür.'))
      + `<div class="uy">${R('arsiv-kisi')}<div>İzin ve vekil İnsan Kaynakları'nda belirlenir, burada değiştirilmez. Vekili olmayan kişinin onayları dönene kadar bekler.</div></div>`;
  },
};
function dolapEkrani() {
  const d = dolap(S.dolap); if (!d) return yetkisiz();
  const k = d.klasorler.find(x => x.id === S.klasor);
  return `<div class="yol"><button type="button" class="bag" data-a="git" data-v="kutuphane">Kütüphane</button>${C('chevron-next')}<span>${esc(oda(d.oda).ad)}</span>${C('chevron-next')}<b>${esc(d.ad)}</b></div>`
    + bas(R('arsiv-dolap'), esc(d.ad), `${esc(d.birim)} birimi · ${DUZEY[d.duzey]} · İzin verilen tipler: ${d.tipler.map(esc).join(', ')}`, (d.yetkilerim ? dug('Yetkiler', 'shield-check', 'yetki', d.id) : '') + (d.duzey === 'tam' && !D.salt ? dug('Klasör ekle', 'folder-outline', 'klasoryeni', d.id) : ''))
    + `<div class="izgara">${d.klasorler.map(x => `<button type="button" class="kutu" aria-pressed="${x === k}" data-a="klasor" data-v="${x.id}">${R('arsiv-klasor')}<span><b>${esc(x.ad)}</b><small>Doküman yok</small></span></button>`).join('')}</div>`
    + kart(k ? esc(k.ad) + ' klasörü' : 'Bütün klasörler', bos('arsiv-klasor', 'Bu klasörde doküman yok', 'Doküman ekleme bir sonraki aşamada açılacak.'), k ? dug('Hepsini göster', 'close', 'klasor', '', 'kucuk') : '');
}
