/* Dört dilli aile formu. Personel panelinde de aynı parça açılır (personel dolduruyor, ölçü düzeltme, önizleme). */
'use strict';
(() => {
const { SOZLUK, YENI } = BO;
const BAYRAK = {"tr": "data:image/svg+xml,%3Csvg%20viewBox%3D%220%200%2040%2024%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20role%3D%22img%22%20aria-label%3D%22T%C3%BCrkiye%20bayra%C4%9F%C4%B1%22%3E%3Crect%20width%3D%2240%22%20height%3D%2224%22%20fill%3D%22%23e30a17%22/%3E%3Ccircle%20cx%3D%2217%22%20cy%3D%2212%22%20r%3D%227.1%22%20fill%3D%22%23fff%22/%3E%3Ccircle%20cx%3D%2219.5%22%20cy%3D%2212%22%20r%3D%225.6%22%20fill%3D%22%23e30a17%22/%3E%3Cpolygon%20points%3D%2226%2C7.5%2027%2C10.5%2030.1%2C10.6%2027.6%2C12.5%2028.5%2C15.5%2026%2C13.8%2023.5%2C15.5%2024.4%2C12.5%2021.9%2C10.6%2025%2C10.5%22%20fill%3D%22%23fff%22/%3E%3C/svg%3E", "ar": "data:image/svg+xml,%3Csvg%20viewBox%3D%220%200%2040%2024%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20role%3D%22img%22%20aria-label%3D%22Suudi%20Arabistan%20bayra%C4%9F%C4%B1%22%3E%3Crect%20width%3D%2240%22%20height%3D%2224%22%20fill%3D%22%23006c35%22/%3E%3Ctext%20x%3D%2220%22%20y%3D%2210.8%22%20fill%3D%22white%22%20font-family%3D%22Arial%2Csans-serif%22%20font-size%3D%225.4%22%20text-anchor%3D%22middle%22%3E%D9%84%D8%A7%20%D8%A5%D9%84%D9%87%20%D8%A5%D9%84%D8%A7%20%D8%A7%D9%84%D9%84%D9%87%3C/text%3E%3Cpath%20d%3D%22M9%2017%20L33%2017%20M10%2016.8%20L7.5%2015.9%22%20stroke%3D%22%23fff%22%20stroke-width%3D%221.7%22%20fill%3D%22none%22%20stroke-linecap%3D%22round%22/%3E%3C/svg%3E", "fa": "data:image/svg+xml,%3Csvg%20viewBox%3D%220%200%2040%2024%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20role%3D%22img%22%20aria-label%3D%22%C4%B0ran%20bayra%C4%9F%C4%B1%22%3E%3Crect%20width%3D%2240%22%20height%3D%228%22%20fill%3D%22%23239f40%22/%3E%3Crect%20y%3D%228%22%20width%3D%2240%22%20height%3D%228%22%20fill%3D%22%23fff%22/%3E%3Crect%20y%3D%2216%22%20width%3D%2240%22%20height%3D%228%22%20fill%3D%22%23da0000%22/%3E%3Ctext%20x%3D%2220%22%20y%3D%2214.6%22%20fill%3D%22%23da0000%22%20font-family%3D%22Arial%2Csans-serif%22%20font-size%3D%227.2%22%20font-weight%3D%22bold%22%20text-anchor%3D%22middle%22%3E%D8%A7%D9%84%D9%84%D9%87%3C/text%3E%3C/svg%3E", "so": "data:image/svg+xml,%3Csvg%20viewBox%3D%220%200%2040%2024%22%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20role%3D%22img%22%20aria-label%3D%22Somali%20bayra%C4%9F%C4%B1%22%3E%3Crect%20width%3D%2240%22%20height%3D%2224%22%20fill%3D%22%234189dd%22/%3E%3Cpolygon%20points%3D%2220%2C4.5%2022.3%2C9.4%2027.7%2C10.1%2023.7%2C13.7%2024.8%2C19%2020%2C16.4%2015.2%2C19%2016.3%2C13.7%2012.3%2C10.1%2017.7%2C9.4%22%20fill%3D%22%23fff%22/%3E%3C/svg%3E"};
const DILLER = [['tr', 'Türkçe'], ['ar', 'العربية'], ['fa', 'فارسی'], ['so', 'Soomaali']];
const YAS = { tr: 'yaş', ar: 'سنة', fa: 'سال', so: 'sano' }, NO = { tr: 'numara', ar: 'رقم', fa: 'شماره', so: 'Lambar' };
const YETISKIN = ['XS', 'S', 'M', 'L', 'XL', 'XXL', '3XL', '4XL', '5XL', 'UNKNOWN'];
const COCUK = ['AGE_0_1', 'AGE_1', 'AGE_2', 'AGE_3', 'AGE_4', 'AGE_5', 'AGE_6', 'AGE_7', 'AGE_8', 'AGE_9', 'AGE_10', 'AGE_11', 'AGE_12', 'AGE_13', 'AGE_14', 'AGE_15_16', 'UNKNOWN'];
const dizi = (on, bas, son, adim) => { const r = []; for (let i = bas; i <= son; i += adim) r.push(on + i); return r.concat('UNKNOWN'); };
const ALT = dizi('SIZE_', 26, 56, 2), AYAK = dizi('SHOE_', 17, 47, 1), BEBEK_BEZ = dizi('BABY_DIAPER_', 1, 6, 1);
const IC = ['AGE_2_3', 'AGE_4_5', 'AGE_6_7', 'AGE_8_9', 'AGE_10_11', 'AGE_12_13', 'AGE_14_15', 'XS', 'S', 'M', 'L', 'XL', 'XXL', '3XL', '4XL', 'UNKNOWN'];
const OZEL = ['SLIM_BUILD', 'LARGE_BUILD', 'SPECIAL_SIZE_NEED', 'DISABILITY_CLOTHING_NEED', 'COLOR_REQUIRED', 'EASY_WEAR_REQUIRED'];
const BAKIM = ['SPECIAL_CARE_NONE', 'DISABLED', 'BEDRIDDEN', 'SPECIAL_CARE_OTHER'];
const UYRUK = ['TURKEY', 'SYRIA', 'IRAQ', 'IRAN', 'AFGHANISTAN', 'SOMALIA', 'OTHER'];
const YIL = new Date().getFullYear();
const bosFert = () => ({ ad: '', cins: '', yil: '', ust: '', alt: '', ayak: '', ic: '', montFarkli: false, mont: '', bakim: 'SPECIAL_CARE_NONE', bezKul: '', hBez: '', bBez: '', ozel: [], not: '' });
const yasi = m => /^\d{4}$/.test(m.yil) && +m.yil >= 1900 && +m.yil <= YIL ? YIL - +m.yil : null;

class AileFormu extends BO.Taban {
  constructor(p) {
    super(p);
    this.state = this.ilk(p || {});
  }
  ilk(p) {
    const a = p.aile || {}, ek = p.ek || {};
    const f = p.baslangic && p.baslangic.length ? p.baslangic.map(m => ({ ...bosFert(), ...m })) : [{ ...bosFert(), ad: a.ad }];
    return { dil: null, adim: p.duzelt ? 1 : 0, sayi: p.baslangic ? String(f.length) : '', f, adresFarkli: false, il: '', ilce: '', mah: '', uyruk: ek.uyruk || '', diger: ek.diger || '', altTel: ek.altTel || '', nokta: a.nokta || '', onay: false, riza: false, rizaIste: false, rizaSilindi: false, neden: '', dene: false, bitti: false, fis: '', gidiyor: false, hata: '', kayitli: false, ...(p.kayitli || {}) };
  }
  // Yarım kalan form ailenin kendi telefonunda saklanır; gönderilince silinir (form-ac.js).
  componentDidMount() {
    if (!this.props.onTaslak) return;
    this.sakla = () => {
      const { adim, sayi, f, adresFarkli, il, ilce, mah, uyruk, diger, altTel, nokta, dil, bitti } = this.state; if (bitti || !adim) return;
      const y = JSON.stringify({ adim, sayi, f, adresFarkli, il, ilce, mah, uyruk, diger, altTel, nokta, dil });
      if (y !== this.son && this.props.onTaslak(y)) { this.son = y; this.setState({ kayitli: true }); }
    };
    this.saat = setInterval(this.sakla, (this.props.taslak || 25) * 1000); this.gizli = () => { if (document.hidden) this.sakla(); }; document.addEventListener('visibilitychange', this.gizli); addEventListener('pagehide', this.sakla);
  }
  componentWillUnmount() { clearInterval(this.saat); if (this.gizli) { document.removeEventListener('visibilitychange', this.gizli); removeEventListener('pagehide', this.sakla); } }
  dilKodu() { return this.state.dil || this.props.dilSecimi || 'tr'; }
  sec(k) {
    const l = this.dilKodu(), o = SOZLUK.O[l] || {}, ek = (this.props.sozlukEk || {})['O:' + k];
    if (ek) return ek[l];
    if (!k) return '—';
    let m;
    if ((m = k.match(/^AGE_(\d+)(?:_(\d+))?$/))) return m[1] + (m[2] ? '-' + m[2] : '') + ' ' + YAS[l];
    if ((m = k.match(/^(?:SIZE|SHOE)_(\d+)$/))) return m[1];
    if ((m = k.match(/^BABY_DIAPER_(\d)$/))) return l === 'tr' ? m[1] + ' numara' : NO[l] + ' ' + m[1];
    return o[k] || SOZLUK.O.tr[k] || k;
  }
  grup(m) {
    const y = yasi(m); if (y === null) return '';
    const k = m.cins === 'FEMALE';
    return y <= 2 ? 'BABY' : y <= 12 ? 'CHILD' : y <= 17 ? 'YOUNG' : y >= 60 ? (k ? 'ELDERLY_WOMAN' : 'ELDERLY_MAN') : (k ? 'ADULT_WOMAN' : 'ADULT_MAN');
  }
  renderVals() {
    const s = this.state, p = this.props, dil = this.dilKodu(), t = { ...SOZLUK.T.tr, ...SOZLUK.T[dil], ...YENI[dil] };
    Object.entries(p.sozlukEk || {}).forEach(([k, v]) => { if (k[0] !== 'O') t[k.slice(2)] = v[dil]; });
    const bl = (k, l, v) => { const x = (p.bedenler && p.bedenler[k]) || l; return !v || x.includes(v) ? x : [v, ...x]; };
    const aile = p.aile || {}, noktaAile = !!p.noktaAile, ic = !!p.icGiyim, noktalar = p.noktalar || [];
    if (p.kurum && !p.kurum.includes('Akdeniz')) t.kurum = 'Deniz Feneri Derneği – ' + p.kurum;
    const durum = p.durum || 'acik', kapali = durum !== 'acik' && !s.bitti, son = s.f.length + 2, on = 'af' + String(aile.no).replace(/\W/g, '');
    const kur = d => this.setState(d), op = l => l.map(k => ({ k, t: this.sec(k) }));
    const alan = (id, e, v, yaz, x) => ({ id: on + id, e, v, s: ev => yaz(ev.target.value), z: true, etiketli: true, secim: false, yazi: false, cok: false, isaret: false, o: [], y: '', h: false, hm: t.zorunlu, mod: 'text', uz: 100, sabit: false, ...x });
    let alanlar = [];

    if (s.adim === 1) {
      if (s.adresFarkli) alanlar.push(...[['il', t.currentCity], ['ilce', t.currentDistrict], ['mah', t.currentNeighborhood]].map(([k, e]) => alan(k, e, s[k], v => kur({ [k]: v }), { yazi: true, eksik: !s[k].trim() })));
      alanlar.push(alan('uyruk', t.nationality, s.uyruk, v => kur({ uyruk: v }), { secim: true, z: false, o: op(UYRUK) }));
      if (s.uyruk === 'OTHER') alanlar.push(alan('diger', t.otherNation, s.diger, v => kur({ diger: v }), { yazi: true, z: false }));
      alanlar.push(alan('tel2', t.alternativePhone, s.altTel, v => kur({ altTel: v }), { yazi: true, z: false, mod: 'tel', uz: 30 }));
      alanlar.push(alan('sayi', t.memberCount, s.sayi, v => {
        const n = +v || 1, f = s.f.slice(0, n); while (f.length < n) f.push(bosFert()); kur({ sayi: v, f });
      }, { secim: true, o: Array.from({ length: Math.max(p.azami || 15, s.f.length) }, (_, i) => ({ k: String(i + 1), t: String(i + 1) })), y: t.householdCountGuide, eksik: !s.sayi, hm: t.householdCountMissing }));
    }
    const fi = s.adim - 2, fertte = s.adim >= 2 && s.adim < son;
    if (fertte) {
      const m = s.f[fi], y = yasi(m), genc = y !== null && y <= 17, yaz = k => v => {
        const f = s.f.slice(), yeni = { ...m, [k]: v };
        if (k === 'yil') { const y2 = yasi(yeni); if (y2 !== null && (y2 <= 17) !== genc) { yeni.ust = ''; yeni.alt = ''; yeni.mont = ''; } if (y2 !== null && y2 > 2) yeni.bBez = ''; }
        if (k === 'bakim' && v === 'SPECIAL_CARE_NONE') { yeni.bezKul = ''; yeni.hBez = ''; }
        f[fi] = yeni; kur({ f });
      };
      const A = (k, e, x) => alan(k + fi, e, m[k], yaz(k), { eksik: !m[k], ...x });
      alanlar = [
        A('ad', t.name, { yazi: true, sabit: fi === 0, eksik: m.ad.trim().length < 3, hm: t.nameShort, uz: 120 }),
        A('cins', t.gender, { secim: true, o: op(['FEMALE', 'MALE']) }),
        A('yil', t.birthYear, { yazi: true, mod: 'numeric', uz: 4, eksik: y === null, hm: t.yalnizYil, y: y === null ? t.yalnizYil : t.age + ': ' + y + ' / ' + this.sec(this.grup(m)) }),
        A('ust', t.upper, { secim: true, o: op(genc ? bl('upperChild', COCUK, m.ust) : bl('upperAdult', YETISKIN, m.ust)) }),
        A('alt', t.lower, { secim: true, o: op(genc ? bl('lowerChild', COCUK, m.alt) : bl('lowerAdult', ALT, m.alt)) })
      ];
      if (ic) alanlar.push(A('ic', t.underwear, { secim: true, o: op(bl('underwear', IC, m.ic)) }));
      alanlar.push(A('ayak', t.shoe, { secim: true, o: op(bl('shoe', AYAK, m.ayak)) }));
      alanlar.push(alan('mf' + fi, t.differentCoat, m.montFarkli, null, { isaret: true, etiketli: false, z: false, ck: e => yaz('montFarkli')(e.target.checked) }));
      if (m.montFarkli) alanlar.push(A('mont', t.coat, { secim: true, o: op(genc ? bl('coatChild', COCUK, m.mont) : bl('coatAdult', YETISKIN, m.mont)) }));
      if (y !== null && y <= 2) alanlar.push(A('bBez', t.babyDiaper, { secim: true, o: op(bl('babyDiaper', BEBEK_BEZ, m.bBez)) }));
      alanlar.push(A('bakim', t.specialCare, { secim: true, o: op(BAKIM) }));
      if (m.bakim && m.bakim !== 'SPECIAL_CARE_NONE') {
        alanlar.push(A('bezKul', t.patientDiaperUse, { secim: true, o: [{ k: 'YES', t: t.yes }, { k: 'NO', t: t.no }] }));
        if (m.bezKul === 'YES') alanlar.push(A('hBez', t.patientDiaper, { secim: true, o: op(bl('patientDiaper', ['S', 'M', 'L', 'XL', 'UNKNOWN'], m.hBez)) }));
      }
      alanlar.push(alan('ozel' + fi, t.specialConditions, '', null, { cok: true, z: false, etiketli: false, y: '', ozet: t.specialConditions + ' · ' + (m.ozel.length ? t.secilen + ': ' + m.ozel.length : t.cokSec),
        o: OZEL.map(k => ({ t: this.sec(k), v: m.ozel.includes(k), s: () => yaz('ozel')(m.ozel.includes(k) ? m.ozel.filter(q => q !== k) : m.ozel.concat(k)) })) }));
      alanlar.push(A('not', t.explanation, { yazi: true, z: false, eksik: false, uz: 1000, y: t.explanationNote }));
    }
    alanlar.forEach(f => { f.h = !!(s.dene && f.eksik); });
    const noktaGoster = noktaAile && !p.duzelt, noktaEksik = s.adim === 1 && noktaGoster && !s.nokta;
    const aileOnayi = !p.duzelt, rizaVar = !(p.duzelt && p.rizaVar) && (!!p.rizaYayin || s.rizaIste) && s.f.some(m => m.bakim && m.bakim !== 'SPECIAL_CARE_NONE' || m.ozel.includes('DISABILITY_CLOTHING_NEED')), rizaYok = s.adim === son && rizaVar && !s.riza;
    const eksikler = alanlar.filter(f => f.eksik).length + (noktaEksik ? 1 : 0) + (s.adim === son ? (aileOnayi ? (s.onay ? 0 : 1) : (s.neden.trim() ? 0 : 1)) : 0) + (rizaYok ? 1 : 0);
    const yukari = () => { const k = document.querySelector('.af'); if (k && k.scrollIntoView) k.scrollIntoView({ block: 'start' }); };
    const ileri = () => {
      if (eksikler) return kur({ dene: true });
      if (s.gidiyor) return;
      if (s.adim < son) { kur({ adim: s.adim + 1, dene: false }); return yukari(); }
      kur({ gidiyor: true, hata: '' });
      p.onGonder({ f: s.f.map(({ cev, ...u }) => u), nokta: s.nokta, adres: s.adresFarkli ? { il: s.il, ilce: s.ilce, mah: s.mah } : null, dil, uyruk: s.uyruk, diger: s.diger, altTel: s.altTel, riza: rizaVar && s.riza }, s.neden)
        .then(() => { kur({ bitti: true, gidiyor: false, fis: 'BDN-' + String(aile.no).replace(/\D/g, '') }); yukari(); }, e => kur({ gidiyor: false, ...(e.kod === 'riza' ? { rizaIste: true, riza: false, dene: true } : {}), hata: e.kod === 'riza' ? t.rizaEksik : p.personel && e.message || (e.kod === 'hata' && e.message ? t.missingTitle : t.gonderilemedi) }));
    };
    const nAd = n => n[dil] || n.tr, maske = v => String(v || '').replace(/^(\d{4}) \d{3} \d{2} (\d{2})$/, '$1 ••• •• $2');
    const adimli = !kapali && !s.bitti && s.adim > 0;
    return {
      t, dil, kvkkVar: !!p.kvkkYayin, kvkk: [1, 2, 3, 4, 5, 6, 7].flatMap(i => i === 4 && p.rizaYayin ? [t.kv4, t.kvRiza] : [t['kv' + i]]).filter(Boolean), yon: dil === 'ar' || dil === 'fa' ? 'rtl' : 'ltr',
      logo: BO.FORM_DOSYA + 'logo.png', diller: DILLER.map(([k, ad]) => ({ k, ad, bayrak: BAYRAK[k], secili: k === dil, sec: () => kur({ dil: k }) })),
      personel: !!p.personel, aileMi: !p.personel, govde: { maxWidth: p.personel ? '1080px' : '560px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '12px', padding: '12px 12px 8px' }, altStil: { bottom: p.onKapat ? '-18px' : 0 }, alanStil: p.personel ? { display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(min(100%,250px),1fr))', alignItems: 'start' } : {}, yenidenAcik: !!p.yenidenAcik && !s.bitti, duzelt: !!p.duzelt, aileOnayi,
      kapaliMetin: durum === 'kapali' ? (p.dagitimKapali ? t.bagIptal : t.closedForm) : durum === 'baglanti' ? t.bagIptal : durum === 'sure' ? t.bagSure : durum === 'gecersiz' ? t.gecersiz : durum === 'yuklenemedi' ? t.yuklenemedi : t.alreadySent, iletisim: p.iletisim || '', yenidenDene: durum === 'yuklenemedi', dene_: () => location.reload(),
      a: { kapali, giris: !kapali && !s.bitti && s.adim === 0, adimli, aile: adimli && s.adim === 1, fert: adimli && fertte, alanli: adimli && s.adim < son, nokta: adimli && s.adim === 1 && noktaGoster, ozet: adimli && s.adim === son, bitti: s.bitti },
      adimYazi: t.adim + ' ' + s.adim + ' / ' + son, oran: Math.round(s.adim / son * 100) + '%',
      hataVar: s.dene && eksikler > 0, hataSayi: eksikler,
      kayit: [{ a: t.fileNo, d: aile.no }, { a: t.familyName, d: aile.ad }, { a: t.phone, d: maske(aile.tel) }, { a: t.konum, d: [aile.il, aile.ilce, aile.mah].join(' / ') }],
      ad: { adres: on + 'adres', nokta: on + 'nokta', neden: on + 'neden' },
      adresEvet: !s.adresFarkli, adresHayir: s.adresFarkli, adresE: () => kur({ adresFarkli: false }), adresH: () => kur({ adresFarkli: true }),
      alanlar, fertBaslik: fertte ? t.member + ' ' + (fi + 1) + ' / ' + s.f.length + (s.f[fi].ad ? ' · ' + s.f[fi].ad : '') : '', ilkFert: fi === 0,
      noktalar: noktalar.map(n => ({ ad: nAd(n), adres: n.adres, v: String(s.nokta) === String(n.id), s: () => kur({ nokta: n.id }) })), noktaHata: s.dene && noktaEksik,
      noktaOzet: noktaGoster && s.nokta ? nAd(noktalar.find(n => String(n.id) === String(s.nokta)) || { tr: '' }) : '',
      ozet: s.f.map((m, i) => ({ ad: m.ad || t.member + ' ' + (i + 1), git: () => { kur({ adim: i + 2, dene: false }); yukari(); },
        o: [[t.birthYear, m.yil], [t.upper, this.sec(m.ust)], [t.lower, this.sec(m.alt)], ic && [t.underwear, this.sec(m.ic)], [t.shoe, this.sec(m.ayak)], m.montFarkli && [t.coat, this.sec(m.mont)], m.bBez && [t.babyDiaper, this.sec(m.bBez)], m.bezKul === 'YES' && [t.patientDiaper, this.sec(m.hBez)], m.bakim !== 'SPECIAL_CARE_NONE' && [t.specialCare, this.sec(m.bakim)], m.not && [t.explanation, m.not]].filter(Boolean).map(([a, d]) => ({ a, d })) })),
      onay: s.onay, onayla: e => kur({ onay: e.target.checked }), onayHata: s.dene && s.adim === son && !s.onay,
      rizaVar, riza: s.riza, rizaSec: e => kur({ riza: e.target.checked, hata: '' }), rizaHata: s.dene && rizaYok,
      rizaSilindi: s.rizaSilindi && !rizaVar, rizaSil: () => kur({ riza: false, rizaSilindi: true, hata: '', f: s.f.map(m => ({ ...m, bakim: 'SPECIAL_CARE_NONE', bezKul: '', hBez: '', ozel: m.ozel.filter(q => q !== 'DISABILITY_CLOTHING_NEED') })) }),
      neden: s.neden, nedenYaz: e => kur({ neden: e.target.value }), nedenHata: s.dene && s.adim === son && !s.neden.trim(),
      ileri, geri: () => { kur({ adim: Math.max(0, s.adim - 1), dene: false }); yukari(); }, ileriYazi: s.gidiyor ? t.gonderiliyor : s.adim === son ? (p.duzelt ? 'Düzeltmeyi kaydet' : t.submit) : t.ileri, gidiyor: s.gidiyor, gonderHata: s.hata, kayitYazi: s.kayitli ? t.kaydedildi : '',
      fisNo: s.fis, donus: !!p.onKapat, kapat: () => p.onKapat && p.onKapat()
    };
  }
}
BO.parca('AileFormu', 'form', AileFormu);
})();
