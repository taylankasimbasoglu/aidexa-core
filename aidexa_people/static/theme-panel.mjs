// DS-07 / EXA-64: tema paneli - taslak durumu, kayit-disi on kontrol ve gorunum.
// Kontrast karari sunucudadir (POST /admin/theme/preview); bu modul kurali yeniden uygulamaz, yalnizca
// sunucu raporunu gosterir. Bu modul ag cagrisi yapmaz; API katmani theme-panel-api.mjs'tedir.

const HEX = /^#[0-9a-fA-F]{6}$/;

// Kapsam basliklari: kullaniciya Turkce gosterilir; teknik kimlik yalnizca ikincil yazida kalir.
const SCOPE_TITLES = {
  'v10': 'Ana arayüz (V10)',
  'ui-kit': 'Ortak bileşenler',
  'people-management': 'Personel tablosu',
  'portal-blue': 'Portal mavi tema',
};

// Alan adlari: teknik anahtar yerine Turkce etiket. Bilinmeyen anahtar oldugu gibi gosterilir.
export const FIELD_LABELS = {
  'page-bg': 'Sayfa zemini',
  'surface': 'Yüzey',
  'border': 'Kenarlık',
  'text': 'Metin',
  'text-muted': 'Soluk metin',
  'accent': 'Vurgu',
  'accent-subtle': 'Hafif vurgu',
  'accent-gold': 'Altın vurgu',
  'sidebar-bg': 'Kenar çubuğu zemini',
  'menu-active-bg': 'Seçili menü zemini',
  'menu-active-text': 'Seçili menü metni',
  'button-primary': 'Ana buton',
  'button-primary-hover': 'Ana buton (üzerine gelince)',
  'button-primary-text': 'Ana buton metni',
  'focus': 'Odak halkası',
};

// Sohbet1 sonraki dilimde bu gruplari doldurur; simdilik yalnizca yer ayrilir, deger uydurulmaz.
export const RESERVED_GROUPS = [
  { id: 'gradient-shadow', title: 'Degrade ve gölge' },
  { id: 'entry-brand', title: 'Giriş ve marka' },
];

export function scopeTitle(scope) {
  return SCOPE_TITLES[scope] ?? scope;
}

export function fieldLabel(key) {
  return FIELD_LABELS[key] ?? key;
}

// Taslak: her alan icin gecerli #RRGGBB degeri. Fabrika degerinden baslar, sonra override uygular.
export function createDraft(factory, scopes, overrides = {}) {
  const draft = {};
  for (const scope of Object.keys(scopes)) {
    draft[scope] = {};
    for (const key of scopes[scope]) {
      const value = overrides?.[scope]?.[key] ?? factory?.[scope]?.[key];
      if (typeof value === 'string' && HEX.test(value)) draft[scope][key] = value.toLowerCase();
    }
  }
  return draft;
}

// Tek alan degisikligi. Gecersiz deger taslagi degistirmez.
export function setColor(draft, scope, key, value) {
  if (!draft?.[scope] || !(key in draft[scope])) return { draft, error: 'UNKNOWN_FIELD' };
  if (typeof value !== 'string' || !HEX.test(value)) return { draft, error: 'INVALID_HEX' };
  return { draft: { ...draft, [scope]: { ...draft[scope], [key]: value.toLowerCase() } }, error: null };
}

// Sunucuya yalniz fabrika degerinden farkli alanlar gonderilir.
export function diffOverrides(draft, factory) {
  const out = {};
  for (const [scope, fields] of Object.entries(draft)) {
    for (const [key, value] of Object.entries(fields)) {
      const base = factory?.[scope]?.[key];
      if (typeof base === 'string' && base.toLowerCase() === value) continue;
      (out[scope] ??= {})[key] = value;
    }
  }
  return out;
}

// Yayin on kilidi: gecersiz hex veya sunucu raporunda basarisiz kontrol varsa kilitli.
export function publishBlockers(draft, serverReport) {
  const blockers = [];
  for (const [scope, fields] of Object.entries(draft)) {
    for (const [key, value] of Object.entries(fields)) {
      if (!HEX.test(value)) blockers.push({ code: 'INVALID_HEX', scope, key });
    }
  }
  if (!serverReport) blockers.push({ code: 'NOT_CHECKED' });
  else if (!serverReport.ok) {
    const codes = (serverReport.errors ?? []).map((e) => e.code);
    if (!codes.length) blockers.push({ code: 'REJECTED' });
    for (const code of codes) blockers.push({ code });
  }
  return blockers;
}

// Sunucu kontrast satirlari -> gorunum satirlari.
export function contrastRows(serverReport) {
  return (serverReport?.checks ?? []).map((c) => ({
    foreground: c.foreground,
    background: c.background,
    ratio: c.ratio,
    pass: c.pass,
  }));
}

// Oran metni: Turkce ondalik virgul, iki basamak.
export function formatRatio(ratio) {
  return Number(ratio).toFixed(2).replace('.', ',') + ':1';
}

// ---- DOM ----
const SVG_NS = 'http://www.w3.org/2000/svg';
const ICON_PATHS = {
  save: 'M5 12.5l4.5 4.5L19 7.5',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  undo: 'M9 14L4 9l5-5M4 9h10a6 6 0 010 12h-3',
  reset: 'M4 4v6h6M20 20v-6h-6M5.6 14A8 8 0 0019 12M18.4 10A8 8 0 005 12',
  publish: 'M12 19V5M6 11l6-6 6 6',
  warn: 'M12 9v4m0 4h.01M10.3 3.9L2.4 17.5A2 2 0 004.1 20.5h15.8a2 2 0 001.7-3L13.7 3.9a2 2 0 00-3.4 0z',
};

function icon(name) {
  const s = document.createElementNS(SVG_NS, 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('aria-hidden', 'true');
  s.setAttribute('focusable', 'false');
  s.setAttribute('class', 'ui-ico');
  const p = document.createElementNS(SVG_NS, 'path');
  p.setAttribute('d', ICON_PATHS[name]);
  s.append(p);
  return s;
}

// Butonlar ui-kit siniflarini kullanir: ana (mavi) veya ikincil (cerceveli). Her butonda SVG simge.
function button(text, iconName, onClick, variant = 'secondary') {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = `ui-btn btn-${variant}`;
  b.append(icon(iconName), document.createTextNode(text));
  b.addEventListener('click', () => onClick());
  return b;
}

// render(root, state, handlers)
// state: { scopes, scope, draft, factory, serverReport, notice }
// handlers: { onScope(scope), onColor(scope,key,value), onSave(), onValidate(), onPublish(), onFactory(), onPrevious() }
export function render(root, state, handlers) {
  root.replaceChildren();
  const blockers = publishBlockers(state.draft, state.serverReport);

  const picker = document.createElement('select');
  picker.setAttribute('aria-label', 'Tema kapsamı');
  for (const scope of Object.keys(state.scopes)) {
    const o = document.createElement('option');
    o.value = scope;
    o.textContent = scopeTitle(scope);
    o.selected = scope === state.scope;
    picker.append(o);
  }
  picker.addEventListener('change', () => handlers.onScope(picker.value));
  root.append(picker);

  const bar = document.createElement('div');
  bar.className = 'tp-bar';
  const status = document.createElement('p');
  status.setAttribute('role', 'status');
  status.className = blockers.length ? 'tp-status tp-bad' : 'tp-status tp-good';
  status.append(icon(blockers.length ? 'warn' : 'check'), document.createTextNode(
    blockers.length ? `Yayın kilitli: ${blockers.length} sorun` : 'Taslak yayına hazır'));
  const publish = button('Yayınla', 'publish', handlers.onPublish, 'primary');
  publish.disabled = blockers.length > 0;
  bar.append(
    status,
    button('Kaydet', 'save', handlers.onSave, 'primary'),
    button('Doğrula', 'check', handlers.onValidate),
    button('Önceki sürüme dön', 'undo', handlers.onPrevious),
    button('Fabrika değerine dön', 'reset', handlers.onFactory),
    publish,
  );
  root.append(bar);

  const notice = document.createElement('p');
  notice.setAttribute('role', 'status');
  notice.className = 'tp-notice';
  notice.textContent = state.notice ?? '';
  root.append(notice);

  const keys = state.scopes[state.scope] ?? [];
  const group = document.createElement('section');
  group.className = 'tp-group';
  const h = document.createElement('h3');
  h.textContent = scopeTitle(state.scope);
  group.append(h);
  for (const key of keys) {
    const value = state.draft[state.scope]?.[key] ?? '#000000';
    const row = document.createElement('div');
    row.className = 'tp-field';
    const label = document.createElement('label');
    label.textContent = fieldLabel(key);
    const tech = document.createElement('small');
    tech.className = 'muted tp-tech';
    tech.textContent = key;
    label.append(tech);
    const color = document.createElement('input');
    color.type = 'color';
    color.value = HEX.test(value) ? value : '#000000';
    color.setAttribute('aria-label', `${fieldLabel(key)} renk seçici`);
    const hex = document.createElement('input');
    hex.type = 'text';
    hex.maxLength = 7;
    hex.value = value;
    hex.className = 'tp-hex';
    hex.setAttribute('aria-label', `${fieldLabel(key)} HEX değeri`);
    color.addEventListener('input', () => handlers.onColor(state.scope, key, color.value));
    hex.addEventListener('change', () => handlers.onColor(state.scope, key, hex.value));
    row.append(label, color, hex);
    group.append(row);
  }
  root.append(group);

  for (const r of RESERVED_GROUPS) {
    const s = document.createElement('section');
    s.className = 'tp-group tp-reserved';
    s.dataset.group = r.id;
    const rh = document.createElement('h3');
    rh.textContent = r.title;
    const note = document.createElement('p');
    note.className = 'muted';
    note.textContent = 'Bu grup sonraki dilimde eklenecek.';
    s.append(rh, note);
    root.append(s);
  }

  const list = document.createElement('ul');
  list.className = 'tp-report';
  list.setAttribute('aria-label', 'Kontrast raporu');
  for (const r of contrastRows(state.serverReport)) {
    const li = document.createElement('li');
    li.className = r.pass ? 'tp-good' : 'tp-bad';
    li.append(icon(r.pass ? 'check' : 'warn'), document.createTextNode(
      `Kontrast ${formatRatio(r.ratio)}: ${r.pass ? 'geçti' : 'geçmedi (en az 4,5:1)'}`));
    list.append(li);
  }
  root.append(list);
  return { blockers };
}

// KAR-019 kisisel secim: kapsam icin secilebilecek yayindaki temalar ve mevcut secim.
// 'Kurum varsayilani' secenegi revisionId=null ile temsil edilir.
export function personalOptions(myTheme, scope) {
  const options = (myTheme?.options ?? []).filter((o) => o.area === 'color' && o.scope === scope);
  const eff = (myTheme?.effective ?? []).find((e) => e.area === 'color' && e.scope === scope);
  return {
    options: options.map((o) => ({ id: o.id, name: o.name })),
    current: eff?.personalChoice ?? null,
    effectiveSource: eff?.source ?? 'factory',
  };
}

export function renderPersonal(root, { scope, options, current, effectiveSource }, onSelect) {
  const box = document.createElement('section');
  box.className = 'tp-group tp-personal';
  box.dataset.section = 'personal';
  const h = document.createElement('h3');
  h.textContent = 'Kişisel tema';
  const note = document.createElement('p');
  note.className = 'muted';
  note.textContent = 'Yalnız yönetici tarafından yayınlanmış temalardan seçebilirsiniz. Seçim yoksa kurum teması geçerlidir.';
  const select = document.createElement('select');
  select.setAttribute('aria-label', 'Kişisel tema seçimi');
  const def = document.createElement('option');
  def.value = '';
  def.textContent = 'Kurum varsayılanı';
  select.append(def);
  for (const o of options) {
    const opt = document.createElement('option');
    opt.value = o.id;
    opt.textContent = o.name;
    select.append(opt);
  }
  select.value = current ?? '';
  const source = document.createElement('p');
  source.className = 'muted';
  source.textContent = `Şu an geçerli: ${effectiveSource === 'personal' ? 'kişisel seçim' : effectiveSource === 'org' ? 'kurum varsayılanı' : 'fabrika varsayılanı'}`;
  select.addEventListener('change', () => onSelect(scope, select.value || null));
  box.append(h, note, select, source);
  root.append(box);
  return box;
}
