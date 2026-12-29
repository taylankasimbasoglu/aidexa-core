"""A-281: eski kayitta kisinin o gunku birimi ve unvani. Kayitlara kopya yazilmaz; tarihli kariyer hareketi ve organizasyon gecmisinden okunur."""


def onceki(c, rows):
    """rows: subject, unit_id ve title tasiyan satirlar. Kisinin onceki birim ve unvanlari, eskiden yeniye: {kisi: [{until, title, unit, unitId}]}; 'until' gunu yeni bilgi gecerlidir.
    Kaynak kariyer hareketidir (gecerlilik tarihiyle). 'duzeltme' yanlis kaydi duzeltir, gecmis sayilmaz. Birimin adi degistiyse eski adi da doner.
    unitId bilinmiyorsa bos kalir; eski lokasyon uydurulmaz."""
    out = {}
    for m in c.execute("""SELECT m.subject,m.effective,m.old_title,m.old_unit,(SELECT h.data->>'unit_id' FROM aidexa_people.org_history h JOIN aidexa_people.units u ON u.id::text=h.data->>'unit_id'
            WHERE h.kind='kisi' AND h.key=m.subject AND h.at<=m.created_at AND u.name=m.old_unit ORDER BY h.id DESC LIMIT 1) AS unit_id
            FROM aidexa_people.career_movement m WHERE m.kind<>'duzeltme' ORDER BY m.subject,m.effective,m.created_at LIMIT 20000""").fetchall():
        out.setdefault(m['subject'], []).append({'until': m['effective'], 'title': m['old_title'], 'unit': m['old_unit'], 'unitId': m['unit_id']})
    adlar = {}
    for h in c.execute("""SELECT key,ad,yeni,(at AT TIME ZONE 'Europe/Istanbul')::date AS gun FROM (SELECT id,key,at,lag(data->>'name') OVER w AS ad,data->>'name' AS yeni FROM aidexa_people.org_history WHERE kind='birim' WINDOW w AS (PARTITION BY key ORDER BY id)) x
            WHERE ad IS NOT NULL AND yeni IS NOT NULL AND ad<>yeni ORDER BY id LIMIT 5000""").fetchall(): adlar.setdefault(h['key'], []).append(h)
    for r in rows:
        for h in adlar.get(str(r['unit_id']), []) if r['unit_id'] else []:
            l = out.setdefault(r['subject'], [])
            if not l or l[-1]['until'] < h['gun']: l.append({'until': h['gun'], 'title': r['title'], 'unit': h['ad'], 'unitId': str(r['unit_id'])})
    return out


def o_gun(gecmis, gun):
    """gecmis: onceki() sonucundaki bir kisinin listesi. O gunden bugune degismediyse None."""
    return next((x for x in gecmis or () if gun < x['until']), None)
