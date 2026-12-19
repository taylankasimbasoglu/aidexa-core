// DS-07 / EXA-64: yonetim paneli - renk taslagi, anlik kontrast gostergesi ve yayin kilidi.
// Saf mantik (DOM'suz) ustte; render() DOM'u kurar. Veri baglama (API sozlesmesi) disaridan enjekte edilir:
// bu modul hicbir uç nokta cagirmaz, yayin yetkisi vermez. Yayin karari sunucu tarafinda kalir.
import { contrastRatio, editableColorFields, CONTRAST_MINIMUM } from '../../shared/design-system/theme-color-validator.mjs';

const HEX = /^#[0-9a-fA-F]{6}$/;

const SCOPE_TITLES = {
  'v10': 'V10 ana arayuz renkleri',
  'ui-kit': 'Ortak bilesen renkleri (buton, sinir, odak)',
  'people-management': 'Personel ve organizasyon',
  'portal-blue': 'Portal mavi tema',
};

// Taslagi kur: alanlar fabrika degerinden kopyalanir; kaynakta olmayan alan eklenmez.
export function createDraft(factory, scopes = editableColorFields()) {
  const draft = {};
  for (const scope of Object.keys(scopes)) {
    draft[scope] = {};
    for (const key of scopes[scope]) {
      const value = factory?.[scope]?.[key];
      if (HEX.test(value ?? '')) draft[scope][key] = value.toLowerCase();
    }
  }
  return draft;
}

// Tek alan degisikligi. Gecersiz #RRGGBB degeri taslagi degistirmez; hata doner.
export function setColor(draft, scope, key, value) {
  if (!draft?.[scope] || !(key in draft[scope])) return { draft, error: 'UNKNOWN_FIELD' };
  if (!HEX.test(value)) return { draft, error: 'INVALID_HEX' };
  return { draft: { ...draft, [scope]: { ...draft[scope], [key]: value.toLowerCase() } }, error: null };
}

// Fabrikaya donus: yalnizca yerel taslagi sifirlar; sunucu yayini geri alma ayridir.
export function resetToFactory(factory, scopes) {
  return createDraft(factory, scopes);
}

// Bir kontrast cifti icin deger: taslakta ise taslak, degilse literal #RRGGBB.
function resolve(draft, scope, token) {
  if (HEX.test(token)) return token.toLowerCase();
  return draft?.[scope]?.[token] ?? null;
}

// Kontrast kontrolu: her cift icin oran ve gecme durumu. Yayin icin hepsi gecmeli.
export function contrastReport(draft, scopes = editableColorFields(), rules) {
  const rows = [];
  for (const [scope, pairs] of Object.entries(rules ?? {})) {
    for (const [fgToken, bgToken] of pairs.pairs) {
      const fg = resolve(draft, scope, fgToken), bg = resolve(draft, scope, bgToken);
      if (!fg || !bg) { rows.push({ scope, fgToken, bgToken, ratio: null, pass: false, reason: 'MISSING' }); continue; }
      const ratio = contrastRatio(fg, bg);
      rows.push({ scope, fgToken, bgToken, ratio: Number(ratio.toFixed(2)), pass: ratio >= CONTRAST_MINIMUM, reason: null });
    }
  }
  return rows;
}

// Yayin kilidi: her alan gecerli hex ve tum kontrast cifti gecer. Bu yalnizca arayuz on kontroludur;
// sunucu ayni kurali yeniden dogrular.
export function publishBlockers(draft, report) {
  const blockers = [];
  for (const [scope, fields] of Object.entries(draft)) {
    for (const [key, value] of Object.entries(fields)) {
      if (!HEX.test(value)) blockers.push({ code: 'INVALID_HEX', scope, key });
    }
  }
  for (const row of report) if (!row.pass) blockers.push({ code: row.reason ?? 'CONTRAST_FAIL', scope: row.scope, fg: row.fgToken, bg: row.bgToken });
  return blockers;
}

// ---- DOM ----
const SVG_NS = 'http://www.w3.org/2000/svg';
const ICON_PATHS = {
  save: 'M5 12.5l4.5 4.5L19 7.5',
  undo: 'M9 14L4 9l5-5M4 9h10a6 6 0 010 12h-3',
  reset: 'M4 4v6h6M20 20v-6h-6M5.6 14A8 8 0 0019 12M18.4 10A8 8 0 005 12',
  publish: 'M12 19V5M6 11l6-6 6 6',
  warn: 'M12 9v4m0 4h.01M10.3 3.9L2.4 17.5A2 2 0 004.1 20.5h15.8a2 2 0 001.7-3L13.7 3.9a2 2 0 00-3.4 0z',
  ok: 'M5 12.5l4.5 4.5L19 7.5',
};

function icon(name) {
  const s = document.createElementNS(SVG_NS, 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('aria-hidden', 'true');
  s.setAttribute('focusable', 'false');
  s.setAttribute('class', 'tp-ico');
  const p = document.createElementNS(SVG_NS, 'path');
  p.setAttribute('d', ICON_PATHS[name]);
  s.append(p);
  return s;
}

function button(text, iconName, onClick, cls = 'btn') {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = cls;
  b.append(icon(iconName), document.createTextNode(text));
  b.addEventListener('click', onClick);
  return b;
}

// render(root, state, handlers): state = {factory, draft, scopes, rules, savedAt}; handlers = {onColor, onFactory, onUndo, onPublish}
export function render(root, state, handlers) {
  const report = contrastReport(state.draft, state.scopes, state.rules);
  const blockers = publishBlockers(state.draft, report);
  root.replaceChildren();

  const bar = document.createElement('div');
  bar.className = 'tp-bar';
  const status = document.createElement('p');
  status.setAttribute('role', 'status');
  status.className = blockers.length ? 'tp-status tp-bad' : 'tp-status tp-good';
  status.append(icon(blockers.length ? 'warn' : 'ok'), document.createTextNode(
    blockers.length ? `Yayin kilitli: ${blockers.length} sorun var` : 'Taslak yayina hazir'));
  const publish = button('Yayinla', 'publish', () => handlers.onPublish(), 'btn tp-primary');
  publish.disabled = blockers.length > 0;
  bar.append(status, button('Geri al', 'undo', handlers.onUndo), button('Fabrika degerine don', 'reset', handlers.onFactory), publish);
  root.append(bar);

  for (const [scope, keys] of Object.entries(state.scopes)) {
    const section = document.createElement('section');
    section.className = 'tp-group';
    const h = document.createElement('h3');
    h.textContent = SCOPE_TITLES[scope] ?? scope;
    section.append(h);
    for (const key of keys) {
      const value = state.draft[scope]?.[key] ?? '#000000';
      const row = document.createElement('div');
      row.className = 'tp-field';
      const label = document.createElement('label');
      label.textContent = key;
      const picker = document.createElement('input');
      picker.type = 'color';
      picker.value = HEX.test(value) ? value : '#000000';
      picker.setAttribute('aria-label', `${key} renk secici`);
      const hex = document.createElement('input');
      hex.type = 'text';
      hex.maxLength = 7;
      hex.value = value;
      hex.setAttribute('aria-label', `${key} HEX degeri`);
      hex.className = 'tp-hex';
      picker.addEventListener('input', () => handlers.onColor(scope, key, picker.value));
      hex.addEventListener('change', () => handlers.onColor(scope, key, hex.value));
      row.append(label, picker, hex);
      section.append(row);
    }
    root.append(section);
  }

  const list = document.createElement('ul');
  list.className = 'tp-report';
  list.setAttribute('aria-label', 'Kontrast raporu');
  for (const r of report) {
    const li = document.createElement('li');
    li.className = r.pass ? 'tp-good' : 'tp-bad';
    li.append(icon(r.pass ? 'ok' : 'warn'), document.createTextNode(
      `${r.scope}: ${r.fgToken} / ${r.bgToken} ${r.ratio ?? '—'}:1 ${r.pass ? 'gecti' : 'gecmedi (en az 4,5:1)'}`));
    list.append(li);
  }
  root.append(list);
  return { report, blockers };
}
