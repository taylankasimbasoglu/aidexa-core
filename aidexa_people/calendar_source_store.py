from datetime import date
"""Explicit source collection; candidates never enter the published calendar."""
import argparse
import os
from .calendar_source import fetch
from .calendar_verified import validate_bundle
from .db import Store


def collect(store, url, year, loader=fetch):
    result = loader(url, year)
    if result['source'] != url or result['year'] != year or result['reviewed'] is not False:
        raise ValueError('Invalid candidate provenance')
    pairs = [validate_bundle(year, dict(source=url, reviewed=True, version=None, **p))[1:] for p in result['candidates']]
    if not pairs or len(pairs)>2 or len({a for a,b in pairs}) != len(pairs):
        raise ValueError('Invalid candidate set')
    with store.tx() as c:
        for a,b in pairs:
            c.execute('''INSERT INTO aidexa_people.calendar_source_candidate(source,year,ramadan,sacrifice)
                VALUES(%s,%s,%s,%s) ON CONFLICT(source,year,ramadan,sacrifice)
                DO UPDATE SET last_seen=now()''',(url,year,a,b))
    return len(pairs)


def candidates(store, year):
    if type(year) is not int or not 2000<=year<=2100:
        raise ValueError('Invalid year')
    with store.tx() as c:
        return c.execute('SELECT * FROM aidexa_people.calendar_source_candidate WHERE year=%s ORDER BY last_seen DESC,ramadan LIMIT 200',(year,)).fetchall()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('url'); p.add_argument('year',type=int)
    a=p.parse_args()
    print('Unreviewed candidates:',collect(Store(os.environ['AIDEXA_PEOPLE_DSN']),a.url,a.year))

if __name__=='__main__': main()


def review_candidate(store, actor, year, data):
    from .domain import shape, text, Invalid, Conflict
    shape(data, ('source','ramadan','sacrifice','decision','reason'))
    source,a,b=validate_bundle(year,dict(source=data['source'],ramadan=data['ramadan'],sacrifice=data['sacrifice'],reviewed=True,version=None))
    decision=data['decision']; reason=text(data['reason'],500)
    if decision not in ('accepted','rejected'): raise Invalid('Geçersiz karar')
    with store.tx() as c:
        row=c.execute("""UPDATE aidexa_people.calendar_source_candidate SET decision=%s, decided_by=%s, decided_at=now(), decision_reason=%s
            WHERE source=%s AND year=%s AND ramadan=%s AND sacrifice=%s AND decision='pending' RETURNING year""",(decision,actor,reason,source,year,a,b)).fetchone()
        if not row: raise Conflict('Aday bulunamadı veya daha önce incelendi')
        store.audit(c,actor,str(year),'calendar.candidate.'+decision)
    return {'ok':True}


def publish_candidate(store, actor, year, data):
    from .domain import shape, text, Invalid, Conflict
    shape(data, ('source','ramadan','sacrifice','action','reason'))
    source,a,b=validate_bundle(year,dict(source=data['source'],ramadan=data['ramadan'],sacrifice=data['sacrifice'],reviewed=True,version=None))
    action=data['action']; reason=text(data['reason'],500)
    if action not in ('publish','withdraw'): raise Invalid('Geçersiz işlem')
    with store.tx() as c:
        c.execute('SELECT pg_advisory_xact_lock(8216042)')
        if action=='publish':
            conflict=c.execute("SELECT 1 FROM aidexa_people.calendar_source_candidate WHERE published_at IS NOT NULL AND unpublished_at IS NULL AND (abs(ramadan-%s)<300 OR abs(sacrifice-%s)<300)",(a,b)).fetchone()
            if conflict: raise Conflict('Çakışan yayımlanmış paket mevcut')
            row=c.execute("UPDATE aidexa_people.calendar_source_candidate SET published_at=now(),published_by=%s,publication_reason=%s,unpublished_at=NULL WHERE source=%s AND year=%s AND ramadan=%s AND sacrifice=%s AND decision='accepted' AND (published_at IS NULL OR unpublished_at IS NOT NULL) RETURNING year",(actor,reason,source,year,a,b)).fetchone()
        else:
            row=c.execute("UPDATE aidexa_people.calendar_source_candidate SET unpublished_at=now() WHERE source=%s AND year=%s AND ramadan=%s AND sacrifice=%s AND published_at IS NOT NULL AND unpublished_at IS NULL RETURNING year",(source,year,a,b)).fetchone()
        if not row: raise Conflict('Aday işlem için uygun değil')
        c.execute('INSERT INTO aidexa_people.calendar_publication_history(source,year,ramadan,sacrifice,action,actor,reason) VALUES(%s,%s,%s,%s,%s,%s,%s)',(source,year,a,b,action,actor,reason))
        store.audit(c,actor,str(year),'calendar.candidate.'+action)
    return {'ok':True}


def publication_status(store, year):
    from .calendar_verified import reconcile_bundles
    from .domain import Invalid
    if type(year) is not int or not 2000<=year<=2100: raise Invalid('Geçersiz yıl')
    with store.tx() as c:
        legacy=c.execute('SELECT year,source,ramadan,sacrifice FROM aidexa_people.calendar_review WHERE withdrawn_at IS NULL AND year BETWEEN %s AND %s',(year-1,year+1)).fetchall()
        published=c.execute('SELECT year,source,ramadan,sacrifice FROM aidexa_people.calendar_source_candidate WHERE published_at IS NOT NULL AND unpublished_at IS NULL AND year BETWEEN %s AND %s',(year-1,year+1)).fetchall()
        history=c.execute('SELECT source,ramadan,sacrifice,action,actor,reason,recorded_at FROM aidexa_people.calendar_publication_history WHERE year=%s ORDER BY id DESC LIMIT 200',(year,)).fetchall()
        coverage=c.execute('SELECT year,fingerprint,evidence,reviewed_by,reviewed_at FROM aidexa_people.calendar_coverage WHERE year=%s',(year,)).fetchone()
        coverage_history=c.execute('SELECT action,evidence,reviewed_by,reviewed_at,recorded_by,recorded_at FROM aidexa_people.calendar_coverage_history WHERE year=%s ORDER BY id DESC LIMIT 200',(year,)).fetchall()
        manual=c.execute("SELECT id,title,starts,ends,half_day,source FROM aidexa_people.calendar_entry WHERE active AND kind='religious_holiday' AND starts<=%s AND ends>=%s ORDER BY starts,id",(date(year,12,31),date(year,1,1))).fetchall()
    selected,conflicts=reconcile_bundles(legacy,published)
    from .calendar_verified import merge_holidays
    _,_,manual_conflicts=merge_holidays(date(year,1,1),manual,selected,date(year,12,31))
    from .calendar_verified import coverage_missing
    valid=not conflicts and not manual_conflicts and not coverage_missing({year},selected,[coverage] if coverage else [])
    return {'manual_conflicts':manual_conflicts,'conflicts':[r for r in conflicts if r['year']==year],'history':history,'coverage':coverage,'coverage_valid':valid,'coverage_history':coverage_history}
