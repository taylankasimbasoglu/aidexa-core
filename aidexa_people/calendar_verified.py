"""Operator-reviewed annual holiday bundles. No calculated lunar dates or remote trust claims."""
from datetime import date,timedelta
from urllib.parse import urlsplit
from .domain import Invalid,shape,day,text,boolean,version

LABELS={'ramadan':'Ramazan Bayramı','sacrifice':'Kurban Bayramı'}

def validate_bundle(year,d):
    if type(year) is not int or not 2000<=year<=2100: raise Invalid('Geçersiz yıl')
    shape(d,('source','reviewed','ramadan','sacrifice','version'))
    source=text(d['source'],500)
    try: u=urlsplit(source)
    except ValueError: raise Invalid('Geçersiz kaynak adresi') from None
    if u.scheme!='https' or u.hostname not in ('diyanet.gov.tr','www.diyanet.gov.tr','vakithesaplama.diyanet.gov.tr') or u.netloc!=u.hostname or not u.path or u.path=='/': raise Invalid('Diyanet kaynak sayfası gerekli')
    if not boolean(d['reviewed']): raise Invalid('Kaynak karşılaştırması onaylanmalı')
    a,b=day(d['ramadan']),day(d['sacrifice'])
    if a.year!=year or (b-a).days not in range(68,73): raise Invalid('Bayram tarihleri tutarsız')
    if d['version'] is not None: version(d['version'])
    return source,a,b

def bundle_rows(bundle):
    rows=[]
    for key,n in [('ramadan',3),('sacrifice',4)]:
        start=bundle[key]; title=LABELS[key]; eve=start-timedelta(days=1)
        for a,b,h,t in [(eve,eve,True,title+' arifesi (13.00)'),(start,start+timedelta(days=n-1),False,title)]:
            rows.append(dict(kind='religious_holiday',title=t,starts=a,ends=b,half_day=h,source=bundle['source']))
    return rows

def merge_holidays(now,manual,bundles,end=None):
    # Exact duplicates disappear; disputed records are quarantined, not deleted.
    years={b['year'] for b in bundles}; conflicts=[]; rows=[]
    generated=[r for b in bundles for r in bundle_rows(b)]
    covered=years | {y for g in generated for y in range(g['starts'].year,g['ends'].year+1)}
    for r in manual:
        if any(r['starts']==g['starts'] and r['ends']==g['ends'] and r.get('half_day')==g['half_day'] for g in generated):
            continue
        if any(r['starts'].year<=y<=r['ends'].year for y in covered):
            conflicts.append(r)
            continue
        rows.append(r)
    rows.extend(generated)
    return [r for r in rows if r['ends']>=now and (end is None or r['starts']<=end)], years, conflicts


def reconcile_bundles(legacy, published):
    """Keep legacy precedence; report non-identical suppressed pairs."""
    selected=list(legacy); conflicts=[]
    for p in sorted(published,key=lambda r:(r['ramadan'],r['sacrifice'],r['source'])):
        overlaps=[b for b in selected if abs((p['ramadan']-b['ramadan']).days)<300 or abs((p['sacrifice']-b['sacrifice']).days)<300]
        if not overlaps: selected.append(p)
        elif not any(p['ramadan']==b['ramadan'] and p['sacrifice']==b['sacrifice'] for b in overlaps):
            conflicts.append(p)
    return selected,conflicts


def coverage_fingerprint(year, bundles):
    """Version 2 binds all bundles intersecting the civil year, including arifes."""
    import hashlib, json
    lo, hi = date(year,1,1), date(year,12,31)
    rows=sorted((b['year'],b['source'],b['ramadan'].isoformat(),b['sacrifice'].isoformat()) for b in bundles if any(r['starts']<=hi and r['ends']>=lo for r in bundle_rows(b)))
    return hashlib.sha256(json.dumps(['civil-year-v2',rows],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def coverage_missing(required, bundles, attestations):
    known={a['year']:a['fingerprint'] for a in attestations}
    return sorted(y for y in required if known.get(y)!=coverage_fingerprint(y,bundles))
