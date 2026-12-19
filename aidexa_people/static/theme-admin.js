// DS-07 / EXA-64: Tema ve renk yonetimi sayfasi. Mantik theme-panel.mjs ve theme-panel-api.mjs'tedir.
import { createDraft, setColor, diffOverrides, render, personalOptions, renderPersonal, renderLogo, readLogoFile } from './theme-panel.mjs';
import * as api from './theme-panel-api.mjs';

const root = document.getElementById('tp-root');
const state = { my: null, myEnabled: false, csrf: null, factory: null, scopes: null, active: {}, items: [], scope: null, draft: null, draftRev: null, serverReport: null, notice: '', logo: null };
let previewTimer = null;

const flat = () => diffOverrides(state.draft, state.factory)[state.scope] ?? {};

function draw() {
  render(root, state, handlers);
  renderLogo(root, state.logo, handlers);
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
  say(e.message || 'İşlem tamamlanmadı.');
}

// Sunucudan okunan durumdan taslagi ve kapsami yeniden kurar.
async function load() {
  const data = await api.loadTheme();
  state.factory = data.catalog.factory.color;
  state.scopes = data.catalog.editable.color;
  state.active = Object.fromEntries(data.active.filter((a) => a.area === 'color').map((a) => [a.scope, a]));
  state.items = data.items;
  state.my = await api.loadMyTheme().catch((e) => { if (e instanceof api.ThemeDisabled) return null; throw e; });
  state.myEnabled = state.my !== null;
  state.scope ??= Object.keys(state.scopes)[0];
  state.draftRev = data.items.find((i) => i.area === 'color' && i.scope === state.scope && ['draft', 'validated'].includes(i.status)) ?? null;
  const baseId = state.draftRev ? null : state.active[state.scope]?.revision_id;
  const base = state.draftRev ?? data.items.find((i) => i.id === baseId) ?? {};
  state.draft = createDraft(state.factory, { [state.scope]: state.scopes[state.scope] }, { [state.scope]: base.overrides ?? {} });
  await refreshPreview();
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
    if (state.logo?.url) URL.revokeObjectURL(state.logo.url);
    state.logo = await readLogoFile(file);
    state.notice = '';
    draw();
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

api.csrfToken()
  .then((t) => { state.csrf = t; return load(); })
  .catch(fail);
