"""EXA-114: kurallar, bildirimler, kullanım durumları, onay akışları, kurum logosu ve çıktı formları (K-28, K-29, K-77, K-80, K-81, K-88)."""
import base64

from ..arsiv.hizmet import dizi, evet, metin, sec, tam
from ..domain import Conflict, Invalid
from . import kurallar as K

FORM = {'stok-giris': 'Stok giriş zimmet belgesi', 'zimmet': 'Zimmet verme', 'ic-transfer': 'İç transfer', 'dis-transfer': 'Dış transfer', 'teslim': 'Teslim alma', 'ic-iade': 'İç transfer iadesi', 'iade': 'Yaprak / koçan iadesi', 'donem-iade': 'Dönemlik iade', 'sirtlik': 'Klasör sırtlığı', 'rapor': 'Rapor üst ve alt bilgisi', **K.RAPOR}
ZORUNLU = {**{f: ('no', 'tarih', 'yaprak', 'kocan', 'onay', 'eden', 'alan') for f in list(FORM)[:8]}, 'sirtlik': ('klasor', 'aralik'), **{f: ('baslik', 'tablo') for f in ('rapor', *K.RAPOR)}}
VERI = ('baslik', 'no', 'tarih', 'cikti', 'birim', 'depo', 'gonderen', 'aliciad', 'tur', 'durum', 'aciklama', 'karar', 'yaprak', 'kocan', 'tablo', 'onay', 'eden', 'alan', 'suzgec', 'kisi', 'klasor', 'sirtlik', 'aralik', 'belge', 'toplam', 'metin', 'logo', 'cizgi', 'kutu')
LOGO = 200_000


class Ayarlar:
    def genel(self, o, d):
        o.iste('ayarlar'); g = dict(o.ayar.get('genel') or {}); D = d.get('degerler'); L = []
        if not isinstance(D, dict) or not D or not set(D) <= set(K.GENEL): raise Invalid('Ayar geçersiz')
        for k in D:
            v = K.GENEL[k]; g[k] = evet(D, k) if isinstance(v, bool) else tam(D, k, f'Değer {v[1]} ile {v[2]} arasında bir tam sayı olmalı', v[1], v[2]); L.append(f'{k}: {g[k]}')
        o.v.ayar_yaz('genel', g, o.sub); o.iz('Ayar', 'genel', ', '.join(L)); return 'Ayarlar kaydedildi'
    def bildirim_ayar(self, o, d):
        o.iste('ayarlar'); D = d.get('degerler')
        if not isinstance(D, dict) or not set(D) <= set(K.OLAY): raise Invalid('Bildirim geçersiz')
        o.v.ayar_yaz('bildirim', {k: False for k in D if not evet(D, k)}, o.sub); o.iz('Ayar', 'bildirim', 'Kapalı bildirimler: ' + (', '.join(K.OLAY[k] for k in D if not D[k]) or 'yok')); return 'Bildirim ayarları kaydedildi'
    def durumlar(self, o, d):
        """Kullanım durumları: üç temel durum değişmez, altına kurumun kendi adları eklenir."""
        o.iste('ayarlar'); L = []
        for x in dizi(d, 'satirlar', 30, True):
            if not isinstance(x, dict): raise Invalid('Satır geçersiz')
            L.append({'ad': metin(x, 'ad', 40, 'Durum adı zorunlu'), 'tur': sec(x, 'kayit', K.KAYIT_TUR, 'Durumun karşılığını seçin')})
        ad = [K.sade(x['ad']) for x in L] + [K.sade(v) for v in K.KAYIT_TUR.values()]
        if len(set(ad)) != len(ad): raise Conflict('Aynı adla iki durum olamaz')
        o.v.ayar_yaz('durum', L, o.sub); o.iz('Ayar', 'durum', 'Kullanım durumları: ' + (', '.join(x['ad'] for x in L) or 'yalnız temel durumlar')); return 'Kullanım durumları kaydedildi'
    def akis_ayar(self, o, d):
        """Onay adımlarının sırası. Sayım yapan ve belgenin sahibi olan müdürlüğün adımları değişmez."""
        o.iste('tanimlar'); a = sec(d, 'akis', [k for k in K.AKIS if k not in K.AKIS_SABIT], 'Bu akışın adımları değişmez'); L = dizi(d, 'adimlar', 5); g = dict(o.ayar.get('akis') or {})
        if any(not isinstance(x, str) or x not in K.AKIS[a][1] for x in L) or len(set(L)) != len(L): raise Invalid('Onay adımı geçersiz')
        g[a] = L
        if tuple(L) == K.AKIS[a][1]: g.pop(a)
        o.v.ayar_yaz('akis', g, o.sub); o.iz('Ayar', 'akis', f"{K.AKIS[a][0]}: {' > '.join(L)}"); return K.AKIS[a][0] + ' onay adımları kaydedildi. Değişiklik bundan sonra açılan kayıtlarda geçerlidir.'
    def logo(self, o, d):
        o.iste('ayarlar'); v = d.get('veri')
        if v is None: o.v.ayar_yaz('logo', None, o.sub); o.iz('Ayar', 'logo', 'Kurum logosu kaldırıldı'); return 'Kurum logosu kaldırıldı'
        try: b = base64.b64decode(v if isinstance(v, str) else '', validate=True)
        except ValueError: b = b''
        tip = 'image/png' if b[:8] == b'\x89PNG\r\n\x1a\n' else 'image/jpeg' if b[:3] == b'\xff\xd8\xff' else None
        if not tip: raise Invalid('Logo PNG ya da JPG dosyası olmalı')
        if len(b) > LOGO: raise Invalid('Logo en çok 200 KB olabilir')
        o.v.ayar_yaz('logo', {'tip': tip, 'veri': v}, o.sub); o.iz('Ayar', 'logo', 'Kurum logosu yüklendi'); return 'Kurum logosu kaydedildi'

    # ---- çıktı formları: her kayıt yeni sürüm
    def form(self, o, d):
        o.iste('formlar'); f = sec(d, 'form', FORM, 'Form geçersiz'); t = d.get('tasarim'); L = []
        if t is not None:
            if not isinstance(t, dict): raise Invalid('Tasarım geçersiz')
            kagit, yon = sec(t, 'kagit', ('A4', 'A5')), sec(t, 'yon', ('Dikey', 'Yatay')); w, h = (210, 297) if kagit == 'A4' else (148, 210); w, h = (w, h) if yon == 'Dikey' else (h, w)
            for x in dizi(t, 'alanlar', 60):
                if not isinstance(x, dict): raise Invalid('Alan geçersiz')
                k = sec(x, 'k', VERI, 'Alan geçersiz'); s = lambda a, en: self._mm(x, a, en)
                L.append({'k': k, 'x': s('x', w), 'y': s('y', h), 'w': s('w', w), 'h': s('h', h), 'b': tam(x, 'b', 'Yazı boyutu 6 ile 48 arasında olmalı', 6, 48), 'kalin': evet(x, 'kalin'), 'italik': evet(x, 'italik'), 'hiza': sec(x, 'hiza', ('sol', 'orta', 'sag')), 'gizli': evet(x, 'gizli'), 'metin': metin(x, 'metin', 300)})
            eksik = [z for z in ZORUNLU[f] if not any(x['k'] == z and not x['gizli'] for x in L)]
            if eksik: raise Invalid('Zorunlu alanlar formdan çıkarılamaz')
            t = {'kagit': kagit, 'yon': yon, 'alanlar': L}
        n = o.v.bir('SELECT coalesce(max(surum),0)+1 AS n FROM aidexa_people.bky_form WHERE form=%s', f)['n']; o.v.ekle('form', form=f, surum=n, tasarim=t or {}, kim=o.kim, kisi=o.sub); o.iz('Form', f, f'{FORM[f]} · sürüm {n}' + ('' if t else ' · varsayılan tasarım')); return f'{FORM[f]}: sürüm {n} kaydedildi', [n]
    @staticmethod
    def _mm(x, a, en):
        v = x.get(a)
        if type(v) not in (int, float) or not 0 <= v <= en: raise Invalid('Alan sayfanın dışına taşıyor')
        return round(v, 1)


def ayar_durum(o):
    L = o.v.liste('form'); adm = o.rol == 'gm.adm'
    return {'genel': K.genel(o.ayar.get('genel')), 'durumlar': o.ayar.get('durum') or [], 'logo': bool(o.ayar.get('logo')), 'akislar': {k: {'ad': v[0], 'adimlar': K.akis(k, o.ayar.get('akis')), 'hepsi': v[1], 'sabit': k in K.AKIS_SABIT} for k, v in K.AKIS.items()},
            'formlar': [{'form': x['form'], 'surum': x['surum'], 'at': x['at'].isoformat(), 'tasarim': x['tasarim'], 'kim': x['kim'] if adm else None} for x in L], 'bildirimAyar': {k: {'ad': v, 'acik': (o.ayar.get('bildirim') or {}).get(k, True)} for k, v in K.OLAY.items()} if adm else None}
