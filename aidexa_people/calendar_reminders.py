"""Read-only in-app reminders derived from authoritative calendar snapshots."""
from .domain import today
from .calendar_notifications import notification_key


REMIND_DAYS = {'hafta': 7, 'gun': 1, 'saat': 0}


def reminders(calendar, prefs, now=None):
    now = now or today()
    if not calendar or prefs.get('calendarReminders', True) is False:
        return []
    lead = prefs.get('calendarReminderDays', 3)
    if type(lead) is not int or not 0 <= lead <= 30:
        lead = 3
    result = {}
    for group in ('holidays', 'events'):
        if prefs.get(group) is False:
            continue
        for row in calendar.get(group, []):
            days = (row['starts'] - now).days
            own = row.get('remind')  # etkinliği ekleyen seçtiyse kişinin genel süresi yerine o geçer
            if not 0 <= days <= (lead if own is None else max((REMIND_DAYS[x] for x in own), default=-1)):
                continue
            key = notification_key(row)
            result[key] = dict(title=row['title'], kind=row['kind'], starts=row['starts'], days=days, key=key)
    return sorted(result.values(), key=lambda r: (r['starts'], r['kind'], r['title']))
