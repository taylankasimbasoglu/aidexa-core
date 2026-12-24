/* BKY statik prototip motoru — tuvaldeki .dc.html ekranlarını tarayıcıda çalıştırır.
   Preact (MIT) üzerine kuruludur. Ekran dosyaları değiştirilmeden kullanılır. */
(function () {
  'use strict';
  var P = window.preact;
  var h = P.h;
  try {
    var st = document.createElement('style');
    st.textContent = 'x-dc{display:none!important}';
    document.head.appendChild(st);
  } catch (e) {}

  /* ---------- HTML ayrıştırıcı (tablo düzeltmesi yapmaz, harf büyüklüğünü korur) ---------- */
  var VOID = { area: 1, base: 1, br: 1, col: 1, embed: 1, hr: 1, img: 1, input: 1, link: 1, meta: 1, source: 1, track: 1, wbr: 1 };
  var RAW = { script: 1, style: 1, textarea: 1, title: 1 };
  var decoder = document.createElement('textarea');
  function decode(s) {
    if (s.indexOf('&') < 0) return s;
    decoder.innerHTML = s;
    return decoder.value;
  }
  function parse(src) {
    var root = { tag: '#root', attrs: [], children: [] };
    var stack = [root];
    var i = 0, n = src.length;
    function top() { return stack[stack.length - 1]; }
    function text(t) { if (t) top().children.push({ text: decode(t) }); }
    while (i < n) {
      var lt = src.indexOf('<', i);
      if (lt < 0) { text(src.slice(i)); break; }
      if (lt > i) text(src.slice(i, lt));
      if (src.startsWith('<!--', lt)) {
        var ce = src.indexOf('-->', lt + 4);
        i = ce < 0 ? n : ce + 3;
        continue;
      }
      if (src[lt + 1] === '/') {
        var ge = src.indexOf('>', lt);
        var name = src.slice(lt + 2, ge).trim().toLowerCase();
        for (var k = stack.length - 1; k > 0; k--) {
          if (stack[k].tag.toLowerCase() === name) { stack.length = k; break; }
        }
        i = ge + 1;
        continue;
      }
      if (src[lt + 1] === '!' || src[lt + 1] === '?') {
        var ge2 = src.indexOf('>', lt);
        i = ge2 + 1;
        continue;
      }
      var m = /^<([A-Za-z][A-Za-z0-9:-]*)/.exec(src.slice(lt, lt + 64));
      if (!m) { text('<'); i = lt + 1; continue; }
      var tag = m[1];
      var j = lt + m[0].length;
      var attrs = [];
      var selfClose = false;
      while (j < n) {
        while (j < n && /\s/.test(src[j])) j++;
        if (src[j] === '>') { j++; break; }
        if (src[j] === '/' && src[j + 1] === '>') { selfClose = true; j += 2; break; }
        var am = /^[^\s=>\/]+/.exec(src.slice(j, j + 200));
        if (!am) { j++; continue; }
        var an = am[0];
        j += an.length;
        while (j < n && /\s/.test(src[j])) j++;
        var av = '';
        if (src[j] === '=') {
          j++;
          while (j < n && /\s/.test(src[j])) j++;
          var q = src[j];
          if (q === '"' || q === "'") {
            var qe = src.indexOf(q, j + 1);
            av = src.slice(j + 1, qe);
            j = qe + 1;
          } else {
            var um = /^[^\s>]*/.exec(src.slice(j));
            av = um[0];
            j += av.length;
          }
          av = decode(av);
        } else {
          av = true;
        }
        attrs.push([an, av]);
      }
      var node = { tag: tag, attrs: attrs, children: [] };
      top().children.push(node);
      var lower = tag.toLowerCase();
      if (RAW[lower] && !selfClose) {
        var re = new RegExp('</' + lower + '\\s*>', 'ig');
        re.lastIndex = j;
        var cm = re.exec(src);
        var close = cm ? cm.index : n;
        var raw = src.slice(j, close);
        if (raw) node.children.push({ text: lower === 'textarea' || lower === 'title' ? decode(raw) : raw });
        var ge3 = src.indexOf('>', close);
        i = ge3 < 0 ? n : ge3 + 1;
        continue;
      }
      if (!selfClose && !VOID[lower]) stack.push(node);
      i = j;
    }
    return root;
  }
  function find(node, tag) {
    if (node.tag && node.tag.toLowerCase() === tag) return node;
    var c = node.children || [];
    for (var k = 0; k < c.length; k++) {
      var r = find(c[k], tag);
      if (r) return r;
    }
    return null;
  }
  function attr(node, name) {
    for (var k = 0; k < node.attrs.length; k++) if (node.attrs[k][0].toLowerCase() === name) return node.attrs[k][1];
    return undefined;
  }

  /* ---------- {{ boşluk }} çözümleme ---------- */
  var HOLE = /\{\{\s*([^}]*?)\s*\}\}/g;
  function lookup(path, scope) {
    if (path === 'true') return true;
    if (path === 'false') return false;
    if (path === 'null') return null;
    if (path === 'undefined') return undefined;
    if (/^-?\d+(\.\d+)?$/.test(path)) return Number(path);
    if (/^'.*'$|^".*"$/.test(path)) return path.slice(1, -1);
    var parts = path.split('.');
    var v = scope;
    for (var k = 0; k < parts.length; k++) {
      if (v == null) return undefined;
      v = v[parts[k]];
    }
    return v;
  }
  function compileValue(s) {
    if (typeof s !== 'string' || s.indexOf('{{') < 0) return { lit: s };
    var whole = /^\{\{\s*([^}]*?)\s*\}\}$/.exec(s);
    if (whole) return { path: whole[1] };
    var parts = [];
    var last = 0, mm;
    HOLE.lastIndex = 0;
    while ((mm = HOLE.exec(s))) {
      if (mm.index > last) parts.push({ lit: s.slice(last, mm.index) });
      parts.push({ path: mm[1] });
      last = HOLE.lastIndex;
    }
    if (last < s.length) parts.push({ lit: s.slice(last) });
    return { parts: parts };
  }
  function str(v) { return v == null || v === false || v === true ? '' : String(v); }
  function evalValue(c, scope) {
    if ('lit' in c) return c.lit;
    if ('path' in c) return lookup(c.path, scope);
    var out = '';
    for (var k = 0; k < c.parts.length; k++) {
      var p = c.parts[k];
      out += 'lit' in p ? p.lit : str(lookup(p.path, scope));
    }
    return out;
  }

  /* ---------- şablonu derleme ---------- */
  function kebabToCamel(s) { return s.replace(/-([a-z])/g, function (_, c) { return c.toUpperCase(); }); }
  function prep(node, imports) {
    if (node.text != null) return { t: compileValue(node.text) };
    var tag = node.tag;
    var lower = tag.toLowerCase();
    var out = { tag: tag, lower: lower, attrs: [], children: [] };
    for (var k = 0; k < node.attrs.length; k++) {
      out.attrs.push([node.attrs[k][0], compileValue(node.attrs[k][1])]);
    }
    if (lower === 'dc-import') {
      var nm = attr(node, 'name');
      out.importName = nm;
      if (nm) imports[nm] = 1;
    }
    for (var c = 0; c < node.children.length; c++) {
      var ch = node.children[c];
      if (ch.tag && ch.tag.toLowerCase() === 'helmet') continue;
      if (ch.tag && (ch.tag.toLowerCase() === 'x-dc' || (ch.tag.toLowerCase() === 'template' && attr(ch, 'data-x-dc') !== undefined))) {
        var inner = prep(ch, imports).children;
        for (var q = 0; q < inner.length; q++) out.children.push(inner[q]);
        continue;
      }
      out.children.push(prep(ch, imports));
    }
    return out;
  }

  var registry = {};
  function build(nodes, scope) {
    var out = [];
    for (var k = 0; k < nodes.length; k++) {
      var r = buildOne(nodes[k], scope);
      if (r == null) continue;
      if (Array.isArray(r)) { for (var q = 0; q < r.length; q++) out.push(r[q]); } else out.push(r);
    }
    return out;
  }
  function getAttr(n, name) {
    for (var k = 0; k < n.attrs.length; k++) if (n.attrs[k][0].toLowerCase() === name) return n.attrs[k][1];
    return null;
  }
  function buildOne(n, scope) {
    if (n.t) {
      var v = evalValue(n.t, scope);
      if (typeof v === 'string') return v;
      return str(v);
    }
    if (n.lower === 'sc-if') {
      var cv = getAttr(n, 'value');
      return cv && evalValue(cv, scope) ? build(n.children, scope) : null;
    }
    if (n.lower === 'sc-for') {
      var lv = getAttr(n, 'list');
      var list = lv ? evalValue(lv, scope) : null;
      var as = getAttr(n, 'as');
      var asName = as ? evalValue(as, scope) : 'item';
      if (!list || typeof list.length !== 'number') return null;
      var res = [];
      for (var i = 0; i < list.length; i++) {
        var sc = Object.create(scope);
        sc[asName] = list[i];
        sc.$index = i;
        var b = build(n.children, sc);
        for (var z = 0; z < b.length; z++) res.push(b[z]);
      }
      return res;
    }
    if (n.lower === 'dc-import') {
      var C = registry[n.importName];
      if (!C) return null;
      var props = {};
      for (var a = 0; a < n.attrs.length; a++) {
        var an = n.attrs[a][0];
        var al = an.toLowerCase();
        if (al === 'name' || al.indexOf('hint-') === 0) continue;
        props[kebabToCamel(an)] = evalValue(n.attrs[a][1], scope);
      }
      return h(C, props);
    }
    var p = {};
    for (var b2 = 0; b2 < n.attrs.length; b2++) {
      var name = n.attrs[b2][0];
      var val = evalValue(n.attrs[b2][1], scope);
      if (name.indexOf('hint-') === 0) continue;
      if (/^on[A-Z]/.test(name)) {
        if (typeof val !== 'function') continue;
        if (name === 'onChange' && (n.lower === 'textarea' || (n.lower === 'input' && !/^(checkbox|radio|file)$/i.test(str(getAttrVal(n, 'type', scope)))))) name = 'onInput';
        if (name === 'onDoubleClick') name = 'ondblclick';
        p[name] = val;
        continue;
      }
      if (name === 'className') name = 'class';
      if (name === 'htmlFor') name = 'for';
      if (val === undefined || val === null) continue;
      p[name] = val;
    }
    var kids = build(n.children, scope);
    return h.apply(null, [n.tag, p].concat(kids));
  }
  function getAttrVal(n, name, scope) {
    var c = getAttr(n, name);
    return c ? evalValue(c, scope) : undefined;
  }

  /* ---------- bileşen yükleme ---------- */
  var helmetDone = {};
  function injectHelmet(fileName, tree) {
    if (helmetDone[fileName]) return;
    helmetDone[fileName] = 1;
    var hm = find(tree, 'helmet');
    if (!hm) return;
    for (var k = 0; k < hm.children.length; k++) {
      var c = hm.children[k];
      if (!c.tag) continue;
      var t = c.tag.toLowerCase();
      if (t === 'style') {
        var s = document.createElement('style');
        s.setAttribute('data-dc', fileName);
        s.textContent = c.children.length ? c.children[0].text : '';
        document.head.appendChild(s);
      } else if (t === 'link') {
        var l = document.createElement('link');
        for (var a = 0; a < c.attrs.length; a++) l.setAttribute(c.attrs[a][0], c.attrs[a][1] === true ? '' : c.attrs[a][1]);
        document.head.appendChild(l);
      }
    }
  }
  function makeClass(fileName, src) {
    var tree = parse(src);
    var xdc = find(tree, 'x-dc') || find(tree, 'template');
    var imports = {};
    var tpl = xdc ? prep(xdc, imports).children : [];
    var code = '';
    var scripts = [];
    (function walk(nd) {
      if (nd.tag && nd.tag.toLowerCase() === 'script' && /x-dc/.test(String(attr(nd, 'type') || ''))) scripts.push(nd);
      (nd.children || []).forEach(walk);
    })(tree);
    if (scripts.length) code = scripts[0].children.length ? scripts[0].children[0].text : '';
    var Base = function (props) { P.Component.call(this, props); };
    Base.prototype = Object.create(P.Component.prototype);
    Base.prototype.constructor = Base;
    Base.prototype.render = function () {
      var vals = typeof this.renderVals === 'function' ? this.renderVals() || {} : {};
      var out = build(tpl, vals);
      return out.length === 1 ? out[0] : h(P.Fragment, null, out);
    };
    var C;
    try {
      C = new Function('DCLogic', code + '\n;return typeof Component !== "undefined" ? Component : null;')(Base) || Base;
    } catch (e) {
      console.error('[BKY] ' + fileName + ' betiği çalıştırılamadı', e);
      C = Base;
    }
    return { C: C, tree: tree, imports: Object.keys(imports) };
  }
  var loading = {};
  function load(name) {
    if (loading[name]) return loading[name];
    loading[name] = fetch(name + '.dc.html', { cache: 'no-cache' })
      .then(function (r) { return r.text(); })
      .then(function (src) {
        var m = makeClass(name, src);
        registry[name] = m.C;
        injectHelmet(name, m.tree);
        return Promise.all(m.imports.map(load));
      });
    return loading[name];
  }

  function start() {
    var path = decodeURIComponent(location.pathname.split('/').pop() || '');
    var self = path.replace(/\.dc\.html$/, '');
    fetch(path, { cache: 'no-cache' })
      .then(function (r) { return r.text(); })
      .then(function (src) {
        var m = makeClass(self, src);
        injectHelmet(self, m.tree);
        return Promise.all(m.imports.map(load)).then(function () { return m; });
      })
      .then(function (m) {
        var mount = document.createElement('div');
        mount.id = 'bky-root';
        document.body.appendChild(mount);
        P.render(h(m.C, {}), mount);
      })
      .catch(function (e) {
        console.error('[BKY] ekran açılamadı', e);
        document.body.insertAdjacentHTML('beforeend', '<p style="font-family:sans-serif;padding:24px">Ekran açılamadı. Sayfayı yenileyin.</p>');
      });
  }
  /* ---------- yeni sürüm bildirimi ---------- */
  var loadedVersion = null;
  function readVersion() {
    return fetch('version.json', { cache: 'no-store' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; });
  }
  function fmtDate(iso) {
    try {
      var d = new Date(iso);
      var p = function (x) { return String(x).padStart(2, '0'); };
      return p(d.getDate()) + '.' + p(d.getMonth() + 1) + '.' + d.getFullYear() + ' ' + p(d.getHours()) + ':' + p(d.getMinutes());
    } catch (e) { return ''; }
  }
  var dismissedVersion = null;
  function showBanner(v) {
    if (document.getElementById('bky-surum') || v.surum === dismissedVersion) return;
    var box = document.createElement('div');
    box.id = 'bky-surum';
    box.setAttribute('role', 'status');
    box.setAttribute('aria-live', 'polite');
    box.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:2147483000;max-width:min(560px,calc(100vw - 32px));display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:12px 16px;background:#374151;border:1px solid #4B5563;border-radius:8px;box-shadow:0 8px 24px rgba(17,24,39,.25);color:#FFFFFF;font:14px/1.4 Inter,system-ui,sans-serif';
    var t = document.createElement('span');
    t.style.cssText = 'flex:1 1 220px';
    var b = document.createElement('strong');
    b.textContent = 'Yeni sürüm yayınlandı';
    t.appendChild(b);
    t.appendChild(document.createTextNode(' (' + fmtDate(v.tarih) + ')' + (v.aciklama ? ': ' + v.aciklama : '')));
    function mkBtn(label, css, hover, onClick) {
      var el = document.createElement('button');
      el.type = 'button';
      el.textContent = label;
      el.style.cssText = 'height:32px;padding:0 14px;border-radius:6px;font:inherit;font-weight:600;cursor:pointer;transition:background-color 150ms,border-color 150ms;' + css;
      var base = el.style.backgroundColor;
      el.onmouseenter = function () { el.style.backgroundColor = hover; };
      el.onmouseleave = function () { el.style.backgroundColor = base; };
      el.onclick = onClick;
      return el;
    }
    var yenile = mkBtn('Yenile', 'border:1px solid #FFFFFF;background:#FFFFFF;color:#374151', '#E5E7EB', function () { location.reload(); });
    var sonra = mkBtn('Sonra yenile', 'border:1px solid #9CA3AF;background:#374151;color:#FFFFFF', '#4B5563', function () { dismissedVersion = v.surum; box.remove(); });
    var btns = document.createElement('span');
    btns.style.cssText = 'display:flex;gap:8px;flex:0 0 auto';
    btns.appendChild(yenile); btns.appendChild(sonra);
    box.appendChild(t); box.appendChild(btns);
    document.body.appendChild(box);
  }
  function watchVersion() {
    readVersion().then(function (v) {
      if (v && v.surum) loadedVersion = v.surum;
      setInterval(function () {
        readVersion().then(function (n) {
          if (n && n.surum && loadedVersion && n.surum !== loadedVersion) showBanner(n);
        });
      }, 60000);
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { start(); watchVersion(); });
  else { start(); watchVersion(); }
})();
