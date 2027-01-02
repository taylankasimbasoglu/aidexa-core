/* EXA-16: ekrandaki çizgi simgelerin kütüphanedeki yeri ve çizimi (shared/design-system/icons/src). Yeni çizim yazılmaz; tests/test_dokumantasyon.py kütüphaneyle birebir aynı olduğunu denetler. */
'use strict';
const SIMGE = {
  'arrow-right': ['ik/arrow-right', '<path d="M5 12h14M13 6l6 6-6 6"/>'],
  'book': ['ui/book', '<path d="M4 4h7l1 2 1-2h7v16h-7l-1 1-1-1H4zM12 6v15"/>'],
  'check': ['ui/check', '<path d="m5 12 4 4L19 6"/>'],
  'chevron-expand': ['ik/chevron-expand', '<path d="M6 10l6 6 6-6"/>'],
  'chevron-next': ['ik/chevron-next', '<path d="M9 6l6 6-6 6"/>'],
  'close': ['ik/close', '<path d="M6 6l12 12M18 6L6 18"/>'],
  'dashboard': ['ik/dashboard', '<rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/>'],
  'file-text': ['ik/file-text', '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h7M9 17h5"/>'],
  'folder-outline': ['ik/folder-outline', '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'],
  'gear': ['ui/gear', '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h0a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51h0a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v0a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>'],
  'pencil': ['ik/pencil', '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>'],
  'plus': ['ui/plus', '<path d="M12 5v14M5 12h14"/>'],
  'refresh-cw': ['ik/refresh-cw', '<path d="M20 11a8 8 0 10-2 6M20 5v6h-6"/>'],
  'save-disk': ['ik/save-disk', '<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/>'],
  'send': ['ik/send', '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4z"/>'],
  'shield-check': ['ik/shield-check', '<path d="M12 3l8 3v6c0 4.5-3.2 8-8 9-4.8-1-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>'],
  'user-check': ['ik/user-check', '<path d="M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2 20a7 7 0 0114 0M17 11l2 2 3-4"/>'],
};
