"""Owner-only coverage attestation after independent official source comparison."""
import argparse, os
from aidexa_people.calendar_verified import reconcile_bundles, coverage_fingerprint

def main():
    import psycopg
    from psycopg.rows import dict_row
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('year',type=int); p.add_argument('--evidence',required=True); p.add_argument('--confirmed',action='store_true')
    a=p.parse_args()
    if not a.confirmed or not 2000<=a.year<=2100 or not 1<=len(a.evidence.strip())<=1000: p.error('Explicit official comparison and evidence required')
    with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN'],row_factory=dict_row) as c:
        for lock in (8216005,8216042): c.execute('SELECT pg_advisory_xact_lock(%s)',(lock,))
        bounds=(a.year-1,a.year+1)
        legacy=c.execute('SELECT year,source,ramadan,sacrifice FROM aidexa_people.calendar_review WHERE withdrawn_at IS NULL AND year BETWEEN %s AND %s',bounds).fetchall()
        published=c.execute('SELECT year,source,ramadan,sacrifice FROM aidexa_people.calendar_source_candidate WHERE published_at IS NOT NULL AND unpublished_at IS NULL AND year BETWEEN %s AND %s',bounds).fetchall()
        selected,conflicts=reconcile_bundles(legacy,published)
        if conflicts: raise ValueError('Conflicting bundles')
        c.execute('INSERT INTO aidexa_people.calendar_coverage(year,fingerprint,evidence) VALUES(%s,%s,%s) ON CONFLICT(year) DO UPDATE SET fingerprint=EXCLUDED.fingerprint,evidence=EXCLUDED.evidence,reviewed_by=session_user,reviewed_at=now()',(a.year,coverage_fingerprint(a.year,selected),a.evidence.strip()))
    print('Coverage attestation committed')
if __name__=='__main__': main()
