"""Operator-enabled background materialization; no external delivery or identity bypass."""
import os
from .db import Store
from .domain import today, Forbidden, Missing
from .calendar_service import CalendarService
from .calendar_reminders import reminders
from .calendar_notifications import CalendarNotifications


def run(store, batch_size=100):
    if type(batch_size) is not int or not 1 <= batch_size <= 500:
        raise ValueError('Invalid batch size')
    now = today()
    service = CalendarService(store)
    inbox = CalendarNotifications(store)
    cursor = ''
    processed = skipped = failed = 0
    while True:
        with store.tx() as c:
            rows = c.execute("SELECT subject FROM aidexa_people.person WHERE active AND account_type='staff' AND subject>%s ORDER BY subject LIMIT %s", (cursor,batch_size)).fetchall()
        if not rows:
            break
        for row in rows:
            cursor = row['subject']
            try:
                with store.tx() as c:
                    store.lock(c,cursor,staff=True)
                    c.execute('SELECT pg_advisory_xact_lock_shared(8216005)')
                    calendar = service.snapshot(now,sub=cursor)
                    pref = c.execute('SELECT settings FROM aidexa_people.preference WHERE subject=%s',(cursor,)).fetchone()
                    inbox.reconcile_full(c,cursor)
                    inbox.insert_rows(c,cursor,reminders(calendar,pref['settings'] if pref else {},now))
                processed += 1
            except (Forbidden,Missing):
                skipped += 1
            except Exception:
                failed += 1
    return dict(processed=processed,skipped=skipped,failed=failed)


def main():
    if os.environ.get('AIDEXA_CALENDAR_WORKER_ENABLED') != 'YES':
        raise SystemExit('Calendar worker not enabled')
    result = run(Store(os.environ['AIDEXA_PEOPLE_DSN']))
    try:
        from .hassas import Hassas
        from .ik_rapor import IkRapor
        store = Store(os.environ['AIDEXA_PEOPLE_DSN'])
        hr = IkRapor(store, Hassas(store)).zamanla()  # İK hatırlatma kuralları ve zamanlı raporlar (EXA-121)
    except Exception as e:
        hr = {'failed': 1, 'error': type(e).__name__}
    try:
        from .hassas import Hassas
        from .talimat_gozden import TalimatGozden
        from .teblig import Teblig
        from .teblig_okuma import TebligOkuma
        store = Store(os.environ['AIDEXA_PEOPLE_DSN'])
        n = Teblig(store).gunu_gelen()  # yayın günü gelen tebliğler (EXA-132)
        m = TebligOkuma(store, Hassas(store)).zamanla()  # hatırlatma ve gecikme (EXA-133)
        m['noticeFailed'] += n['noticeFailed']; r = TalimatGozden(store).zamanla()  # talimatların gözden geçirme günü (EXA-150)
        hr.update({**n, **m, **r}, failed=hr['failed'] + m['noticeFailed'])
    except Exception as e:
        hr.update(failed=hr['failed'] + 1, noticeError=type(e).__name__)
    try:
        from .anahtar_yedek import AnahtarYedek
        from .hassas import Hassas
        store = Store(os.environ['AIDEXA_PEOPLE_DSN'])
        hr.update(AnahtarYedek(store, Hassas(store)).hatirlat())  # anahtar yedeği hatırlatmaları (A-272)
    except Exception as e:
        hr.update(failed=hr['failed'] + 1, keyError=type(e).__name__)
    try:
        from .belge_kocan.gunluk import zamanla
        hr.update(zamanla(Store(os.environ['AIDEXA_PEOPLE_DSN'])))  # Belge Koçan: çelişki taraması, iade günü ve geciken onaylar (EXA-114)
    except Exception as e:
        hr.update(failed=hr['failed'] + 1, documentControlError=type(e).__name__)
    print(result, hr)
    if result['failed'] or hr['failed']:
        raise SystemExit(2)

if __name__ == '__main__':
    main()
