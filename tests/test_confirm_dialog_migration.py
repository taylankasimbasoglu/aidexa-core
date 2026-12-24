"""EXA-60 / KAR-021: tarayıcının yerel confirm() kutusunu kullanan 6 onay noktası ortak AidexaUI.confirm penceresine taşındı.
Statik sözleşme: her nokta beklenen başlık, açıklama ve eylem düğmesiyle ortak pencereyi çağırır; yerel confirm() bu noktalarda kalmaz."""
import re,unittest
from pathlib import Path
S=Path(__file__).resolve().parents[1]/'aidexa_people/static'
G='Bu işlem geri alınamaz.'
# (dosya, başlık, açıklama veya None, eylem düğmesi)
POINTS=[
 ('management.js','Birim türü silinsin mi?',G,'Sil'),
 ('management.js','Unvan silinsin mi?',G,'Sil'),
 ('management.js','Takdir kaydı kaldırılsın mı?',None,'Kaldır'),
 # EXA-101: silme artik geri alinamaz bir islem degil, IK onayina giden bir taleptir.
 ('live-home.js','Silme talebi İK onayına gönderilsin mi?','Kayıt, İK onaylayana kadar değişmez.','Gönder'),
 ('city.js','Fotoğraf kaldırılsın mı?',G,'Kaldır'),
 ('training.js','Katılımcı listesi temizlensin mi?',None,'Temizle'),
]
class ConfirmMigration(unittest.TestCase):
    def test_points_use_shared_dialog(self):
        for f,title,msg,action in POINTS:
            with self.subTest(f=f,title=title):
                src=(S/f).read_text(encoding='utf-8')
                self.assertNotIn("confirm('"+title+"')",src)
                calls=re.findall(r"await AidexaUI\.confirm\(\{title:'"+re.escape(title)+r"'([^}]*)\}\)",src)
                self.assertEqual(len(calls),1,calls)
                body=calls[0]
                self.assertIn("confirmText:'"+action+"'",body)
                self.assertIn('danger:true',body)
                if msg:self.assertIn("message:'"+msg+"'",body)
                else:self.assertNotIn('message:',body)
                self.assertNotIn('Tamam',body)
    def test_pages_load_ui_kit(self):
        for page in ('management.html','live-home.html','city.html','training.html'):
            with self.subTest(page=page):
                html=(S/page).read_text(encoding='utf-8')
                self.assertIn('ui-kit.js',html);self.assertIn('ui-kit.css',html)
    def test_fallback_shows_title(self):
        src=(S/'ui-kit.js').read_text(encoding='utf-8')
        self.assertIn("window.confirm([title,message].filter(Boolean).join('\\n'))",src)
if __name__=='__main__':unittest.main()
