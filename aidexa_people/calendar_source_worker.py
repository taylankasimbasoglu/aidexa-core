"""Opt-in scheduled candidate collection. Never publishes dates."""
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from .calendar_source import check_url
from .calendar_source_store import collect
from .db import Store


def configuration(raw, current_year):
    entries = json.loads(raw)
    if not isinstance(entries, list) or not 1 <= len(entries) <= 8:
        raise ValueError('Expected 1–8 configured source entries')
    result = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {'url', 'year'}:
            raise ValueError('Invalid source entry')
        url, year = entry['url'], entry['year']
        if not isinstance(url, str) or len(url) > 500 or type(year) is not int or not max(2000,current_year-1) <= year <= min(2100,current_year+2):
            raise ValueError('Invalid source URL or year')
        check_url(url)
        if (url, year) in result:
            raise ValueError('Duplicate source entry')
        result.append((url, year))
    return result


def run(env, collector=collect, store_factory=Store, current_year=None):
    if env.get('AIDEXA_CALENDAR_SOURCE_ENABLED') != 'YES':
        print('Calendar source collection disabled')
        return 0
    year = current_year if current_year is not None else datetime.now(ZoneInfo('Europe/Istanbul')).year
    entries = configuration(env['AIDEXA_CALENDAR_SOURCE_ENTRIES'], year)
    store = store_factory(env['AIDEXA_PEOPLE_DSN'])
    failed = 0
    for index, (url, target_year) in enumerate(entries, 1):
        try:
            count = collector(store, url, target_year)
            print(f'Source {index}, year {target_year}: {count} unreviewed candidates')
        except Exception as exc:
            failed += 1
            print(f'Source {index}, year {target_year}: failed ({type(exc).__name__})')
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(run(os.environ))
