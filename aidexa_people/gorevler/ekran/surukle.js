// Tutamakla sürükleme: pano, takvim, matris ve panel ortak kullanır. Bırakılabilen yer [data-birak] taşır.
import { h } from './dom.js';
import { simge } from './simge.js';

/** ad(): taşınırken görünen yazı. birak(yer): bırakılan öğe. menu(düğme): klavyeyle Enter ya da boşluk. */
export function tutamak(etiket, odak, { ad, birak, menu, sinif = 'tutamak' }) {
  const b = h('button', { type: 'button', class: sinif, 'aria-label': etiket + ': sürükleyerek taşı', title: 'Sürükleyerek taşı', 'data-odak': odak, 'aria-haspopup': 'menu', 'aria-expanded': 'false' }, simge('tut'));
  b.addEventListener('click', e => { e.stopPropagation(); if (e.detail === 0) menu(b); });
  b.addEventListener('pointerdown', e => {
    if (e.button || !e.isPrimary) return; e.preventDefault(); b.focus({ preventScroll: true });
    const x0 = e.clientX, y0 = e.clientY; let golge = null, hedef = null; b.setPointerCapture(e.pointerId);
    const git = o => {
      if (!golge) { if (Math.hypot(o.clientX - x0, o.clientY - y0) < 5) return; golge = h('div', { class: 'golge' }, ad()); document.body.append(golge); document.body.classList.add('tasiniyor'); }
      golge.style.setProperty('--x', o.clientX + 12 + 'px'); golge.style.setProperty('--y', o.clientY + 8 + 'px');
      const y = document.elementFromPoint(o.clientX, o.clientY)?.closest('[data-birak]') || null; if (y !== hedef) { hedef?.classList.remove('uzerinde'); hedef = y; hedef?.classList.add('uzerinde'); }
      if (o.clientY < 60) scrollBy(0, -12); else if (o.clientY > innerHeight - 60) scrollBy(0, 12);
    };
    const bit = iptal => { b.removeEventListener('pointermove', git); b.removeEventListener('pointerup', son); b.removeEventListener('pointercancel', son); document.removeEventListener('keydown', vaz, true); golge?.remove(); hedef?.classList.remove('uzerinde'); document.body.classList.remove('tasiniyor'); if (!iptal && golge && hedef) birak(hedef); };
    const son = o => bit(o.type === 'pointercancel'), vaz = o => { if (o.key === 'Escape') { o.preventDefault(); bit(true); } };
    b.addEventListener('pointermove', git); b.addEventListener('pointerup', son); b.addEventListener('pointercancel', son); document.addEventListener('keydown', vaz, true);
  });
  return b;
}
