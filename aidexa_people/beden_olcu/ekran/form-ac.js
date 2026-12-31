/* Ailenin açtığı sayfa. Kişiye özel anahtar adresin # bölümündedir: sunucu günlüğüne ve başka sitelere gitmez. */
'use strict';
(() => {
  const YOL = '/giyim-yardimi/beden-olcu/form/', t = location.hash.slice(1), ANAHTAR = 'aidexa-beden-' + t.slice(0, 12), GUN = 864e5;
  BO.FORM_DOSYA = YOL + 'dosya/';
  addEventListener('hashchange', () => location.reload());  // aynı telefonda ikinci ailenin bağlantısı açılırsa
  const iste = async (uc, d) => {
    const r = await fetch(YOL + uc, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ t, ...d }), cache: 'no-store', credentials: 'omit' }), y = await r.json().catch(() => ({}));
    if (!r.ok) throw Object.assign(new Error(y.error || ''), { kod: y.kod || 'hata' });
    return y;
  };
  const oku = () => { try { const x = JSON.parse(localStorage.getItem(ANAHTAR)); return x && Date.now() - x.z < 60 * GUN ? x.v : null; } catch { return null; } };
  const sil = () => { try { localStorage.removeItem(ANAHTAR); } catch { /* saklama kapalı */ } };
  const onTaslak = v => { try { localStorage.setItem(ANAHTAR, JSON.stringify({ z: Date.now(), v: JSON.parse(v) })); return true; } catch { return false; } };
  const tarayici = () => { const l = (navigator.language || '').slice(0, 2); return ['ar', 'fa', 'so'].includes(l) ? l : 'tr'; };
  const kapali = durum => BO.goster('AileFormu', { durum, dilSecimi: tarayici() });
  if (!t) return kapali('gecersiz');
  iste('ac').then(o => {
    if (o.durum !== 'acik') sil();
    const kayitli = o.durum === 'acik' ? oku() : null;
    if (kayitli) { // dağıtımın noktaları ya da kişi sınırı değişmiş olabilir
      if (!o.noktalar.some(n => n.id === kayitli.nokta)) kayitli.nokta = '';
      kayitli.kayitli = true;
    }
    BO.goster('AileFormu', { ...o, dilSecimi: o.dil === 'tr' ? tarayici() : o.dil, kayitli, onTaslak, onGonder: x => iste('gonder', x).then(sil, e => { if (e.kod === 'kapali' || e.kod === 'gecersiz') location.reload(); throw e; }) });
  }, e => kapali(e.kod === 'gecersiz' ? 'gecersiz' : 'yuklenemedi'));
})();
