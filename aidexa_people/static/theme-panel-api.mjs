// DS-07 / EXA-64: tema paneli API istemcisi. Uclar sunucuda AIDEXA_THEME_ENABLED=1 iken kayitlidir;
// anahtar kapaliyken 404 doner ve bu istemci ThemeDisabled hatasi firlatir. Onay ucu (approve) kaldirildi (410):
// bu istemci onay adimi kullanmaz. Yayin tek adimdir.
const BASE = '/panel/people-v1';

export class ThemeDisabled extends Error {
  constructor() { super('Tema yönetimi henüz etkin değil'); this.name = 'ThemeDisabled'; }
}

export const LOGO_TOO_LARGE = 'Logo dosyası sunucu sınırını aştı.';

// tooLarge: 413 yaniti icin bu istege ozel mesaj (sunucu govdesi HTML olabilir, mesaj yine de okunur olmali).
async function call(path, { method = 'GET', body, csrf, tooLarge } = {}) {
  const init = { method, credentials: 'same-origin', cache: 'no-store', headers: {} };
  if (method !== 'GET') {
    init.headers = { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf };
    init.body = JSON.stringify(body ?? {});
  }
  const r = await fetch(BASE + path, init);
  if (r.status === 404) throw new ThemeDisabled();
  let data = null;
  try { data = await r.json(); } catch { /* govdesiz yanit */ }
  if (!r.ok) {
    const message = r.status === 413 && tooLarge
      ? tooLarge
      : (data && data.error) || `İşlem tamamlanmadı (${r.status}).`;
    const err = new Error(message);
    err.status = r.status;
    throw err;
  }
  return data;
}

export async function csrfToken() {
  const ctx = await call('/admin/context');
  return ctx.csrf;
}

export const loadTheme = () => call('/admin/theme');
export const loadAudit = (scope) => call(`/admin/theme/audit?area=color&scope=${encodeURIComponent(scope)}`);
export const preview = (scope, overrides, csrf) => call('/admin/theme/preview', { method: 'POST', csrf, body: { area: 'color', scope, overrides } });
export const createRevision = (name, scope, overrides, csrf) => call('/admin/theme/revisions', { method: 'POST', csrf, body: { area: 'color', scope, name, from: 'factory', overrides } });
export const updateRevision = (id, version, name, overrides, csrf) => call(`/admin/theme/revisions/${id}`, { method: 'PUT', csrf, body: { version, name, overrides } });
export const validateRevision = (id, version, csrf) => call(`/admin/theme/revisions/${id}/validate`, { method: 'POST', csrf, body: { version } });
export const publishRevision = (id, version, activeVersion, csrf) => call(`/admin/theme/revisions/${id}/publish`, { method: 'POST', csrf, body: { version, activeVersion } });
export const rollbackActive = (scope, activeVersion, to, csrf) => call(`/admin/theme/active/color/${encodeURIComponent(scope)}/rollback`, { method: 'POST', csrf, body: { activeVersion, to } });

// DS-07 logo uclari (EXA-64): yukleme taslak olusturur, yayin ve geri alma ayri adimlardir.
export const loadLogo = () => call('/admin/theme/logo');
export const uploadLogo = (contentBase64, name, csrf) => call('/admin/theme/logo/revisions', { method: 'POST', csrf, body: { contentBase64, name }, tooLarge: LOGO_TOO_LARGE });
export const publishLogo = (id, version, activeVersion, csrf) => call(`/admin/theme/logo/revisions/${id}/publish`, { method: 'POST', csrf, body: { version, activeVersion } });
export const rollbackLogo = (activeVersion, to, csrf) => call('/admin/theme/logo/rollback', { method: 'POST', csrf, body: { activeVersion, to } });

// KAR-019: kisisel tema secimi. Yalniz yayindaki renk temalarindan secilir; secim yoksa kurum temasi gecerli olur.
export const loadMyTheme = () => call('/me/theme');
export const selectTheme = (area, scope, revisionId, csrf) => call('/me/theme/selection', { method: 'PUT', csrf, body: { area, scope, revisionId } });
