// DS-07 / EXA-64: tema paneli testleri (node --test). Kontrast karari sunucuda; burada sunucu raporu taklit edilir.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createDraft, setColor, diffOverrides, publishBlockers, contrastRows, RESERVED_GROUPS, personalOptions, scopeOptionLabel, logoProblems, hasTransparency, LOGO_RULES } from './theme-panel.mjs';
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
