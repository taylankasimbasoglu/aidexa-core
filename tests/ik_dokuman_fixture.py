"""EXA-121 · Doküman Yönetimi ekranı için bellekte çalışan sentetik sunucu (ik_gercek_fixture.Api üzerine dosya uçları).

Tanım kuralları hr_records'tan, istek ve dosya denetimi dokuman.py ile hassas.py'den gelir; şifreleme ve yetki sorgusu
gerçek PostgreSQL ile tests/test_dokuman_postgres.py içinde denenir. Kişiler ve belgeler uydurmadır.
"""
import json

import hassas_ornek as O
import ik_gercek_fixture as gf
import insan_kaynaklari_fixture as fx

from aidexa_people import dokuman, hassas
from aidexa_people.domain import today
from aidexa_people.talimat_gozden import TalimatGozden

ZAMAN = '2026-12-20T09:00:00+03:00'


class DokumanApi(gf.Api):
    """kapali: dolu ise dosyalar kapalıdır (görev yetkisi ya da anahtar yok). kayip: sonraki yazma işlenir, yanıtı ulaşmaz."""
    def __init__(self, dolu=True):
        super().__init__(gf.KISILER)
        self.dosyalar, self.kapali, self.erisim, self.kayip, self.onaylar, self.gozden = [], '', [], False, {}, {}
        self.yetki('ik', 'İK'), self.yetki('isg', 'İSG Sorumlusu')
        if dolu:
            k = lambda tur, /, **d: self.kayit('dokuman', tur, d, sort=len(self.defter['dokuman']))  # noqa: E731
            self.kat = k('dkategori', ad='Çalışma Kuralları', acik='Kurum içi çalışma kuralları', ic='file', okundu=True, on=True)
            self.kat2 = k('dkategori', ad='Bilgi Formları', acik='Boş formlar', ic='edit', okundu=False, on=True)
            self.grup = k('dgrup', ad='Bilgi İşlem Ekibi', tur='Birim', uye=[self.b('BTM')['id']], on=True)
            self.klasor = k('dklasor', kat=self.kat, ad='Mesai Düzeni', erisim=None, okundu='devral', aciklama='Hafta sonu dahil', on=True)
            self.sablon = k('dsablon', ad='Mesai Formu', klasor=self.klasor, surum='1.2', dosya='mesai.docx', acik='Boş form', on=True)
            self.belge_ = self.dosya('klasor', 'Mesai Kuralları.pdf', hedef=self.klasor, surum='2.0', okundu=True)
            self.tal = gf.kimlik('talimat', '1')
            d = self.dosya('talimat', 'Ziyaretçi.pdf', hedef=self.tal, surum='1.0', okundu=True)
            self.tal = k('dtalimat', ad='Ziyaretçi karşılama', tur='kural', ozet='Ziyaretçi girişinde yapılacaklar', surum='1.0', dosya=d, yayin=today().isoformat(),
                         hedef=dict(tum=True, birimler=[], unvanlar=[], loks=[], kisiler=[]), onay=True, sure=10, yeniden=True, on=True)
            self.dosyalar[-1]['hedef'] = self.tal
            self.pb = self.dosya('personel', 'sozlesme-taramasi.pdf', subject='kisi-3', tur='Sözleşme', surum='1.0', imza='2026-01-05', imza_tur='Islak imza', baslik='İş sözleşmesi')

    def dosya(self, yer, ad, ident=None, veri=None, **k):
        d = dict(id=ident or gf.kimlik('dosya', str(len(self.dosyalar))), yer=yer, hedef=None, subject=None, tur=None, surum='1.0', imza=None, imza_tur=None, kitle=None, okundu=False, sablon=None, gecerli=True,
                 bicim='application/pdf', boyut=1, version=1, created_by='kisi-1', created_at=ZAMAN, yaz=True, dosya=ad)
        self.dosyalar.append(dict(d, veri=veri or O.pdf(), **{x: k[x] for x in k if x not in d}) | {x: k[x] for x in k if x in d})
        return d['id']

    def gunluk_yaz(self, metin): self.defter_gunluk['dokuman'].insert(0, dict(topic='Belge', summary=metin, actor='kisi-0', created_at=ZAMAN))

    def oku(self, yol):
        j = super().oku(yol)
        if yol == '/admin/hr/records/dokuman':
            j.update(yetkiler=[{'code': y['code'], 'name': y['name']} for y in self.yetkiler], yaz=not self.kapali, kapali=self.kapali, onaylar=self.onaylar, numaralar={}, gozden=self.gozden, dosyalar=[] if self.kapali else [{k: v for k, v in d.items() if k != 'veri'} for d in self.dosyalar])
        return j

    def yaz(self, yontem, yol, d):
        bol = yol.split('/')
        if bol[2:4] != ['hr', 'documents']:
            if yol.endswith('/records/dokuman'):  # dokuman.Dokumanlar._denet
                for x in d['changes']:
                    if x['data'] is None and any(x['id'] in (f['hedef'], f['sablon'], *(f['kitle'] or ())) for f in self.dosyalar):
                        return 409, {'error': 'Kayıtlı dosyası var, silinemez. Pasife alabilirsiniz.'}
            return super().yaz(yontem, yol, d)
        if bol[-1] == 'remind':
            return super().yaz(yontem, yol, d)
        if bol[-1] in ('review', 'review-interval'):
            m, g = TalimatGozden(gf.DogrulayanStore(), None), self.gozden[bol[5]]
            gf.dogrula(m.tamam if bol[-1] == 'review' else m.aralik, 'kisi-0', bol[5], d)
            if bol[-1] == 'review': g.update(sonraki='2027-12-20', kalan=365); g['kontroller'].insert(0, {'gun': '2026-12-20', 'ad': 'Ren Kobayashi', 'not': d['not']})
            else: g.update(ozel=d['ay'], **({'sonraki': None, 'kalan': None} if d['ay'] == 0 else {}))
            return 200, g
        m, ne, ident = dokuman.Dokumanlar(gf.DogrulayanStore(), None), bol[4], bol[5]
        gf.dogrula({'folder': m.yukle, 'instruction': m.talimat, 'personal': m.personel_degis if yontem == 'PATCH' else m.personel}[ne], 'kisi-0', ident, d)
        if self.kapali:
            return 403, {'error': self.kapali}
        if yontem == 'PATCH':
            o = next(x for x in self.dosyalar if x['id'] == ident)
            if o['version'] != d['version'] or not o['gecerli']:
                return 409, {'error': dokuman.DEGISTI}
            o.update(dict(gecerli=False, neden=d['reason']) if d['action'] == 'void' else dict(tur=d['tur'], baslik=d['baslik'], surum=d['surum'], imza=d['imza'], imza_tur=d['imzaTur']), version=o['version'] + 1)
            self.gunluk_yaz('Personel belgesi ' + ('geçersiz kılındı' if d['action'] == 'void' else 'güncellendi'))
            return 200, {'id': ident}
        if any(x['id'] == ident for x in self.dosyalar):
            return 409, {'error': 'Bu kayıt zaten mevcut'}
        bicim, veri = hassas.belge_coz(d['icerik'])
        ad = hassas.belge_adi(d['ad'], bicim)
        if ne == 'folder':
            self.dosya('klasor', ad, ident, veri, hedef=d['klasor'], surum=d['surum'], kitle=d['kitle'], okundu=d['okundu'], sablon=d['sablon'], bicim=bicim, created_by='kisi-0')
            self.gunluk_yaz('Belge yüklendi: ' + ad)
        elif ne == 'instruction':
            kod, j = self.kayit_yaz('dokuman', {'changes': [{'kind': 'dtalimat', 'id': d['id'], 'version': d['version'], 'subject': None, 'sort': 0, 'data': dict(d['data'], dosya=ident, yayin=today().isoformat())}], 'topic': 'Talimat', 'summary': 'Talimat/kural yayınlandı: ' + d['data']['ad']})
            if kod != 200:
                return kod, j
            self.dosya('talimat', ad, ident, veri, hedef=d['id'], surum=d['data']['surum'], created_by='kisi-0')
        else:
            if any(x['subject'] == d['subject'] and x['gecerli'] and (x['tur'], x['surum'], x['baslik']) == (d['tur'], d['surum'], d['baslik']) for x in self.dosyalar):
                return 409, {'error': 'Bu personel için aynı belge ve sürüm zaten kayıtlı'}
            self.dosya('personel', ad, ident, veri, subject=d['subject'], tur=d['tur'], surum=d['surum'], imza=d['imza'], imza_tur=d['imzaTur'], baslik=d['baslik'], created_by='kisi-0')
            self.gunluk_yaz('Personel belgesi eklendi')
        return 200, {'id': ident}

    def handler(self, sonraki):
        asil = super().handler(sonraki)

        def handle(route):
            r, on = route.request, fx.BASE + gf.KOK + '/admin/hr/documents/'
            if r.url.startswith(on) and r.method == 'GET':
                ident, _, islem = r.url[len(on):].partition('?islem=')
                assert islem in ('goruntule', 'indir')
                if self.zorla.get('dosya'):
                    return route.fulfill(status=self.zorla['dosya'][0], content_type='application/json', body=json.dumps({'error': self.zorla['dosya'][1]}))
                d = next(x for x in self.dosyalar if x['id'] == ident)
                self.erisim.append((ident, islem))
                self.gunluk_yaz(('Belge görüntülendi: ' if islem == 'goruntule' else 'Belge indirildi: ') + d['dosya'])
                return route.fulfill(status=200, content_type=d['bicim'], body=d['veri'])
            if self.kayip and r.method != 'GET' and r.url.startswith(fx.BASE + gf.KOK):
                self.kayip = False
                assert self.yaz(r.method, r.url[len(fx.BASE + gf.KOK):], json.loads(r.post_data))[0] == 200
                return route.abort()
            return asil(route)
        return handle
