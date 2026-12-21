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
  'portal-fluent-gray': 'Fluent gri',
  'portal-night': 'Gece',
  'portal-violet': 'Mor',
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

// Sohbet1 sonraki dilimde bu grubu doldurur; simdilik yalnizca yer ayrilir, deger uydurulmaz.
// 'Giriş ve marka' grubu renderLogo ile doldurulur (asagida).
export const RESERVED_GROUPS = [
  { id: 'gradient-shadow', title: 'Degrade ve gölge' },
];

export function scopeTitle(scope) {
  return SCOPE_TITLES[scope] ?? scope;
}

// Secici seceneği: Turkce ad birincil, teknik kod ikincil (ad bilinmiyorsa yalniz kod).
export function scopeOptionLabel(scope) {
  const title = scopeTitle(scope);
  return title === scope ? scope : `${title} · ${scope}`;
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
  for (const [scope, fields] of Object.entries(draft || {})) {
    for (const [key, value] of Object.entries(fields || {})) {
      // Tipli degerler (degrade/golge) nesnedir; bicimleri setTyped'da, sunucu raporu ile de denetlenir.
      if (typeof value === 'string' && !HEX.test(value)) blockers.push({ code: 'INVALID_HEX', scope, key });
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

// ---- DS-07 / EXA-64 (KAR-002): tipli degrade ve golge alanlari ----
// Sinirlar shared/design-system/surface-rules.json ile ayni. Sunucu tek yetkilidir (CSS sunucuda uretilir);
// bu denetim yalniz erken geri bildirimdir.
export const SURFACE_LIMITS = { angle: [0, 360], stops: [2, 4], position: [0, 100], layers: [1, 3], offset: [-40, 40], blur: [0, 80], spread: [-20, 20], opacity: [0, 100] };
const SURFACE_LABELS = { 'card-bg': 'Kart arka planı (degrade)', 'panel-shadow': 'Panel gölgesi', 'card-shadow': 'Kart gölgesi' };
export const surfaceLabel = (key) => SURFACE_LABELS[key] ?? key;
const SURFACE_MESSAGES = {
  INVALID_GRADIENT: 'Degrade değeri geçersiz: 2 ile 4 durak, 0 ve 100 konumları, artan sıra ve 0–360 derece.',
  INVALID_SHADOW: 'Gölge değeri geçersiz: 1 ile 3 katman; konum ±40, bulanıklık 0–80, yayılma ±20, saydamlık %0–100.',
  UNKNOWN_FIELD: 'Bu kapsamda tanımlı bir degrade veya gölge alanı yok.',
};
export const surfaceMessage = (code) => SURFACE_MESSAGES[code] ?? 'Değer kabul edilmedi.';

const inRange = (v, [lo, hi]) => Number.isInteger(v) && v >= lo && v <= hi;

// Yeni bir alan icin baslangic degeri (kullanici duzenlemeye baslayinca).
export function defaultTyped(kind) {
  if (kind === 'gradient') return { kind: 'linear', angle: 145, stops: [{ color: '#ffffff', position: 0 }, { color: '#e7f2ff', position: 100 }] };
  if (kind === 'shadow') return { layers: [{ x: 0, y: 7, blur: 13, spread: 0, color: '#183f74', opacity: 25 }] };
  return null;
}

// Bicim ve sinir denetimi: null (gecerli) veya hata kodu.
export function typedProblem(kind, v) {
  if (kind === 'gradient') {
    if (!v || v.kind !== 'linear' || !inRange(v.angle, SURFACE_LIMITS.angle)) return 'INVALID_GRADIENT';
    if (!Array.isArray(v.stops) || v.stops.length < SURFACE_LIMITS.stops[0] || v.stops.length > SURFACE_LIMITS.stops[1]) return 'INVALID_GRADIENT';
    if (!v.stops.every((s) => typeof s?.color === 'string' && HEX.test(s.color) && inRange(s.position, SURFACE_LIMITS.position))) return 'INVALID_GRADIENT';
    const pos = v.stops.map((s) => s.position);
    if (pos[0] !== 0 || pos[pos.length - 1] !== 100 || pos.some((p, i) => i > 0 && p <= pos[i - 1])) return 'INVALID_GRADIENT';
    return null;
  }
  if (kind === 'shadow') {
    const layers = v?.layers;
    if (!Array.isArray(layers) || layers.length < SURFACE_LIMITS.layers[0] || layers.length > SURFACE_LIMITS.layers[1]) return 'INVALID_SHADOW';
    const ok = layers.every((L) => typeof L?.color === 'string' && HEX.test(L.color) && inRange(L.x, SURFACE_LIMITS.offset) && inRange(L.y, SURFACE_LIMITS.offset)
      && inRange(L.blur, SURFACE_LIMITS.blur) && inRange(L.spread, SURFACE_LIMITS.spread) && inRange(L.opacity, SURFACE_LIMITS.opacity));
    return ok ? null : 'INVALID_SHADOW';
  }
  return 'UNKNOWN_FIELD';
}

// Tipli alan degisikligi. typedFields: catalog.surface ({kapsam: {anahtar: {type}}}). Gecersiz deger taslagi degistirmez.
export function setTyped(draft, typedFields, scope, key, value) {
  const def = typedFields?.[scope]?.[key];
  if (!def) return { draft, error: 'UNKNOWN_FIELD' };
  const error = typedProblem(def.type, value);
  if (error) return { draft, error };
  return { draft: { ...draft, [scope]: { ...draft[scope], [key]: structuredClone(value) } }, error: null };
}

// Tipli alani taslaktan kaldirir: sunucuya gonderilmez, yani ayarlanmamis (temel) degere doner.
export function resetTyped(draft, scope, key) {
  const next = { ...(draft[scope] ?? {}) };
  delete next[key];
  return { ...draft, [scope]: next };
}

// Kapsamdaki tum tipli alanlari taslaktan kaldirir (renk alanlarina dokunmaz).
export function resetAllTyped(draft, typedFields, scope) {
  let next = draft;
  for (const key of Object.keys(typedFields?.[scope] ?? {})) next = resetTyped(next, scope, key);
  return next;
}

// Kayitli tipli degerleri taslaga ekler; gecersiz bicimdekiler atlanir (sunucu zaten reddetmistir).
export function attachTyped(draft, typedFields, scope, overrides) {
  let next = draft;
  for (const key of Object.keys(typedFields?.[scope] ?? {})) {
    const value = overrides?.[key];
    if (value && typeof value === 'object' && typedProblem(typedFields[scope][key].type, value) === null) {
      next = setTyped(next, typedFields, scope, key, value).draft;
    }
  }
  return next;
}

// Sunucu raporundaki tipli kontrast satirlari (metin/gradyan durak).
export function typedRows(serverReport) {
  return (serverReport?.typedChecks ?? []).map((c) => ({ key: c.key, foreground: c.foreground, background: c.background, ratio: c.ratio, pass: c.pass }));
}

// ---- DOM ----
const SVG_NS = 'http://www.w3.org/2000/svg';
const ICON_PATHS = {
  save: 'M5 12.5l4.5 4.5L19 7.5',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  undo: 'M9 14L4 9l5-5M4 9h10a6 6 0 010 12h-3',
  reset: 'M4 4v6h6M20 20v-6h-6M5.6 14A8 8 0 0019 12M18.4 10A8 8 0 005 12',
  publish: 'M12 19V5M6 11l6-6 6 6',
  upload: 'M12 16V4m0 0L7 9m5-5l5 5M4 16v3a1 1 0 001 1h14a1 1 0 001-1v-3',
  warn: 'M12 9v4m0 4h.01M10.3 3.9L2.4 17.5A2 2 0 004.1 20.5h15.8a2 2 0 001.7-3L13.7 3.9a2 2 0 00-3.4 0z',
  eye: 'M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12zm10 3a3 3 0 100-6 3 3 0 000 6z',
  x: 'M6 6l12 12M18 6L6 18',
  plus: 'M12 5v14M5 12h14',
  trash: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13',
  edit: 'M4 20h4L19 9l-4-4L4 16v4z',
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
    o.textContent = scopeOptionLabel(scope);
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

// ---- Giriş ve marka: logo ----
// Dosya kuralları istemcide on kontrol olarak uygulanır; kesin kabul sunucudadır.
export const LOGO_RULES = { type: 'image/png', maxBytes: 2 * 1024 * 1024, minSide: 512 };

const LOGO_MESSAGES = {
  NOT_PNG: 'Yalnız PNG dosyası yüklenebilir.',
  TOO_LARGE: 'Dosya en çok 2 MB olabilir.',
  TOO_SMALL: 'Logo en az 512×512 piksel olmalı.',
  NOT_TRANSPARENT: 'Logo şeffaf zemin içermeli.',
};

export function logoProblems({ type, size, width, height, transparent }) {
  const problems = [];
  if (type !== LOGO_RULES.type) problems.push('NOT_PNG');
  if (size > LOGO_RULES.maxBytes) problems.push('TOO_LARGE');
  if (!(width >= LOGO_RULES.minSide && height >= LOGO_RULES.minSide)) problems.push('TOO_SMALL');
  if (transparent !== true) problems.push('NOT_TRANSPARENT');
  return problems;
}

// RGBA dizisinde en az bir alfa degeri 255'ten kucukse logo seffaf zemin icerir.
export function hasTransparency(rgba) {
  for (let i = 3; i < rgba.length; i += 4) if (rgba[i] < 255) return true;
  return false;
}

// Dosyayi okur: tur, boyut, piksel olcusu ve seffaflik. Gorsel acilamazsa olcu 0 doner.
export async function readLogoFile(file) {
  const base = { name: file.name, type: file.type, size: file.size };
  const url = URL.createObjectURL(file);
  const img = new Image();
  try {
    await new Promise((resolve, reject) => {
      img.onload = resolve;
      img.onerror = reject;
      img.src = url;
    });
  } catch {
    return { ...base, url, width: 0, height: 0, transparent: false };
  }
  const width = img.naturalWidth;
  const height = img.naturalHeight;
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(img, 0, 0);
  const transparent = hasTransparency(ctx.getImageData(0, 0, width, height).data);
  return { ...base, url, width, height, transparent };
}

// Logo geri alma butonlarinin durumu. live: { custom, hasPrevious } (yoksa null: durum bilinmiyor, butonlar acik kalir).
// custom: yayinda ozel logo var. hasPrevious: geri donulebilecek onceki yayin var.
export function logoActionState(live) {
  const previousDisabled = live ? !live.hasPrevious : false;
  const factoryDisabled = live ? !live.custom : false;
  return {
    previousDisabled,
    factoryDisabled,
    previousHint: previousDisabled ? 'Geri alınabilecek önceki logo yok.' : '',
    factoryHint: factoryDisabled ? 'Yayında zaten fabrika logosu var.' : '',
  };
}

// Giriş ve marka grubu: yukleme, onizleme (acik ve koyu zemin), sinir uyarisi ve islem butonlari.
// live: { custom, hasPrevious } aktif logonun durumunu ve geri alma olanagini gosterir.
export function renderLogo(root, logo, handlers, live = null) {
  const section = document.createElement('section');
  section.className = 'tp-group tp-logo';
  section.dataset.group = 'entry-brand';
  const h = document.createElement('h3');
  h.textContent = 'Giriş ve marka';
  const note = document.createElement('p');
  note.className = 'muted';
  note.textContent = 'Logo: yalnız PNG, şeffaf zemin, en az 512×512 piksel, en çok 2 MB.';

  const input = document.createElement('input');
  input.type = 'file';
  input.accept = LOGO_RULES.type;
  input.hidden = true;
  input.setAttribute('aria-label', 'Logo dosyası seç');
  input.addEventListener('change', () => {
    const f = input.files?.[0];
    input.value = '';
    if (f) handlers.onLogoFile(f);
  });

  const drop = document.createElement('div');
  drop.className = 'tp-logo-drop';
  drop.setAttribute('role', 'region');
  drop.setAttribute('aria-label', 'Logo bırakma alanı');
  drop.append(document.createTextNode('Logoyu buraya sürükleyin veya '), button('Dosya seç', 'upload', () => input.click()), input);
  drop.addEventListener('dragover', (e) => { e.preventDefault(); drop.classList.add('over'); });
  drop.addEventListener('dragleave', () => drop.classList.remove('over'));
  drop.addEventListener('drop', (e) => {
    e.preventDefault();
    drop.classList.remove('over');
    const f = e.dataTransfer?.files?.[0];
    if (f) handlers.onLogoFile(f);
  });

  const preview = document.createElement('div');
  preview.className = 'tp-logo-preview';
  if (logo?.url) {
    for (const [cls, label] of [['tp-logo-light', 'açık'], ['tp-logo-dark', 'koyu']]) {
      const box = document.createElement('div');
      box.className = cls;
      const img = document.createElement('img');
      img.src = logo.url;
      img.alt = `Logo önizleme (${label} zemin)`;
      box.append(img);
      preview.append(box);
    }
  }

  const list = document.createElement('ul');
  list.className = 'tp-report';
  list.setAttribute('aria-label', 'Logo sınır kontrolü');
  if (logo) {
    const problems = logoProblems(logo);
    if (!problems.length) {
      const li = document.createElement('li');
      li.className = 'tp-good';
      li.append(icon('check'), document.createTextNode('Logo kurallara uygun.'));
      list.append(li);
    }
    for (const p of problems) {
      const li = document.createElement('li');
      li.className = 'tp-bad';
      li.append(icon('warn'), document.createTextNode(LOGO_MESSAGES[p]));
      list.append(li);
    }
  }

  const current = document.createElement('p');
  current.className = 'muted';
  if (live) current.textContent = live.custom ? 'Şu an yayında: özel logo' : 'Şu an yayında: fabrika logosu';

  const bar = document.createElement('div');
  bar.className = 'tp-bar';
  const publish = button('Yayınla', 'publish', () => handlers.onLogoPublish?.(logo), 'primary');
  const previous = button('Önceki logoya dön', 'undo', () => handlers.onLogoPrevious?.());
  const factory = button('Fabrika logosuna dön', 'reset', () => handlers.onLogoFactory?.());
  const actions = logoActionState(live);
  publish.disabled = !logo || logoProblems(logo).length > 0;
  previous.disabled = actions.previousDisabled;
  factory.disabled = actions.factoryDisabled;
  bar.append(publish, previous, factory);

  const hints = document.createElement('div');
  hints.className = 'tp-hints';
  for (const [btn, text, id] of [[previous, actions.previousHint, 'tp-logo-prev-hint'], [factory, actions.factoryHint, 'tp-logo-factory-hint']]) {
    if (!text) continue;
    const p = document.createElement('p');
    p.className = 'muted tp-hint';
    p.id = id;
    p.textContent = text;
    btn.setAttribute('aria-describedby', id);
    hints.append(p);
  }

  section.append(h, note, current, drop, preview, list, bar, hints);
  root.append(section);
  return section;
}

// Önceki logo: aktif olmayan, daha once yayinlanmis ve geri alinmis en yeni kayit (yoksa null).
export function previousLogo(logoState) {
  const activeId = logoState?.active?.revision_id ?? null;
  const candidates = (logoState?.items ?? []).filter((i) => i.id !== activeId && i.status === 'withdrawn' && i.published_at && i.withdrawn_at);
  candidates.sort((a, b) => Date.parse(b.withdrawn_at) - Date.parse(a.withdrawn_at));
  return candidates[0] ?? null;
}

// ---- DS-07 / EXA-64: degrade ve golge duzenleyici bolumu ----
// view: { scope, typedFields (kapsam alanlari), draft (kapsam taslagi), report (sunucu onizleme raporu), colors, loading }
// handlers: { onTyped(key, value), onTypedReset(key), onTypedResetAll(), onPreview(), onSave(), onRevert() }
function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
}

function labelled(text, input) {
  const l = el('label', 'tp-typed-field');
  l.append(el('span', 'tp-typed-name', text), input);
  return l;
}

function numberInput(text, value, [min, max], attrs) {
  const i = el('input');
  i.type = 'number';
  i.step = '1';
  i.min = String(min);
  i.max = String(max);
  i.value = String(value);
  for (const [k, v] of Object.entries(attrs)) i.dataset[k] = v;
  i.setAttribute('aria-label', text);
  return labelled(text, i);
}

function colorInput(text, value, attrs) {
  const i = el('input');
  i.type = 'color';
  i.value = value;
  for (const [k, v] of Object.entries(attrs)) i.dataset[k] = v;
  i.setAttribute('aria-label', text);
  return labelled(text, i);
}

function renderGradientEditor(fs, value) {
  fs.append(numberInput('Açı (derece)', value.angle, SURFACE_LIMITS.angle, { field: 'angle' }));
  value.stops.forEach((st, i) => {
    const row = el('div', 'tp-typed-row');
    row.append(colorInput(`Durak ${i + 1} rengi`, st.color, { stop: String(i), prop: 'color' }),
      numberInput(`Durak ${i + 1} konumu (%)`, st.position, SURFACE_LIMITS.position, { stop: String(i), prop: 'position' }));
    fs.append(row);
  });
  return value.stops.length;
}

function renderShadowEditor(fs, value) {
  value.layers.forEach((L, i) => {
    const row = el('div', 'tp-typed-row');
    const name = `Katman ${i + 1}`;
    row.append(
      numberInput(`${name} yatay (px)`, L.x, SURFACE_LIMITS.offset, { layer: String(i), prop: 'x' }),
      numberInput(`${name} dikey (px)`, L.y, SURFACE_LIMITS.offset, { layer: String(i), prop: 'y' }),
      numberInput(`${name} bulanıklık (px)`, L.blur, SURFACE_LIMITS.blur, { layer: String(i), prop: 'blur' }),
      numberInput(`${name} yayılma (px)`, L.spread, SURFACE_LIMITS.spread, { layer: String(i), prop: 'spread' }),
      numberInput(`${name} saydamlık (%)`, L.opacity, SURFACE_LIMITS.opacity, { layer: String(i), prop: 'opacity' }),
      colorInput(`${name} rengi`, L.color, { layer: String(i), prop: 'color' }));
    fs.append(row);
  });
  return value.layers.length;
}

function renderField(key, def, view, handlers) {
  const fs = el('fieldset', 'tp-typed');
  fs.dataset.key = key;
  fs.append(el('legend', '', surfaceLabel(key)));
  const value = view.draft?.[key] ?? null;
  const kind = def.type;

  // Onizleme: CSS yalniz sunucu raporundan gelir (istemci CSS uretmez).
  const preview = el('div', 'tp-surface-preview', 'Örnek metin');
  preview.dataset.preview = key;
  const css = view.report?.typed?.[key]?.css;
  if (css && value) {
    if (kind === 'gradient') preview.style.backgroundImage = css;
    else { preview.style.backgroundColor = '#ffffff'; preview.style.boxShadow = css; }
  }
  preview.style.color = view.colors?.[def.text_on?.[0]] ?? '#1f2a3a';
  fs.append(preview);

  if (!value) {
    fs.append(el('p', 'muted tp-typed-note', 'Bu alan için özel değer yok; temel değer kullanılıyor.'));
    fs.append(button('Düzenle', 'edit', () => handlers.onTyped(key, defaultTyped(kind)), 'secondary'));
    return fs;
  }

  const editor = el('div', 'tp-typed-editor');
  let count;
  if (kind === 'gradient') count = renderGradientEditor(editor, value);
  else count = renderShadowEditor(editor, value);
  fs.append(editor);

  // Ekleme ve silme sinirlari: durak 2-4, katman 1-3.
  const [min, max] = kind === 'gradient' ? SURFACE_LIMITS.stops : SURFACE_LIMITS.layers;
  const actions = el('div', 'tp-bar');
  const add = button(kind === 'gradient' ? 'Durak ekle' : 'Katman ekle', 'plus', () => {
    const next = structuredClone(value);
    if (kind === 'gradient') {
      const n = next.stops.length; const before = next.stops[n - 2];
      next.stops.splice(n - 1, 0, { color: before.color, position: Math.round((before.position + 100) / 2) });
    } else next.layers.push(structuredClone(next.layers[next.layers.length - 1]));
    handlers.onTyped(key, next);
  }, 'secondary');
  add.disabled = count >= max;
  const remove = button(kind === 'gradient' ? 'Son durağı sil' : 'Son katmanı sil', 'trash', () => {
    const next = structuredClone(value);
    if (kind === 'gradient') next.stops.pop(); else next.layers.pop();
    handlers.onTyped(key, next);
  }, 'secondary');
  remove.disabled = count <= min;
  actions.append(add, remove, button('Fabrika değerine dön', 'reset', () => handlers.onTypedReset(key), 'secondary'));
  fs.append(actions);

  // Degisiklik olayi: tek alan okunur, tum deger yeniden kurulur ve handler'a gider.
  fs.addEventListener('change', (e) => {
    const t = e.target;
    const next = structuredClone(value);
    if (kind === 'gradient') {
      if (t.dataset.field === 'angle') next.angle = Number(t.value);
      else if (t.dataset.stop !== undefined) next.stops[Number(t.dataset.stop)][t.dataset.prop] = t.dataset.prop === 'position' ? Number(t.value) : t.value;
      else return;
    } else {
      const L = next.layers[Number(t.dataset.layer)];
      if (!L || t.dataset.prop === undefined) return;
      L[t.dataset.prop] = t.dataset.prop === 'color' ? t.value : Number(t.value);
    }
    handlers.onTyped(key, next);
  });
  return fs;
}

export function renderSurface(root, view, handlers) {
  const section = el('section', 'tp-group tp-surface');
  section.dataset.group = 'surface';
  section.setAttribute('aria-labelledby', 'tp-surface-h');
  const h = el('h3', '', 'Degrade ve gölge');
  h.id = 'tp-surface-h';
  section.append(h);

  if (view.loading) {
    const p = el('p', 'muted', 'Yükleniyor…');
    p.setAttribute('role', 'status');
    p.setAttribute('aria-busy', 'true');
    section.append(p);
  } else if (!Object.keys(view.typedFields ?? {}).length) {
    section.append(el('p', 'muted', 'Bu kapsam için degrade veya gölge alanı yok.'));
  } else {
    for (const [key, def] of Object.entries(view.typedFields)) section.append(renderField(key, def, view, handlers));
    const bar = el('div', 'tp-bar');
    bar.append(
      button('Önizle', 'eye', () => handlers.onPreview(), 'secondary'),
      button('Kaydet', 'save', () => handlers.onSave(), 'primary'),
      button('Vazgeç', 'x', () => handlers.onRevert(), 'secondary'),
      button('Fabrika değerine dön', 'reset', () => handlers.onTypedResetAll(), 'secondary'));
    section.append(bar);
    const rows = typedRows(view.report);
    if (rows.length) {
      const list = el('ul', 'tp-report');
      list.setAttribute('aria-label', 'Degrade kontrast raporu');
      for (const r of rows) {
        const li = el('li', r.pass ? 'tp-good' : 'tp-bad');
        li.append(icon(r.pass ? 'check' : 'warn'), document.createTextNode(`${surfaceLabel(r.key)}: kontrast ${formatRatio(r.ratio)} ${r.pass ? 'geçti' : 'geçmedi (en az 4,5:1)'}`));
        list.append(li);
      }
      section.append(list);
    }
  }
  root.append(section);
}
