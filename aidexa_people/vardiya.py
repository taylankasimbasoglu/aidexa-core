"""EXA-121: Kişinin biriminin geçerli vardiyası ve mesai şablonu (Takvim ve Mesai Tanımları).

Kural: kişinin biriminden yukarı doğru, atanmış vardiyası olan ilk birim geçerlidir; o birimde başlangıcı gelmiş atamaların en yenisi
kullanılır. Atama yoksa None döner ve çağıran bugünkü davranışını (haftada 5 iş günü) aynen sürdürür.
"""
from datetime import date
from . import ik_ayar
from .db import uuid
from .domain import Forbidden, Missing, shape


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


class BirimVardiya:
    """Birim yöneticisinin kendi yönettiği birime vardiya ataması. Kurum ayarı (org_setting unit_manager_shift) kapalıyken yazılamaz; varsayılan kapalıdır."""
    KAPALI = 'Birim yöneticisinin vardiya ataması kapalı; atamayı İnsan Kaynakları yapar'

    def __init__(self, store, tanim): self.store, self.tanim = store, tanim

    @staticmethod
    def _birimler(c, actor): return c.execute('SELECT id,name FROM aidexa_people.units WHERE manager_subject=%s AND active ORDER BY name,id', (actor,)).fetchall()

    def listele(self, actor):
        with self.store.tx() as c:
            B = self._birimler(c, actor); acik = ik_ayar.ayar(c, 'unit_manager_shift')
            V = c.execute("SELECT id,data FROM aidexa_people.hr_definition WHERE kind='shift' AND active ORDER BY data->>'name'").fetchall() if B and acik else []
            A = c.execute("SELECT id,data,version FROM aidexa_people.hr_definition WHERE kind='shift_unit' AND active AND data->>'unitId'=ANY(%s) ORDER BY data->>'starts' DESC", ([str(b['id']) for b in B],)).fetchall() if B else []
        return {'enabled': bool(acik and B), 'units': B, 'shifts': [{'id': v['id'], 'name': v['data']['name'], 'start': v['data']['start'], 'end': v['data']['end']} for v in V], 'items': [dict(a['data'], id=a['id'], version=a['version']) for a in A]}

    def _izin(self, actor, birim):
        with self.store.tx() as c:
            if not ik_ayar.ayar(c, 'unit_manager_shift'): raise Forbidden(self.KAPALI)
            if birim not in {str(b['id']) for b in self._birimler(c, actor)}: raise Forbidden('Yalnız yönettiğiniz birime vardiya atayabilirsiniz')

    def ata(self, actor, ident, d):
        shape(d, ('unitId', 'shiftId', 'starts')); self._izin(actor, str(uuid(d['unitId'])))
        return self.tanim.put(actor, 'shift_unit', ident, {'version': None, 'active': True, 'data': d})

    def kaldir(self, actor, ident, d):
        shape(d, ('version',))
        with self.store.tx() as c: r = c.execute("SELECT data FROM aidexa_people.hr_definition WHERE id=%s AND kind='shift_unit'", (uuid(ident),)).fetchone()
        if not r: raise Missing('Kayıt bulunamadı')
        self._izin(actor, r['data']['unitId']); return self.tanim.delete(actor, 'shift_unit', ident, d)
