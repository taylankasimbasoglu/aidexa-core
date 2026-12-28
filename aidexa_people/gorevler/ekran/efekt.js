// GRV-K13 tamamlama efekti: tıklanan yerde büyüyen onay işareti, yıldızlar ve yazı. Hareketi azaltan ayarda yalnız işaret görünüp söner.
import { h, ust } from './dom.js';
import { simge } from './simge.js';

let yer = null;
document.addEventListener('pointerdown', e => { yer = [e.clientX, e.clientY]; }, true);
document.addEventListener('keydown', e => {
  if ((e.key !== 'Enter' && e.key !== ' ') || !document.activeElement) return;
  const r = document.activeElement.getBoundingClientRect(); yer = [r.left + r.width / 2, r.top + r.height / 2];
}, true);

export function efekt(onay) {
  const [x, y] = yer || [innerWidth / 2, innerHeight / 2], metin = onay ? 'Görev onaya gönderildi' : 'Harika, görev tamamlandı!', az = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const e = h('div', { class: 'efekt' + (onay ? ' onay' : '') + (x > document.documentElement.clientWidth - 260 ? ' solda' : ''), role: 'status', '--x': x + 'px', '--y': y + 'px' }, h('span', { class: 'ef-b' }, simge(onay ? 'saat' : 'tik')));
  if (!onay && !az) for (let i = 0; i < 12; i++) {
    const a = i / 12 * Math.PI * 2, r = 46 + Math.round(Math.random() * 26);
    e.append(h('i', { class: 'r' + i % 3, 'aria-hidden': 'true', '--dx': Math.round(Math.cos(a) * r) + 'px', '--dy': Math.round(Math.sin(a) * r) + 'px', '--g': i * 14 + 'ms' }, simge('yildiz')));
  }
  e.append(h('span', { class: 'ef-y' }, metin)); ust().append(e); setTimeout(() => e.remove(), 1700);
}
