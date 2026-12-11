"""Opt-in retention; aggregate audit only, no personal content in logs."""
import os
from .db import Store


def policy(env):
    if env.get('AIDEXA_RETENTION_ENABLED') != 'YES':
        return None
    values = tuple(int(env[k]) for k in ('AIDEXA_RETENTION_READ_DAYS','AIDEXA_RETENTION_UNREAD_DAYS'))
    if any(not 31 <= v <= 3650 for v in values):
        raise ValueError('Retention days must be 31–3650')
    return values


def run(store, read_days, unread_days, batch=500, *, preview=False):
    if any(type(v) is not int or not 31 <= v <= 3650 for v in (read_days, unread_days)) or type(batch) is not int or not 1 <= batch <= 1000:
        raise ValueError('Invalid retention policy')
    with store.tx() as c:
        c.execute('SELECT pg_advisory_xact_lock(8216006)')
        # Preview uses the same eligibility predicate without deleting or auditing.
        predicate = '''
          SELECT n.subject,n.notification_key FROM aidexa_people.calendar_notification n
          WHERE NOT EXISTS (SELECT 1 FROM aidexa_people.notification_retention_hold h WHERE h.subject=n.subject AND h.notification_key=n.notification_key)
          AND starts < CURRENT_DATE AND created_at < now() - make_interval(days => %s)
          AND ((read_at IS NOT NULL AND read_at < now() - make_interval(days => %s))
            OR (read_at IS NULL AND created_at < now() - make_interval(days => %s)))
          ORDER BY created_at,subject,notification_key LIMIT %s'''
        args = (min(read_days,unread_days),read_days,unread_days,batch)
        if preview:
            return c.execute('SELECT count(*) AS count FROM (' + predicate + ') eligible',args).fetchone()['count']
        result = c.execute('WITH expired AS (' + predicate + ''' FOR UPDATE SKIP LOCKED
        ) DELETE FROM aidexa_people.calendar_notification n USING expired e
        WHERE n.subject=e.subject AND n.notification_key=e.notification_key''',
        args)
        count = result.rowcount
        c.execute('INSERT INTO aidexa_people.notification_retention_log(read_days,unread_days,deleted_count) VALUES(%s,%s,%s)',(read_days,unread_days,count))
        return count


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    values = policy(os.environ)
    if values is None:
        raise SystemExit('Retention not enabled')
    print({'eligible' if args.preview else 'deleted':run(Store(os.environ['AIDEXA_PEOPLE_DSN']),*values,preview=args.preview)})

if __name__ == '__main__':
    main()
