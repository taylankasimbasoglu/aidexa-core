"""A-263 / A-264 / A-265: yetki düzeninin uygulanması. Düzen 'etkin' değilken hiçbir karar vermez; eski kurallar aynen geçerlidir.

Portal yöneticisi bu kapıdan geçmez. Diğer herkes için yönetim uçları aşağıdaki açık listeye göre açılır: tabloda olmayan uç yalnız portal
yöneticisinindir. Kapsamı sınırlı rolde (kendi birimi, lokasyonu, kendisi) yalnız kişi kaydı süzülebilen uçlar açılır; süzülemeyen uç reddedilir.
Hassas bilgi ayrıca hassas.py içinde denetlenir.
"""
from .domain import Missing, today
from .teblig_duzen import unvan_yetkileri
from .yetki import SALT_DISI, Yetki

SALT = 'Rolünüz salt okunur; bu işlemi yapamazsınız.'
TANITIM = 'Bu işlem yalnız tanıtım içindir; kaydedilmez.'
YOK = 'Rolünüz bu işlem için yetkili değil.'
DISI = 'Bu personel, rolünüzün kapsamı dışındadır.'
KURUM = 'Bu işlem için rolünüzün kapsamı bütün kurum olmalıdır.'

GOR, YAP, ONAY = 1, 2, 3
KISI = 'personel-listesi personel-karti calisan-karnesi yeni-personel'  # Personel Kartı penceresini açan ekranlar
ORTAK = '*'  # rolünde en az bir İnsan Kaynakları ekranı olan herkes
KENDI = '-'  # yalnız kişinin kendi işareti; salt okunur roller de kullanabilir


def _tablo(metin):
    out = {}
    for satir in metin.strip().splitlines():
        yontem, kural, ekranlar = satir.split(None, 2)
        out[(yontem, kural)] = ekranlar if ekranlar in (ORTAK, KENDI) else (KISI if ekranlar == 'KISI' else ekranlar.replace('KISI', KISI))
    return out


# Okuma: ekranlardan birinde 'görür' yeter. Ekranların istediği kaynaklar tests/test_yetki_kapi.py içinde ekran listesiyle karşılaştırılır.
OKU = _tablo('''
GET /admin/context *
GET /admin/units *
GET /admin/unit-types *
GET /admin/titles *
GET /admin/cities *
GET /admin/hr/people *
GET /admin/hr/people/<sub>/photo *
GET /admin/hr/reminders -
GET /admin/locations organizasyon-tanimlari
GET /admin/org/changes organizasyon-tanimlari
GET /admin/org/hidden organizasyon-semasi organizasyon-semasi-tam-sayfa
GET /admin/org/history organizasyon-semasi-tam-sayfa
GET /admin/org/history/<gun> organizasyon-semasi-tam-sayfa
GET /admin/directory-users yeni-personel personel-listesi
GET /admin/registry-no/suggest yeni-personel personel-listesi
GET /admin/hr/summary ik-paneli
GET /admin/family-requests ik-paneli sistem-ayarlari
GET /admin/contact-requests ik-paneli sistem-ayarlari
GET /admin/document-requests ik-paneli sistem-ayarlari
GET /admin/leave-requests izin-takvimi calisan-karnesi ik-paneli raporlar sistem-ayarlari
GET /admin/leave-overview izin-takvimi ik-paneli raporlar takvim-ve-mesai-tanimlari benim-sayfam-yonetimi sistem-ayarlari ise-baslatma oryantasyon-takibi df-egitim-akademisi bordro-ve-puantaj
GET /admin/leave/<sub> izin-takvimi KISI
GET /admin/hr/people/<sub> KISI
GET /admin/hr/people/<sub>/vehicle KISI
GET /admin/people/<sub>/family KISI
GET /admin/hr/people/<sub>/movement-requests KISI
GET /admin/hr/people/<sub>/discipline KISI
GET /admin/hr/people/<sub>/discipline/<ident> KISI
GET /admin/hr/people/<sub>/discipline/<ident>/file KISI
GET /admin/hr/hassas/yeni yeni-personel personel-listesi
GET /admin/hr/people/<sub>/hassas KISI
GET /admin/hr/people/<sub>/hassas/<alan> KISI
GET /admin/hr/people/<sub>/hassas/belge/<ident> KISI
GET /admin/hr/records/kart KISI
GET /admin/hr/changes personel-listesi personel-karti yeni-personel
GET /admin/hr/records/zimmet KISI zimmet-paneli raporlar
GET /admin/hr/records/performans personel-listesi personel-karti yeni-personel performans
GET /admin/hr/records/isg isg-ve-uyum raporlar
GET /admin/hr/records/egitim df-egitim-akademisi raporlar
GET /admin/hr/records/dokuman dokuman-yonetimi personel-listesi personel-karti yeni-personel
GET /admin/hr/documents/<ident> dokuman-yonetimi KISI
GET /admin/hr/learning isg-ve-uyum raporlar
GET /admin/hr/safety/health isg-ve-uyum
GET /admin/hr/delegations vekalet calisan-karnesi
GET /admin/hr/definitions izin-takvimi calisan-karnesi ik-paneli raporlar vekalet takvim-ve-mesai-tanimlari benim-sayfam-yonetimi sistem-ayarlari giris-cikis
GET /admin/hr/definitions/<kind>/log sistem-ayarlari
GET /admin/hr/reports raporlar
GET /admin/hr/reports/data/<source> raporlar
GET /admin/hr/page benim-sayfam-yonetimi
GET /admin/feedback benim-sayfam-yonetimi
GET /admin/recruitment ise-alim raporlar yeni-personel personel-listesi
GET /admin/recruitment/candidates/<ident>/cv ise-alim
GET /admin/onboarding ise-baslatma oryantasyon-takibi df-egitim-akademisi
GET /admin/attendance giris-cikis
GET /admin/attendance/<sub>/week/<first> giris-cikis
GET /admin/attendance/files/<ident> giris-cikis
GET /admin/para/borc personel-borclari calisan-karnesi
GET /admin/para/borc/sinir/<sub> personel-borclari harcama-ve-avans
GET /admin/para/harcama harcama-ve-avans raporlar ik-paneli
GET /admin/para/harcama/<ident>/belge/<alan> harcama-ve-avans
GET /admin/para/bordro bordro-ve-puantaj calisan-karnesi personel-listesi personel-karti
GET /admin/para/bordro/tutar bordro-ve-puantaj
GET /admin/para/butce ik-butcesi
GET /admin/hr/notices dijital-talimatlar
GET /admin/hr/notices/<ident> dijital-talimatlar
GET /admin/hr/notices/<ident>/files/<dosya_id> dijital-talimatlar
GET /admin/hr/notice-sources dijital-talimatlar
GET /admin/hr/notice-sources/<ident> dijital-talimatlar
GET /admin/hr/notice-archive dijital-talimatlar dokuman-yonetimi
GET /admin/hr/notice-archive/<ident> dijital-talimatlar dokuman-yonetimi
GET /admin/hr/notice-archive/<ident>/files/<dosya_id> dijital-talimatlar dokuman-yonetimi
''')
# İşlem: ekranlardan birinde 'işlem yapar' gerekir.
YAPAR = _tablo('''
POST /admin/hr/reminders/read -
PUT /admin/hr/reminders/preferences -
PUT /admin/leave-notes/<ident> -
PUT /admin/people/<sub> yeni-personel personel-karti personel-listesi
PUT /admin/hr/people/<sub>/detail yeni-personel personel-karti personel-listesi
PUT /admin/hr/people/<sub>/photo yeni-personel personel-karti personel-listesi
PUT /admin/hr/people/<sub>/movements/<ident> yeni-personel personel-karti personel-listesi
PUT /admin/hr/people/<sub>/experience/<ident> yeni-personel personel-karti personel-listesi
DELETE /admin/hr/people/<sub>/experience/<ident> yeni-personel personel-karti personel-listesi
PUT /admin/hr/people/<sub>/manager yeni-personel personel-karti personel-listesi
PUT /admin/hr/people/<sub>/vehicle yeni-personel personel-karti personel-listesi
PUT /admin/people/<sub>/family/<ident> yeni-personel personel-karti personel-listesi
DELETE /admin/people/<sub>/family/<ident> yeni-personel personel-karti personel-listesi
PUT /admin/hr/people/<sub>/movement-requests/<ident> personel-karti personel-listesi calisan-karnesi
PUT /admin/hr/people/<sub>/discipline/<ident> personel-karti personel-listesi calisan-karnesi
PUT /admin/hr/people/<sub>/hassas/<alan> yeni-personel personel-karti personel-listesi
PUT /admin/hr/people/<sub>/hassas/belge/<ident> yeni-personel personel-karti personel-listesi
DELETE /admin/hr/people/<sub>/hassas/belge/<ident> yeni-personel personel-karti personel-listesi
PUT /admin/hr/records/kart personel-listesi
PUT /admin/hr/records/zimmet zimmet-paneli
PUT /admin/hr/records/performans performans
PUT /admin/hr/performance/remind performans
PUT /admin/hr/records/isg isg-ve-uyum
PUT /admin/hr/records/egitim df-egitim-akademisi
PUT /admin/hr/people/<sub>/learning/<ident> isg-ve-uyum
PUT /admin/hr/safety/program/notify isg-ve-uyum
PUT /admin/hr/safety/health/<ident> isg-ve-uyum
DELETE /admin/hr/safety/health/<ident> isg-ve-uyum
PUT /admin/hr/safety/health/<ident>/remind isg-ve-uyum
PUT /admin/hr/records/dokuman dokuman-yonetimi
PUT /admin/hr/documents/folder/<ident> dokuman-yonetimi
PUT /admin/hr/documents/instruction/<ident> dokuman-yonetimi
PUT /admin/hr/documents/instruction/<ident>/remind dokuman-yonetimi
PUT /admin/hr/documents/instruction/<ident>/review dokuman-yonetimi
PUT /admin/hr/documents/instruction/<ident>/review-interval dokuman-yonetimi
PUT /admin/hr/documents/personal/<ident> dokuman-yonetimi
PATCH /admin/hr/documents/personal/<ident> dokuman-yonetimi
PUT /admin/leave/<sub> izin-takvimi
PUT /admin/leave-requests/<sub>/<ident> izin-takvimi
PATCH /admin/leave-requests/<sub>/<ident>/deputy izin-takvimi vekalet
PUT /admin/leave-types/<code> izin-takvimi
PATCH /admin/leave-types/<code> izin-takvimi
DELETE /admin/leave-types/<code> izin-takvimi
PATCH /admin/leave-type-order izin-takvimi
PUT /admin/leave-settings/<key> izin-takvimi
PUT /admin/hr/delegations/<ident> vekalet calisan-karnesi
PATCH /admin/hr/delegations/<ident> vekalet
PUT /admin/hr/reports/runs/<ident> raporlar
PUT /admin/hr/page/texts/<group> benim-sayfam-yonetimi
PUT /admin/hr/page/topics/<ident> benim-sayfam-yonetimi
DELETE /admin/hr/page/topics/<ident> benim-sayfam-yonetimi
POST /admin/hr/page/reset benim-sayfam-yonetimi
PUT /admin/hr/announcements/<ident> benim-sayfam-yonetimi
DELETE /admin/hr/announcements/<ident> benim-sayfam-yonetimi
PATCH /admin/feedback/<ident> benim-sayfam-yonetimi
PUT /admin/org/hidden organizasyon-semasi organizasyon-semasi-tam-sayfa
PUT /admin/recruitment/definitions/<ident> ise-alim
PATCH /admin/recruitment/definitions/<ident> ise-alim
DELETE /admin/recruitment/definitions/<ident> ise-alim
PUT /admin/recruitment/positions/<ident> ise-alim
PATCH /admin/recruitment/positions/<ident> ise-alim
DELETE /admin/recruitment/positions/<ident> ise-alim
PUT /admin/recruitment/candidates/<ident> ise-alim
PATCH /admin/recruitment/candidates/<ident> ise-alim
DELETE /admin/recruitment/candidates/<ident> ise-alim
PUT /admin/recruitment/candidates/<ident>/cv ise-alim
PUT /admin/onboarding/<sub> ise-baslatma oryantasyon-takibi
DELETE /admin/onboarding/<sub> ise-baslatma
PUT /admin/attendance/entries/<ident> giris-cikis
PATCH /admin/attendance/entries/<ident> giris-cikis
PUT /admin/attendance/corrections/<ident> giris-cikis
PUT /admin/attendance/overtime/<ident> giris-cikis
PUT /admin/attendance/<tur>/<talep>/file/<ident> giris-cikis
PATCH /admin/para/borc personel-borclari
PATCH /admin/para/harcama harcama-ve-avans
PATCH /admin/para/bordro bordro-ve-puantaj
PATCH /admin/para/butce ik-butcesi
PUT /admin/hr/notices/<ident> dijital-talimatlar
PATCH /admin/hr/notices/<ident> dijital-talimatlar
PUT /admin/hr/notices/<ident>/revision dijital-talimatlar
PUT /admin/hr/notice-audience dijital-talimatlar
PUT /admin/hr/notice-types dijital-talimatlar
PUT /admin/hr/notice-library/<ident> dijital-talimatlar
PUT /admin/hr/notice-files/<ident> dijital-talimatlar
PUT /admin/hr/notice-files/<ident>/<int:sira> dijital-talimatlar
PUT /admin/hr/notice-settings dijital-talimatlar
PUT /admin/hr/notice-sources/<ident> dijital-talimatlar
PUT /admin/hr/notice-series/<ident> dijital-talimatlar
PUT /admin/hr/notice-design dijital-talimatlar
PUT /admin/hr/notice-numbers dijital-talimatlar
PUT /admin/hr/notice-authority/<ident> dijital-talimatlar
PUT /admin/hr/notices/<ident>/remind dijital-talimatlar
PUT /admin/hr/notices/<ident>/questions/<soru> dijital-talimatlar
PUT /admin/hr/definitions/<kind>/<ident> TANIM
DELETE /admin/hr/definitions/<kind>/<ident> TANIM
''')
# Karar: 'onaylar' gerekir. Kişi kendi talebini hiçbir düzeyde sonuçlandıramaz (own=False).
ONAYLAR = _tablo('''
PATCH /admin/leave-requests/<sub>/<ident> izin-takvimi ik-paneli
PATCH /admin/family-requests/<ident> ik-paneli
PATCH /admin/contact-requests/<ident> ik-paneli
PATCH /admin/document-requests/<ident> ik-paneli
PATCH /admin/hr/people/<sub>/movement-requests/<ident> personel-karti personel-listesi calisan-karnesi
PATCH /admin/attendance/corrections/<ident> giris-cikis
PATCH /admin/attendance/overtime/<ident> giris-cikis ik-paneli
''')
# Birim amirinin kararı: ekranı görmesi yeter, salt okunur rol yapamaz. Kimin neyi onaylayacağını modül denetler (teblig.py).
AMIR = _tablo('''
PATCH /admin/hr/notices/<ident>/decision dijital-talimatlar
''')
# Tanım türü -> tanımın yönetildiği ekran. Yeni tür burada yazılana kadar yalnız portal yöneticisinindir.
TANIM = {**dict.fromkeys(('worktime', 'shift', 'shift_unit', 'reader', 'place'), 'takvim-ve-mesai-tanimlari'), 'delegation_rule': 'vekalet', 'component': 'benim-sayfam-yonetimi',
         **dict.fromkeys(('report_template', 'report_rule', 'timekeeper'), 'raporlar'), **dict.fromkeys(('notice_template', 'request_type', 'approval_flow', 'quiet_hours', 'org_setting'), 'sistem-ayarlari')}
UCLAR = {**{k: (GOR, v) for k, v in OKU.items()}, **{k: (YAP, v) for k, v in YAPAR.items()}, **{k: (ONAY, v) for k, v in ONAYLAR.items()}, **{k: (GOR, v) for k, v in AMIR.items()}}

# ---- Kapsamı sınırlı roller (seçebildikleri ekranlar: yetki.SINIRLI_EKRAN)
KISISIZ = frozenset({'/admin/context', '/admin/units', '/admin/unit-types', '/admin/titles', '/admin/cities', '/admin/hr/reminders'})  # yanıtında başka personelin kaydı yoktur
MODUL_SUZER = frozenset({'/admin/hr/summary', '/admin/hr/changes', '/admin/para/borc', '/admin/para/bordro', '/admin/para/harcama', '/admin/attendance/files/<ident>', '/admin/hr/documents/<ident>', '/admin/hr/notices', '/admin/hr/notices/<ident>', '/admin/hr/notices/<ident>/files/<dosya_id>', '/admin/hr/notice-archive', '/admin/hr/notice-archive/<ident>', '/admin/hr/notice-archive/<ident>/files/<dosya_id>', '/admin/hr/notice-sources', '/admin/hr/notice-sources/<ident>'})  # modül kapsamı kendisi uygular
MODUL_YAZAR = frozenset({('PUT', '/admin/hr/notices/<ident>'), ('PATCH', '/admin/hr/notices/<ident>'), ('PUT', '/admin/hr/notices/<ident>/revision'), ('PATCH', '/admin/hr/notices/<ident>/decision'), ('PUT', '/admin/hr/notice-audience'), ('PUT', '/admin/hr/notice-library/<ident>'), ('PUT', '/admin/hr/notice-files/<ident>'), ('PUT', '/admin/hr/notice-sources/<ident>'), ('PUT', '/admin/hr/notice-files/<ident>/<int:sira>'), ('PUT', '/admin/hr/notices/<ident>/remind'), ('PUT', '/admin/hr/notices/<ident>/questions/<soru>')})  # yazmada kapsamı modül denetler
# Kişinin yerini ve unvanını değiştiren işlem başka rol getirebilir; kapsamı sınırlı rol yapamaz.
KURUM_ISTER = frozenset({('PUT', '/admin/people/<sub>'), ('PUT', '/admin/hr/people/<sub>/movements/<ident>'), ('PUT', '/admin/hr/people/<sub>/manager'), ('PATCH', '/admin/hr/people/<sub>/movement-requests/<ident>')})
SAHIBI = {('PATCH', '/admin/attendance/entries/<ident>'): 'attendance_entry', ('PATCH', '/admin/attendance/corrections/<ident>'): 'attendance_correction', ('PATCH', '/admin/attendance/overtime/<ident>'): 'overtime_request',
          ('PATCH', '/admin/family-requests/<ident>'): 'family_request', ('PATCH', '/admin/contact-requests/<ident>'): 'contact_request', ('PATCH', '/admin/document-requests/<ident>'): 'document_request'}
GOVDEDE = frozenset({('PUT', '/admin/attendance/entries/<ident>'), ('PUT', '/admin/attendance/corrections/<ident>'), ('PUT', '/admin/attendance/overtime/<ident>')})  # gövdedeki subject
DEFTER = ('PUT', '/admin/hr/records/performans')  # hr_records.save kapsamı satır satır denetler


def _satir(anahtar): return lambda L, S: [r for r in L if r.get(anahtar) in S]


def _defter(j, S):
    from .hr_records import kisiler
    def ic(r): k = {r['subject']} if r['subject'] else kisiler(r['kind'], r['data']); return not k or bool(k & S)
    return {**j, 'items': [r for r in j['items'] if ic(r)], 'log': [], **{k: [r for r in j[k] if r.get('subject') in S] for k in ('istekler', 'aracZimmetleri') if k in j}}


def _alanlar(*ad, kisi='subject', **sabit):
    s = _satir(kisi)
    return lambda j, S: {**j, **{k: s(j[k], S) for k in ad}, **sabit}


def _giris(j, S): return {**_alanlar('days', 'leaves', 'entries', 'corrections', 'overtime', 'log')(j, S), 'people': [s for s in j['people'] if s in S]}


def _vekalet(j, S): return {**j, 'items': [r for r in j['items'] if r['principal'] in S or r['deputy'] in S]}


SUZ = {'/admin/hr/people': _alanlar('items'), '/admin/leave-requests': _alanlar('items'), '/admin/family-requests': _alanlar('items'), '/admin/contact-requests': _alanlar('items'), '/admin/document-requests': _alanlar('items'),
       '/admin/leave-overview': _alanlar('people'), '/admin/hr/definitions': lambda j, S: {**j, 'items': [r for r in j['items'] if r['kind'] not in ('report_template', 'timekeeper')], 'log': []},
       '/admin/hr/records/kart': _defter, '/admin/hr/records/zimmet': _defter, '/admin/hr/records/performans': _defter, '/admin/hr/records/dokuman': lambda j, S: {**_defter(j, S), 'onaylar': {}}, '/admin/hr/delegations': _vekalet, '/admin/attendance': _giris,
       '/admin/org/hidden': lambda j, S: j}


class Izin:
    """Bir isteğin sonucu. red: '' ise izin var. sinir: None bütün kurum, küme ise yalnız bu kişiler. suz: yanıt süzgeci."""
    __slots__ = ('red', 'sinir', 'suz', 'kendi', 'kaynak')

    def __init__(self, red='', sinir=None, suz=None, kendi=False): self.red, self.sinir, self.suz, self.kendi, self.kaynak = red, sinir, suz, kendi, ()

    def vekaleten(self, kisi=None):
        """İşlem yalnız vekaletle gelen yetkiyle yapılabiliyorsa vekil olunan kişiler (A-87); kişinin kendi rolü de yetiyorsa boş."""
        L = [v for kapsam, v in self.kaynak if kapsam is None or kisi is None or kisi in kapsam]
        return () if None in L else tuple(sorted(set(L)))


class Karar:
    """Kişinin o andaki yetkisi. satir: [(ekran -> düzey, kapsam, tür)]; tür: tam | salt | tanitim."""
    def __init__(self, sub, satir, vekil=None): self.sub, self.satir, self.vekil = sub, satir, vekil or [None] * len(satir)  # vekil: satır vekaletten geliyorsa vekil olunan kişi

    def duzey(self, ekran): return max((e.get(ekran, 0) for e, _, _ in self.satir), default=0)

    def ik_ekranlari(self): return {e[3:] for d, _, _ in self.satir for e, n in d.items() if n and e.startswith('ik/')}

    def uygulamalar(self):
        out = {}
        for d, _, _ in self.satir:
            for e, n in d.items():
                if n and e.startswith('app/') and not (n < 2 and e.startswith(SALT_DISI)): _, a, b = e.split('/', 2); out.setdefault(a, {})[b] = max(n, out.get(a, {}).get(b, 0))
        return out

    def adresler(self):
        """Menüde görünen ve açılabilen İnsan Kaynakları ekranları. Bildirimler, İK Paneli'nin kayıtlarını okur."""
        e = self.ik_ekranlari(); return e | ({'bildirimler'} if 'ik-paneli' in e else set()) | {'benim-sayfam', 'gorevler'}

    def yalniz_salt(self): return bool(self.satir) and all(t != 'tam' for _, _, t in self.satir)

    def roller(self, eski):
        """Keycloak rollerinden yalnız kimlik ve portal girişi kalır; modül erişimi rol kaydından gelir."""
        out = {r for r in eski if not r.startswith('access-')} | {'access-' + a for a in self.uygulamalar()}
        return out | {'access-human-resources'} if self.ik_ekranlari() else out

    def uc(self, yontem, kural, tur=None):
        """İzin ve kapsam (kişi kümesi). Tabloda olmayan uç reddedilir."""
        z = self._uc(yontem, kural, tur)
        if z.red or z.kendi or yontem == 'GET' or not any(self.vekil): return z
        en_az, ekranlar = UCLAR[(yontem, kural)]; E = [('ik/' + e) for e in (TANIM.get(tur, '') if ekranlar == 'TANIM' else ekranlar).split()]
        z.kaynak = [(k, v) for (d, k, _), v in zip(self.satir, self.vekil) if any(d.get(e, 0) >= en_az for e in E)]; return z

    def _uc(self, yontem, kural, tur=None):
        t = UCLAR.get((yontem, kural))
        if not t or not self.ik_ekranlari(): return Izin(YOK)
        en_az, ekranlar = t
        if ekranlar == KENDI: return Izin(kendi=True)
        if ekranlar == 'TANIM': ekranlar = TANIM.get(tur, '')
        def uyan(n): return [(k, x) for d, k, x in self.satir if (any(e.startswith('ik/') for e in d) if ekranlar == ORTAK else any(d.get('ik/' + e, 0) >= n for e in ekranlar.split()))]
        L = uyan(en_az) if (yontem, kural) not in AMIR else [(k, x) for k, x in uyan(en_az) if x == 'tam']
        if not L:
            g = {x for _, x in uyan(GOR)}
            return Izin(TANITIM if 'tanitim' in g and 'tam' not in g else SALT if g and 'tam' not in g else YOK)
        if any(k is None for k, _ in L): return Izin()
        S = frozenset().union(*(k for k, _ in L))
        if yontem == 'GET':
            if kural in KISISIZ or kural in MODUL_SUZER or '<sub>' in kural: return Izin(sinir=S)
            return Izin(sinir=S, suz=SUZ[kural]) if kural in SUZ else Izin(KURUM)
        u = (yontem, kural)
        return Izin(sinir=S) if u not in KURUM_ISTER and ('<sub>' in kural or u in SAHIBI or u in GOVDEDE or u in MODUL_YAZAR or u == DEFTER) else Izin(KURUM)


class Kapi:
    def __init__(self, store, katalog=None): self.store = store; self.yetki = Yetki(store, katalog); self._son = None

    @staticmethod
    def etkin_mi(c): return c.execute('SELECT durum FROM aidexa_people.yetki_duzeni').fetchone()['durum'] == 'etkin'

    def oku(self, c, sub):
        try: L = self.yetki.etkin(c, sub)
        except Missing: L = []
        satir, vekil = [], []
        for k, r in L:
            tur = 'tanitim' if r['tour'] else 'salt' if r['all'] else 'tam'; ekran = {e: 1 for e in self.yetki.anahtar if not e.startswith(SALT_DISI)} if r['all'] else dict(r['screens'])
            satir.append((ekran, self.yetki.kisiler(c, k, r), tur)); vekil.append(k['_kisi'] if k['kind'] == 'vekalet' else None)
        for k, r in unvan_yetkileri(c, sub): satir.append(({'ik/dijital-talimatlar': 2}, self.yetki.kisiler(c, k, r), 'tam')); vekil.append(None)  # unvana verilen tebliğ yetkisi (EXA-150); hazırlama ve onay ayrımını teblig.py yapar
        return Karar(sub, satir, vekil)

    def karar(self, sub):
        """None: düzen etkin değil. Veritabanına ulaşılamazsa: düzenin etkin olmadığı biliniyorsa eski kurallar, bilinmiyorsa hata (kapalı)."""
        import psycopg
        try:
            with self.store.tx() as c:
                acik = self.etkin_mi(c); self._son = acik
                return self.oku(c, sub) if acik else None
        except psycopg.Error:
            if self._son is False: return None
            raise

    def sahibi(self, tablo, ident):
        from .db import uuid
        with self.store.tx() as c: return (c.execute('SELECT subject FROM aidexa_people.' + tablo + ' WHERE id=%s', (uuid(ident),)).fetchone() or {}).get('subject')
