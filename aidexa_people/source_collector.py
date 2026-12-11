"""Read-only official-site candidate collector. Not a publishing service.
Use content_worker after verifying site permissions.
Requires beautifulsoup4 and requests. No credentials or donations are submitted.
"""
import argparse, json, re, os, tempfile
from decimal import Decimal
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup
BASE='https://www.denizfeneri.org.tr'
NEWS=BASE+'/haberler'
PRICES=BASE+'/?curr=TL'
HOSTS={'www.denizfeneri.org.tr','denizfeneri.org.tr'}
PROJECTS={
 'Gazze Sıcak Yemek':('Gazze','Yemek desteği'), 'Gazze Battaniye Yardımı':('Gazze','Battaniye'), 'Gazze Kumanya':('Gazze','Kumanya'), 'Katarakt Projesi':('Uluslararası','1 adet'), 'Yurtdışı Adak, Akika, Şükür Kurbanı':('Yurtdışı','1 adet'), 'Gazze Kadın Hijyen Seti Yardımı':('Gazze','Hijyen seti'), 'Gazze Çadır Yardımı':('Gazze','Çadır desteği'), 'Sudan Acil Yardım':('Sudan','Yayımlanan bağış tutarı')}
def official(url):
 u=urlsplit(url);return u.scheme=='https' and u.hostname in HOSTS and not u.username and not u.password and u.port is None

def get(url,allowed=None):
 for _ in range(4):
  if not official(url):raise ValueError('Non-official URL')
  if allowed is None or not allowed(url):raise ValueError('Source permission not verified')
  with requests.get(url,timeout=(8,20),allow_redirects=False,stream=True,headers={'User-Agent':'AIDEXA-Internal-Reader','Accept':'text/html'}) as r:
   if r.is_redirect:
    url=urljoin(url,r.headers['Location']);continue
   r.raise_for_status()
   if 'html' not in r.headers.get('Content-Type','').lower():raise ValueError('Unexpected content type')
   raw=bytearray()
   for c in r.iter_content(65536):
    raw.extend(c)
    if len(raw)>4_000_000:raise ValueError('Response too large')
   return BeautifulSoup(bytes(raw),'html.parser')
 raise ValueError('Too many redirects')

def news_links(soup):
 out=[]
 for a in soup.select('a[href]'):
  u=urljoin(NEWS,a['href'])
  if official(u) and re.fullmatch(r'/haberler/[^/]+_\d+/?',urlsplit(u).path) and u not in out:out.append(u)
 return out

def extract_article(soup,url,checked):
 def meta(name):
  t=soup.find('meta',attrs={'property':name});return t.get('content','').strip() if t else ''
 title=meta('og:title') or (soup.h1.get_text(' ',strip=True) if soup.h1 else '')
 title=re.sub(r'\s*\|\s*Deniz Feneri.*$','',title).strip()
 # Only article-local date metadata or an unambiguous dated article. Reject ambiguity.
 date=meta('article:published_time')[:10]
 if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date):
  a=soup.find('article') or soup.find('main')
  if not a:return None
  dates=set(re.findall(r'\b(\d{2}-\d{2}-\d{4})\b',a.get_text(' ',strip=True)))
  if len(dates)!=1:return None
  date=datetime.strptime(dates.pop(),'%d-%m-%Y').date().isoformat()
 try:datetime.strptime(date,'%Y-%m-%d')
 except ValueError:return None
 if date>checked:return None
 desc=meta('og:description');image=urljoin(url,meta('og:image')) if meta('og:image') else ''
 if not title or not desc:return None
 return dict(title=title[:180],body=desc[:600],date=date,checked=checked,url=url,image=image if image and official(image) else '')

def extract_prices(soup,checked):
 # Only exact named projects adjacent to an explicit TL amount, never infer from input defaults.
 for x in soup.select('script,style,noscript'):x.decompose()
 text=' '.join(soup.stripped_strings);out=[];warnings=[]
 for title,(region,unit) in PROJECTS.items():
  matches=re.findall(r'(?<![\d.,])([\d.]+(?:,\d{1,2})?)\s*TL\s+'+re.escape(title)+r'(?![\w])',text,re.I)
  amounts=set()
  for v in matches:
   if re.fullmatch(r'(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d{1,2})?',v):
    a=Decimal(v.replace('.','').replace(',','.'))
    if 0<a<=1_000_000_000:amounts.add(a)
  if len(amounts)!=1:
   warnings.append(title+': missing/conflicting exact amount');continue
  out.append(dict(title=title,region=region,unit=unit,kind='listed',amount=str(amounts.pop()),currency='TRY',url=PRICES,checked=checked))
 return out,warnings

