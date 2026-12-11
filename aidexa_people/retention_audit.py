"""Explicit owner-only audit retention; preview by default."""
import argparse
import os
from .db import Store


def run(store, days, batch=500, *, apply=False):
    if type(days) is not int or not 31 <= days <= 3650 or type(batch) is not int or not 1 <= batch <= 1000:
        raise ValueError('Invalid audit retention policy')
    with store.tx() as c:
        c.execute('SELECT pg_advisory_xact_lock(8216006)')
        predicate = "SELECT id FROM aidexa_people.notification_retention_log WHERE recorded_at < now() - make_interval(days => %s) ORDER BY recorded_at,id LIMIT %s"
        if not apply:
            return c.execute('SELECT count(*) AS count FROM (' + predicate + ') eligible',(days,batch)).fetchone()['count']
        return c.execute('WITH expired AS (' + predicate + ' FOR UPDATE SKIP LOCKED) DELETE FROM aidexa_people.notification_retention_log l USING expired e WHERE l.id=e.id',(days,batch)).rowcount


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if args.apply and os.environ.get('AIDEXA_AUDIT_RETENTION_ENABLED') != 'YES':
        raise SystemExit('Audit retention not approved')
    print({'deleted' if args.apply else 'eligible':run(Store(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']),int(os.environ['AIDEXA_AUDIT_RETENTION_DAYS']),apply=args.apply)})

if __name__ == '__main__': main()
