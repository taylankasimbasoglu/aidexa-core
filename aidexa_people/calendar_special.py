"""Informational observances, not statutory leave. Fixed dates only."""
from datetime import date

OBSERVANCES = (
 (3,8,'Dünya Kadınlar Günü','https://www.un.org/en/observances/womens-day'),
 (3,22,'Dünya Su Günü','https://www.un.org/en/observances/water-day'),
 (6,20,'Dünya Mülteciler Günü','https://www.un.org/en/observances/refugee-day'),
 (8,19,'Dünya İnsani Yardım Günü','https://www.un.org/en/observances/humanitarian-day'),
 (10,29,'Kızılay Haftası başlangıcı','https://www.kizilay.org.tr/'),
 (12,3,'Dünya Engelliler Günü','https://www.un.org/en/observances/day-of-persons-with-disabilities'),
 (12,5,'Dünya Gönüllüler Günü','https://www.un.org/en/observances/volunteer-day'),
 (12,10,'İnsan Hakları Günü','https://www.un.org/en/observances/human-rights-day'),
)

def upcoming(now):
    rows=[]
    for year in (now.year,now.year+1):
        for month,day,title,source in OBSERVANCES:
            d=date(year,month,day)
            if d>=now:
                rows.append(dict(kind='observance',title=title,starts=d,ends=d,half_day=False,source=source))
    return sorted(rows,key=lambda r:r['starts'])
