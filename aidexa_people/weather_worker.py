"""Operator-enabled provider adapter. Fetch city centres only, never user locations."""
import json,os
import requests
from .db import Store
from .city import weather_values

def fetch(lat,lon,mode,key=None):
    if mode not in ('noncommercial','customer') or (mode=='customer' and not key):raise ValueError('Provider configuration required')
    url='https://'+('customer-api' if mode=='customer' else 'api')+'.open-meteo.com/v1/forecast'
    params={'latitude':lat,'longitude':lon,'current':'temperature_2m,weather_code,is_day','timezone':'GMT','temperature_unit':'celsius'}
    if mode=='customer':params['apikey']=key
    with requests.get(url,params=params,timeout=(4,8),allow_redirects=False,stream=True) as r:
        if r.status_code!=200:raise ValueError('Provider response failed')
        raw=bytearray()
        for chunk in r.iter_content(8192):
            raw.extend(chunk)
            if len(raw)>65536:raise ValueError('Provider response too large')
    return weather_values(json.loads(raw))

def record_status(store,r,ok):
    with store.tx() as c:
        c.execute('INSERT INTO aidexa_people.city_weather_status(city_code,latitude,longitude,ok) VALUES(%s,%s,%s,%s) ON CONFLICT(city_code) DO UPDATE SET latitude=EXCLUDED.latitude,longitude=EXCLUDED.longitude,ok=EXCLUDED.ok,attempted_at=now()', (r['code'],r['latitude'],r['longitude'],ok))

def main():
    if os.environ.get('AIDEXA_WEATHER_AUTHORIZED')!='YES':raise SystemExit('Meteoroloji sağlayıcı kullanım şartları onaylanmadı')
    mode=os.environ.get('AIDEXA_WEATHER_MODE');key=os.environ.get('AIDEXA_WEATHER_API_KEY')
    if mode not in ('noncommercial','customer') or (mode=='customer' and not key):raise SystemExit('Sağlayıcı yapılandırması gerekli')
    store=Store(os.environ['AIDEXA_PEOPLE_DSN'])
    with store.tx() as c:rows=c.execute('SELECT code,latitude,longitude FROM aidexa_people.city WHERE active ORDER BY code').fetchall()
    failed=0
    for r in rows:
        try:
            values=fetch(r['latitude'],r['longitude'],mode,key)
            with store.tx() as c:
                c.execute('INSERT INTO aidexa_people.city_weather(city_code,temperature,code,is_day,observed_at,latitude,longitude) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(city_code) DO UPDATE SET temperature=EXCLUDED.temperature,code=EXCLUDED.code,is_day=EXCLUDED.is_day,observed_at=EXCLUDED.observed_at,latitude=EXCLUDED.latitude,longitude=EXCLUDED.longitude,fetched_at=now()', (r['code'],*values,r['latitude'],r['longitude']))
            record_status(store,r,True)
        except Exception as e:
            failed+=1;print(r['code'],type(e).__name__) # never log URL/API key
            try:record_status(store,r,False)
            except Exception:print(r['code'],'StatusWriteFailed')
    print('Başarılı:',len(rows)-failed,'Başarısız:',failed)
    if failed:raise SystemExit(2)
if __name__=='__main__':main()
