"""Validation and calendar calculations, independent of database/framework."""
import calendar
import re
import time
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

class Invalid(ValueError): pass
class Conflict(Exception): pass
class Missing(Exception): pass
class Forbidden(Exception): pass
TZ = ZoneInfo('Europe/Istanbul')
LEVELS = ((1,'İlk Yılımız'),(3,'Deneyim'),(5,'Kurumsal Birikim'),(10,'Kurumsal Kıdem'),(15,'Değerli Yolculuk'),(20,'Kurumsal Emektar'))
PREFS = frozenset('city tenure badge leave family holidays events announcements celebrate auto images weather clock development recognition inspiration achievements feedback support colleagues news aidPrices sidebarCollapsed shareBirthday shareService calendarReminders'.split())
SLIDE_SECONDS=(5,7,10,15,30,60)
KINDS={'child':'Çocuğumun doğum günü','spouse':'Eşimin doğum günü','marriage':'Evlilik yıl dönümü','self':'Doğum günüm','other':'Doğum günü'}
EVENTS={'birth':'Doğum günü','marriage':'Evlilik yıl dönümü','death':'Vefat günü','other':'Özel gün'}

def family_label(kind,event): return KINDS[kind] if event=='birth' else EVENTS[event]

def text(v, limit=100, required=True):
    if not isinstance(v,str): raise Invalid('Geçersiz metin')
    v=v.strip()
    if len(v)>limit or (required and not v) or any(ord(c)<32 for c in v): raise Invalid('Geçersiz metin uzunluğu veya karakter')
    return v

REGISTRY_RE=re.compile(r'P[0-9]{7}')
def registry_no(v,required=True):
    """A-24: Personel Sicil Numarasi: P + 7 rakam. required=False iken None 'degisiklik yok' demektir."""
    if v is None or (isinstance(v,str) and not v.strip()):
        if required: raise Invalid('Personel Sicil Numarası zorunludur')
        return None
    if not isinstance(v,str) or not REGISTRY_RE.fullmatch(v.strip()): raise Invalid('Biçim P + 7 rakam olmalı (örn. P3407001)')
    return v.strip()

def subject(v):
    if not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',v): raise Invalid('Geçersiz kullanıcı kimliği')
    return v

def shape(d, required, optional=()):
    if not isinstance(d,dict) or not set(required)<=d.keys() or d.keys()-set(required)-set(optional): raise Invalid('Geçersiz alanlar')
    return d

def version(v):
    if type(v) is not int or not 1<=v<2**63-1: raise Invalid('Geçersiz kayıt sürümü')
    return v

def boolean(v):
    if type(v) is not bool: raise Invalid('Geçersiz seçim')
    return v

def day(v):
    if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v): raise Invalid('Geçersiz tarih')
    try: return date.fromisoformat(v)
    except ValueError: raise Invalid('Geçersiz tarih') from None

def today(): return datetime.now(TZ).date()

def amount(v):
    if isinstance(v,bool) or not isinstance(v,(str,int,float)): raise Invalid('Geçersiz izin günü')
    try: d=Decimal(str(v))
    except InvalidOperation: raise Invalid('Geçersiz izin günü') from None
    if not d.is_finite() or not 0<=d<=99999 or d.as_tuple().exponent < -2: raise Invalid('Geçersiz izin günü')
    return d

def family(d):
    """kind: yakınlık, event: günün türü, date: yılıyla tarih. 'marriage' yakınlığı yalnız eski kayıtlarda vardır."""
    shape(d,('name','kind','event','date'))
    if not isinstance(d['kind'],str) or d['kind'] not in KINDS or d['kind']=='marriage': raise Invalid('Yakınlığı seçin')
    if not isinstance(d['event'],str) or d['event'] not in EVENTS: raise Invalid('Günün türünü seçin')
    t=day(d['date'])
    if not date(1900,1,1)<=t<=today(): raise Invalid('Tarih 1900 yılından önce ve bugünden sonra olamaz')
    return (text(d['name']),d['kind'],d['event'],t.year,t.month,t.day)

def prefs(d):
    shape(d,(),PREFS|{'cityName','cityMode','celebrationDays','calendarReminderDays','slideSeconds'})
    out={k:boolean(v) for k,v in d.items() if k in PREFS}
    if 'cityMode' in d:
        if d['cityMode'] not in ('manual','auto'):raise Invalid('Geçersiz şehir seçim modu')
        out['cityMode']=d['cityMode']
    if 'cityName' in d: out['cityName']=text(d['cityName'],100,False)
    if 'celebrationDays' in d:
        v=d['celebrationDays']
        if type(v) is not int or not 0<=v<=30: raise Invalid('Geçersiz kutlama süresi')
        out['celebrationDays']=v
    if 'calendarReminderDays' in d:
        v=d['calendarReminderDays']
        if type(v) is not int or not 0<=v<=30: raise Invalid('Geçersiz hatırlatma süresi')
        out['calendarReminderDays']=v
    if 'slideSeconds' in d:  # KAR-053: herkes kendi süresini seçer; seçmeyende yöneticinin süresi geçerlidir
        v=d['slideSeconds']
        if type(v) is not int or v not in SLIDE_SECONDS: raise Invalid('Geçersiz slayt süresi')
        out['slideSeconds']=v
    return out

def occurrence(y,m,d): return date(y,m,min(d,calendar.monthrange(y,m)[1]))
def next_day(m,d,now=None):
    now=now or today(); candidate=occurrence(now.year,m,d)
    return candidate if candidate>=now else occurrence(now.year+1,m,d)

def tenure(start,now=None):
    if start is None: return None
    now=now or datetime.now(TZ)
    if now.tzinfo is None: raise Invalid('Saat dilimi gerekli')
    now=now.astimezone(TZ)
    if start>now.date(): return None
    def add_months(months):
        y,m=divmod(start.year*12+start.month-1+months,12)
        return occurrence(y,m+1,start.day)
    months=(now.year-start.year)*12+now.month-start.month
    if add_months(months)>now.date(): months-=1
    years, rem=divmod(months,12)
    days=(now.date()-add_months(months)).days
    anniversary=next_day(start.month,start.day,now.date())
    badges=[{'years':y,'label':label,'earned':years>=y,'date':occurrence(start.year+y,start.month,start.day).isoformat()} for y,label in LEVELS]
    return dict(values=[years,rem,days,now.hour,now.minute],years=years,badges=badges,nextAnniversary=anniversary.isoformat(),remainingDays=(anniversary-now.date()).days,precision='date_start_midnight')

# A-21 (oturum suresi karari 16.12.2026): yonetici MFA tazeligi KAYAN penceredir; kural portal/mfa_policy.py ile ayni
# olmali (paket bagimsizligi icin kopya; tests/test_admin_reverify.py esitligi dogrular). Pencere (sn) yonetim
# panelinden ayarlanir; verilmezse varsayilan 120 dk. seen: oturumdaki son basarili yonetici istegi zamani.
ADMIN_MFA_MAX_AGE=7200

def admin_allowed(roles, claims, expected_acr, sub, now=None, seen=None, max_age=ADMIN_MFA_MAX_AGE, role='portal-admin'):
    # role: EXA-121 İK yöneticisi aynı MFA ve tazelik kuralından geçer; hangi uçta geçerli olduğu ik_erisim.py'dedir.
    t=claims.get('auth_time') if isinstance(claims,dict) else None
    now=time.time() if now is None else now
    last=max(t,seen) if type(t) in (int,float) and type(seen) in (int,float) else t
    return bool(roles and {'portal-access',role}<=set(roles) and expected_acr and isinstance(claims,dict) and claims.get('active') is True and claims.get('sub')==sub and claims.get('acr')==expected_acr and type(t) in (int,float) and 0<=now-last<=max_age)

def indirme_adi(r,ad):
    """İndirilen dosyanın adı. Türkçe harf (ğ, ş, ı, İ) başlıkta düz yazılamaz, sunucu 500 verir; bu yüzden UTF-8 olarak kodlanır."""
    from urllib.parse import quote
    if ad.isascii(): r.headers.set('Content-Disposition','attachment',filename=ad)
    else: r.headers['Content-Disposition']="attachment; filename*=UTF-8''"+quote(ad,safe='')
