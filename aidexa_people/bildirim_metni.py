"""EXA-121: portal bildirimlerinin metni ve kuralı (Sistem Ayarları › Bildirim Kuralları).

Varsayılan metin buradadır; İK'nın kaydettiği metin hr_definition 'notice_template' kaydındadır ve gönderim anında okunur.
Zorunlu olmayan bildirim kapatılabilir. E-posta ve SMS yoktur; bildirim yalnız portal gelen kutusuna gider.
"""
import re

# kod -> (olay, alıcı, zamanlama, varsayılan metin, değişkenler, zorunlu)
METIN = {
    'leave_manager': ('Yeni izin talebi', 'Talep sahibinin birim amiri', 'Talep gönderilince', 'Yeni İzin Talebi · {kisi} · {tur} · {tarih}', ('kisi', 'tur', 'tarih'), True),
    'leave_deputy': ('Vekil seçildiniz', 'İzin talebinde seçilen vekil', 'Talep gönderilince', 'Vekâlet · {kisi} izinde, vekili sizsiniz · {tarih}', ('kisi', 'tarih'), True),
    'hr_reminder': ('Akıllı hatırlatma', 'Kuralda seçilen alıcılar', 'Kuralın eşiği gelince', '{olay}: {kayit} · {tarih}', ('olay', 'kayit', 'tarih'), False),
    'hr_report': ('Zamanlı rapor hazır', 'Şablonun alıcıları', 'Şablonun saati gelince', 'Rapor hazır: {rapor} · Raporlar ekranından indirebilirsiniz', ('rapor',), False),
    'performance': ('Performans hatırlatması', 'Seçilen gruptaki kişiler ve yöneticileri', 'Kuralın günü gelince ya da Hatırlat ile', 'Performans · {asama} · son gün {tarih}', ('asama', 'tarih'), False),
    'isg': ('İSG geçerlilik uyarısı', 'Uyarı kuralında seçilen roller', 'Kuralın günü gelince', 'İSG · {uyari}: {kisi} · {kayit} · {tarih}', ('uyari', 'kisi', 'kayit', 'tarih'), False),
    'isg_request': ('İSG rapor ve test talebi', 'Talebin istendiği kişi', 'Talep gönderilince, değişince ve Hatırlat ile', 'İSG rapor ve test talebi · {durum} · son gün {tarih}', ('durum', 'tarih'), False),
    'isg_program': ('İSG yıllık programı', 'Bütün etkin personel', 'Programı personele bildir ile', 'İSG · {yil} yıllık eğitim programı · {sayi} eğitim', ('yil', 'sayi'), False),
    'document': ('Okundu onayı bekleyen talimat', 'Talimatı onaylamayan kişi', 'Yayımlanınca ve Hatırlat ile', 'Okundu onayınız bekleniyor · {talimat} · son gün {tarih}', ('talimat', 'tarih'), False),
    'notice_approval': ('Onay bekleyen tebliğ', 'Tebliği onaylayabilecek kişiler', 'Onaya gönderilince', 'Tebliğ onayınızı bekliyor · {konu} · {kisi}', ('konu', 'kisi'), True),
    'notice_result': ('Tebliğin sonucu', 'Tebliği hazırlayan', 'Onaylanınca, düzeltme istenince, yayımlanınca', 'Tebliğ · {konu} · {durum}', ('konu', 'durum'), False),
}
DEGISKEN = re.compile(r'\{([a-z]*)\}')


def bicim(kod, metin): return DEGISKEN.sub(lambda m: str(kod.get(m[1], '')), metin)


def metin(c, kod, **v):
    """Gönderilecek metin; kural kapalıysa None."""
    r = c.execute("SELECT data,active FROM aidexa_people.hr_definition WHERE kind='notice_template' AND key=%s", (kod,)).fetchone(); m = METIN[kod]
    if r and not r['active'] and not m[5]: return None
    return bicim(v, r['data']['title'] if r else m[3])[:300]


def liste(): return [{'code': k, 'event': m[0], 'audience': m[1], 'timing': m[2], 'title': m[3], 'variables': list(m[4]), 'mandatory': m[5]} for k, m in METIN.items()]
