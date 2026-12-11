"""Diyanet source candidate extraction; never publishes or marks reviewed."""
import argparse
import json
import re
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

HOSTS = {'diyanet.gov.tr','www.diyanet.gov.tr','vakithesaplama.diyanet.gov.tr'}
LIMIT = 2_000_000

def check_url(url):
    u = urlsplit(url)
    if u.scheme != 'https' or u.netloc not in HOSTS or not u.path.strip('/'):
        raise ValueError('Yalnızca Diyanet HTTPS kaynak sayfası kabul edilir')
    return url

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows=[]; self.row=None; self.cell=None
    def handle_starttag(self, tag, attrs):
        if tag=='tr': self.row=[]
        elif tag in ('td','th') and self.row is not None: self.cell=[]
    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ('td','th') and self.cell is not None and self.row is not None:
            self.row.append(' '.join(''.join(self.cell).split())); self.cell=None
        elif tag=='tr' and self.row is not None:
            self.rows.append(self.row); self.row=None; self.cell=None

MONTHS='ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık'.split()
def normalize(s):
    return s.replace('İ','i').replace('I','ı').lower()

def dates(s):
    result=set()
    for d,m,y in re.findall(r'(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)',s):
        result.add(date(int(y),int(m),int(d)))
    for d,m,y in re.findall(r'(?<!\d)(\d{1,2})\s+('+'|'.join(MONTHS)+r')\s+(\d{4})(?!\d)',normalize(s)):
        result.add(date(int(y),MONTHS.index(m)+1,int(d)))
    return result

def extract(html, url, year):
    check_url(url)
    if type(year) is not int or not 2000<=year<=2100: raise ValueError('Geçersiz yıl')
    parser=Rows(); parser.feed(html)
    found={'ramadan':set(),'sacrifice':set()}
    for row in parser.rows:
        label=normalize(' '.join(row))
        if not re.search(r'\b1\s*\.?\s*gün(?:ü)?\b',label): continue
        if 'arife' in label: continue
        keys=[k for k,v in [('ramadan','ramazan bayram'),('sacrifice','kurban bayram')] if v in label]
        if len(keys)!=1: continue
        ds=dates(' '.join(row))
        if len(ds)!=1: raise ValueError('Belirsiz kaynak tarihi')
        found[keys[0]].update(ds)
    a=sorted(d for d in found['ramadan'] if d.year==year)
    pairs=[(r,k) for r in a for k in sorted(found['sacrifice']) if 68<=(k-r).days<=72]
    if not a or any(sum(r==p[0] for p in pairs)!=1 for r in a): raise ValueError('Eksik veya belirsiz bayram paketi')
    return {'source':url,'year':year,'reviewed':False,'candidates':[{'ramadan':r.isoformat(),'sacrifice':k.isoformat()} for r,k in pairs]}

def fetch(url,year):
    check_url(url)
    with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'AIDEXA calendar review/1','Accept':'text/html'}),timeout=15) as response:
        if response.headers.get_content_type()!='text/html': raise ValueError('HTML kaynak gerekli')
        raw=response.read(LIMIT+1)
        if len(raw)>LIMIT: raise ValueError('Kaynak boyutu sınırı aşıldı')
        return extract(raw.decode(response.headers.get_content_charset() or 'utf-8'),url,year)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('url'); p.add_argument('year',type=int)
    a=p.parse_args(); print(json.dumps(fetch(a.url,a.year),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
