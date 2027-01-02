/* EXA-16, 2. aşama: doküman ekranları. Hangi düğmenin çizileceğini sunucunun verdiği 'eylem' listesi belirler. */
'use strict';
const TUR = { word: ['Word', 'dokuman-word'], excel: ['Excel', 'dokuman-excel'], sunum: ['PowerPoint', 'dokuman-sunum'], pdf: ['PDF', 'dokuman-pdf'], tarama: ['Taranmış doküman', 'dokuman-tarama'], cizim: ['Çizim', 'dokuman-cizim'] };
const ADIM = { calisma: ['Düzeltiliyor', 'bekleyen', 'arsiv-kilit'], taslak: ['Taslak', '', 'dokuman-calisma'], onay: ['Onay bekliyor', 'bekleyen', 'arsiv-saat'], yayin: ['Yayın bekliyor', 'yeni', 'dokuman-yayin'], yayinda: ['Yayında', 'tamam', 'arsiv-onay'] };
const belge = id => D.dokumanlar.find(d => d.id === +id), bekler = () => D.dokumanlar.filter(d => d.sira), elimde = () => D.dokumanlar.filter(d => d.elimde);
const roz = d => { const [y, c, s] = ADIM[d.durum]; return `<span class="ax-rozet ${c}">${R(s)}${y}</span>`; };
const bic = d => R(TUR[d.tur][1]), surumAdi = d => d.yayin ? 'R' + d.yayin.no : 'Yok', gecerli = d => d.gecer ? tar(d.gecer) : 'Süresiz';
const gunu = t => new Date(t).toLocaleDateString('tr-TR', { timeZone: 'Europe/Istanbul', day: '2-digit', month: '2-digit', year: 'numeric' }), saatli = t => new Date(t).toLocaleString('tr-TR', { timeZone: 'Europe/Istanbul', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
const bag = d => `<button type="button" class="bag" data-a="ac" data-v="${d.id}">${esc(d.ad)}</button>`;
const bel = d => `<div class="bel">${bic(d)}<div>${bag(d)}<small>${esc(d.no)} · ${esc(d.tip)} · ${TUR[d.tur][0]}${d.hassas ? ' · Hassas' : ''}${d.ozel ? ' · Kişiye özel' : ''}</small>${d.eksik ? `<span class="ax-rozet bekleyen">${R('arsiv-saat')}Arşiv numarası bekleniyor</span>` : ''}</div></div>`;
const yeniVar = () => !D.salt && D.dolaplar.some(d => d.duzey === 'tam'), yeniDugme = () => yeniVar() ? dug('Yeni doküman', 'plus', 'yeni', '', 'ana') : '';

/* ---- sıralanan ve süzülen tablo */
const SUT = { ad: ['Doküman', d => d.ad, bel], yer: ['Yeri', d => d.dolapAd, d => `${esc(d.dolapAd)}<br><small class="ax-not">${esc(d.klasorAd)}</small>`], tip: ['Tip', d => d.tip, d => esc(d.tip)], surum: ['Sürüm', surumAdi, surumAdi], durum: ['Durum', d => ADIM[d.durum][0], roz],
  gecer: ['Geçerlilik', d => d.gecer || '9', gecerli], sorumlu: ['Sorumlu', d => d.sorumlu, d => esc(d.sorumlu)], kilit: ['Üzerinde çalışan', d => d.calisan, d => esc(d.calisan || 'Yok')] };
const SUZ = ['tip', 'yer', 'durum', 'sorumlu', 'kilit'], tabloAdi = () => S.ekran + (S.dolap || '');
function tablo(L, sut, isl) {
  const a = tabloAdi(), sr = S.sira[a], sz = S.suz[a] || {};
  let G = L.filter(d => Object.entries(sz).every(([k, v]) => !v.length || v.includes(SUT[k][1](d))));
  if (sr) G = [...G].sort((x, y) => String(SUT[sr.k][1](x)).localeCompare(String(SUT[sr.k][1](y)), 'tr', { numeric: true }) * sr.y);
  return `<div class="ax-tablo-alan" tabindex="0" role="region" aria-label="Doküman listesi"><table class="ax-tablo"><thead><tr>${sut.map(k => `<th scope="col" ${sr && sr.k === k ? `aria-sort="${sr.y > 0 ? 'ascending' : 'descending'}"` : ''}><span class="th">${SUT[k][0]}<button type="button" class="thb ${sr && sr.k === k ? 'on' : ''}" data-a="sirala" data-v="${k}" title="Sırala" aria-label="${SUT[k][0]}: sırala">${C('sort', '')}</button>${SUZ.includes(k) ? `<button type="button" class="thb ${(sz[k] || []).length ? 'on' : ''}" data-a="suzac" data-v="${k}" title="Filtrele" aria-label="${SUT[k][0]}: filtrele">${C('filter-funnel', '')}</button>` : ''}</span></th>`).join('')}${isl ? '<th scope="col"><span class="gizli-yazi">İşlemler</span></th>' : ''}</tr></thead><tbody>${G.map(d => `<tr>${sut.map(k => `<td ${k === 'ad' ? '' : `data-l="${SUT[k][0]}"`}><div>${SUT[k][2](d)}</div></td>`).join('')}${isl ? `<td class="sag"><div class="dz">${isl(d)}</div></td>` : ''}</tr>`).join('')}</tbody></table></div>${G.length ? '' : bos('dokuman-arama', 'Eşleşen doküman yok', 'Sütun süzmesini kaldırıp yeniden bakın.', dug('Süzmeyi kaldır', 'close', 'suztemiz'))}`;
}
const tablodaki = () => S.ekran === 'elimde' ? elimde() : S.ekran === 'onay' ? bekler() : D.dokumanlar.filter(d => d.dolap === S.dolap);

/* ---- düğmeler */
const EYLEM = { onayla: ['Onayla', 'check', 'ana'], geri: ['Geri gönder', 'reply', ''], yayinla: ['Yayınla', 'megaphone', 'ana'], ver: ['Geri ver', 'upload', 'ana'], arsivno: ['Arşiv numarasını yaz', 'archive-box', 'ana'], gonder: ['Onaya gönder', 'send', 'ana'], al: ['Düzeltmeye al', 'pencil', ''], kilit: ['Kilidi aç', 'lock-open', ''] };
function eylemler(d, kucuk) { return Object.keys(EYLEM).filter(k => d.eylem.includes(k)).map(k => { const [y, s, t] = EYLEM[k]; return dug(k === 'al' && d.durum === 'taslak' ? 'Yeniden düzelt' : y, s, k, d.id, (kucuk ? 'kucuk ' : '') + (k === 'al' && d.eylem[0] === 'al' ? 'ana' : t)); }).join(''); }
const acDugme = (s, t = '') => (s.acilir ? dug('Görüntüle', 'eye', 'gor', s.id, t) : '') + (s.iner ? dug('İndir', 'download-tray', 'indir', s.id, t) : '');

Object.assign(E, {
  genel() {
    if (!D.kalite) return yetkisiz();
    const Y = D.dokumanlar.filter(d => d.yayin), B = bekler(), e = elimde(), T = D.talepler.filter(t => D.bekleyen.includes(t.id)), A = D.dokumanlar.filter(d => d.ayrilan), N = D.dokumanlar.filter(d => d.eksik && d.elimde), n = B.length + T.length + A.length + N.length;
    const is = (s, ic, p) => `<li>${R(s)}<div>${ic}<small>${esc(p)}</small></div></li>`, g = (r, s, n, b, a, v) => `<button type="button" class="ax-gosterge" data-canli="${r}" data-a="git" data-v="${v}"><span class="ax-gosterge-simge">${R(s)}</span><div><span>${b}</span><b>${n}</b><small>${a}</small></div></button>`;
    return bas(R('dokuman-genel-durum'), 'Genel Durum', 'Size açık dolaplardaki dokümanların bugünkü durumu.', yeniDugme())
      + `<div class="ax-gosterge-alan">${g(3, 'arsiv-onay', Y.length, 'Yayında', 'Okuyabildiğiniz dokümanlar', 'kutuphane')}${g(2, 'arsiv-saat', n, 'Sizi bekleyen', 'Onay, yayın ve diğer işler', B.length || !T.length ? 'onay' : 'talep')}${g(1, 'dokuman-elimde', e.length, 'Üzerinizde', 'Taslak ve düzeltmeler', 'elimde')}</div>`
      + `<div class="iki">${kart('Önce bakılacaklar', n ? `<ul class="liste">${T.map(t => is('arsiv-gelen', `<button type="button" class="bag" data-a="git" data-v="talep">${esc(t.ad)}</button>`, `${t.tur} talebi ${t.durum === 'dy' ? 'açılmayı' : 'onayınızı'} bekliyor`)).join('')}${A.map(d => is('arsiv-kisi', bag(d), d.ayrilan + ' ayrıldı, yeni sorumlu seçin')).join('')}${N.map(d => is('dokuman-tarama', bag(d), 'Arşiv belge numarası yazılmadı, taslakta bekliyor')).join('')}${B.map(d => is(d.durum === 'yayin' ? 'dokuman-yayin' : 'arsiv-saat', bag(d), `${d.durum === 'yayin' ? 'Yayınlamanızı' : 'Onayınızı'} bekliyor · hazırlayan ${d.calisan}`)).join('')}</ul>` : bos('arsiv-onay', 'Bekleyen iş yok', 'Onayınızı bekleyen doküman veya talep geldiğinde burada görünür.'))}`
      + kart('Dosya türüne göre', Y.length ? halka(Y) : bos('dokuman-kutuphane', 'Doküman yok', 'Size açık dolaplarda yayında doküman bulunmuyor.')) + '</div>'
      + `<div class="iki">${kart('Son hareketler', D.sonHareket.length ? `<ul class="liste">${D.sonHareket.map(h => { const d = belge(h.dokuman); return d ? `<li>${bic(d)}<div>${bag(d)}<small>${esc(h.islem)} · ${esc(h.kim)}</small></div><small class="ax-not">${gunu(h.at)}</small></li>` : ''; }).join('')}</ul>` : bos('dokuman-surum', 'Hareket yok', 'Doküman eklenince burada görünür.'))}${kart('Dolaplarınız', dolapOzet(Y), D.dolaplar.length ? dug('Kütüphane', 'arrow-right', 'git', 'kutuphane', 'kucuk') : '')}</div>`;
  },
  elimde() {
    if (!D.kalite) return yetkisiz();
    const L = elimde(); return bas(R('dokuman-elimde'), 'Üzerimdekiler', 'Düzeltmeye aldığınız ve hazırladığınız dokümanlar. Yayındaki sürüm bu sırada herkese açık kalır.') + kart(`${L.length} doküman`, L.length ? tablo(L, ['ad', 'yer', 'durum', 'surum'], d => eylemler(d, 1)) : bos('dokuman-elimde', 'Üzerinizde doküman yok', 'Bir dokümanı düzeltmeye aldığınızda burada görünür.', dug('Kütüphaneye git', 'arrow-right', 'git', 'kutuphane')));
  },
  onay() {
    const L = bekler(); if (!D.kalite && !L.length) return bas(R('arsiv-saat'), 'Onay Bekleyenler', '') + bos('arsiv-onay', 'Sizi bekleyen onay yok', 'Yeni bir doküman geldiğinde bildirim alırsınız.');
    return bas(R('arsiv-saat'), 'Onay Bekleyenler', 'Sırası size gelen onay ve yayın adımları.') + vekilUyari() + kart(`${L.length} doküman`, L.length ? tablo(L, ['ad', 'yer', 'durum', 'kilit'], d => eylemler(d, 1)) : bos('arsiv-onay', 'Sizi bekleyen onay yok', 'Yeni bir doküman geldiğinde bildirim alırsınız.'));
  },
  dokuman() { return dokumanEkrani(); },
});
/* Ortak halka grafik (KAR-061) */
function halka(Y) {
  const s = {}; Y.forEach(d => { s[d.tur] = (s[d.tur] || 0) + 1; }); const L = Object.entries(s).sort((a, b) => b[1] - a[1]), rk = ['#1d63ed', '#f59e0b', '#10b981', '#8b5cf6', '#f4511e', '#0ea5e9']; let x = 0;
  return `<div class="ax-halka"><svg viewBox="0 0 150 150" role="img" aria-label="Dosya türüne göre dağılım, toplam ${Y.length} doküman">${L.map(([, v], i) => { const u = v / Y.length * 377, c = `<circle cx="75" cy="75" r="60" fill="none" stroke="${rk[i]}" stroke-width="24" stroke-dasharray="${Math.max(1, u - (L.length > 1 ? 2 : 0)).toFixed(1)} 377" stroke-dashoffset="${(-x).toFixed(1)}" transform="rotate(-90 75 75)"/>`; x += u; return c; }).join('')}<text x="75" y="83">${Y.length}</text></svg><ul>${L.map(([k, v], i) => `<li><svg viewBox="0 0 10 10" aria-hidden="true"><rect width="10" height="10" rx="2" fill="${rk[i]}"/></svg>${TUR[k][0]}<b>${v}</b></li>`).join('')}</ul></div>`;
}
function dolapOzet(Y) {
  const L = D.dolaplar.map(d => [d, Y.filter(x => x.dolap === d.id).length]).sort((a, b) => b[1] - a[1]), c = Math.max(1, ...L.map(x => x[1]));
  return L.length ? `<ul class="dolaplar">${L.map(([d, n]) => `<li><button type="button" class="bag" data-a="dolap" data-v="${d.id}">${esc(d.ad)}</button><b>${n}</b><svg viewBox="0 0 100 6" preserveAspectRatio="none" aria-hidden="true"><rect width="100" height="6" rx="3" fill="#e8edf2"/><rect width="${n / c * 100}" height="6" rx="3" fill="#1d63ed"/></svg></li>`).join('')}</ul>` : bos('arsiv-kilit', 'Size açık dolap yok', 'Dolaba kimin gireceğini o birimin yöneticisi belirler.');
}

/* ---- doküman sayfası */
function dokumanEkrani() {
  const d = D.dokuman; if (!d || d.id !== S.dok) return bos('arsiv-kilit', 'Bu doküman size açık değil', 'Doküman kaldırılmış, onay sıranız geçmiş ya da yetkiniz değişmiş olabilir.', dug('Listeye dön', 'arrow-left', 'git', ilkEkran()));
  const c = d.calis, A = [['calisma', 'Çalışma kopyası', 'dokuman-elimde'], ['taslak', 'Taslak', 'dokuman-calisma'], ['onay', 'Onay', 'arsiv-saat'], ...(d.onay.kalite || c && c.durum === 'yayin' ? [['yayin', 'Yayınlayan', 'dokuman-yayin']] : []), ['yayinda', 'Yayında', 'arsiv-onay']], si = c ? A.findIndex(a => a[0] === c.durum) : A.length, guncel = d.surumler.find(s => s.durum === 'yayinda');
  return `<div class="yol">${D.kalite && d.dolapAcik ? `<button type="button" class="bag" data-a="git" data-v="kutuphane">Kütüphane</button>${C('chevron-next')}<button type="button" class="bag" data-a="dolap" data-v="${d.dolap}">${esc(d.dolapAd)}</button>` : `<button type="button" class="bag" data-a="git" data-v="${ilkEkran()}">${D.kalite ? 'Dokümantasyon Yönetimi' : 'Benim Sayfam'}</button>${C('chevron-next')}<span>${esc(d.dolapAd)}</span>`}${C('chevron-next')}<span>${esc(d.klasorAd)}</span></div>`
    + bas(bic(d), esc(d.ad), `${esc(d.no)}${d.yayin ? `, R${d.yayin.no} · ${tar(d.yayin.tarih)} tarihinde yayınlandı` : ' · Henüz yayınlanmadı'}`, roz(d) + (d.hassas ? `<span class="ax-rozet ret">${R('arsiv-kalkan')}Hassas</span>` : '') + (d.ozel ? `<span class="ax-rozet yeni">${R('arsiv-kisi')}Kişiye özel</span>` : ''))
    + `<div class="dz">${eylemler(d)}${guncel ? acDugme(guncel) : c ? acDugme(d.surumler.find(s => s.id === c.id)) : ''}</div>`
    + (c && c.durum === 'calisma' ? `<div class="uy sari">${R('arsiv-kilit')}<div><b>${esc(c.kisi)} düzeltiyor.</b> ${tar(c.tarih)} tarihinden beri kilitli; geri verilene kadar başkası düzeltmeye alamaz. ${d.yayin ? `Okuyanlar R${d.yayin.no} sürümünü görür.` : ''}</div></div>` : '')
    + (d.eksik ? `<div class="uy sari">${R('dokuman-tarama')}<div><b>Arşiv belge numarası bekleniyor.</b> Kâğıt aslı Arşiv Yönetimi'ne girip numarası yazılana kadar doküman taslak kalır.</div></div>` : '')
    + (d.ayrilan ? `<div class="uy sari">${R('arsiv-kisi')}<div><b>${esc(d.ayrilan)} ayrıldı.</b> Dokümanın sorumluluğu yöneticisi olarak size geçti. "Sorumluyu değiştir" ile yeni sorumluyu seçin.</div></div>` : '')
    + (c && c.geri ? `<div class="uy kir">${R('arsiv-ret')}<div><b>Geri gönderildi:</b> ${esc(c.geri)}</div></div>` : '')
    + `<ol class="adim" aria-label="Sürüm adımları">${A.map((a, i) => `<li class="${i < si ? 'gec' : i === si ? 'su' : ''}" ${i === si ? 'aria-current="step"' : ''}>${R(a[2])}${a[1]}</li>`).join('')}</ol>`
    + `<div class="ax-sekmeler" role="tablist">${[['genel', 'Bilgiler', 'info'], ['surum', 'Sürümler', 'stack'], ['onay', 'Onay', 'stamp'], ['har', 'Hareketler', 'history']].map(t => `<button type="button" role="tab" class="ax-sekme" aria-selected="${S.sek === t[0]}" data-a="sek" data-v="${t[0]}">${C(t[2])}${t[1]}</button>`).join('')}</div>` + SEKME[S.sek](d, c);
}
const SEKME = {
  genel: (d, c) => `<div class="${d.gorenler ? 'iki' : ''}">${kart('Doküman bilgileri', `<dl class="bilgi"><dt>Numara</dt><dd>${esc(d.no)}</dd><dt>Tip</dt><dd>${esc(d.tip)}</dd><dt>Dosya</dt><dd>${TUR[d.tur][0]}</dd><dt>Yeri</dt><dd>${esc(d.oda)}, ${esc(d.dolapAd)}, ${esc(d.klasorAd)}</dd><dt>Sorumlu</dt><dd>${esc(d.sorumlu || 'Seçilmedi')}</dd><dt>Yöneticisi</dt><dd>${esc(d.yonetici || 'Tanımlı değil')}</dd>${d.tarama || d.arsivNo ? `<dt>Arşiv belge no</dt><dd>${d.arsivNo ? esc(d.arsivNo) + '<br><small class="ax-not">Kâğıt aslın yeri Arşiv Yönetimi\'nde</small>' : 'Yazılmadı'}</dd>` : ''}${d.firma ? `<dt>İlgili firma</dt><dd>${esc(d.firma)}</dd>` : ''}<dt>Geçerlilik</dt><dd>${gecerli(d)}${c && d.yayin && (c.gecer || '') !== (d.gecer || '') ? `<br><small class="ax-not">Hazırlanan sürümde: ${c.gecer ? tar(c.gecer) : 'süresiz'}</small>` : ''}</dd></dl>`, d.eylem.includes('sorumlu') ? dug('Sorumluyu değiştir', 'user-check', 'sorumlu', d.id, 'kucuk') : '')}`
    + (d.gorenler ? kart('Kimler görebilir', `<ul class="liste">${d.gorenler.map(k => `<li><span class="ax-avatar">${esc(harf(k.ad))}</span><div>${esc(k.ad)}<small>${DUZEY[k.duzey]}</small></div></li>`).join('')}</ul><p class="ax-not">${d.ozel ? 'Kişiye özel: dolabı görenlerin tamamı değil, yalnız bu kişiler görür.' : 'Yetki dolaptan gelir; birim yöneticisi belirler.'}</p>`, d.eylem.includes('yetki') ? dug('Yetkiyi daralt', 'shield-check', 'dokyetki', d.id, 'kucuk') : '') : '') + '</div>',
  surum: (d, c) => {
    const Y = d.surumler.filter(s => s.durum === 'yayinda' || s.durum === 'eski'), T = d.surumler.filter(s => !Y.includes(s));
    return kart('Yayınlanan sürümler', Y.length ? `<ul class="liste">${Y.map(s => `<li>${R(s.durum === 'yayinda' ? 'arsiv-onay' : 'dokuman-surum')}<div><b>R${s.no}</b> ${s.durum === 'yayinda' ? '<span class="ax-rozet tamam">Yayında</span>' : '<span class="ax-rozet">Eski sürüm</span>'}<small>${tar(s.tarih)} · ${esc(s.kisi)} yayınladı · ${esc(s.aciklama)}</small></div><div class="dz">${acDugme(s, 'kucuk')}</div></li>`).join('')}</ul>` : bos('dokuman-surum', 'Henüz yayınlanmadı', 'İlk sürüm R0 olarak yayınlanır.'))
      + (c || T.length ? kart('Taslaklar', T.length ? `<ul class="liste">${T.map(s => `<li>${R('dokuman-calisma')}<div><b>R${s.no} ${s.durum === 'calisma' ? 'çalışma kopyası' : s.durum === 'birakildi' ? 'eski taslağı' : 'taslağı'}</b><small>${tar(s.tarih)} · ${esc(s.kisi)}${s.aciklama ? ' · ' + esc(s.aciklama) : ''}${s.durum === 'birakildi' ? ' · saklanıyor' : ''}</small></div><div class="dz">${acDugme(s, 'kucuk')}</div></li>`).join('')}</ul>` : '') : '');
  },
  onay: (d, c) => {
    const o = d.onay, yok = '<span class="ax-not">Tanımlı değil</span>';
    return kart('Onay tanımı: ' + esc(d.tip), `<dl class="bilgi"><dt>Onay sırası</dt><dd>${o.tur}</dd><dt>Onaylayan</dt><dd>${o.tanim.map(esc).join(', ') || (o.kalite ? 'Yalnız genel müdür' : yok)}</dd>${o.kalite ? `<dt>Son onay</dt><dd>${o.gm ? esc(o.gm) + ', Genel Müdür' : yok}</dd>` : ''}<dt>Onay süresi</dt><dd>${o.gun} gün</dd>${o.kalite ? `<dt>Yayınlayan</dt><dd>${o.yayincilar.map(esc).join(', ') || 'Dolabın tam yetkilisi'}</dd>` : ''}</dl>${o.adimlar.length ? `<ul class="liste">${o.adimlar.map(a => `<li>${R(a.yapan ? 'arsiv-onay' : 'arsiv-saat')}<div>${esc(a.yapan ? onayAdi(a) : a.asil)}<small>${a.yapan ? 'Onayladı · ' + tar(a.tarih) : esc(bekNot(a.sira).replace('b', 'B'))}</small></div></li>`).join('')}</ul>` : ''}<p class="ax-not">Buradaki onay AIDEXA içinde kayıtlı onaydır; nitelikli elektronik imza yerine geçmez. Kimse kendi hazırladığı dokümanı onaylamaz veya yayınlamaz; adım önce amirine, o yoksa doküman yöneticisine geçer.</p>`);
  },
  har: d => kart('Kim, ne zaman, ne yaptı', d.hareket.length ? `<ul class="liste">${d.hareket.map(h => `<li><span class="ax-avatar">${esc(harf(h.kim))}</span><div>${esc(h.islem)}<small>${saatli(h.at)} · ${esc(h.kim)}</small></div></li>`).join('')}</ul>` : bos('dokuman-surum', 'Hareket yok', 'Yayınlanan sürümler burada görünür.')),
};

/* ---- Ayarlar ve Tanımlar */
Object.assign(AYAR, {
  tip: () => kart('Doküman tipleri', `<div class="ax-tablo-alan" tabindex="0" role="region" aria-label="Doküman tipleri"><table class="ax-tablo"><thead><tr>${['Tip', 'Kod', 'Adımlar', 'Onay sırası', 'Onaylayan', 'Onay süresi'].map(x => `<th scope="col">${x}</th>`).join('')}<th scope="col"><span class="gizli-yazi">İşlemler</span></th></tr></thead><tbody>${D.yapi.tipler.map(t => `<tr><td><div class="bel">${R(t.simge)}<b>${esc(t.ad)}</b></div></td><td data-l="Kod">${esc(t.kod)}</td><td data-l="Adımlar">${t.kalite ? 'Hazırlayan, onaylayan, genel müdür, yayınlayan' : 'Hazırlayan, onaylayan'}</td><td data-l="Onay sırası">${t.onay_tur}</td><td data-l="Onaylayan"><div>${t.onaylayanlar.map(k => esc(k.ad)).join(', ') || '<span class="ax-rozet bekleyen">Seçilmedi</span>'}</div></td><td data-l="Onay süresi">${t.onay_gun} gün</td><td class="sag">${dug('Düzenle', 'pencil', 'tipduz', t.id, 'kucuk')}</td></tr>`).join('')}</tbody></table></div><p class="ax-not">Onaylayanı seçilmeyen tipte doküman onaya gönderilemez.</p>`, dug('Tip ekle', 'plus', 'tipduz', '', 'kucuk ana')),
  sinir: () => {
    const a = S.ayar = S.ayar || { ...D.yapi.ayar }, g = k => a[k] !== D.yapi.ayar[k] ? ` <span class="ax-rozet yeni">Değişti</span> ${dug('Geri al', 'undo-2', 'ayargeri', k, 'kucuk')}` : '';
    return (D.yukleme ? '' : `<div class="uy sari">${R('arsiv-geciken')}<div><b>Sunucuda virüs taraması kurulu değil.</b> Tarama kurulana kadar dosya eklenemez.</div></div>`)
      + kart('Dosya ve hatırlatma', `<div class="ayar">${R('arsiv-gelen')}<div><b>Dosya sınırı</b>${g('dosya_mb')}<small>Yüklenen bir dosya en fazla kaç MB olabilir</small></div><input class="ax-kutu" type="number" min="1" max="200" value="${a.dosya_mb}" data-sayi="dosya_mb" aria-label="Dosya sınırı, MB"></div><div class="ayar">${R('arsiv-geciken')}<div><b>Onay hatırlatması</b>${g('onay_hatirlat')}<small>Onay süresi geçen kişiye hatırlatma gider</small></div><button type="button" class="ui-switch" role="switch" aria-checked="${a.onay_hatirlat}" aria-label="Onay hatırlatması" data-a="ayarcevir" data-v="onay_hatirlat"></button></div>`) + `<div class="dz">${dug('Kaydet', 'save-disk', 'ayarkaydet', '', 'ana')}</div>`;
  },
});
