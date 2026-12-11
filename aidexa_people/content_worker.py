"""Explicitly authorized read-only source ingestion; run under scheduler with restricted DSN."""
import argparse,json,os
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
import requests
from .db import Store
from .content import Content
from . import source_collector as sc
from .domain import today

AGENT='AIDEXA-Internal-Reader'
def allowed(path):
    # Fail closed on inaccessible robots.txt, even on 404 (operator may resolve separately).
    host=urlsplit(path).hostname
    if host not in sc.HOSTS:return False
    with requests.get('https://'+host+'/robots.txt',timeout=(5,10),allow_redirects=False,stream=True,headers={'User-Agent':AGENT}) as r:
        if r.status_code!=200:return False
        raw=bytearray()
        for chunk in r.iter_content(16384):
            raw.extend(chunk)
            if len(raw)>200000:return False
    rp=RobotFileParser();rp.parse(raw.decode('utf-8',errors='replace').splitlines());return rp.can_fetch(AGENT,path)

def collect(kind):
    checked=today().isoformat();warnings=[];items=[]
    if kind=='price':
        rows,warnings=sc.extract_prices(sc.get(sc.PRICES,allowed),checked)
        items=[{k:v for k,v in x.items() if k!='checked'} for x in rows]
    else:
        for u in sc.news_links(sc.get(sc.NEWS,allowed))[:12]:
            try:
                r=sc.extract_article(sc.get(u,allowed),u,checked)
                if r:items.append({k:v for k,v in r.items() if k!='checked'})
                else:warnings.append('Eksik haber bilgisi')
            except Exception:warnings.append('Haber kaynağı okunamadı')
    return items,'; '.join(warnings)[:500]

def main():
    p=argparse.ArgumentParser();p.add_argument('kind',choices=['news','price','seed']);a=p.parse_args()
    content=Content(Store(os.environ['AIDEXA_PEOPLE_DSN']))
    if a.kind=='seed':
        rows=json.loads((Path(__file__).resolve().parents[1]/'data/daily-messages.json').read_text());content.seed(rows);print('Seed records:',len(rows));return
    if os.environ.get('AIDEXA_SOURCE_AUTHORIZED')!='YES':raise SystemExit('Kaynak kullanım izni doğrulanmadan otomatik erişim yapılamaz')
    try:items,detail=collect(a.kind);content.automatic(a.kind,items,detail)
    except Exception as exc:
        content.automatic(a.kind,[], 'Kaynak veya doğrulama hatası: '+type(exc).__name__);raise SystemExit('Kaynak alınamadı; önceki kayıtlar korundu') from None
    print(a.kind,len(items),'aday kayıt; manuel kayıtlar korunur')
    if not items:raise SystemExit(2)
if __name__=='__main__':main()
