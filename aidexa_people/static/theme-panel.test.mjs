// DS-07 / EXA-64: tema paneli testleri (node --test). Kontrast karari sunucuda; burada sunucu raporu taklit edilir.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createDraft, setColor, diffOverrides, publishBlockers, contrastRows, RESERVED_GROUPS, personalOptions, scopeOptionLabel, logoProblems, hasTransparency, LOGO_RULES, previousLogo, logoActionState } from './theme-panel.mjs';
import * as api from './theme-panel-api.mjs';

const scopes = { v10: ['text', 'surface'] };
const factory = { v10: { text: '#1f2a3a', surface: '#ffffff' } };
const okReport = { ok: true, errors: [], checks: [{ foreground: '#1f2a3a', background: '#ffffff', ratio: 13.1, pass: true }] };

test('createDraft uses factory values and applies revision overrides', () => {
  const draft = createDraft(factory, scopes, { v10: { text: '#101820' } });
  assert.deepEqual(draft, { v10: { text: '#101820', surface: '#ffffff' } });
});

test('createDraft drops invalid factory hex values', () => {
  assert.deepEqual(createDraft({ v10: { text: 'red' } }, scopes), { v10: {} });
});

test('setColor rejects invalid hex and unknown fields without changing the draft', () => {
  const draft = createDraft(factory, scopes);
  assert.equal(setColor(draft, 'v10', 'text', 'javascript:1').error, 'INVALID_HEX');
  assert.equal(setColor(draft, 'v10', 'nope', '#000000').error, 'UNKNOWN_FIELD');
  assert.equal(setColor(draft, 'v10', 'text', '#ABCDEF').draft.v10.text, '#abcdef');
});

test('diffOverrides sends only fields that differ from factory', () => {
  const draft = setColor(createDraft(factory, scopes), 'v10', 'text', '#000000').draft;
  assert.deepEqual(diffOverrides(draft, factory), { v10: { text: '#000000' } });
  assert.deepEqual(diffOverrides(createDraft(factory, scopes), factory), {});
});

test('publish is blocked when the server reports a failing check or no check ran', () => {
  const draft = createDraft(factory, scopes);
  assert.deepEqual(publishBlockers(draft, okReport), []);
  assert.ok(publishBlockers(draft, null).some((b) => b.code === 'NOT_CHECKED'));
  const failed = { ok: false, errors: [{ code: 'LOW_CONTRAST' }] };
  assert.ok(publishBlockers(draft, failed).some((b) => b.code === 'LOW_CONTRAST'));
});

test('contrastRows maps server checks to display rows', () => {
  assert.deepEqual(contrastRows(okReport), [{ foreground: '#1f2a3a', background: '#ffffff', ratio: 13.1, pass: true }]);
  assert.deepEqual(contrastRows(null), []);
});

test('gradient/shadow group stays reserved; entry-brand is filled by the logo section', () => {
  assert.deepEqual(RESERVED_GROUPS.map((g) => g.id), ['gradient-shadow']);
});

test('scope picker shows Turkish names for the three portal themes, technical code secondary', () => {
  assert.equal(scopeOptionLabel('portal-fluent-gray'), 'Fluent gri · portal-fluent-gray');
  assert.equal(scopeOptionLabel('portal-night'), 'Gece · portal-night');
  assert.equal(scopeOptionLabel('portal-violet'), 'Mor · portal-violet');
  assert.equal(scopeOptionLabel('portal-blue'), 'Portal mavi tema · portal-blue');
  assert.equal(scopeOptionLabel('unknown-scope'), 'unknown-scope');
});

test('logo rules: PNG only, transparent, at least 512x512, at most 2 MB', () => {
  const ok = { type: 'image/png', size: 1000, width: 512, height: 512, transparent: true };
  assert.deepEqual(logoProblems(ok), []);
  assert.deepEqual(logoProblems({ ...ok, type: 'image/jpeg' }), ['NOT_PNG']);
  assert.deepEqual(logoProblems({ ...ok, size: 2 * 1024 * 1024 + 1 }), ['TOO_LARGE']);
  assert.deepEqual(logoProblems({ ...ok, width: 511 }), ['TOO_SMALL']);
  assert.deepEqual(logoProblems({ ...ok, transparent: false }), ['NOT_TRANSPARENT']);
  assert.equal(LOGO_RULES.minSide, 512);
});

test('hasTransparency detects any alpha below 255', () => {
  assert.equal(hasTransparency(new Uint8ClampedArray([0, 0, 0, 255, 0, 0, 0, 254])), true);
  assert.equal(hasTransparency(new Uint8ClampedArray([0, 0, 0, 255, 9, 9, 9, 255])), false);
});

test('API client reports ThemeDisabled on 404 (flag off)', async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => new Response('{}', { status: 404 });
  try {
    await assert.rejects(api.loadTheme(), (e) => e instanceof api.ThemeDisabled);
  } finally {
    globalThis.fetch = original;
  }
});

test('API client surfaces server error text on 409', async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => new Response(JSON.stringify({ error: 'Tema sürümü değişti.' }), { status: 409 });
  try {
    await assert.rejects(api.publishRevision('x', 1, 0, 'tok'), (e) => e.status === 409 && e.message === 'Tema sürümü değişti.');
  } finally {
    globalThis.fetch = original;
  }
});

test('personalOptions lists only published color themes for the scope (KAR-019)', () => {
  const my = {
    options: [
      { id: 'r1', area: 'color', scope: 'v10', name: 'Sicak' },
      { id: 'r2', area: 'color', scope: 'ui-kit', name: 'Diger kapsam' },
    ],
    effective: [{ area: 'color', scope: 'v10', source: 'personal', personalChoice: 'r1' }],
  };
  const v = personalOptions(my, 'v10');
  assert.deepEqual(v.options, [{ id: 'r1', name: 'Sicak' }]);
  assert.equal(v.current, 'r1');
  assert.equal(v.effectiveSource, 'personal');
});

test('personalOptions falls back to the factory source when no choice exists', () => {
  const v = personalOptions({ options: [], effective: [] }, 'v10');
  assert.deepEqual(v, { options: [], current: null, effectiveSource: 'factory' });
});

test('previousLogo picks the newest withdrawn, once-published revision that is not active', () => {
  const logoState = {
    active: { revision_id: 'r3', version: 5 },
    items: [
      { id: 'r3', status: 'published', published_at: '2026-12-10T00:00:00Z', withdrawn_at: null },
      { id: 'r1', status: 'withdrawn', published_at: '2026-12-01T00:00:00Z', withdrawn_at: '2026-12-05T00:00:00Z' },
      { id: 'r2', status: 'withdrawn', published_at: '2026-12-06T00:00:00Z', withdrawn_at: '2026-12-09T00:00:00Z' },
      { id: 'r4', status: 'draft', published_at: null, withdrawn_at: null },
      { id: 'r5', status: 'withdrawn', published_at: null, withdrawn_at: '2026-12-11T00:00:00Z' },
    ],
  };
  assert.equal(previousLogo(logoState).id, 'r2');
  assert.equal(previousLogo({ active: null, items: [] }), null);
});

test('logo API client: GET reports ThemeDisabled on 404', async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => new Response('{}', { status: 404 });
  try {
    await assert.rejects(api.loadLogo(), (e) => e instanceof api.ThemeDisabled);
  } finally {
    globalThis.fetch = original;
  }
});

test('logo API client: upload sends base64 body with CSRF header and publish sends both versions', async () => {
  const original = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url, init });
    return new Response(JSON.stringify({ id: 'x', version: 1 }), { status: 200 });
  };
  try {
    await api.uploadLogo('QUJD', 'Logo', 'tok');
    await api.publishLogo('rev-1', 1, 4, 'tok');
  } finally {
    globalThis.fetch = original;
  }
  assert.equal(calls[0].url, '/panel/people-v1/admin/theme/logo/revisions');
  assert.equal(calls[0].init.headers['X-CSRF-Token'], 'tok');
  assert.deepEqual(JSON.parse(calls[0].init.body), { contentBase64: 'QUJD', name: 'Logo' });
  assert.equal(calls[1].url, '/panel/people-v1/admin/theme/logo/revisions/rev-1/publish');
  assert.deepEqual(JSON.parse(calls[1].init.body), { version: 1, activeVersion: 4 });
});

test('logo actions: factory button is disabled while the factory logo is live', () => {
  const s = logoActionState({ custom: false, hasPrevious: true });
  assert.equal(s.factoryDisabled, true);
  assert.equal(s.factoryHint, 'Yayında zaten fabrika logosu var.');
  assert.equal(s.previousDisabled, false);
  assert.equal(s.previousHint, '');
});

test('logo actions: previous button is disabled with a hint when no earlier publish can be restored', () => {
  const s = logoActionState({ custom: true, hasPrevious: false });
  assert.equal(s.previousDisabled, true);
  assert.equal(s.previousHint, 'Geri alınabilecek önceki logo yok.');
  assert.equal(s.factoryDisabled, false);
  assert.equal(s.factoryHint, '');
});

test('logo actions: both buttons are enabled for a custom logo with a restorable previous one', () => {
  const s = logoActionState({ custom: true, hasPrevious: true });
  assert.deepEqual(s, { previousDisabled: false, factoryDisabled: false, previousHint: '', factoryHint: '' });
});

test('logo actions: unknown live state leaves both buttons enabled', () => {
  const s = logoActionState(null);
  assert.equal(s.previousDisabled, false);
  assert.equal(s.factoryDisabled, false);
});

test('logo API client: a 413 on upload reports the Turkish size-limit message, not a raw status', async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => new Response('<html>413 Request Entity Too Large</html>', { status: 413 });
  try {
    await assert.rejects(api.uploadLogo('QUJD', 'Logo', 'tok'), (e) => {
      assert.equal(e.message, 'Logo dosyası sunucu sınırını aştı.');
      assert.equal(e.status, 413);
      return true;
    });
  } finally {
    globalThis.fetch = original;
  }
});

test('logo API client: a 413 with a JSON body still shows the logo size-limit message', async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => new Response(JSON.stringify({ error: 'payload too large' }), { status: 413 });
  try {
    await assert.rejects(api.uploadLogo('QUJD', 'Logo', 'tok'), (e) => e.message === 'Logo dosyası sunucu sınırını aştı.');
  } finally {
    globalThis.fetch = original;
  }
});

test('logo API client: other errors keep the generic message with the status code', async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => new Response('{}', { status: 500 });
  try {
    await assert.rejects(api.publishLogo('rev-1', 1, 4, 'tok'), (e) => e.message === 'İşlem tamamlanmadı (500).');
  } finally {
    globalThis.fetch = original;
  }
});

test('logo API client: rollback to factory posts the factory target', async () => {
  const original = globalThis.fetch;
  let body = null;
  globalThis.fetch = async (url, init) => { body = JSON.parse(init.body); return new Response('{}', { status: 200 }); };
  try {
    await api.rollbackLogo(7, 'factory', 'tok');
  } finally {
    globalThis.fetch = original;
  }
  assert.deepEqual(body, { activeVersion: 7, to: 'factory' });
});

// DS-07 / EXA-64: tipli degrade ve golge alanlari (istemci on denetimi; sunucu tek yetkili).
import { defaultTyped, typedProblem, setTyped, resetTyped, resetAllTyped, attachTyped, typedRows, SURFACE_LIMITS, publishBlockers as pb2 } from './theme-panel.mjs';

const typedFields = { v10: { 'panel-shadow': { type: 'shadow' } }, 'portal-blue': { 'card-bg': { type: 'gradient', text_on: ['text', 'text-muted'] }, 'panel-shadow': { type: 'shadow' } } };
const grad = (stops = [{ color: '#ffffff', position: 0 }, { color: '#e7f2ff', position: 100 }], angle = 145) => ({ kind: 'linear', angle, stops });
const shadow = (over = {}) => ({ layers: [{ x: 0, y: 7, blur: 13, spread: 0, color: '#183f74', opacity: 25, ...over }] });

test('defaultTyped produces values that pass the client check', () => {
  assert.equal(typedProblem('gradient', defaultTyped('gradient')), null);
  assert.equal(typedProblem('shadow', defaultTyped('shadow')), null);
  assert.equal(defaultTyped('other'), null);
});

test('typedProblem rejects gradients outside the contract', () => {
  const bad = [
    { kind: 'radial', angle: 0, stops: grad().stops },
    grad(undefined, 361), grad(undefined, 1.5),
    grad([{ color: '#ffffff', position: 0 }]),
    grad([{ color: '#ffffff', position: 0 }, { color: '#000000', position: 50 }, { color: '#111111', position: 40 }, { color: '#222222', position: 100 }]),
    grad([{ color: '#ffffff', position: 10 }, { color: '#000000', position: 100 }]),
    grad([{ color: 'red', position: 0 }, { color: '#000000', position: 100 }]),
    'linear-gradient(red,blue)',
  ];
  for (const v of bad) assert.equal(typedProblem('gradient', v), 'INVALID_GRADIENT', JSON.stringify(v));
  assert.equal(SURFACE_LIMITS.stops[1], 4);
});

test('typedProblem rejects shadows outside the contract', () => {
  assert.equal(typedProblem('shadow', { layers: [] }), 'INVALID_SHADOW');
  assert.equal(typedProblem('shadow', shadow({ x: 41 })), 'INVALID_SHADOW');
  assert.equal(typedProblem('shadow', shadow({ blur: 81 })), 'INVALID_SHADOW');
  assert.equal(typedProblem('shadow', shadow({ spread: -21 })), 'INVALID_SHADOW');
  assert.equal(typedProblem('shadow', shadow({ opacity: 101 })), 'INVALID_SHADOW');
  assert.equal(typedProblem('shadow', shadow({ y: 1.5 })), 'INVALID_SHADOW');
  assert.equal(typedProblem('shadow', { layers: [shadow().layers[0], shadow().layers[0], shadow().layers[0], shadow().layers[0]] }), 'INVALID_SHADOW');
});

test('setTyped stores a copy and leaves the draft untouched on error', () => {
  const draft = { 'portal-blue': {} };
  const value = grad();
  const ok = setTyped(draft, typedFields, 'portal-blue', 'card-bg', value);
  assert.equal(ok.error, null);
  value.angle = 10; // kopya: taslak dis degisiklikten etkilenmez
  assert.equal(ok.draft['portal-blue']['card-bg'].angle, 145);
  const bad = setTyped(draft, typedFields, 'portal-blue', 'card-bg', grad(undefined, 400));
  assert.equal(bad.error, 'INVALID_GRADIENT');
  assert.equal(bad.draft, draft);
});

test('setTyped rejects fields outside the scope', () => {
  assert.equal(setTyped({ v10: {} }, typedFields, 'v10', 'card-bg', grad()).error, 'UNKNOWN_FIELD');
});

test('reset removes the override so it is not sent to the server', () => {
  const d = setTyped({ 'portal-blue': { text: '#101820' } }, typedFields, 'portal-blue', 'panel-shadow', shadow()).draft;
  const r = resetTyped(d, 'portal-blue', 'panel-shadow');
  assert.deepEqual(r['portal-blue'], { text: '#101820' });
  assert.deepEqual(resetAllTyped(d, typedFields, 'portal-blue'), { 'portal-blue': { text: '#101820' } });
});

test('attachTyped restores saved typed values and skips invalid ones', () => {
  const d = attachTyped({ 'portal-blue': { text: '#101820' } }, typedFields, 'portal-blue', { 'card-bg': grad(), 'panel-shadow': { layers: [] } });
  assert.deepEqual(d['portal-blue'], { text: '#101820', 'card-bg': grad() });
});

test('publishBlockers does not flag typed objects as invalid hex', () => {
  const draft = { 'portal-blue': { text: '#101820', 'card-bg': grad() } };
  const report = { ok: true, errors: [] };
  assert.deepEqual(pb2(draft, report), []);
  assert.deepEqual(pb2({ 'portal-blue': { text: 'red' } }, report), [{ code: 'INVALID_HEX', scope: 'portal-blue', key: 'text' }]);
});

test('typedRows maps server typed contrast checks', () => {
  const rows = typedRows({ typedChecks: [{ key: 'card-bg', foreground: 'text', background: '#ffffff', ratio: 21, pass: true, meetsTarget: true }] });
  assert.deepEqual(rows, [{ key: 'card-bg', foreground: 'text', background: '#ffffff', ratio: 21, pass: true }]);
  assert.deepEqual(typedRows(null), []);
});

test('publishBlockers: taslak yoksa (yukleme hatasi) cokmez, kilitli kalir', () => {
  assert.doesNotThrow(() => publishBlockers(null, null));
  assert.ok(publishBlockers(null, null).some((b) => b.code === 'NOT_CHECKED'));
});
