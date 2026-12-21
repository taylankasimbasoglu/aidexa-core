// DS-07 / EXA-64: Tema ve renk yonetimi sayfasi. Mantik theme-panel.mjs ve theme-panel-api.mjs'tedir.
import { createDraft, setColor, diffOverrides, render, personalOptions, renderPersonal, renderLogo, readLogoFile, previousLogo, renderSurface, setTyped, resetTyped, resetAllTyped, attachTyped, surfaceMessage } from './theme-panel.mjs';
import * as api from './theme-panel-api.mjs';

const root = document.getElementById('tp-root');
const state = { my: null, myEnabled: false, csrf: null, factory: null, scopes: null, active: {}, items: [], scope: null, draft: null, draftRev: null, serverReport: null, notice: '', logo: null, logoState: null, typed: {}, loading: false };
let previewTimer = null;

const flat = () => diffOverrides(state.draft, state.factory)[state.scope] ?? {};

function draw() {
  render(root, state, handlers);
  renderLogo(root, state.logo, handlers, {
    custom: !!state.logoState?.active?.revision_id,
    hasPrevious: !!previousLogo(state.logoState),
  });
  renderSurface(root, {
    typedFields: state.typed?.[state.scope] ?? {},
    draft: state.draft?.[state.scope] ?? {},
    report: state.serverReport,
    colors: state.serverReport?.colors,
    loading: state.loading,
  }, handlers.surface);
  if (state.myEnabled) renderPersonal(root, { scope: state.scope, ...personalOptions(state.my, state.scope) }, handlers.onPersonal);
}

function say(text) { state.notice = text; draw(); }

function fail(e) {
  if (e instanceof api.ThemeDisabled) {
    root.replaceChildren();
    const p = document.createElement('p');
    p.setAttribute('role', 'status');
    p.textContent = 'Tema yönetimi henüz etkin değil';
    root.append(p);
    return;
  }
  // Yetkisiz (403) ve diger hatalar: kullaniciya tek, net bir mesaj.
  if (e.status === 403) return say('Bu işlem için yetkiniz yok.');
  say(e.message || 'İşlem tamamlanmadı.');
}

// Sunucudan okunan durumdan taslagi ve kapsami yeniden kurar.
// Yukleme bayragi onizlemeden once kapanir ki bolum 'yukleniyor' durumunda kalmasin.
async function load() {
  state.loading = true;
  try { await loadData(); } finally { state.loading = false; }
  await refreshPreview();
}

async function loadData() {
  const data = await api.loadTheme();
  state.factory = data.catalog.factory.color;
  state.scopes = data.catalog.editable.color;
  state.typed = data.catalog.surface ?? {};
  state.active = Object.fromEntries(data.active.filter((a) => a.area === 'color').map((a) => [a.scope, a]));
  state.items = data.items;
  state.logoState = await api.loadLogo();
  state.my = await api.loadMyTheme().catch((e) => { if (e instanceof api.ThemeDisabled) return null; throw e; });
  state.myEnabled = state.my !== null;
  state.scope ??= Object.keys(state.scopes)[0];
  state.draftRev = data.items.find((i) => i.area === 'color' && i.scope === state.scope && ['draft', 'validated'].includes(i.status)) ?? null;
  const baseId = state.draftRev ? null : state.active[state.scope]?.revision_id;
  const base = state.draftRev ?? data.items.find((i) => i.id === baseId) ?? {};
  state.draft = createDraft(state.factory, { [state.scope]: state.scopes[state.scope] }, { [state.scope]: base.overrides ?? {} });
  state.draft = attachTyped(state.draft, state.typed, state.scope, base.overrides ?? {});
}

async function refreshPreview() {
  const r = await api.preview(state.scope, flat(), state.csrf);
  state.serverReport = r.report;
  draw();
}

function schedulePreview() {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(() => refreshPreview().catch(fail), 300);
}

// Logo: yukleme ve yayin/geri alma sonrasi durum yeniden okunur.
function clearLogo() {
  if (state.logo?.url) URL.revokeObjectURL(state.logo.url);
  state.logo = null;
}

async function reloadLogo(text) {
  state.logoState = await api.loadLogo();
  state.notice = text ?? '';
  draw();
}

function activeLogoVersion() {
  return state.logoState?.active?.version ?? 0;
}

function logoName(file) {
  return file.name.replace(/\.png$/i, '').slice(0, 80) || 'Logo';
}

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = String(reader.result);
      resolve(dataUrl.slice(dataUrl.indexOf(',') + 1));
    };
    reader.onerror = () => reject(new Error('Dosya okunamadı.'));
    reader.readAsDataURL(file);
  });
}

async function reloadAndDraw(text) {
  await load();
  state.notice = text ?? '';
  draw();
}

const handlers = {
  async onScope(scope) {
    state.scope = scope;
    await load().catch(fail);
    draw();
  },
  // DS-07: degrade ve golge. Taslak degisir, sunucu onizlemesi yenilenir; kayit ayri adimdir.
  onTyped(key, value) {
    const r = setTyped(state.draft, state.typed, state.scope, key, value);
    if (r.error) return say(surfaceMessage(r.error));
    state.draft = r.draft;
    state.notice = '';
    draw();
    schedulePreview();
  },
  onTypedReset(key) {
    state.draft = resetTyped(state.draft, state.scope, key);
    state.notice = '';
    draw();
    schedulePreview();
  },
  onTypedResetAll() {
    state.draft = resetAllTyped(state.draft, state.typed, state.scope);
    state.notice = '';
    draw();
    schedulePreview();
  },
  onPreview() { return refreshPreview(); },
  // Vazgec: taslak sunucudaki son kayitli haline doner.
  onRevert() { return reloadAndDraw('Değişiklikler geri alındı.'); },
  onColor(scope, key, value) {
    const r = setColor(state.draft, scope, key, value);
    if (r.error) return say(r.error === 'INVALID_HEX' ? 'Geçersiz HEX: #RRGGBB biçimi kullanın.' : 'Bilinmeyen alan.');
    state.draft = r.draft;
    state.notice = '';
    draw();
    schedulePreview();
  },
  async onSave() {
    const name = state.draftRev?.name ?? 'Taslak';
    if (state.draftRev) await api.updateRevision(state.draftRev.id, state.draftRev.version, undefined, flat(), state.csrf);
    else await api.createRevision(name, state.scope, flat(), state.csrf);
    await reloadAndDraw('Taslak kaydedildi.');
  },
  async onValidate() {
    if (!state.draftRev) return say('Önce taslağı kaydedin.');
    const r = await api.validateRevision(state.draftRev.id, state.draftRev.version, state.csrf);
    await reloadAndDraw(r.status === 'validated' ? 'Doğrulandı; yayınlanabilir.' : 'Doğrulama geçmedi; rapora bakın.');
  },
  async onPublish() {
    if (!state.draftRev || state.draftRev.status !== 'validated') return say('Yayın için önce doğrulayın.');
    const activeVersion = state.active[state.scope]?.version ?? 0;
    await api.publishRevision(state.draftRev.id, state.draftRev.version, activeVersion, state.csrf);
    await reloadAndDraw('Yayınlandı.');
  },
  async onPersonal(scope, revisionId) {
    await api.selectTheme('color', scope, revisionId, state.csrf);
    await reloadAndDraw('Kişisel tema seçimi kaydedildi.');
  },
  async onPrevious() {
    const audit = await api.loadAudit(state.scope);
    const last = audit.items.find((r) => r.action === 'theme.publish' && r.old_value);
    const prev = last?.old_value?.activeRevision;
    if (!prev) return say('Önceki yayınlanmış sürüm yok.');
    const activeVersion = state.active[state.scope]?.version ?? 0;
    await api.rollbackActive(state.scope, activeVersion, prev, state.csrf);
    await reloadAndDraw('Önceki sürüme dönüldü.');
  },
  async onLogoFile(file) {
    clearLogo();
    state.logo = { ...(await readLogoFile(file)), file };
    state.notice = '';
    draw();
  },
  // Taslak yoksa once yuklenir, sonra yayinlanir. Yayin basarisizsa taslak kalir ve tekrar denenir.
  async onLogoPublish(logo) {
    if (!logo?.file) return say('Önce bir logo seçin.');
    if (!logo.revision) {
      const contentBase64 = await fileToBase64(logo.file);
      logo.revision = await api.uploadLogo(contentBase64, logoName(logo.file), state.csrf);
    }
    await api.publishLogo(logo.revision.id, logo.revision.version, activeLogoVersion(), state.csrf);
    clearLogo();
    await reloadLogo('Logo yayınlandı.');
  },
  async onLogoPrevious() {
    const prev = previousLogo(state.logoState);
    if (!prev) return say('Önceki yayınlanmış logo yok.');
    await api.rollbackLogo(activeLogoVersion(), prev.id, state.csrf);
    await reloadLogo('Önceki logoya dönüldü.');
  },
  async onLogoFactory() {
    await api.rollbackLogo(activeLogoVersion(), 'factory', state.csrf);
    await reloadLogo('Fabrika logosuna dönüldü.');
  },
  async onFactory() {
    const activeVersion = state.active[state.scope]?.version ?? 0;
    await api.rollbackActive(state.scope, activeVersion, 'factory', state.csrf);
    await reloadAndDraw('Fabrika değerine dönüldü.');
  },
};

// Her eylem hatayi yakalar; ThemeDisabled dahil.
for (const [name, fn] of Object.entries(handlers)) {
  handlers[name] = (...args) => Promise.resolve().then(() => fn(...args)).catch(fail);
}
// Degrade/golge bolumunun eylemleri: kaydet ve vazgec mevcut eylemleri kullanir.
handlers.surface = {
  onTyped: handlers.onTyped,
  onTypedReset: handlers.onTypedReset,
  onTypedResetAll: handlers.onTypedResetAll,
  onPreview: handlers.onPreview,
  onSave: handlers.onSave,
  onRevert: handlers.onRevert,
};

api.csrfToken()
  .then((t) => { state.csrf = t; return load(); })
  .catch(fail);
