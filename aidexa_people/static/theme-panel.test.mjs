// DS-07 / EXA-64: theme-panel saf mantik testleri (node --test).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createDraft, setColor, resetToFactory, contrastReport, publishBlockers } from './theme-panel.mjs';

const scopes = { v10: ['text', 'surface', 'page-bg'] };
const rules = { v10: { editable: ['text', 'surface', 'page-bg'], pairs: [['text', 'surface'], ['text', 'page-bg']] } };
const factory = { v10: { text: '#1f2a3a', surface: '#ffffff', 'page-bg': '#f0f5fc' } };

test('createDraft copies only valid factory hex values', () => {
  const draft = createDraft({ v10: { text: '#ABCDEF', surface: 'red' } }, scopes);
  assert.deepEqual(draft, { v10: { text: '#abcdef' } });
});

test('setColor rejects invalid hex and unknown fields without changing the draft', () => {
  const draft = createDraft(factory, scopes);
  assert.equal(setColor(draft, 'v10', 'text', 'javascript:1').error, 'INVALID_HEX');
  assert.equal(setColor(draft, 'v10', 'nope', '#000000').error, 'UNKNOWN_FIELD');
  assert.equal(setColor(draft, 'v10', 'text', '#000000').draft.v10.text, '#000000');
});

test('contrast report flags a failing pair and publish is blocked', () => {
  const draft = createDraft(factory, scopes);
  const ok = contrastReport(draft, scopes, rules);
  assert.ok(ok.every((r) => r.pass));
  assert.deepEqual(publishBlockers(draft, ok), []);

  const bad = setColor(draft, 'v10', 'text', '#fafafa').draft;
  const report = contrastReport(bad, scopes, rules);
  assert.equal(report.find((r) => r.fgToken === 'text' && r.bgToken === 'surface').pass, false);
  assert.ok(publishBlockers(bad, report).some((b) => b.code === 'CONTRAST_FAIL'));
});

test('resetToFactory returns the factory values', () => {
  const draft = setColor(createDraft(factory, scopes), 'v10', 'text', '#000000').draft;
  assert.equal(resetToFactory(factory, scopes).v10.text, '#1f2a3a');
  assert.notEqual(draft.v10.text, resetToFactory(factory, scopes).v10.text);
});
