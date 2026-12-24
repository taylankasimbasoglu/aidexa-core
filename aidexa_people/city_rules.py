"""Opt-in offline coarse IP lookup and deterministic image selection."""
import ipaddress,json,os
from functools import lru_cache
from pathlib import Path
from datetime import datetime,timezone,timedelta
from .domain import Invalid
LIGHTS=('any','day','night')
CONDITIONS=('any','clear','cloudy','fog','rain','snow','storm')
def tags(d):
    a=d.get('light','any');b=d.get('condition','any')
    if a not in LIGHTS or b not in CONDITIONS:raise Invalid('Geçersiz fotoğraf koşulu')
    return a,b

def weather_condition(code):
    if code==0:return 'clear'
    if code in (1,2,3):return 'cloudy'
    if code in (45,48):return 'fog'
    if code in (51,53,55,56,57,61,63,65,66,67,80,81,82):return 'rain'
    if code in (71,73,75,77,85,86):return 'snow'
    if code in (95,96,99):return 'storm'
    return None

def fresh(w,now=None):
    # Hava durumu saatte bir yenilenir (EXA-119): bir saat + zamanlayıcı ve çağrı payı.
    now=now or datetime.now(timezone.utc)
    return bool(w and now-timedelta(minutes=75)<=w['fetched_at']<=now+timedelta(minutes=1) and now-timedelta(hours=2)<=w['observed_at']<=now+timedelta(minutes=20))

def choose_images(rows,w,now=None):
    current=fresh(w,now);light=('day' if w['is_day'] else 'night') if current else None
    condition=weather_condition(w['code']) if current else None
    # Keep matching and unconditional images in configured order; never show incompatible tags.
    return [r for r in rows if r.get('light','any') in ('any',light) and r.get('condition','any') in ('any',condition)]

@lru_cache(maxsize=4)
def _load(path,mtime,size):
    if size>2_000_000:raise ValueError('IP mapping too large')
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(data,list) or len(data)>20000:raise ValueError('Invalid IP mapping')
    import re
    out=[];seen=set()
    for r in data:
        if not isinstance(r,dict) or set(r)!= {'network','city'} or not isinstance(r['city'],str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,39}',r['city']):raise ValueError('Invalid IP mapping row')
        net=ipaddress.ip_network(r['network'],strict=True)
        if net in seen or net.prefixlen< (8 if net.version==4 else 16):raise ValueError('Duplicate or overly broad network')
        seen.add(net);out.append((net,r['city']))
    return tuple(sorted(out,key=lambda x:x[0].prefixlen,reverse=True))

def lookup_ip(raw,path=None):
    """No network request, storage or logging of IP. Fail closed on missing/invalid mapping."""
    try:
        ip=ipaddress.ip_address(raw)
        if not ip.is_global or ip.is_multicast or ip.is_reserved:return None
        path=path or os.environ.get('AIDEXA_CITY_IP_MAP')
        if not path:return None
        stat=Path(path).stat();rows=_load(path,stat.st_mtime_ns,stat.st_size)
        return next((city for net,city in rows if net.version==ip.version and ip in net),None)
    except (OSError,ValueError,TypeError,KeyError):return None

def select_city(cities,prefs,detected=None):
    manual=next((x for x in cities if x['name']==prefs.get('cityName')),None)
    auto=prefs.get('cityMode')=='auto'
    match=next((x for x in cities if x['code']==detected),None) if auto else None
    return (match,'unit') if match else (manual,'manual-fallback' if auto else 'manual')
