"""EXA-150 (A-43): Tebliğ tanımları: numara serileri, belge tasarımı ve unvana göre yetki (migrations/097).

Numarayı onay verir. Seri satırı kilitlenir; aynı anda onaylanan iki belge aynı numarayı alamaz, verilmiş numaranın altına inilemez. Belge düzeni
onayda tebliğe yazılır: ayar sonradan değişse de yayımlanmış belge aynı görünür. Hazırlama ve onay yetkisi unvandadır; o unvandaki kişi değişince
yetki yeni kişiye geçer. Adı "personeli" ile biten unvana yetki verilmez.
"""
import re
from .db import uuid
from .domain import Conflict, Forbidden, Invalid, Missing, boolean, shape, text, today, version
from .hassas import belge_coz
from .personnel import WORKING
from .titles import tr_sort_key

S = 'aidexa_people.'
ALANLAR = ('yayin', 'yururluk', 'rev', 'revTarih', 'kisiler', 'sayfa')
RENKLER = ('#1147b8', '#b10e1c', '#0e6b2f', '#0b0f14')
YIL = ('bas', 'dvm', 'yok')
KAPSAM = ('kurum', 'kendi_lokasyon', 'kendi_birim')
LOGO_EN_COK = 300 * 1024
HARF = str.maketrans('abcçdefgğhıijklmnoöpqrsştuüvwxyz', 'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ')
ESKI = 'Ayar değişti. Güncel bilgiyi yeniden alın.'


def _kod(v, en_cok, ad):
    v = text(v, 20).translate(HARF)
    if not re.fullmatch(r'[A-ZÇĞİÖŞÜ0-9]{2,%d}' % en_cok, v): raise Invalid('%s 2 ile %d harf ya da rakam olmalı' % (ad, en_cok))
    return v


def duzen(c): return c.execute('SELECT kisaltma,ayrac,rev,talimat_seri,kurum,logo_yer,logo,renk,alanlar,alt_bilgi,version FROM ' + S + 'teblig_duzen').fetchone()


def tasarim(d, seri_ad):
    """Belgeyle saklanan düzen."""
    return {'baslik': seri_ad, 'rev': d['rev'], 'kurum': d['kurum'], 'logoYer': d['logo_yer'], 'logo': str(d['logo']) if d['logo'] else None, 'renk': d['renk'], 'alanlar': list(d['alanlar']), 'alt': d['alt_bilgi']}


def rev_yaz(bicim, n): return 'R%d' % n if bicim == 'R' else 'Rev.%02d' % n


# ---------- numara
def _bicim(d, s, n): return d['ayrac'].join(x for x in (d['kisaltma'], s['kod'], '' if s['yil'] == 'yok' else str(today().year), str(n).zfill(s['basamak'])) if x)


def _donem(s): return today().year if s['yil'] == 'bas' else 0


def numara(c, seri):
    """Serinin sıradaki numarası. Kod ya da ayraç değiştiği için önceden kullanılmış bir numaraya denk gelirse atlanır."""
    s = c.execute('SELECT * FROM ' + S + 'teblig_seri WHERE id=%s FOR UPDATE', (seri,)).fetchone(); d = duzen(c)
    while True:
        n = c.execute('INSERT INTO ' + S + 'teblig_sayac AS s(seri,yil,son,verilen) VALUES(%s,%s,1,1) ON CONFLICT(seri,yil) DO UPDATE SET son=s.son+1,verilen=s.son+1 RETURNING son', (s['id'], _donem(s))).fetchone()['son']; no = _bicim(d, s, n)
        if not c.execute('SELECT 1 FROM ' + S + 'teblig WHERE no=%s UNION ALL SELECT 1 FROM ' + S + 'talimat_no WHERE no=%s', (no, no)).fetchone(): return no


def talimat_numarasi(c, actor, talimat):
    """Sürekli talimatın numarası; varsa aynısı kalır."""
    r = c.execute('SELECT no FROM ' + S + 'talimat_no WHERE talimat=%s', (talimat,)).fetchone()
    if r: return r['no']
    no = numara(c, duzen(c)['talimat_seri']); c.execute('INSERT INTO ' + S + 'talimat_no(talimat,no,created_by) VALUES(%s,%s,%s)', (talimat, no, actor)); return no


NUMARASIZ = "SELECT r.id FROM aidexa_people.hr_record r WHERE r.kind='dtalimat' AND NOT EXISTS(SELECT 1 FROM aidexa_people.talimat_no n WHERE n.talimat=r.id)"


def seriler(c, d):
    o = []
    for s in c.execute('SELECT * FROM ' + S + 'teblig_seri ORDER BY updated_at,kod').fetchall():
        en_az, sira = _sira(c, s); o.append({'id': str(s['id']), 'ad': s['ad'], 'kod': s['kod'], 'basamak': s['basamak'], 'yil': s['yil'], 'version': s['version'], 'sonraki': sira, 'enAz': en_az, 'ornek': _bicim(d, s, sira)})
    return sorted(o, key=lambda s: (s['kod'] not in ('TBL', 'TLM'), s['kod']))


def _sira(c, s):
    """(verilebilecek en küçük numara, sıradaki numara)"""
    R = {r['yil']: r for r in c.execute('SELECT yil,son,verilen FROM ' + S + 'teblig_sayac WHERE seri=%s AND yil IN (0,%s)', (s['id'], today().year)).fetchall()}
    en_az = max((r['verilen'] for r in R.values()), default=0) + 1; r = R.get(_donem(s))
    return en_az, max(en_az, r['son'] + 1 if r else 1)


# ---------- unvana göre yetki
def unvan_yetkileri(c, sub):
    """[(kaynak, kapsam satırı)]: kişinin bugünkü unvanlarından gelen tebliğ yetkisi. Ayrılan ya da pasif kişide yoktur. Biçim yetki.Yetki.kisiler ile aynıdır."""
    L = c.execute('SELECT y.hazirlar,y.onaylar,y.kapsam FROM ' + S + 'teblig_yetki y JOIN ' + S + 'person_titles pt ON pt.title_id=y.title_id JOIN ' + S + 'titles t ON t.id=y.title_id AND t.active JOIN ' + S + "person p ON p.subject=pt.person_subject AND p.account_type='staff' AND " + WORKING + ' WHERE p.subject=%s AND (y.hazirlar OR y.onaylar)', (today(), sub)).fetchall()
    return [({'kind': 'unvan', '_kisi': sub, '_birim': None}, {'scope': r['kapsam'], 'hazirlar': r['hazirlar'], 'onaylar': r['onaylar']}) for r in L]


def onaylayan_unvanlilar(c): return {r['subject'] for r in c.execute('SELECT pt.person_subject AS subject FROM ' + S + 'person_titles pt JOIN ' + S + 'teblig_yetki y ON y.title_id=pt.title_id WHERE y.onaylar').fetchall()}


def _personeli(ad): return ad.replace('İ', 'i').replace('I', 'ı').lower().rstrip().endswith('personeli')


def unvanlar(c):
    kim = {}
    for r in c.execute('SELECT pt.title_id,btrim(concat(p.first_name,' "' '" ',p.last_name)) AS ad FROM ' + S + 'person_titles pt JOIN ' + S + "person p ON p.subject=pt.person_subject WHERE p.account_type='staff' AND " + WORKING, (today(),)).fetchall(): kim.setdefault(r['title_id'], []).append(r['ad'])
    L = c.execute('SELECT t.id,t.name,y.hazirlar,y.onaylar,y.kapsam,y.version FROM ' + S + 'titles t LEFT JOIN ' + S + 'teblig_yetki y ON y.title_id=t.id WHERE t.active').fetchall()
    o = [{'id': str(r['id']), 'ad': r['name'], 'kisiler': sorted(kim.get(r['id'], []), key=tr_sort_key), 'hazirlar': bool(r['hazirlar']), 'onaylar': bool(r['onaylar']), 'kapsam': r['kapsam'] or 'kurum', 'version': r['version']} for r in L if not _personeli(r['name'])]
    return sorted(o, key=lambda r: tr_sort_key(r['ad']))


class TebligDuzen:
    """Yazmalar. teblig: yetkiyi teblig.Teblig hesaplar."""
    def __init__(self, store, teblig): self.store, self.t = store, teblig

    def _kurum(self, c, actor, yonetici):
        if self.t._hazirlayan(c, actor, yonetici).hazirla is not None: raise Forbidden('Bu ayarı bütün kurum için yetkili kişi değiştirir.')

    def seri(self, actor, ident, d, yonetici=False):
        shape(d, ('ad', 'kod', 'sonraki', 'basamak', 'yil', 'version')); ident = uuid(ident); ad, kod, n = text(d['ad'], 40, False), _kod(d['kod'], 5, 'Kod'), d['sonraki']
        if not ad: raise Invalid('Belge adını yazın')
        if type(n) is not int or not 1 <= n <= 9999999: raise Invalid('Sıradaki numarayı yazın')
        if type(d['basamak']) is not int or not 3 <= d['basamak'] <= 5 or d['yil'] not in YIL: raise Invalid('Numara biçimini seçin')
        with self.store.tx() as c:
            self._kurum(c, actor, yonetici); r = c.execute('SELECT * FROM ' + S + 'teblig_seri WHERE id=%s FOR UPDATE', (ident,)).fetchone()
            if (r is None) != (d['version'] is None) or r and r['version'] != version(d['version']): raise Conflict(ESKI)
            if c.execute('SELECT 1 FROM ' + S + 'teblig_seri WHERE kod=%s AND id<>%s', (kod, ident)).fetchone(): raise Conflict('Bu kod başka seride kullanılıyor')
            if r: c.execute('UPDATE ' + S + 'teblig_seri SET ad=%s,kod=%s,basamak=%s,yil=%s,version=version+1,updated_by=%s WHERE id=%s', (ad, kod, d['basamak'], d['yil'], actor, ident))
            else: c.execute('INSERT INTO ' + S + 'teblig_seri(id,ad,kod,basamak,yil,updated_by) VALUES(%s,%s,%s,%s,%s,%s)', (ident, ad, kod, d['basamak'], d['yil'], actor))
            s = {'id': ident, 'yil': d['yil']}; en_az = _sira(c, s)[0]
            if n < en_az: raise Invalid('Bu numara verilmiş. En az %d olabilir.' % en_az)
            c.execute('INSERT INTO ' + S + 'teblig_sayac(seri,yil,son) VALUES(%s,%s,%s) ON CONFLICT(seri,yil) DO UPDATE SET son=EXCLUDED.son', (ident, _donem(s), n - 1)); self.store.audit(c, actor, str(ident), 'teblig.seri')
        return {'version': (r['version'] if r else 0) + 1}

    def duzenle(self, actor, d, yonetici=False):
        """Numara yazımı ve belge tasarımı. logoYeni: base64 PNG ya da JPEG; logo: false kaldırır, true olduğu gibi bırakır."""
        shape(d, ('kisaltma', 'ayrac', 'rev', 'talimatSeri', 'kurum', 'logoYer', 'logo', 'logoYeni', 'renk', 'alanlar', 'alt', 'version')); kis, kurum, alt = _kod(d['kisaltma'], 6, 'Kurum kısaltması'), text(d['kurum'], 120, False), text(d['alt'], 200, False); seri = uuid(d['talimatSeri']); kalsin = boolean(d['logo'])
        if not kurum: raise Invalid('Kurum adını yazın')
        if d['ayrac'] not in ('-', '.', '/') or d['rev'] not in ('R', 'Rev.') or d['logoYer'] not in ('sol', 'orta', 'yok') or d['renk'] not in RENKLER: raise Invalid('Geçersiz seçim')
        if not isinstance(d['alanlar'], list) or any(a not in ALANLAR for a in d['alanlar']): raise Invalid('Geçersiz seçim')
        bicim = None
        if d['logoYeni'] is not None:
            bicim, veri = belge_coz(d['logoYeni'])
            if bicim not in ('image/png', 'image/jpeg'): raise Invalid('Logo PNG ya da JPEG olmalı')
            if len(veri) > LOGO_EN_COK: raise Invalid('Logo en çok 300 KB olabilir')
        with self.store.tx() as c:
            self._kurum(c, actor, yonetici)
            if not c.execute('SELECT 1 FROM ' + S + 'teblig_seri WHERE id=%s', (seri,)).fetchone(): raise Invalid('Numara serisini seçin')
            logo = c.execute('INSERT INTO ' + S + 'teblig_logo(bicim,veri,created_by) VALUES(%s,%s,%s) RETURNING id', (bicim, veri, actor)).fetchone()['id'] if bicim else duzen(c)['logo'] if kalsin else None
            r = c.execute('UPDATE ' + S + 'teblig_duzen SET kisaltma=%s,ayrac=%s,rev=%s,talimat_seri=%s,kurum=%s,logo_yer=%s,logo=%s,renk=%s,alanlar=%s,alt_bilgi=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE version=%s RETURNING version',
                          (kis, d['ayrac'], d['rev'], seri, kurum, d['logoYer'], logo, d['renk'], [a for a in ALANLAR if a in d['alanlar']], alt, actor, version(d['version']))).fetchone()
            if not r: raise Conflict(ESKI)
            self.store.audit(c, actor, 'teblig_duzen', 'teblig.duzen')
        return {'version': r['version']}

    def logo(self, ident):
        with self.store.tx() as c: r = c.execute('SELECT bicim,veri FROM ' + S + 'teblig_logo WHERE id=%s', (uuid(ident),)).fetchone()
        if not r: raise Missing('Logo bulunamadı')
        return 'logo' + ('.png' if r['bicim'] == 'image/png' else '.jpg'), r['bicim'], bytes(r['veri'])

    def talimatlar(self, actor, d, yonetici=False):
        """Numarası olmayan sürekli talimatlara, yayın sırasıyla numara verir."""
        shape(d, ())
        with self.store.tx() as c:
            self._kurum(c, actor, yonetici); c.execute('SELECT 1 FROM ' + S + 'teblig_duzen FOR UPDATE'); L = [r['id'] for r in c.execute(NUMARASIZ + " ORDER BY r.data->>'yayin',r.sort,r.id").fetchall()]
            for i in L: self.store.audit(c, actor, str(i), 'teblig.talimat_no:' + talimat_numarasi(c, actor, i))
        return {'verilen': len(L)}

    def yetki(self, actor, ident, d, yonetici=False):
        """Yalnız portal yöneticisi ve bütün kurum için onay yetkisi olan değiştirir; hazırlayan kendi unvanına onay yetkisi veremez."""
        shape(d, ('hazirlar', 'onaylar', 'kapsam', 'version')); ident = uuid(ident); h, o = boolean(d['hazirlar']), boolean(d['onaylar'])
        if d['kapsam'] not in KAPSAM: raise Invalid('Geçersiz seçim')
        with self.store.tx() as c:
            if not self.t._yetkili(c, actor, yonetici).yetki_verir(): raise Forbidden('Görev yetkisini portal yöneticisi ya da bütün kurum için onay yetkisi olan kişi verir.')
            t = c.execute('SELECT name FROM ' + S + 'titles WHERE id=%s AND active FOR SHARE', (ident,)).fetchone()
            if not t: raise Missing('Unvan bulunamadı')
            if _personeli(t['name']): raise Invalid('Bu unvana hazırlama ya da onay yetkisi verilmez')
            if d['version'] is None: r = c.execute('INSERT INTO ' + S + 'teblig_yetki(title_id,hazirlar,onaylar,kapsam,updated_by) VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING version', (ident, h, o, d['kapsam'], actor)).fetchone()
            else: r = c.execute('UPDATE ' + S + 'teblig_yetki SET hazirlar=%s,onaylar=%s,kapsam=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE title_id=%s AND version=%s RETURNING version', (h, o, d['kapsam'], actor, ident, version(d['version']))).fetchone()
            if not r: raise Conflict('Yetki değişti. Güncel bilgiyi yeniden alın.')
            self.store.audit(c, actor, str(ident), 'teblig.yetki:%s%s:%s' % ('h' if h else '-', 'o' if o else '-', d['kapsam']))
        return {'version': r['version']}
