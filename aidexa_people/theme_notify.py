"""DS-07 / EXA-64 (15a482d2): tema ve logo yayin/geri alma bildirimi. Hedef kitle portal-admin; okundu isareti kullanici bazinda.
Bagimlilik yoktur: theme.py ve theme_logo.py ikisi de bu modulu kullanir (dongusel ice aktarim olmaz)."""


def notify(c, kind, message, actor):
    c.execute('INSERT INTO aidexa_people.theme_notification(kind,message,actor) VALUES(%s,%s,%s)', (kind, message[:300], actor))
