// Görevler ekranının simgeleri: [Design System sözlüğündeki ad, çizim]. Çizimler shared/design-system/icons kaynağıyla aynıdır;
// tests/test_gorevler_ekran.py denetler. Yeni simge önce sözlüğe eklenir.
export const SIMGE = {
  'panel': ['ui/home', '<path d="m3 10 9-7 9 7v10h-6v-7H9v7H3z"/>'],
  'takvim': ['ui/calendar', '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18"/>'],
  'gunes': ['ik/sun', '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>'],
  'gorevler': ['ui/tasks', '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 9 2 2 3-4m2 3h3m-10 5 2 2 3-4m2 3h3"/>'],
  'uyari': ['ui/alert', '<path d="M12 3 2 21h20zM12 9v5m0 3h.01"/>'],
  'saat': ['ui/clock', '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/>'],
  'gelen': ['ui/inbox', '<path d="M3 13 6 4h12l3 9v7H3zM3 13h5l1.5 3h5L16 13h5"/>'],
  'kisi': ['ik/user', '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/>'],
  'kisiler': ['ui/users', '<circle cx="9" cy="7" r="3"/><path d="M3 20v-3a6 6 0 0 1 12 0v3M16 4a3 3 0 0 1 0 6m2 3a5 5 0 0 1 3 5v2"/>'],
  'zil': ['ui/bell', '<path d="M5 17h14l-2-3V9a5 5 0 0 0-10 0v5zM10 21h4"/>'],
  'tik': ['ui/check', '<path d="m5 12 4 4L19 6"/>'],
  'igne': ['ui/pin', '<path d="M8 3h8M9 3v7l-3 4h12l-3-4V3M12 14v7"/>'],
  'yildiz': ['ui/star', '<path d="m12 3 3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z"/>'],
  'birim': ['ui/building', '<path d="M4 21V3h16v18M2 21h20M8 7h2m4 0h2M8 11h2m4 0h2M10 21v-6h4v6"/>'],
  'arsiv': ['ui/archive', '<rect x="3" y="3" width="18" height="5" rx="1"/><path d="M5 8v13h14V8M10 12h4"/>'],
  'cop': ['ui/trash', '<path d="M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7"/>'],
  'arti': ['ui/plus', '<path d="M12 5v14M5 12h14"/>'],
  'gorev-ekle': ['ui/task-add', '<path d="M20 11V5a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h6M8 9.5l2 2 4-4.5M17.5 14.5v7M14 18h7"/>'],
  'pano': ['ui/board', '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16M15 4v16M5.5 8h1M11.5 8h1M17.5 8h1M5.5 11h1M11.5 11h1"/>'],
  'liste': ['ik/list-lines', '<path d="M4 6h16M4 12h16M4 18h10"/>'],
  'ara': ['ui/search', '<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>'],
  'suzgec': ['ui/filter', '<path d="M3 4h18l-7 8v8l-4-2v-6z"/>'],
  'yenile': ['ui/refresh', '<path d="M20 8a9 9 0 1 0 1 8M20 3v5h-5"/>'],
  'sirala': ['ui/sort', '<path d="m8 4-3 3-3-3M5 4v16m11 0 3-3 3 3m-3 0V4"/>'],
  'uc-nokta': ['ik/more-vertical', '<circle cx="12" cy="5" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="19" r="1.7" fill="currentColor" stroke="none"/>'],
  'kapat': ['ik/close', '<path d="M6 6l12 12M18 6L6 18"/>'],
  'asagi': ['ui/chevron-down', '<path d="m5 9 7 7 7-7"/>'],
  'yukari': ['ik/chevron-up', '<path d="M6 15l6-6 6 6"/>'],
  'sag': ['ui/chevron-right', '<path d="m9 5 7 7-7 7"/>'],
  'sol': ['ui/chevron-left', '<path d="m15 5-7 7 7 7"/>'],
  'baglanti': ['ik/link', '<path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1"/>'],
  'tut': ['ui/grip', '<path d="M9 5.5h.01M9 12h.01M9 18.5h.01M15 5.5h.01M15 12h.01M15 18.5h.01"/>'],
  'geri-al': ['ik/undo', '<path d="M3 7v6h6M3 13a9 9 0 1015-6.7"/>'],
  'etiket': ['ik/tag', '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.3"/>'],
  'kilit': ['ik/lock-outline', '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>'],
  'nokta': ['ik/dot', '<circle cx="12" cy="12" r="3"/>'],
  'bilgi': ['ik/info', '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.5"/>'],
  'asagi-ok': ['ik/arrow-down', '<path d="M12 5v14M6 13l6 6 6-6"/>'],
  'kopya': ['ik/copy', '<path d="M9 9h11v11H9zM5 15H4V4h11v1"/>'],
  'yazdir': ['ik/printer', '<path d="M6 9V3h12v6M6 18H4a1 1 0 0 1-1-1v-6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v6a1 1 0 0 1-1 1h-2M7 14h10v7H7z"/>'],
  'katman': ['ui/layers', '<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>'],
  'menu': ['ik/menu', '<path d="M4 7h16M4 12h16M4 17h16"/>'],
  'geri': ['ik/arrow-left', '<path d="M19 12H5M11 6l-6 6 6 6"/>'],
  'goz': ['ik/eye', '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z"/>'],
  'gonder': ['ik/send', '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4z"/>'],
};

const NS = 'http://www.w3.org/2000/svg';
export function simge(ad, sinif = '') {
  const s = document.createElementNS(NS, 'svg');
  for (const [k, v] of Object.entries({ viewBox: '0 0 24 24', class: ('sg ' + sinif).trim(), 'aria-hidden': 'true', focusable: 'false' })) s.setAttribute(k, v);
  s.innerHTML = SIMGE[ad][1];
  return s;
}
