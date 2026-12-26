"""Private celebrations derived only from the authenticated user's records."""
from .domain import occurrence, today, day

def celebrations(profile, family, prefs, on=None, texts=None):
    if not profile or profile.get('type') != 'staff' or not prefs.get('celebrate', True):
        return []
    on = on or today()
    texts = texts or {}  # Benim Sayfam Yönetimi'nde yazılan metinler
    keep = prefs.get('celebrationDays', texts.get('kutGun', 3))
    if type(keep) is not int or not 0 <= keep <= 30: keep = 3
    out = []
    def last(m,d):
        a=occurrence(on.year,m,d)
        return a if a<=on else occurrence(on.year-1,m,d)
    def add(ident,a,message):
        age=(on-a).days
        if 0<=age<=keep: out.append(dict(id=ident+':'+a.isoformat(),date=a.isoformat(),age=age,text=message))
    if profile.get('start'):
        start=day(profile['start']); a=last(start.month,start.day); years=a.year-start.year
        if years>0: add('service',a,texts.get('service','Birlikte {yil} yılı geride bıraktık. Emekleriniz için teşekkür ederiz.').replace('{yil}',str(years)))
    for f in family:
        if f['event']=='death': continue  # vefat günü kutlama mesajı üretmez
        kind=f['kindCode'] if f['event']=='birth' else f['event']; a=last(f['month'],f['day'])
        msg={'marriage':texts.get('anniversary','Evlilik yıl dönümünüz kutlu olsun. Birlikteliğiniz daim olsun.'), 'self':'Doğum gününüz kutlu olsun. Sağlıklı ve mutlu nice yıllara.', 'other':f"{f['name']} özel gününüz kutlu olsun."}.get(kind,texts.get('birthday','İyi ki doğdun {ad}! Sağlık, huzur ve mutluluk dolu nice yıllara.').replace('{ad}',f['name']))
        add('family:'+str(f['id']),a,msg)
    return sorted(out,key=lambda x:(x['age'],x['id']))
