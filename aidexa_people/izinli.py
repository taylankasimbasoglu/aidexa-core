"""A-284, A-286: diğer ekranların gördüğü tek izin bilgisi: kişi hangi günlerde izinli ve o gün vekili kim.

İznin türü, nedeni, süresi ve açıklaması bilerek okunmaz. İzinde vekil seçilmemişse o günlerde yürürlükte olan vekâlet geçerlidir;
kurumdan ayrılan kişi vekil gösterilmez.
"""


def izinler(c, ilk, son=None):
    """ilk gününden (son verilirse o güne kadar) süren onaylı izinler: [{subject, starts, ends, vekil}]. Aynı gün için birden çok satır dönebilir; vekili olan satır geçerlidir."""
    return c.execute("""WITH i AS (SELECT subject,starts,ends,deputy FROM aidexa_people.leave_request
            WHERE status IN ('approved','completed') AND ends>=%(ilk)s AND starts<=COALESCE(%(son)s::date,'infinity'::date)),
          v AS (SELECT subject FROM aidexa_people.person WHERE active AND account_type='staff')
        SELECT i.subject,i.starts,i.ends,v.subject AS vekil FROM i LEFT JOIN v ON v.subject=i.deputy
        UNION ALL
        SELECT i.subject,greatest(i.starts,d.starts),least(i.ends,d.ends),v.subject FROM i
          JOIN aidexa_people.staff_delegation d ON d.principal=i.subject AND d.status='active' AND d.starts<=i.ends AND d.ends>=i.starts
          JOIN v ON v.subject=d.deputy WHERE i.deputy IS NULL
        ORDER BY 1,2,4""", {'ilk': ilk, 'son': son}).fetchall()


def gunluk(satirlar, gun):
    """O gün izinli olan -> vekili (yoksa None)."""
    out = {}
    for r in satirlar:
        if r['starts'] <= gun <= r['ends']: out[r['subject']] = out.get(r['subject']) or r['vekil']
    return out
