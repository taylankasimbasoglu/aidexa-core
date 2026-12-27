"""EXA-121 (kullanıcı kararı 27.12.2026): personelin iletişim bilgisi değişikliği İK onayından geçer.

Personel cep telefonu, kurumsal hat, dahili ve kurumsal e-postayı ayrı alanlarda düzenler; yalnız değişen alanlar talebe
yazılır (NULL: değişmedi, '': silinsin). Kart, İK onaylayana kadar değişmez. Kişinin tek bekleyen talebi olur; yenisi
bekleyenin yerine geçer.
"""
import re
from uuid import uuid4

from .db import uuid
from .domain import *
from .ik_erisim import KENDI_TALEBI
from .personnel import PHONE_RE, TEXTS

ALANLAR = {'mobile': 'Cep telefonu', 'corporate_line': 'Kurumsal hat', 'extension': 'Dahili', 'work_email': 'Kurumsal e-posta'}
ALAN = 'id,' + ','.join(ALANLAR) + ',reason,status,note,version,created_at,decided_at'
TABLO = 'aidexa_people.contact_request'
EPOSTA = re.compile(r'[^@\s]+@[^@\s]+\.[^@\s]+')


def denetle(alan, deger):
    """Yeni değer; hata metni hangi alanın düzeltileceğini söyler."""
    ad = ALANLAR[alan]
    if not isinstance(deger, str): raise Invalid(ad + ' geçersiz')
    v = text(deger, TEXTS[alan], False)
    if not v: return ''
    if alan == 'work_email':
        if not EPOSTA.fullmatch(v): raise Invalid('Kurumsal e-posta adresi geçersiz')
    elif not PHONE_RE.fullmatch(v): raise Invalid(ad + ' alanına yalnız rakam yazın')
    elif alan == 'mobile' and len(re.sub(r'\D', '', v)) < 10: raise Invalid('Cep telefonu en az 10 rakam olmalı')
    return v


def disa(r):
    return dict(r, id=str(r['id']), created_at=r['created_at'].isoformat(), decided_at=r['decided_at'].isoformat() if r['decided_at'] else None)


class ContactRequests:
    def __init__(self, store): self.store = store

    def _kart(self, c, sub, kilit=False):
        r = c.execute('SELECT ' + ','.join(ALANLAR) + ' FROM aidexa_people.person_detail WHERE subject=%s' + (' FOR UPDATE' if kilit else ''), (sub,)).fetchone()
        return r, {k: (r or {}).get(k) or '' for k in ALANLAR}

    def propose(self, sub, d):
        shape(d, ('version', 'contact', 'reason')); shape(d['contact'], tuple(ALANLAR))
        reason = text(d['reason'], 400) if d['reason'] else ''
        with self.store.tx() as c:
            self.store.lock(c, sub, d['version'], staff=True)
            eski = self._kart(c, sub)[1]; g = d['contact']
            # Değişmeyen alan denetlenmez: karttaki eski biçimli bir numara başka alanın düzeltilmesini engellemez.
            yeni = {k: None if isinstance(g[k], str) and g[k].strip() == eski[k] else denetle(k, g[k]) for k in ALANLAR}
            yeni = {k: None if v == eski[k] else v for k, v in yeni.items()}
            if all(v is None for v in yeni.values()): raise Invalid('Değişen bilgi yok')
            vals = [yeni[k] for k in ALANLAR]
            old = c.execute(f"SELECT id FROM {TABLO} WHERE subject=%s AND status='pending' FOR UPDATE", (sub,)).fetchone()
            if old:
                rid = old['id']
                c.execute(f'UPDATE {TABLO} SET ' + ','.join(k + '=%s' for k in ALANLAR) + ',reason=%s,version=version+1,created_at=clock_timestamp() WHERE id=%s', (*vals, reason, rid))
            else:
                rid = uuid4()
                c.execute(f'INSERT INTO {TABLO}(id,subject,' + ','.join(ALANLAR) + ',reason) VALUES(%s,%s,%s,%s,%s,%s,%s)', (rid, sub, *vals, reason))
            self.store.audit(c, sub, sub, 'contact.request_update')
            return {'requestId': str(rid), 'status': 'pending', 'version': self.store.bump(c, sub)}

    def withdraw(self, sub, rid, d):
        shape(d, ('version',)); rid = uuid(rid)
        with self.store.tx() as c:
            self.store.lock(c, sub, d['version'], staff=True)
            if not c.execute(f"UPDATE {TABLO} SET status='withdrawn',version=version+1,decided_at=clock_timestamp() WHERE id=%s AND subject=%s AND status='pending' RETURNING id", (rid, sub)).fetchone(): raise Missing('Bekleyen talep bulunamadı')
            self.store.audit(c, sub, sub, 'contact.request_withdraw'); return {'version': self.store.bump(c, sub)}

    def mine(self, sub):
        """Bekleyen ya da son 30 günde sonuçlanan en yeni talep; yoksa None."""
        with self.store.tx() as c:
            r = c.execute(f"SELECT {ALAN} FROM {TABLO} WHERE subject=%s AND (status='pending' OR (status IN ('approved','rejected') AND decided_at>clock_timestamp()-interval '30 days')) ORDER BY status='pending' DESC,created_at DESC LIMIT 1", (sub,)).fetchone()
        return disa(r) if r else None

    def pending(self):
        alan = ','.join('r.' + x for x in ALAN.split(',')); eski = ','.join(f"COALESCE(d.{k},'') AS old_{k}" for k in ALANLAR)
        with self.store.tx() as c:
            rows = c.execute(f"SELECT {alan},r.subject,p.first_name,p.last_name,p.registry_no,{eski} FROM {TABLO} r JOIN aidexa_people.person p ON p.subject=r.subject LEFT JOIN aidexa_people.person_detail d ON d.subject=r.subject WHERE r.status='pending' ORDER BY r.created_at LIMIT 500").fetchall()
        return {'items': [disa(r) for r in rows]}

    def decide(self, actor, rid, d, own=True):
        # own=False: İK yöneticisi kendi talebini sonuçlandıramaz (EXA-121).
        shape(d, ('version', 'action', 'note')); v = version(d['version']); rid = uuid(rid); note = text(d['note'], 300) if d['note'] else ''
        if d['action'] not in ('approve', 'reject'): raise Invalid('Geçersiz işlem')
        with self.store.tx() as c:
            # Kilit sırası personel yollarıyla aynıdır: önce kişi, sonra talep, sonra kart.
            r = c.execute(f'SELECT subject FROM {TABLO} WHERE id=%s', (rid,)).fetchone()
            if not r: raise Missing('Talep bulunamadı')
            sub = r['subject']
            if not own and sub == actor: raise Forbidden(KENDI_TALEBI)
            self.store.lock(c, sub)
            r = c.execute(f'SELECT * FROM {TABLO} WHERE id=%s FOR UPDATE', (rid,)).fetchone()
            if r['status'] != 'pending' or r['version'] != v: raise Conflict('Talep güncellendi')
            if d['action'] == 'approve':
                yeni = {k: r[k] for k in ALANLAR if r[k] is not None}
                if self._kart(c, sub, True)[0]: c.execute('UPDATE aidexa_people.person_detail SET ' + ','.join(k + '=%s' for k in yeni) + ',version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE subject=%s', (*yeni.values(), actor, sub))
                else: c.execute('INSERT INTO aidexa_people.person_detail(' + ','.join(yeni) + ',updated_by,subject) VALUES(' + ','.join(['%s'] * (len(yeni) + 2)) + ')', (*yeni.values(), actor, sub))
            status = 'approved' if d['action'] == 'approve' else 'rejected'
            c.execute(f'UPDATE {TABLO} SET status=%s,note=%s,version=version+1,decided_at=clock_timestamp(),decided_by=%s WHERE id=%s', (status, note, actor, rid))
            self.store.audit(c, actor, sub, 'contact.request_' + d['action']); self.store.bump(c, sub); return {'id': str(rid), 'status': status}
