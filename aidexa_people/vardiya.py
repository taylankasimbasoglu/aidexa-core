"""EXA-121: Kişinin biriminin geçerli vardiyası ve mesai şablonu (Takvim ve Mesai Tanımları).

Kural: kişinin biriminden yukarı doğru, atanmış vardiyası olan ilk birim geçerlidir; o birimde başlangıcı gelmiş atamaların en yenisi
kullanılır. Atama yoksa None döner ve çağıran bugünkü davranışını (haftada 5 iş günü) aynen sürdürür.
"""
from datetime import date


def planci(rows, ust):
    """rows: birim, starts, vardiya/şablon alanları. ust: birim -> üst birim. Dönen işlev (birim, gün) -> satır ya da None."""
    L = {}
    for r in rows: L.setdefault(str(r['birim']), []).append(r)
    for v in L.values(): v.sort(key=lambda r: (r['starts'], r['ad']), reverse=True)
    ust = {str(k): str(v) if v else None for k, v in ust.items()}

    def plan(birim, t):
        b, gorulen = str(birim) if birim else None, set()
        while L and b and b not in gorulen:
            gorulen.add(b)
            r = next((r for r in L.get(b, ()) if r['starts'] <= t), None)
            if r: return r
            b = ust.get(b)
        return None
    return plan


def oku(c):
    """Etkin vardiya atamalarından plan işlevi."""
    R = c.execute("SELECT a.data->>'unitId' AS birim,a.data->>'starts' AS starts,s.data AS v,m.data AS m FROM aidexa_people.hr_definition a "
                  "JOIN aidexa_people.hr_definition s ON s.kind='shift' AND s.id=(a.data->>'shiftId')::uuid AND s.active "
                  "JOIN aidexa_people.hr_definition m ON m.kind='worktime' AND m.id=(s.data->>'worktimeId')::uuid AND m.active WHERE a.kind='shift_unit' AND a.active LIMIT 5000").fetchall()
    rows = [satir(r['birim'], r['starts'], r['v'], r['m']) for r in R]
    ust = {r['id']: r['parent_id'] for r in c.execute('SELECT id,parent_id FROM aidexa_people.units LIMIT 5000').fetchall()} if rows else {}
    return planci(rows, ust)


def satir(birim, starts, v, m):
    return {'birim': str(birim), 'starts': date.fromisoformat(starts), 'ad': v['name'], 'bas': v['start'], 'bit': v['end'], 'mola': v['rest'], 'sablon': m['name'], 'gun': m['days'], 'tolerans': m['tolerance']}
