import base64,io,unittest
from datetime import datetime,timezone,timedelta
from PIL import Image
from aidexa_people.city import optimize,city_values,image_values,weather_values,code
from aidexa_people.domain import Invalid
class CityTests(unittest.TestCase):
    def test_photo_optimization(self):
        b=io.BytesIO();Image.new('RGB',(2400,1600),'#3d8cac').save(b,'JPEG',comment=b'private')
        out=optimize(base64.b64encode(b.getvalue()).decode());im=Image.open(io.BytesIO(out));self.assertEqual(im.format,'WEBP');self.assertLessEqual(im.width,1920);self.assertLessEqual(im.height,1080);self.assertNotIn('exif',im.info)
    def test_bad_image(self):
        for x in ('PHN2Zy8+', '%%%%', ''):
            with self.subTest(x=x),self.assertRaises(Invalid):optimize(x)
    def test_invalid_image_fields(self):
        d=dict(title='',note='',attribution='',active=True,version=None)
        with self.assertRaises(Invalid):image_values(d)
        with self.assertRaises(Invalid):image_values(dict(d,active=True,remove=True))
    def test_city_validation(self):
        d=dict(name='Antalya',latitude=36.9,longitude=30.7,active=True,interval=7,version=None)
        self.assertEqual(city_values(d)[4],7)
        for x in (dict(d,latitude=float('nan')),dict(d,interval=0),dict(d,longitude=181),dict(d,active=1)):
            with self.assertRaises(Invalid):city_values(x)
        with self.assertRaises(Invalid):code('../unsafe')
    def test_weather(self):
        now=datetime(2026,12,10,12,tzinfo=timezone.utc);d={'utc_offset_seconds':0,'current_units':{'temperature_2m':'°C'},'current':{'temperature_2m':15.2,'weather_code':2,'is_day':1,'time':'2026-12-10T12:00'}}
        self.assertEqual(weather_values(d,now),(15.2,2,True,now))
        with self.assertRaises(Invalid):weather_values(d,now+timedelta(hours=3))
        with self.assertRaises(Invalid):weather_values(dict(d,current_units={'temperature_2m':'°F'}),now)
        with self.assertRaises(Invalid):weather_values(dict(d,current={**d['current'],'temperature_2m':float('nan')}),now)
