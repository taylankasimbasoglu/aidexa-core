"""EXA-128: yetki kataloğu derlemesi. Ana uygulama kataloğundan üretilen ağaç ve bayat dosya kontrolü."""
import json, unittest
from pathlib import Path
from unittest import mock

from aidexa_people import yetki_katalog as yk

ROOT = Path(__file__).resolve().parents[1]
KATALOG = json.loads((ROOT / 'portal/catalog.json').read_text(encoding='utf-8'))


class YetkiKatalogu(unittest.TestCase):
    def test_commit_edilen_dosya_guncel(self):
        # Ana uygulama değişince JSON yeniden derlenmemişse bu test başarısız olur: python -m aidexa_people.yetki_katalog
        commit = json.loads((ROOT / 'aidexa_people/yetki_katalog.json').read_text(encoding='utf-8'))
        self.assertEqual(commit, yk.katalog_uret(KATALOG))

    def test_29_uygulama_ve_ik_modulu_var(self):
        agac = yk.katalog_uret(KATALOG)
        uygulamalar = [a['anahtar'] for m in agac['moduller'] for a in m['alt_moduller'] if a['anahtar'] != 'ik']
        self.assertEqual(len(uygulamalar), 29)
        self.assertEqual(set(uygulamalar), {a['slug'] for g in KATALOG for a in g['apps']})
        self.assertEqual(agac['moduller'][0]['ad'], 'İnsan Kaynakları Yönetimi')
        self.assertEqual(agac['moduller'][0]['alt_moduller'][0]['anahtar'], 'ik')
        self.assertEqual(len(agac['moduller'][0]['alt_moduller'][0]['ekranlar']), 28)

    def test_her_ekranda_standart_alti_islem_sirayla(self):
        agac = yk.katalog_uret(KATALOG)
        beklenen = [k for k, _ in yk.ISLEMLER]
        for m in agac['moduller']:
            for a in m['alt_moduller']:
                for e in a['ekranlar']:
                    self.assertEqual([i['anahtar'] for i in e['islemler']], beklenen, e['anahtar'])

    def test_ekran_sayisi_tutarli(self):
        agac = yk.katalog_uret(KATALOG)
        toplam = sum(len(a['ekranlar']) for m in agac['moduller'] for a in m['alt_moduller'])
        self.assertEqual(agac['ekran_sayisi'], toplam)
        self.assertEqual(toplam, 120)

    def test_yeni_uygulama_kendiliginden_gelir(self):
        yeni = json.loads(json.dumps(KATALOG))
        yeni[0]['apps'].append({'slug': 'yeni-modul', 'id': 'yeni', 'title': 'Yeni Modül', 'short': 'Yeni Modül', 'workspace': {'sections': [{'title': 'Ana ekran', 'path': 'ana'}]}})
        agac = yk.katalog_uret(yeni)
        self.assertTrue(any(a['anahtar'] == 'yeni-modul' for m in agac['moduller'] for a in m['alt_moduller']))

    def test_desteklenmeyen_islem_pasif_isaretlenir(self):
        anahtar = 'ik/ik-paneli'
        with mock.patch.dict(yk.KISITLI, {anahtar: ('sil', 'disa_aktar')}):
            agac = yk.katalog_uret(KATALOG)
        ekran = agac['moduller'][0]['alt_moduller'][0]['ekranlar'][0]
        pasif = [i['anahtar'] for i in ekran['islemler'] if not i['desteklenir']]
        self.assertEqual(pasif, ['sil', 'disa_aktar'])


if __name__ == '__main__':
    unittest.main()
