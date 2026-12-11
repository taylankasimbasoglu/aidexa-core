import unittest,json
from pathlib import Path
from datetime import date,datetime,timedelta,timezone
from aidexa_people.content import validate,choose_daily,public_row,url
from aidexa_people.domain import Invalid
from aidexa_people.source_collector import extract_prices,extract_article,news_links
from bs4 import BeautifulSoup
class ContentTests(unittest.TestCase):
 def price(self,**kw):return dict(title='Katarakt Projesi',region='Uluslararası',unit='1 adet',kind='listed',amount='4200',currency='TRY',url='https://www.denizfeneri.org.tr/?curr=TL')|kw
 def test_exact_money(self):self.assertEqual(validate('price',self.price())['amount'],'4200.00')
 def test_bad_money(self):
  for x in ['NaN','Infinity','-1','1.001',True,None]:
   with self.subTest(x=x),self.assertRaises(Invalid):validate('price',self.price(amount=x))
 def test_free(self):
  self.assertIsNone(validate('price',self.price(kind='free',amount=None))['amount'])
  with self.assertRaises(Invalid):validate('price',self.price(kind='free'))
 def test_urls(self):
  for v in ['https://denizfeneri.org.tr.evil.test/','http://denizfeneri.org.tr','https://evil@denizfeneri.org.tr/','javascript:alert(1)','https://denizfeneri.org.tr:123/']:
   with self.subTest(v=v),self.assertRaises(Invalid):url(v)
 def test_seed(self):
  rows=json.loads((Path(__file__).resolve().parents[1]/'data/daily-messages.json').read_text());self.assertEqual(len(rows),100);self.assertEqual(len({x['id'] for x in rows}),100)
  for r in rows:validate('daily',dict(category=r['category'],text=r['text'],source=r['source'],url=r['url'],date=r['date'],reviewed=r['category']=='Özgün iyilik sözü'))
 def test_daily(self):
  def r(i,d='',review=True,active=True):return dict(id=i,active=active,payload=dict(reviewed=review,date=d))
  now=date(2026,12,10);a=[r('a'),r('b',now.isoformat()),r('c',review=False),r('d',active=False)]
  self.assertEqual(choose_daily(a,now)['id'],'b');self.assertEqual(choose_daily(a,now+timedelta(days=1))['id'],'a');self.assertIsNone(choose_daily(a[2:],now))
 def test_stale(self):
  now=datetime.now(timezone.utc);r=dict(id='x',kind='price',origin='automatic',payload=self.price(),verified_at=now-timedelta(hours=25));self.assertTrue(public_row(r,now)['stale']);r['verified_at']=now;self.assertFalse(public_row(r,now)['stale'])
 def test_price_parse(self):
  p,w=extract_prices(BeautifulSoup('<div>4.200 TL Katarakt Projesi</div><div>100 TL Gazze Sıcak Yemek</div>','html.parser'),'2026-12-10');self.assertEqual(len(p),2);self.assertIn('4200',[x['amount'] for x in p]);self.assertTrue(w)
 def test_conflict_parse(self):
  p,w=extract_prices(BeautifulSoup('4.200 TL Katarakt Projesi 4.000 TL Katarakt Projesi','html.parser'),'2026-12-10');self.assertFalse(p);self.assertTrue(w)
 def test_news_parse(self):
  u='https://www.denizfeneri.org.tr/haberler/test_123';s=BeautifulSoup('<meta property="og:title" content="Test"><meta property="article:published_time" content="2026-12-01"><meta property="og:description" content="Özet"><meta property="og:image" content="https://evil.test/photo.png">','html.parser');self.assertEqual(extract_article(s,u,'2026-12-10')['image'],'');self.assertIsNone(extract_article(s,u,'2026-11-30'));self.assertEqual(news_links(BeautifulSoup(f'<a href="{u}">Test</a><a href="https://evil.test/haberler/foo_12">bad</a>','html.parser')),[u])
