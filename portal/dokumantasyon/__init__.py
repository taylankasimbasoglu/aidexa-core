"""EXA-16 (DOC-K15…K45): Dokümantasyon Yönetimi sayfası; Kalite'nin altında, /kalite/dokumanlar.

Onaylanan prototipin (02.01.2027) ekranları; örnek veri yoktur. Açık aşamalar: oda, dolap, klasör, yetki, talep; doküman, yükleme, sürüm, kilit ve onay. Kayıtlar /panel/people-v1/dokumantasyon
uçlarındadır (aidexa_people/dokumantasyon). AIDEXA_DOKUMANTASYON_ACIK=1 olmadıkça adresler eski portal sayfasını gösterir. Aynı sayfa, Kalite yetkisi
olmayan kişinin talep ve onay işleri için /benim-sayfam?ekran=dokumanlar adresinde de açılır. Ekranlar # ile açılır, yeni Nginx adresi gerekmez.
"""
from pathlib import Path

APP_ID = 'kalite'  # yetki: access-quality-management
ESKI = 'dokumantasyon'  # DOC-K20: MOD-06.04 boş sayfasının yerine geçer
ANAHTAR = 'AIDEXA_DOKUMANTASYON_ACIK'
ADRES = '/kalite/dokumanlar'
VARLIK = '/portal-v127/dokumantasyon/'
KOK = Path(__file__).resolve().parent
SAYFA = (KOK / 'sayfa.html').read_text(encoding='utf-8')
KENDI = frozenset({'ekran.css', 'simge.js', 'temel.js', 'ekranlar.js', 'islemler.js', 'belgeler.js', 'belge-islem.js', 'kabuk.js'})
IK = frozenset({'menu.js', 'menu.css', 'renkli-simge.js'})
ORTAK = frozenset({'bilesenler.css'})
PDFJS = frozenset({'pdf.min.mjs', 'pdf.worker.min.mjs', 'jbig2_nowasm_fallback.js', 'openjpeg_nowasm_fallback.js'})


def klasor(ad):
    """İzinli dosyanın bulunduğu klasör; izinli değilse None. Ortak bileşenler kopyalanmaz, kendi yerinden sunulur."""
    if ad in KENDI: return KOK
    if ad in IK: return KOK.parent / 'insan_kaynaklari'
    if ad in PDFJS: return KOK.parent / 'insan_kaynaklari/pdfjs'
    if ad in ORTAK: return next((d for d in (KOK.parent / 'aidexa_people/static', KOK.parents[1] / 'aidexa_people/static') if (d / ad).is_file()), None)
    return None


def menu(katalog):
    """Modül açıkken portal menüsü: Kalite'nin altında yalnız bu modül kalır, MOD-06.04 menüden kalkar (DOC-K20)."""
    def uygulama(a):
        w = a.get('workspace')
        if a['id'] != APP_ID or not w: return a
        return {**a, 'workspace': {**w, 'sections': [{**s, 'title': 'Dokümantasyon Yönetimi'} for s in w.get('sections', ()) if s['path'] == 'dokumanlar']}}
    return [{**g, 'apps': [uygulama(a) for a in g['apps'] if a['id'] != ESKI]} for g in katalog]
