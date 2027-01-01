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
    'instruction_review': ('Gözden geçirilecek talimat', 'Talimatı yayımlayan ve İnsan Kaynakları', 'Gözden geçirme gününe 30 gün kala ve o gün', 'Talimatı gözden geçirin · {talimat} · {tarih}', ('talimat', 'tarih'), False),
    'notice_approval': ('Onay bekleyen tebliğ', 'Tebliği onaylayabilecek kişiler', 'Onaya gönderilince', 'Tebliğ onayınızı bekliyor · {konu} · {kisi}', ('konu', 'kisi'), True),
    'notice_new': ('Yeni tebliğ', 'Tebliğin muhatapları', 'Yayımlanınca', 'Yeni tebliğ · {konu} · son gün {tarih} · Benim Sayfam › Kural ve talimat', ('konu', 'tarih'), True),
    'notice_reminder': ('Onay bekleyen tebliğ hatırlatması', 'Tebliği tamamlamayan kişi', 'Son güne 30, 7 ve 0 gün kala ve Hatırlat ile', 'Tebliği tamamlamanız bekleniyor · {konu} · son gün {tarih}', ('konu', 'tarih'), False),
    'notice_late': ('Geciken tebliğ', 'Kişinin yöneticisi, sonra İnsan Kaynakları', 'Son gün geçince, ayardaki gün sayısına göre', 'Tebliğ gecikti · {konu} · {sayi} kişi tamamlamadı', ('konu', 'sayi'), False),
    'notice_question': ('Tebliğ sorusu', 'Tebliği hazırlayan', 'Personel soru sorunca', 'Tebliğ sorusu · {konu} · {kisi}', ('konu', 'kisi'), True),
    'notice_answer': ('Tebliğ sorusunun yanıtı', 'Soruyu soran kişi', 'Hazırlayan yanıtlayınca', 'Tebliğ sorunuz yanıtlandı · {konu}', ('konu',), True),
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
