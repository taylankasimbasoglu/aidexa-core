/* EXA-16: düğmelerin yaptığı işler. Denetimin asıl yeri sunucudur; sunucunun gerekçesi pencerede gösterilir. */
'use strict';
const ekleDugme = (a, v = '') => dug('Kaydet', 'save-disk', a, v, 'ana');
async function gonder(tur, veri, simge) { const m = await yap(tur, veri, simge); if (m) hata(m); }
function odaPenceresi(t) { S.talep = t || null; pencere('Oda ekle', `<div class="alanlar">${alan('Oda adı', met('ad', t ? t.ad : ''), 'tam')}${alan('Açıklama', met('aciklama', '', 300), 'tam')}</div>`, ekleDugme('odakaydet')); }
function dolapPenceresi(d, odaId, t) {
  const y = D.yapi; S.talep = t || null;
  pencere(d ? 'Dolabı düzenle' : 'Dolap ekle', `<div class="alanlar">${alan('Dolap adı', met('ad', d ? d.ad : t ? t.ad : ''))}${alan('Oda', sec('oda', D.odalar.map(o => [o.id, o.ad]), d ? d.oda : odaId))}${alan('Birim', sec('birim', [['', 'Seçin'], ...y.birimler.map(b => [b.id, b.ad])], d ? d.birimId : t ? t.birimId : '', d || t ? 'disabled' : ''))}<div class="tam"><span class="ax-etiket">İzin verilen doküman tipleri</span><div class="secim">${y.tipler.map(x => kutu('tip', x.ad, d && d.tipId.includes(x.id), x.id)).join('')}</div></div></div><div class="uy">${R('arsiv-kalkan')}<div>Dolaba kimin gireceğini birimin yöneticisi, klasörleri dolabın tam yetkilisi belirler.</div></div>`, ekleDugme('dolapkaydet', d ? d.id : ''));
}
const I = {
  kapat() { kapat(); },
  git(v) { git(v); },
  dolap(v) { Object.assign(S, { ekran: 'kutuphane', dolap: +v, klasor: 0, dok: 0 }); adresYaz(); ciz(1); },
  klasor(v) { S.klasor = S.klasor === +v ? 0 : +v; ciz(); },
  asek(v) { S.asek = v; S.ayar = null; ciz(); },
  tekrar() { basla(); },
  odayeni() { odaPenceresi(); },
  odakaydet() { const ad = al('ad'); if (ad.length < 3) return hata('Oda adı en az 3 karakter olmalı.'); return gonder('oda', { ad, aciklama: al('aciklama'), ...(S.talep ? { talep: S.talep.id } : {}) }, 'dokuman-oda'); },
  dolapyeni(v) { dolapPenceresi(null, +v); },
  dolapduz(v) { dolapPenceresi(D.yapi.dolaplar.find(d => d.id === +v)); },
  dolapkaydet(v) {
    const ad = al('ad'), tipler = secili('tip').map(Number), birim = al('birim'), d = v && D.yapi.dolaplar.find(x => x.id === +v), g = { ad, oda: +al('oda'), tipler };
    if (ad.length < 3) return hata('Dolap adı en az 3 karakter olmalı.'); if (!birim) return hata('Birim seçin.'); if (!tipler.length) return hata('En az bir doküman tipi seçin.');
    return d ? gonder('dolap_degis', { ...g, dolap: d.id, surum: d.surum }, 'arsiv-dolap') : gonder('dolap_ekle', { ...g, birim, ...(S.talep ? { talep: S.talep.id } : {}) }, 'arsiv-dolap');
  },
  klasoryeni(v) { pencere('Klasör ekle', alan('Klasör adı', met('ad')), ekleDugme('klasorkaydet', v)); },
  klasorkaydet(v) { const ad = al('ad'); if (ad.length < 2) return hata('Klasör adı en az 2 karakter olmalı.'); return gonder('klasor', { dolap: +v, ad }, 'arsiv-klasor'); },
  yetki(v) {
    const d = D.yetki.birimler.flatMap(b => b.dolaplar).find(x => x.id === +v); if (!d) return;
    pencere('Yetkiler: ' + esc(d.ad), `<p class="ax-not">Tam yetkili klasör açar, doküman ekler, düzeltir ve arşive alır. Salt okunur yetkili yalnız okur. Listede yalnız yöneticiler vardır; Kalite yetkisi olmayan yönetici dolabı göremez.</p><table class="ax-tablo yetki"><tbody>${D.yetki.yoneticiler.map(k => `<tr><td>${esc(k.ad)}<br><small class="ax-not">${esc(k.unvan)}</small></td><td>${sec('y_' + k.kisi, [['', 'Giremez'], ['oku', 'Salt okunur'], ['tam', 'Tam yetkili']], (d.yetkili.find(x => x.kisi === k.kisi) || {}).duzey || '', `aria-label="${esc(k.ad)} yetkisi"`)}</td></tr>`).join('')}</tbody></table>`, ekleDugme('yetkikaydet', v));
  },
  yetkikaydet(v) {
    const d = D.yetki.birimler.flatMap(b => b.dolaplar).find(x => x.id === +v), yetkiler = {}; D.yetki.yoneticiler.forEach(k => { const z = al('y_' + k.kisi); if (z) yetkiler[k.kisi] = z; });
    if (!Object.values(yetkiler).includes('tam')) return hata('Dolapta en az bir tam yetkili olmalı.'); return gonder('yetki', { dolap: d.id, surum: d.surum, yetkiler }, 'arsiv-kalkan');
  },
  talepyeni() { pencere('Yeni talep', `<div class="alanlar">${alan('Ne isteniyor?', sec('talep_tur', ['Dolap', 'Oda'], 'Dolap'))}${alan('Adı', met('ad'))}${D.talepci.length > 1 ? alan('Birim', sec('birim', D.talepci.map(b => [b.id, b.ad]), D.talepci[0].id), 'tam') : ''}${alan('Neden gerekli?', yazi('neden'), 'tam')}</div>`, dug('Talebi gönder', 'send', 'talepgonder', '', 'ana')); },
  talepgonder() {
    const ad = al('ad'), neden = al('neden'); if (ad.length < 3) return hata('Ad en az 3 karakter olmalı.'); if (neden.length < 5) return hata('Gerekçeyi en az 5 karakterle yazın.');
    return gonder('talep_ac', { birim: D.talepci.length > 1 ? al('birim') : D.talepci[0].id, talep_tur: al('talep_tur'), ad, neden }, 'arsiv-gelen');
  },
  taleponay(v) { return gonder('talep_onay', { talep: +v, durum: talep(v).durum }); },
  talepac(v) {
    const t = talep(v); if (t.tur === 'Oda') return odaPenceresi(t); if (!D.odalar.length) return tost('Önce bir oda ekleyin.', 'dokuman-oda');
    const e = D.yapi.dolaplar.find(d => d.birimId === t.birimId); return dolapPenceresi(null, e ? e.oda : D.odalar[0].id, t);
  },
  talepret(v) { pencere('Talebi reddet', alan('Gerekçe', yazi('neden')), dug('Reddet', 'close', 'talepretkaydet', v, 'ana')); },
  talepretkaydet(v) { const neden = al('neden'); if (neden.length < 5) return hata('Gerekçeyi en az 5 karakterle yazın.'); return gonder('talep_ret', { talep: +v, durum: talep(v).durum, neden }, 'arsiv-ret'); },
};
/* Seçince kaydedilen iki alan: talep rolü ve doküman yöneticisi. Olmazsa önceki seçim geri gelir. */
async function secimKaydet(e) {
  if (e.name === 'talepci') { if (await yapSoyle('talepci', { birim: e.dataset.birim, kisi: e.value || null })) ciz(); }
  else if (e.name === 'doky') { if (!e.value || await yapSoyle('doky', { kisi: e.value })) ciz(); }
}
async function yapSoyle(tur, veri) { const m = await yap(tur, veri, 'arsiv-kisi'); if (m) tost(m, 'arsiv-geciken'); return m; }
