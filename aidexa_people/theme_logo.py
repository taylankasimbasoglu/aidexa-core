"""DS-07 / EXA-64 (2dd514c2, 8db1b6ad): panelden PNG logo yukleme, onizleme, yayin ve geri alma.

Kurallar (8db1b6ad): yalniz PNG (dosya turu uzantidan degil icerikten, PNG imzasi ve Pillow okumasiyla dogrulanir),
seffaf zemin (alfa kanalinda en az bir seffaf piksel), en az 512x512 piksel, en fazla 2 MB.
Gecmeyen dosya kaydedilmez; hata kodu (code) ve Turkce mesaj doner.
Depolama: PostgreSQL bytea (theme_logo_asset). Fabrika logosu: depodaki/imajdaki dosya (aktif isaretci NULL).
Yayin ve geri alma tek islemdir; her islem theme_audit'e ve theme_notification'a yazilir (15a482d2).
"""
import base64
import binascii
import hashlib
import io
import os
from uuid import uuid4
from .domain import Invalid, Conflict, Missing, text, shape, version
from .db import uuid
from .theme import theme_enabled
from .theme_notify import notify

LOGO_LOCK = 8216041
MIN_PX = 512
MAX_BYTES = 2 * 1024 * 1024
MAX_SIDE = 20000  # veritabani sinirina (theme_logo_asset) uyum
MAX_PIXELS = 40_000_000
ENCODED_LIMIT = 3 * 1024 * 1024  # base64 metni icin ust sinir (ikili 2 MB'a karsilik gelir)
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
HERE = os.path.dirname(os.path.abspath(__file__))
FACTORY_CANDIDATES = (os.path.join(HERE, '..', 'aidexa-logo.png'), os.path.join(HERE, '..', 'portal', 'aidexa-logo.png'))
BRAND_CACHE_SECONDS = 5 * 60  # herkese acik logo icin tarayici onbellegi
LIMITS = {'minPx': MIN_PX, 'maxBytes': MAX_BYTES, 'format': 'png', 'transparent': True}


class LogoRejected(Invalid):
    """Gecmeyen yukleme: code makine kodu, Turkce mesaj istisna metnidir."""
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def has_transparency(img):
    """Alfa kanalinda en az bir piksel opak degilse seffaf sayilir."""
    rgba = img if img.mode == 'RGBA' else img.convert('RGBA')
    return rgba.getchannel('A').getextrema()[0] < 255


def inspect_png(data):
    """Yuklenen veriyi dogrular; (genislik, yukseklik) doner. Gecmezse LogoRejected."""
    if not isinstance(data, (bytes, bytearray)) or not data: raise LogoRejected('LOGO_EMPTY', 'Dosya boş.')
    if len(data) > MAX_BYTES: raise LogoRejected('LOGO_TOO_LARGE', 'Logo dosyası en çok 2 MB olabilir.')
    if not bytes(data[:8]) == PNG_SIGNATURE: raise LogoRejected('LOGO_NOT_PNG', 'Yalnız PNG dosyası yüklenebilir.')
    from PIL import Image
    try:
        img = Image.open(io.BytesIO(data))
        if img.format != 'PNG': raise LogoRejected('LOGO_NOT_PNG', 'Yalnız PNG dosyası yüklenebilir.')
        w, h = img.size
    except LogoRejected: raise
    except Exception: raise LogoRejected('LOGO_CORRUPT', 'Dosya okunamadı; PNG bozuk olabilir.') from None
    if w < MIN_PX or h < MIN_PX: raise LogoRejected('LOGO_TOO_SMALL', f'Logo en az {MIN_PX}×{MIN_PX} piksel olmalı (yüklenen {w}×{h}).')
    if w > MAX_SIDE or h > MAX_SIDE or w * h > MAX_PIXELS: raise LogoRejected('LOGO_TOO_LARGE_PIXELS', 'Logo çözünürlüğü çok büyük.')
    try:
        img.load()
    except Exception: raise LogoRejected('LOGO_CORRUPT', 'Dosya okunamadı; PNG bozuk olabilir.') from None
    if getattr(img, 'is_animated', False): raise LogoRejected('LOGO_ANIMATED', 'Hareketli PNG desteklenmiyor.')
    if not has_transparency(img): raise LogoRejected('LOGO_NOT_TRANSPARENT', 'Logo şeffaf zeminli olmalı.')
    return w, h


def decode_upload(value):
    if not isinstance(value, str) or not value: raise LogoRejected('LOGO_EMPTY', 'Dosya boş.')
    if len(value) > ENCODED_LIMIT: raise LogoRejected('LOGO_TOO_LARGE', 'Logo dosyası en çok 2 MB olabilir.')
    try:
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise LogoRejected('LOGO_BAD_ENCODING', 'Dosya içeriği çözümlenemedi.') from None


class ThemeLogo:
    def __init__(self, store, factory_path=None):
        self.store = store; self._factory_path = factory_path; self._factory = None

    def factory(self):
        """Fabrika logosu: dosya icerigi, sha256 ve boyut. Boyut kurali fabrika icin uygulanmaz."""
        if self._factory is None:
            path = self._factory_path or next((p for p in FACTORY_CANDIDATES if os.path.isfile(p)), None)
            if path is None: raise Missing('Fabrika logosu bulunamadı')
            with open(path, 'rb') as f: data = f.read()
            self._factory = {'content': data, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
        return self._factory

    def audit(self, c, actor, action, ident, ver, old, new):
        c.execute("INSERT INTO aidexa_people.theme_audit(actor,action,area,scope,revision_id,revision_version,old_value,new_value) VALUES(%s,%s,'logo','web',%s,%s,%s,%s)",
                  (actor, action, ident, ver, _jsonb(old), _jsonb(new)))

    def _lock_active(self, c):
        c.execute('SELECT pg_advisory_xact_lock(%s)', (LOGO_LOCK,))
        return c.execute('SELECT revision_id,version FROM aidexa_people.theme_logo_active WHERE singleton FOR UPDATE').fetchone()

    @staticmethod
    def _expect(cur, expected):
        if type(expected) is not int or expected < 0: raise Invalid('Geçersiz aktif sürüm')
        if cur['version'] != expected: raise Conflict('Aktif logo değişti. Güncel bilgiyi yeniden alın.')

    @staticmethod
    def _set_active(c, actor, rev):
        return c.execute('UPDATE aidexa_people.theme_logo_active SET revision_id=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE singleton RETURNING version',
                         (rev, actor)).fetchone()['version']

    # ---------------- acik (kimlik gerektirmez) ----------------
    def serve(self):
        """Portal ve giris ekrani icin aktif logo. Anahtar kapaliyken veya veri okunamazsa fabrika logosu (guvenli varsayilan)."""
        if not theme_enabled(): return self.factory()
        try:
            with self.store.tx() as c:
                row = c.execute('SELECT a.sha256,a.content FROM aidexa_people.theme_logo_active ac JOIN aidexa_people.theme_logo_revision r ON r.id=ac.revision_id '
                                'JOIN aidexa_people.theme_logo_asset a ON a.sha256=r.sha256 WHERE ac.singleton').fetchone()
        except Exception:
            return self.factory()
        if row: return {'content': bytes(row['content']), 'sha256': row['sha256']}
        return self.factory()

    # ---------------- yonetici ----------------
    def admin_state(self):
        with self.store.tx() as c:
            act = c.execute('SELECT revision_id,version,updated_by,updated_at FROM aidexa_people.theme_logo_active WHERE singleton').fetchone()
            items = c.execute('SELECT r.id,r.name,r.status,r.version,r.sha256,r.created_by,r.created_at,r.published_by,r.published_at,r.withdrawn_by,r.withdrawn_at,'
                              'a.width,a.height,a.byte_size FROM aidexa_people.theme_logo_revision r JOIN aidexa_people.theme_logo_asset a ON a.sha256=r.sha256 '
                              'ORDER BY r.created_at DESC LIMIT 200').fetchall()
        f = self.factory()
        return {'active': act, 'items': items, 'factory': {'sha256': f['sha256'], 'bytes': f['bytes']}, 'limits': LIMITS}

    def image(self, ident):
        ident = uuid(ident)
        with self.store.tx() as c:
            row = c.execute('SELECT r.sha256,a.content FROM aidexa_people.theme_logo_revision r JOIN aidexa_people.theme_logo_asset a ON a.sha256=r.sha256 WHERE r.id=%s', (ident,)).fetchone()
        if not row: raise Missing('Logo sürümü bulunamadı')
        return {'content': bytes(row['content']), 'sha256': row['sha256']}

    def upload(self, actor, d):
        """Yeni taslak logo. Aktif logo degismez; once onizleme, sonra yayin."""
        shape(d, ('contentBase64',), ('name',))
        name = text(d['name'], 80) if 'name' in d else 'Logo'
        data = decode_upload(d['contentBase64'])
        w, h = inspect_png(data)
        sha = hashlib.sha256(data).hexdigest()
        ident = uuid4()
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (LOGO_LOCK,))
            c.execute('INSERT INTO aidexa_people.theme_logo_asset(sha256,content,width,height,byte_size,uploaded_by) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT (sha256) DO NOTHING',
                      (sha, data, w, h, len(data), actor))
            c.execute('INSERT INTO aidexa_people.theme_logo_revision(id,sha256,name,created_by,updated_by) VALUES(%s,%s,%s,%s,%s)', (ident, sha, name, actor, actor))
            self.audit(c, actor, 'logo.upload', ident, 1, None, {'name': name, 'sha256': sha, 'width': w, 'height': h, 'bytes': len(data)})
        return {'id': ident, 'version': 1, 'status': 'draft', 'sha256': sha, 'width': w, 'height': h, 'byteSize': len(data)}

    def publish(self, actor, ident, d):
        shape(d, ('version', 'activeVersion')); ident = uuid(ident)
        with self.store.tx() as c:
            cur = self._lock_active(c)
            r = c.execute('SELECT id,sha256,name,status,version FROM aidexa_people.theme_logo_revision WHERE id=%s FOR UPDATE', (ident,)).fetchone()
            if not r: raise Missing('Logo sürümü bulunamadı')
            if r['version'] != version(d['version']): raise Conflict('Logo sürümü değişti. Güncel bilgiyi yeniden alın.')
            if r['status'] != 'draft': raise Conflict('Yalnız taslak logo yayınlanabilir')
            self._expect(cur, d['activeVersion'])
            old = cur['revision_id']
            if old is not None:
                c.execute("UPDATE aidexa_people.theme_logo_revision SET status='withdrawn',withdrawn_by=%s,withdrawn_at=clock_timestamp(),version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s AND status='published'", (actor, actor, old))
            c.execute("UPDATE aidexa_people.theme_logo_revision SET status='published',published_by=%s,published_at=clock_timestamp(),version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s", (actor, actor, ident))
            av = self._set_active(c, actor, ident)
            self.audit(c, actor, 'logo.publish', ident, r['version'] + 1, {'activeRevision': str(old) if old else 'factory'}, {'activeRevision': str(ident), 'sha256': r['sha256']})
            notify(c, 'logo.publish', f'Logo yayınlandı: {r["name"]}', actor)
            return {'id': ident, 'version': r['version'] + 1, 'status': 'published', 'activeVersion': av}

    def rollback(self, actor, d):
        """Aktif logoyu daha once yayinlanmis bir surume ya da fabrika logosuna ('factory') dondurur. Yeni denetimli olay; hicbir kayit silinmez."""
        shape(d, ('activeVersion', 'to'))
        to = d['to']
        target = None if to == 'factory' else uuid(to)
        with self.store.tx() as c:
            cur = self._lock_active(c)
            self._expect(cur, d['activeVersion'])
            old = cur['revision_id']
            if old == target: raise Conflict('Seçilen logo zaten aktif')
            if target is not None:
                t = c.execute('SELECT id,sha256,name,status,published_at FROM aidexa_people.theme_logo_revision WHERE id=%s FOR UPDATE', (target,)).fetchone()
                if not t: raise Missing('Logo sürümü bulunamadı')
                if t['published_at'] is None: raise Invalid('Yalnız daha önce yayınlanmış logo geri yüklenebilir')
                if t['status'] == 'withdrawn':
                    c.execute("UPDATE aidexa_people.theme_logo_revision SET status='published',withdrawn_by=NULL,withdrawn_at=NULL,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s", (actor, target))
            if old is not None:
                c.execute("UPDATE aidexa_people.theme_logo_revision SET status='withdrawn',withdrawn_by=%s,withdrawn_at=clock_timestamp(),version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s AND status='published'", (actor, actor, old))
            av = self._set_active(c, actor, target)
            kind = 'logo.factory' if target is None else 'logo.rollback'
            self.audit(c, actor, 'logo.factory_reset' if target is None else 'logo.rollback', target or old, None,
                       {'activeRevision': str(old) if old else 'factory'}, {'activeRevision': str(target) if target else 'factory', 'withdrawn': str(old) if old else None})
            notify(c, kind, 'Logo fabrika logosuna döndürüldü' if target is None else 'Logo önceki sürüme döndürüldü', actor)
            return {'activeRevision': target, 'activeVersion': av}

    def notifications(self, sub):
        with self.store.tx() as c:
            rows = c.execute('SELECT n.id,n.kind,n.message,n.actor,n.created_at FROM aidexa_people.theme_notification n '
                             'WHERE NOT EXISTS (SELECT 1 FROM aidexa_people.theme_notification_read r WHERE r.notification_id=n.id AND r.subject=%s) '
                             'ORDER BY n.id DESC LIMIT 50', (sub,)).fetchall()
        return {'items': rows}

    def mark_read(self, sub, ident):
        if type(ident) is not int or ident < 1: raise Invalid('Geçersiz bildirim kimliği')
        with self.store.tx() as c:
            if not c.execute('SELECT 1 FROM aidexa_people.theme_notification WHERE id=%s', (ident,)).fetchone(): raise Missing('Bildirim bulunamadı')
            c.execute('INSERT INTO aidexa_people.theme_notification_read(notification_id,subject) VALUES(%s,%s) ON CONFLICT DO NOTHING', (ident, sub))
        return {'id': ident, 'read': True}


def _jsonb(v):
    from psycopg.types.json import Jsonb
    return None if v is None else Jsonb(v)
