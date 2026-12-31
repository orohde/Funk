/* Funk!: topics, devices and the live log. The frame (sign-in, settings, users, keys) is app.js. */
'use strict';

const enc = encodeURIComponent;
const keyOf = (broker, topic) => broker + '|' + topic;
const splitKey = key => { const i = key.indexOf('|'); return [key.slice(0, i), key.slice(i + 1)]; };

function ago(ts) {
  if (!ts) return '–';
  const s = Math.max(0, Date.now() / 1000 - ts);
  if (s < 5) return t('fk.now');
  if (s < 60) return Math.round(s) + ' s';
  if (s < 3600) return Math.round(s / 60) + ' min';
  if (s < 86400) return Math.round(s / 3600) + ' h';
  return Math.round(s / 86400) + ' ' + t('fk.unit.day');
}
const span = sec => !sec ? '–' : sec < 90 ? Math.round(sec) + ' s' : sec < 5400 ? Math.round(sec / 60) + ' min' : (sec / 3600).toFixed(1).replace('.0', '') + ' h';
const clock = (ts, ms = false) => {
  const d = new Date(ts * 1000);
  const s = d.toLocaleTimeString(LANG, { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  return ms ? s + '.' + String(d.getMilliseconds()).padStart(3, '0') : s;
};
const dayTime = ts => {
  const d = new Date(ts * 1000);
  const today = new Date().toDateString() === d.toDateString();
  return today ? clock(ts) : d.toLocaleString(LANG, { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
};
const localInput = ts => { const d = new Date(ts * 1000 - new Date().getTimezoneOffset() * 60000); return d.toISOString().slice(0, 19); };
const fromInput = v => v ? new Date(v).getTime() / 1000 : null;
const parseJSON = s => { try { return JSON.parse(s); } catch { return undefined; } };
const mqttMatch = (pattern, topic) => {
  const p = pattern.split('/'), t = topic.split('/');
  for (let i = 0; i < p.length; i++) {
    if (p[i] === '#') return true;
    if (i >= t.length) return false;
    if (p[i] !== '+' && p[i] !== t[i]) return false;
  }
  return p.length === t.length;
};
const isNarrow = () => matchMedia('(max-width: 900px)').matches;

// pretty JSON as HTML; what differs from ``prev`` is marked
function jsonHTML(value, prev, indent = '') {
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const mark = (html, changed) => changed ? `<span class="chg">${html}</span>` : html;
  const scalar = v => {
    if (v === null) return '<span class="b">null</span>';
    if (typeof v === 'string') return `<span class="s">${esc(JSON.stringify(v))}</span>`;
    if (typeof v === 'number') return `<span class="n">${v}</span>`;
    if (typeof v === 'boolean') return `<span class="b">${v}</span>`;
    return esc(String(v));
  };
  if (Array.isArray(value)) {
    if (!value.length) return '[]';
    const inner = indent + '  ';
    const items = value.map((v, i) => inner + jsonHTML(v, Array.isArray(prev) ? prev[i] : undefined, inner));
    return '[\n' + items.join(',\n') + '\n' + indent + ']';
  }
  if (value && typeof value === 'object') {
    const keys = Object.keys(value);
    if (!keys.length) return '{}';
    const inner = indent + '  ';
    const known = prev && typeof prev === 'object' && !Array.isArray(prev);
    const rows = keys.map(k => {
      const v = value[k];
      const p = known ? prev[k] : undefined;
      const changed = known && !same(v, p) && (typeof v !== 'object' || v === null);
      return inner + `<span class="k">${esc(JSON.stringify(k))}</span>: ` +
        (v && typeof v === 'object' ? jsonHTML(v, p, inner) : mark(scalar(v), changed));
    });
    return '{\n' + rows.join(',\n') + '\n' + indent + '}';
  }
  return scalar(value);
}

function payloadHTML(text, prevText) {
  if (text === '' || text == null) return `<span class="fk-muted">${t('fk.empty')}</span>`;
  const v = parseJSON(text);
  if (v !== undefined && typeof v === 'object' && v !== null) {
    const p = prevText != null ? parseJSON(prevText) : undefined;
    return jsonHTML(v, p);
  }
  const changed = prevText != null && prevText !== text;
  return changed ? `<span class="chg">${esc(text)}</span>` : esc(text);
}

// a small line chart: average as line, min/max as band
function chartSVG(rows, height = 120) {
  const pts = rows.filter(r => r.avg != null);
  if (pts.length < 2) return `<p class="set-hint">${t('fk.chart.few')}</p>`;
  const W = 600, H = height, P = 4;
  const t0 = pts[0].ts, t1 = pts[pts.length - 1].ts || t0 + 1;
  let lo = Math.min(...pts.map(r => r.min ?? r.avg)), hi = Math.max(...pts.map(r => r.max ?? r.avg));
  if (hi === lo) { hi += 1; lo -= 1; }
  const x = ts => P + (W - 2 * P) * (ts - t0) / ((t1 - t0) || 1);
  const y = v => H - P - (H - 2 * P) * (v - lo) / (hi - lo);
  const line = pts.map(r => `${x(r.ts).toFixed(1)},${y(r.avg).toFixed(1)}`).join(' ');
  const band = pts.map(r => `${x(r.ts).toFixed(1)},${y(r.max ?? r.avg).toFixed(1)}`).join(' ') + ' ' +
    pts.slice().reverse().map(r => `${x(r.ts).toFixed(1)},${y(r.min ?? r.avg).toFixed(1)}`).join(' ');
  const fmt = v => Math.abs(v) >= 100 ? Math.round(v) : +v.toFixed(2);
  return `<div class="fk-chart"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" class="fk-spark">` +
    `<polygon points="${band}" class="fk-band"/><polyline points="${line}" class="fk-line"/></svg>` +
    `<div class="fk-chart-axis"><span>${fmt(hi)}</span><span>${fmt(lo)}</span></div>` +
    `<div class="fk-chart-time"><span>${dayTime(t0)}</span><span>${dayTime(t1)}</span></div></div>`;
}

// answers of the AI: a little Markdown, topics in backticks become links
function answerHTML(text, broker) {
  const inline = s => esc(s)
    .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
    .replace(/`([^`]+)`/g, (m, t) => `<a href="#/t/${enc(broker)}/${t.split('/').map(enc).join('/')}" class="fk-code">${t}</a>`);
  const out = [];
  let list = null;
  for (const raw of text.split('\n')) {
    const line = raw.trimEnd();
    const item = /^\s*(?:[-*]|\d+\.)\s+(.*)$/.exec(line);
    if (item) { if (!list) { list = []; out.push(list); } list.push(inline(item[1])); continue; }
    list = null;
    if (!line.trim()) continue;
    const h = /^#{1,4}\s+(.*)$/.exec(line);
    out.push(h ? `<h5>${inline(h[1])}</h5>` : `<p>${inline(line)}</p>`);
  }
  return out.map(o => Array.isArray(o) ? '<ul>' + o.map(li => `<li>${li}</li>`).join('') + '</ul>' : o).join('');
}

const Fk = {
  page: null,
  items: new Map(),          // key -> topic state (short form)
  seq: 0,
  open: new Set(store.get('open', [])),
  favs: [],
  selected: null,            // key
  detail: null,
  hidden: new Set(store.get('hiddenBrokers', [])),
  templates: [],
  pollTimer: null,
  devTimer: null,
  liveTimer: null,
  live: { seq: 0, paused: false, rows: [], last: new Map(), at: null, onlyChanges: false, retained: false },
  chartField: null,
  chartHours: store.get('chartHours', 24),

  // ================================================================ start

  async start() {
    this.favs = await api('favorites').catch(() => []);
    this.templates = await api('templates').catch(() => []);
    this.items.clear();
    this.seq = 0;
    await this.poll(true);
  },

  paintStatus(s) {
    State.areas = s.brokers.map(b => ({ name: b.name, label: b.label || b.name, color: b.color }));
    const down = s.brokers.filter(b => !b.state.ok);
    const box = $('fk-live');
    box.classList.toggle('is-down', !!down.length || !s.brokers.length);
    $('fk-live-text').textContent = !s.brokers.length ? t('fk.status.nobroker')
      : down.length ? t('fk.status.down', { names: down.map(b => b.label || b.name).join(', ') }) : `${s.per_second}/s`;
    box.title = s.brokers.map(b => `${b.label || b.name}: ${b.state.ok ? t('fk.connected') : t('fk.disconnected') + (b.state.error ? ' – ' + b.state.error : '')}`).join('\n');
    const badge = $('fk-findings');
    badge.hidden = !s.findings;
    badge.textContent = s.findings;
    $('btn-ask').hidden = !s.ai;
    $('btn-send').hidden = !State.canWrite;
    this.paintChips();
  },

  // ================================================================ routing

  route(hash) {
    if (hash === null) { this.show(null); return; }
    const t = /^#\/t\/([^/]+)\/(.+)$/.exec(hash);
    if (t) {
      this.show('topics');
      const key = keyOf(decodeURIComponent(t[1]), t[2].split('/').map(decodeURIComponent).join('/'));
      this.select(key, true);
      return;
    }
    if (hash.startsWith('#/geraete')) return this.show('devices');
    if (hash.startsWith('#/live')) return this.show('live');
    if (hash.startsWith('#/merkliste')) return this.show('favs');
    if (hash === '#/' || hash === '#' || hash === '') {
      const start = store.get('start', isNarrow() ? 'devices' : 'topics');
      if (!this.page && start !== 'topics' && hash === '') { location.replace('#/' + (start === 'devices' ? 'geraete' : 'live')); return; }
      return this.show('topics');
    }
    this.show('topics');
  },

  show(page) {
    this.page = page;
    const shown = page === 'favs' ? 'topics' : page;
    for (const p of ['topics', 'devices', 'live']) $('pg-' + p).hidden = p !== shown;
    document.querySelectorAll('[data-page]').forEach(a => a.classList.toggle('is-active', a.dataset.page === page));
    $('pg-topics').classList.toggle('is-favs', page === 'favs');
    clearTimeout(this.devTimer);
    clearTimeout(this.liveTimer);
    if (page === 'topics' || page === 'favs') this.renderTree();
    if (page === 'devices') this.loadDevices();
    if (page === 'live') this.pollLive(true);
    if (page === 'topics' && !location.hash.startsWith('#/t/')) $('fk-layout-topics').classList.remove('is-msg');
  },

  // ================================================================ topics

  async poll(first = false) {
    clearTimeout(this.pollTimer);
    const token = this.pollToken = (this.pollToken || 0) + 1;
    try {
      const r = await api('topics?after=' + (first ? 0 : this.seq));
      if (token !== this.pollToken) return;       // a newer poll took over (e.g. after a change elsewhere)
      if (first) this.items.clear();              // everything anew: what is gone stays gone
      for (const t of r.topics) {
        const key = keyOf(t.broker, t.topic);
        const old = this.items.get(key);
        t.flash = !first && (!old || old.ts !== t.ts);
        this.items.set(key, t);
      }
      this.seq = r.seq;
      if (r.topics.length || first) {
        if (this.page === 'topics' || this.page === 'favs') this.renderTree();
        if (this.selected && r.topics.some(t => keyOf(t.broker, t.topic) === this.selected) && !first) this.loadDetail(false);
      }
      $('fk-status').textContent = t('fk.topics.count', { n: this.items.size.toLocaleString(LANG) });
    } catch { /* signed out or offline */ }
    if (token !== this.pollToken) return;
    this.pollTimer = setTimeout(() => this.poll(), document.hidden ? 10000 : 1500);
  },

  // ================================================================ changes elsewhere

  // Live (app.js) reports what another tab, the API or MCP changed. New messages are not among
  // it – they come by polling –, only what polling cannot see.
  async changed(topics) {
    const tree = this.page === 'topics' || this.page === 'favs';
    if (topics.has('favorites')) {
      this.favs = await api('favorites');
      if (tree) this.renderTree();
      if (this.detail && $('fk-fav')) $('fk-fav').textContent = this.favs.includes(this.selected) ? '★' : '☆';
    }
    if (topics.has('topics')) {
      await this.reloadTree();
      // an emptied retained message leaves the tree only when the broker sends it back: look again
      clearTimeout(this.againTimer);
      this.againTimer = setTimeout(() => this.reloadTree(), 2500);
    }
    if (topics.has('settings')) {
      State.me = await api('me');                 // rights on brokers may have changed
      State.canWrite = (State.me.write_areas || []).length > 0;
      document.querySelectorAll('.admin-only').forEach(el => { el.hidden = !State.me.is_admin; });
      loadStatus();
      if (!$('send-dlg').open) this.templates = await api('templates').catch(() => this.templates);
      const settings = !$('settings').hidden;
      // lists only; an open form (broker, user, watch, retention, AI …) is never overwritten
      if (settings && !$('br-list').closest('.set-pane').hidden && $('br-form').hidden) this.loadBrokers();
      if (settings && State.me.is_admin && !$('usr-rows').closest('.set-pane').hidden && $('usr-form').hidden) loadUsers();
    }
    if ((topics.has('settings') || topics.has('topics')) && this.page === 'devices' && $('settings').hidden) this.loadDevices();
  },

  async reloadTree() {
    await this.poll(true);
    if (this.selected && !this.items.has(this.selected)) {
      this.selected = null;
      this.detail = null;
      $('fk-msg').innerHTML = `<div class="fk-none"><p>${t('fk.tree.gone')}</p></div>`;
      if (this.page === 'topics' || this.page === 'favs') this.renderTree();
    }
  },

  paintChips() {
    const box = $('fk-chips');
    if (State.areas.length < 2) { box.innerHTML = ''; return; }
    box.innerHTML = State.areas.map(a =>
      `<button type="button" class="chip" data-b="${esc(a.name)}" aria-pressed="${!this.hidden.has(a.name)}">` +
      `<span class="chip__dot" style="background:${esc(a.color || '#0070f2')}"></span>${esc(a.label)}</button>`).join('');
  },

  visible(t) {
    if (this.hidden.has(t.broker)) return false;
    if (!$('fk-sys').checked && t.topic.startsWith('$SYS/')) return false;
    if ($('fk-retonly').checked && !t.retain) return false;
    return true;
  },

  buildTree() {
    const roots = new Map();
    const multi = State.areas.length > 1;
    for (const [key, it] of this.items) {
      if (!this.visible(it)) continue;
      const parts = it.topic.split('/');
      let level = roots;
      let path = multi ? it.broker : '';
      if (multi) {
        if (!roots.has(it.broker)) roots.set(it.broker, { name: areaLabel(it.broker), path: it.broker, broker: it.broker, kids: new Map(), n: 0, ts: 0, isBroker: true });
        const b = roots.get(it.broker);
        b.n++; b.ts = Math.max(b.ts, it.ts);
        level = b.kids;
      }
      parts.forEach((part, i) => {
        path = path === '' && !multi && i === 0 ? it.broker + '|' + part : (i === 0 ? path + '|' + part : path + '/' + part);
        if (!level.has(part)) level.set(part, { name: part === '' ? t('fk.empty') : part, path, broker: it.broker, kids: new Map(), n: 0, ts: 0 });
        const node = level.get(part);
        node.n++;
        node.ts = Math.max(node.ts, it.ts);
        if (i === parts.length - 1) { node.item = it; node.key = key; }
        level = node.kids;
      });
    }
    return roots;
  },

  renderTree: (() => {
    let queued = false;
    return function () {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => { queued = false; Fk.paintTree(); });
    };
  })(),

  paintTree() {
    const box = $('fk-tree');
    const q = $('fk-q').value.trim().toLowerCase();
    const favs = this.page === 'favs';
    this.paintFavs();
    $('fk-favs').hidden = favs ? false : !this.favs.length;
    box.hidden = favs;
    if (favs) { $('fk-tree-empty').hidden = !!this.favs.length; $('fk-tree-empty').textContent = t('fk.favs.empty'); return; }
    const rows = [];
    const scrollTop = box.scrollTop;
    if (q.length >= 2) {
      const found = [...this.items.entries()].filter(([, t]) => this.visible(t) &&
        (t.topic.toLowerCase().includes(q) || (t.value || '').toLowerCase().includes(q))).sort((a, b) => b[1].ts - a[1].ts);
      for (const [key, t] of found.slice(0, 400)) rows.push(this.leafRow(key, t, 0, t.topic));
      if (found.length > 400) rows.push(`<p class="set-hint fk-pad">${t('fk.search.more', { n: found.length - 400 })}</p>`);
      $('fk-tree-empty').hidden = !!found.length;
      $('fk-tree-empty').textContent = t('fk.search.none');
    } else {
      const walk = (level, depth) => {
        const nodes = [...level.values()].sort((a, b) => a.isBroker ? 0 : a.name.localeCompare(b.name, LANG, { numeric: true }));
        for (const n of nodes) {
          const hasKids = n.kids.size > 0;
          const isOpen = this.open.has(n.path);
          if (!hasKids && n.item) { rows.push(this.leafRow(n.key, n.item, depth, n.name)); continue; }
          const sel = n.key && n.key === this.selected ? ' is-selected' : '';
          const fresh = n.item && n.item.flash ? ' flash' : '';
          rows.push(`<div class="tree-row fk-row${sel}${fresh}" role="treeitem" aria-expanded="${isOpen}" style="--depth:${depth}" data-path="${esc(n.path)}"${n.key ? ` data-key="${esc(n.key)}"` : ''}>` +
            `<span class="tree-caret${isOpen ? ' is-open' : ''}" data-caret>&#8250;</span>` +
            (n.isBroker ? `<span class="area-dot" style="--dot:${esc(areaColor(n.broker))}"></span>` : '') +
            `<span class="tree-name">${n.isBroker ? '<b>' + esc(n.name) + '</b>' : esc(n.name)}</span>` +
            (n.item ? `<span class="fk-val">${esc(n.item.value)}</span>` : '') +
            `<span class="tree-count">${n.n}</span><span class="fk-age">${ago(n.ts)}</span></div>`);
          if (isOpen) walk(n.kids, depth + 1);
        }
      };
      walk(this.buildTree(), 0);
      $('fk-tree-empty').hidden = this.items.size > 0;
      $('fk-tree-empty').textContent = State.areas.length ? t('fk.tree.waiting') : t('fk.tree.nobroker');
    }
    box.innerHTML = rows.join('');
    box.scrollTop = scrollTop;
    for (const t of this.items.values()) t.flash = false;
  },

  leafRow(key, it, depth, label) {
    const sel = key === this.selected ? ' is-selected' : '';
    return `<div class="tree-row fk-row${sel}${it.flash ? ' flash' : ''}" role="treeitem" style="--depth:${depth}" data-key="${esc(key)}">` +
      `<span class="tree-caret"></span><span class="tree-name">${esc(label)}</span>` +
      (it.retain ? `<span class="fk-pill fk-pill--info" title="${esc(t('fk.retained.title'))}">R</span>` : '') +
      `<span class="fk-val">${esc(it.value)}</span><span class="fk-age">${ago(it.ts)}</span></div>`;
  },

  paintFavs() {
    const box = $('fk-favs');
    box.innerHTML = this.favs.map(key => {
      const [b, topic] = splitKey(key);
      const t = this.items.get(key);
      const sel = key === this.selected ? ' is-selected' : '';
      return `<div class="tree-row fk-row${sel}" data-key="${esc(key)}"><span class="tree-caret">★</span>` +
        `<span class="tree-name" title="${esc(topic)}">${esc(topic)}</span>` +
        (State.areas.length > 1 ? `<span class="area-dot" style="--dot:${esc(areaColor(b))}"></span>` : '') +
        `<span class="fk-val">${esc(t ? t.value : '–')}</span><span class="fk-age">${t ? ago(t.ts) : ''}</span></div>`;
    }).join('');
  },

  toggle(path, on) {
    if (on ?? !this.open.has(path)) this.open.add(path); else this.open.delete(path);
    store.set('open', [...this.open].slice(-2000));
    this.renderTree();
  },

  select(key, fromRoute = false) {
    if (!key) return;
    this.selected = key;
    const [b, topic] = splitKey(key);
    // open the branches above
    const parts = topic.split('/');
    let path = State.areas.length > 1 ? b : '';
    if (path) this.open.add(path);
    parts.slice(0, -1).forEach((p, i) => {
      path = i === 0 ? (path ? path + '|' + p : b + '|' + p) : path + '/' + p;
      this.open.add(path);
    });
    const href = `#/t/${enc(b)}/${parts.map(enc).join('/')}`;
    if (!fromRoute && location.hash !== href) history.replaceState(null, '', href);
    $('fk-layout-topics').classList.add('is-msg');
    this.chartField = null;
    this.renderTree();
    this.loadDetail(true);
  },

  async loadDetail(full) {
    const key = this.selected;
    if (!key) return;
    const [b, topic] = splitKey(key);
    try {
      const d = await api(`topic?broker=${enc(b)}&topic=${enc(topic)}&history=${full ? 30 : 30}`);
      if (key !== this.selected) return;
      this.detail = d;
      this.paintDetail(full);
    } catch (e) {
      if (key !== this.selected) return;
      $('fk-msg').innerHTML = `<div class="fk-none"><p>${e.status === 404 ? t('fk.topic.unknown') : esc(errText(e))}</p></div>`;
    }
  },

  paintDetail(full) {
    const d = this.detail;
    const key = keyOf(d.broker, d.topic);
    const fav = this.favs.includes(key);
    const ai = State.status && State.status.ai;
    const box = $('fk-msg');
    const keepScroll = box.scrollTop;
    const fields = Array.isArray(d.fields) ? d.fields : Object.keys(d.fields || {});
    if (this.chartField == null || !fields.includes(this.chartField)) this.chartField = fields.includes('') ? '' : (fields.find(f => /temp/.test(f)) || fields[0]) ?? null;
    const pills = [
      State.areas.length > 1 ? `<span class="fk-pill"><span class="area-dot" style="--dot:${esc(areaColor(d.broker))}"></span>${esc(areaLabel(d.broker))}</span>` : '',
      d.retain ? '<span class="fk-pill fk-pill--info">Retained</span>' : '',
      `<span class="fk-pill">QoS ${d.qos}</span>`,
      `<span class="fk-pill">${t('fk.bytes', { n: d.size.toLocaleString(LANG) })}</span>`,
      `<span class="fk-muted">${t(d.count === 1 ? 'fk.count.one' : 'fk.count.other', { n: d.count.toLocaleString(LANG), since: dayTime(d.first_ts) })}</span>`,
      d.interval ? `<span class="fk-muted">· ${t('fk.interval', { span: span(d.interval) })}</span>` : '',
    ].join(' ');
    const crumbs = d.topic.split('/').map(esc).join('<span class="fk-slash">/</span>');
    box.innerHTML =
      `<div class="fk-head">
        <button type="button" class="fd-button fd-button--transparent only-mobile fk-back" id="fk-back">‹ ${t('fk.back')}</button>
        <div class="fk-head-main">
          <h2 class="fk-topic">${crumbs}</h2>
          <div class="fk-sub">${pills}</div>
        </div>
        <div class="fk-btns">
          <button type="button" class="fd-button" id="fk-fav" title="${fav ? t('fk.fav.off') : t('fk.fav.on')}">${fav ? '★' : '☆'}</button>
          <button type="button" class="fd-button" id="fk-copy" title="${t('fk.copy.title')}">${t('fk.copy')}</button>
          ${d.write ? `<button type="button" class="fd-button" id="fk-send">${t('fk.send.btn')}</button>` : ''}
          ${ai ? `<button type="button" class="fd-button" id="fk-explain">${t('fk.explain')}</button>` : ''}
          <button type="button" class="fd-button fd-button--transparent" id="fk-more" title="${t('fk.more')}">⋯</button>
        </div>
      </div>
      <div class="fk-when"><b>${dayTime(d.ts)}</b> <span class="fk-muted">(${ago(d.ts)})</span>
        ${d.prev_ts ? `<span class="fk-muted"> · ${t('fk.before', { when: dayTime(d.prev_ts) })}</span>` : ''}</div>
      <pre class="fk-json">${payloadHTML(d.payload, d.prev)}</pre>
      <div id="fk-explained"></div>
      ${fields.length ? `<section class="card fk-card">
        <div class="fk-card-head"><h4>${t('fk.history')}</h4>
          <select id="fk-field" class="fd-input fk-small-select">${fields.map(f => `<option value="${esc(f)}"${f === this.chartField ? ' selected' : ''}>${esc(f || t('fk.value'))}</option>`).join('')}</select>
          <div class="chips">${[[6, '6 h'], [24, '24 h'], [168, '7 ' + t('fk.unit.day')], [720, '30 ' + t('fk.unit.day')], [8760, '1 ' + t('fk.unit.year')]].map(([h, l]) =>
            `<button type="button" class="chip${h === this.chartHours ? ' is-active' : ''}" data-h="${h}">${l}</button>`).join('')}</div>
        </div>
        <div id="fk-chart"><p class="set-hint">${t('fk.loading')}</p></div>
      </section>` : ''}
      <section class="card fk-card">
        <div class="fk-card-head"><h4>${t('fk.last')}</h4><a class="fd-link" href="#/live" id="fk-in-live">${t('fk.inlog')}</a></div>
        ${d.history.length ? `<table class="fk-hist"><tbody>${d.history.map((h, i) =>
          `<tr data-i="${i}"><td>${dayTime(h.ts)}</td><td class="fk-mono">${esc(h.payload.length > 300 ? h.payload.slice(0, 300) + ' …' : h.payload)}</td></tr>`).join('')}</tbody></table>`
          : `<p class="set-hint">${t('fk.nohistory')}</p>`}
      </section>`;
    if (!full) box.scrollTop = keepScroll;
    $('fk-back').addEventListener('click', () => { $('fk-layout-topics').classList.remove('is-msg'); history.replaceState(null, '', '#/'); });
    $('fk-fav').addEventListener('click', () => this.toggleFav(key));
    $('fk-copy').addEventListener('click', () => { navigator.clipboard.writeText(d.payload); toast(t('fk.copied'), null, 2000); });
    $('fk-send')?.addEventListener('click', () => this.openSend({ broker: d.broker, topic: d.topic, payload: d.payload, retain: false }));
    $('fk-explain')?.addEventListener('click', () => this.explain(d));
    $('fk-more').addEventListener('click', ev => this.topicMenu(ev.clientX, ev.clientY, d));
    $('fk-in-live').addEventListener('click', ev => {
      ev.preventDefault();
      $('lv-filter').value = d.topic;
      location.hash = '#/live';
    });
    box.querySelectorAll('.fk-hist tr').forEach(tr => tr.addEventListener('click', () => {
      const h = d.history[+tr.dataset.i];
      const older = d.history[+tr.dataset.i + 1];
      box.querySelectorAll('.fk-hist tr').forEach(r => r.classList.toggle('is-selected', r === tr));
      box.querySelector('.fk-json').innerHTML = payloadHTML(h.payload, older ? older.payload : null);
      box.querySelector('.fk-when').innerHTML = `<b>${dayTime(h.ts)}</b> <span class="fk-muted">(${t('fk.older')} – </span><a class="fd-link" href="#" id="fk-latest">${t('fk.newest')}</a><span class="fk-muted">)</span>`;
      $('fk-latest').addEventListener('click', ev => { ev.preventDefault(); this.paintDetail(false); });
    }));
    if (fields.length) {
      $('fk-field').addEventListener('change', () => { this.chartField = $('fk-field').value; this.loadChart(); });
      box.querySelectorAll('[data-h]').forEach(c => c.addEventListener('click', () => {
        this.chartHours = +c.dataset.h; store.set('chartHours', this.chartHours);
        box.querySelectorAll('[data-h]').forEach(x => x.classList.toggle('is-active', x === c));
        this.loadChart();
      }));
      this.loadChart();
    }
  },

  async loadChart() {
    const d = this.detail;
    if (!d || this.chartField == null) return;
    const rows = await api(`series?broker=${enc(d.broker)}&topic=${enc(d.topic)}&field=${enc(this.chartField)}&hours=${this.chartHours}`).catch(() => []);
    if ($('fk-chart')) $('fk-chart').innerHTML = chartSVG(rows);
  },

  topicMenu(x, y, d) {
    const entries = [
      { label: t('fk.m.copytopic'), run: () => { navigator.clipboard.writeText(d.topic); toast(t('fk.topic.copied'), null, 2000); } },
      { label: t('fk.m.inlog'), run: () => { $('lv-filter').value = d.topic; location.hash = '#/live'; } },
      { label: t('fk.m.belowlog'), run: () => { $('lv-filter').value = (d.branch ? d.topic : d.topic.split('/').slice(0, -1).join('/')) + '/#'; location.hash = '#/live'; } },
    ];
    if (d.branch) entries.splice(1, 1);
    if (d.write && d.branch) {
      entries.push({ label: t('fk.m.forgetbranch'), run: () => this.forget(d) });
      entries.push({ label: t('fk.m.clearbranch'), danger: true, run: () => this.clearRetained(d.broker, d.topic, true) });
    }
    if (d.write && !d.branch) {
      entries.push({ label: t('fk.m.forget'), run: () => this.forget(d) });
      if (d.retain) entries.push({ label: t('fk.m.clearone'), danger: true, run: () => this.clearRetained(d.broker, d.topic, false) });
      entries.push({ label: t('fk.m.clearbelow'), danger: true, run: () => this.clearRetained(d.broker, d.topic.split('/').slice(0, -1).join('/') || d.topic, true) });
    }
    menu(x, y, entries);
  },

  async toggleFav(key) {
    const on = !this.favs.includes(key);
    const next = on ? [...this.favs, key] : this.favs.filter(k => k !== key);
    try {
      this.favs = await api('favorites', { method: 'PUT', body: JSON.stringify({ keys: next }) });
    } catch (e) { toast(esc(errText(e))); return; }
    this.renderTree();
    if (this.detail) $('fk-fav').textContent = on ? '★' : '☆';
  },

  async forget(d) {
    let below = !!d.branch;
    const sure = await ask({ title: d.branch ? t('fk.forget.branch') : t('fk.forget.title'), ok: t('fk.forget.ok'),
      fields: d.branch ? [] : [{ key: 'below', type: 'checkbox', label: t('fk.forget.below') }],
      text: t(d.branch ? 'fk.forget.text.branch' : 'fk.forget.text', { topic: d.topic }),
      run: async v => {
        below = !!d.branch || v.below;
        return api('forget', { method: 'POST', body: JSON.stringify({ broker: d.broker, topic: d.topic, below }) });
      } });
    if (!sure) return;
    for (const k of [...this.items.keys()]) {
      const [b, t] = splitKey(k);
      if (b === d.broker && (t === d.topic || (below && t.startsWith(d.topic + '/')))) this.items.delete(k);
    }
    this.selected = null;
    $('fk-msg').innerHTML = `<div class="fk-none"><p>${t('fk.forget.done')}</p></div>`;
    this.renderTree();
  },

  async clearRetained(broker, topic, below) {
    const n = below ? [...this.items.values()].filter(t => t.broker === broker && t.retain && t.value !== '' && (t.topic === topic || t.topic.startsWith(topic + '/'))).length : 1;
    const sure = await ask({
      title: below ? t('fk.clear.many', { n }) : t('fk.clear.one'), ok: t('fk.clear.ok'),
      text: t(below ? 'fk.clear.text.below' : 'fk.clear.text', { topic }),
      run: async () => api('retained/clear', { method: 'POST', body: JSON.stringify({ broker, topic, below }) }),
    });
    if (sure) toast(t('fk.clear.done', { n: sure.cleared ?? n }), null, 4000);
  },

  async explain(d) {
    const box = $('fk-explained');
    box.innerHTML = `<div class="card fk-answer"><p class="set-hint">${t('fk.explain.wait')}</p></div>`;
    try {
      const r = await api('explain', { method: 'POST', body: JSON.stringify({ broker: d.broker, topic: d.topic, language: LANG }) });
      box.innerHTML = `<div class="card fk-answer">${answerHTML(r.answer, d.broker)}<p class="set-hint">${esc(r.model)} · ${r.seconds} s</p></div>`;
    } catch (e) { box.innerHTML = `<div class="card fk-answer"><p class="is-warn">${esc(errText(e))}</p></div>`; }
  },

  // ================================================================ devices

  devices: [],
  devFilter: '',

  async loadDevices() {
    clearTimeout(this.devTimer);
    try {
      this.devices = await api('devices');
      this.paintDevices();
    } catch (e) { $('dv-list').innerHTML = `<p class="set-hint">${esc(errText(e))}</p>`; }
    if (this.page === 'devices') this.devTimer = setTimeout(() => this.loadDevices(), document.hidden ? 60000 : 15000);
  },

  paintDevices() {
    const all = this.devices;
    const bad = all.filter(d => d.problems.length);
    const kinds = k => all.filter(d => d.problems.some(p => p.kind === k)).length;
    $('dv-n-problem').textContent = bad.length || '';
    $('dv-summary').innerHTML = [
      [all.length, t('fk.dv.devices')], [all.filter(d => d.online !== false).length, t('fk.dv.reachable')],
      [kinds('offline'), t('fk.dv.offline'), kinds('offline') ? 'bad' : ''], [kinds('battery'), t('fk.dv.battery'), kinds('battery') ? 'warn' : ''],
      [kinds('silent'), t('fk.dv.silent'), kinds('silent') ? 'warn' : ''],
    ].map(([n, l, c]) => `<div class="fk-stat${c ? ' fk-stat--' + c : ''}"><b>${n}</b><span>${l}</span></div>`).join('');
    const f = this.devFilter;
    const shown = all.filter(d => !f || (f === 'problem' ? d.problems.length : d.source === f));
    const group = $('dv-group').value;
    const groups = new Map();
    const srcName = { zigbee: 'Zigbee', frigate: t('fk.dv.cameras'), other: t('fk.dv.other') };
    for (const d of shown) {
      const g = group === 'state' ? (d.problems.length ? '⚠ ' + t('fk.dv.problem') : t('fk.dv.fine')) : group === 'source' ? srcName[d.source] || d.source : areaLabel(d.broker);
      if (!groups.has(g)) groups.set(g, []);
      groups.get(g).push(d);
    }
    const order = [...groups.keys()].sort((a, b) => (a.startsWith('⚠') ? -1 : b.startsWith('⚠') ? 1 : a.localeCompare(b)));
    $('dv-list').innerHTML = order.map(g => `<section class="fk-devsec"><h3>${esc(g)} <span class="fk-pill">${groups.get(g).length}</span></h3>` +
      `<div class="fk-devgrid">${groups.get(g).map(d => this.deviceCard(d)).join('')}</div></section>`).join('') ||
      `<p class="set-hint">${all.length ? t('fk.dv.nonehere') : t('fk.dv.none')}</p>`;
    $('dv-status').textContent = t('fk.dv.asof', { time: clock(Date.now() / 1000) });
  },

  deviceCard(d) {
    const level = d.problems.some(p => p.kind === 'offline') ? 'bad' : d.problems.length ? 'warn' : '';
    const vals = Object.entries(d.values).slice(0, 5).map(([k, v]) => {
      let shown = typeof v === 'number' ? (Math.abs(v) >= 100 ? Math.round(v) : +v.toFixed(2)) : String(v);
      if (k === 'battery') shown += ' %';
      if (/temperature/.test(k)) shown += ' °C';
      if (k === 'humidity') shown += ' %';
      return `<div><span>${esc(k.replace('_', ' '))}</span><span>${esc(shown)}</span></div>`;
    }).join('');
    const dot = { zigbee: '#f2b600', frigate: '#0070f2' }[d.source] || '#8396a8';
    return `<article class="fk-dev${level ? ' fk-dev--' + level : ''}" data-dev="${esc(d.key)}" tabindex="0">` +
      `<div class="fk-dev-top"><span class="area-dot" style="--dot:${dot}"></span><b title="${esc(d.name)}">${esc(d.name)}</b>` +
      (d.online === false ? '<span class="fk-pill fk-pill--bad">offline</span>' : d.online ? '<span class="fk-pill fk-pill--ok">online</span>' : '') + '</div>' +
      (vals ? `<div class="fk-dev-vals">${vals}</div>` : '') +
      (d.problems.some(p => p.kind !== 'offline') ? `<div class="fk-dev-probs">${d.problems.filter(p => p.kind !== 'offline').map(p => `<span class="fk-pill fk-pill--${p.kind === 'offline' ? 'bad' : 'warn'}">${esc(this.problemText(d, p))}</span>`).join('')}</div>` : '') +
      `<div class="fk-dev-foot"><span>${esc([d.vendor, d.model === 'camera' ? t('fk.dv.camera') : d.model].filter(Boolean).join(' ') || (d.source === 'other' ? d.id : ''))}</span>` +
      `<span title="${d.ts ? dayTime(d.ts) : ''}">${ago(d.ts)}${d.interval ? ' · ' + t('fk.dv.every', { span: span(d.interval) }) : ''}</span></div></article>`;
  },

  // the server words problems in German (also for ntfy); here they follow the language
  problemText(d, p) {
    if (p.kind === 'battery' && typeof d.values.battery === 'number') return t('fk.prob.battery', { n: +d.values.battery.toFixed(1) });
    if (p.kind === 'silent' && d.ts) return t('fk.prob.silent', { span: span(Date.now() / 1000 - d.ts) });
    if (p.kind === 'offline') return t('fk.dv.offline');
    return p.text;
  },

  deviceMenu(x, y, d) {
    const ignored = d.ignored;
    menu(x, y, [
      { label: t('fk.m.open'), run: () => this.openTopic(d.broker, d.state_topic) },
      { label: t('fk.m.inlog'), run: () => { $('lv-filter').value = d.state_topic + (d.source === 'zigbee' ? ' ' + d.state_topic + '/#' : ''); location.hash = '#/live'; } },
      ...(State.canWrite ? [{ label: ignored ? t('fk.m.watchagain') : t('fk.m.ignore'), run: async () => {
        await api('watch/ignore', { method: 'POST', body: JSON.stringify({ key: d.key, on: true }) });
        toast(t('fk.ignored', { name: esc(d.name) }));
        this.loadDevices();
      } }] : []),
    ]);
  },

  openTopic(broker, topic) {
    location.hash = `#/t/${enc(broker)}/${topic.split('/').map(enc).join('/')}`;
  },

  // ================================================================ live

  liveMatch(m) {
    if (!this.live.retained && m.retain && !this.live.at) return false;
    const words = $('lv-filter').value.trim().split(/\s+/).filter(Boolean);
    const plus = words.filter(w => !w.startsWith('-'));
    const minus = words.filter(w => w.startsWith('-') && w.length > 1).map(w => w.slice(1));
    const hit = w => (w.includes('+') || w.includes('#')) ? mqttMatch(w, m.topic) : (m.topic.includes(w) || (m.payload || '').includes(w));
    if (minus.some(hit)) return false;
    return !plus.length || plus.some(hit);
  },

  async pollLive(first = false) {
    clearTimeout(this.liveTimer);
    if (this.page !== 'live') return;
    if (!this.live.paused && !this.live.at) {
      try {
        const r = await api(`live?after=${first && !this.live.seq ? 0 : this.live.seq}&limit=${first ? 500 : 1000}`);
        this.live.seq = r.seq;
        const fresh = [];
        for (const m of r.messages) {
          const key = keyOf(m.broker, m.topic);
          m.changed = this.live.last.get(key) !== m.payload;
          this.live.last.set(key, m.payload);
          fresh.push(m);
        }
        if (fresh.length) {
          this.live.rows = fresh.reverse().concat(this.live.rows).slice(0, 3000);
          this.paintLive(fresh.length);
        } else if (first) this.paintLive(0);
        this.paintRate(r.per_minute, r.skipped);
      } catch { /* later */ }
    }
    this.liveTimer = setTimeout(() => this.pollLive(), document.hidden ? 10000 : 1000);
  },

  paintLive(newCount = 0) {
    const shown = this.live.rows.filter(m => this.liveMatch(m) && (!this.live.onlyChanges || m.changed)).slice(0, 800);
    const multi = State.areas.length > 1;
    const at = this.live.at;
    let closest = null;
    if (at) { let best = Infinity; for (const m of shown) { const dt = Math.abs(m.ts - at); if (dt < best) { best = dt; closest = m; } } }
    $('lv-rows').innerHTML = shown.map((m, i) =>
      `<tr data-i="${this.live.rows.indexOf(m)}" class="${i < newCount && !at ? 'new' : ''}${m === closest ? ' is-mark' : ''}${m === this.live.sel ? ' sel' : ''}">` +
      `<td class="fk-c-time">${at ? dayTime(m.ts) : clock(m.ts, true)}</td>` +
      `<td class="fk-c-topic">${multi ? `<span class="area-dot" style="--dot:${esc(areaColor(m.broker))}"></span>` : ''}${esc(m.topic)}</td>` +
      `<td class="fk-pl">${esc(m.payload)}</td><td class="fk-c-flag">${m.retain ? '<span class="fk-pill fk-pill--info">R</span>' : ''}</td></tr>`).join('');
    $('lv-empty').hidden = !!shown.length;
    $('lv-empty').textContent = this.live.rows.length ? t('fk.lv.nomatch') : at ? t('fk.lv.nothing') : t('fk.lv.waiting');
    if (closest) $('lv-rows').querySelector('.is-mark')?.scrollIntoView({ block: 'center' });
  },

  paintRate(perMinute, skipped = 0) {
    const vals = perMinute || [];
    const max = Math.max(1, ...vals);
    $('lv-rate').innerHTML = vals.map(v => `<i style="height:${Math.max(2, 100 * v / max)}%" title="${v}"></i>`).join('');
    $('lv-rate-now').textContent = [vals.length ? `${vals[vals.length - 1]} / min` : '',
      skipped ? t('fk.lv.skipped', { n: skipped }) : ''].filter(Boolean).join(' · ');
  },

  async timeTravel() {
    const at = fromInput($('lv-at').value);
    if (!at) { toast(t('fk.lv.pick')); return; }
    const spanS = +$('lv-span').value;
    this.live.at = at;
    $('lv-now').hidden = false;
    $('lv-pause').disabled = true;
    $('lv-empty').hidden = false;
    $('lv-empty').textContent = t('fk.searching');
    $('lv-rows').innerHTML = '';
    const words = $('lv-filter').value.trim().split(/\s+/).filter(w => w && !w.startsWith('-'));
    const pattern = words.length === 1 && (words[0].includes('#') || words[0].includes('+') || words[0].includes('/')) ? words[0] : '';
    try {
      const rows = await api(`stream?since=${at - spanS}&until=${at + spanS}&limit=5000` + (pattern && (pattern.includes('#') || pattern.includes('+')) ? '&pattern=' + enc(pattern) : ''));
      this.live.rows = rows;
      this.paintLive();
    } catch (e) { $('lv-empty').textContent = errText(e); }
  },

  backToLive() {
    this.live.at = null;
    this.live.rows = [];
    this.live.seq = 0;
    $('lv-now').hidden = true;
    $('lv-pause').disabled = false;
    this.pollLive(true);
  },

  async liveDetail(m) {
    this.live.sel = m;
    $('lv-rows').querySelectorAll('tr').forEach(tr => tr.classList.toggle('sel', this.live.rows[+tr.dataset.i] === m));
    const box = $('lv-detail');
    box.innerHTML = `<div class="fk-card-head"><h4 class="fk-topic fk-topic--small">${esc(m.topic)}</h4></div>
      <p class="fk-muted">${dayTime(m.ts)} · ${t('fk.bytes', { n: m.size ?? m.payload.length })}${m.retain ? ' · Retained' : ''}${State.areas.length > 1 ? ' · ' + esc(areaLabel(m.broker)) : ''}</p>
      <pre class="fk-json">${payloadHTML(m.payload)}</pre>
      <div class="fk-btns"><button type="button" class="fd-button" id="lv-open">${t('fk.m.open')}</button>
        <button type="button" class="fd-button" id="lv-around">${t('fk.lv.around')}</button></div>
      <div id="lv-ctx"></div>`;
    $('lv-open').addEventListener('click', () => this.openTopic(m.broker, m.topic));
    $('lv-around').addEventListener('click', async () => {
      $('lv-ctx').innerHTML = `<p class="set-hint">${t('fk.searching')}</p>`;
      const rows = await api(`stream?since=${m.ts - 30}&until=${m.ts + 30}&oldest_first=true&limit=300`).catch(() => []);
      $('lv-ctx').innerHTML = `<h4 class="fk-ctx-head">${t('fk.lv.ctx')}</h4>` + (rows.length ? `<table class="fk-hist"><tbody>${rows.map(r =>
        `<tr class="${Math.abs(r.ts - m.ts) < 0.002 && r.topic === m.topic ? 'is-selected' : ''}" data-t="${esc(keyOf(r.broker, r.topic))}">` +
        `<td>${(r.ts - m.ts >= 0 ? '+' : '') + (r.ts - m.ts).toFixed(1)} s</td><td><div class="fk-ctx-topic">${esc(r.topic)}</div><div class="fk-mono fk-muted">${esc(r.payload.slice(0, 160))}</div></td></tr>`).join('')}</tbody></table>`
        : `<p class="set-hint">${t('fk.lv.ctxnone')}</p>`);
      $('lv-ctx').querySelectorAll('tr[data-t]').forEach(tr => tr.addEventListener('click', () => { const [b, tp] = splitKey(tr.dataset.t); this.openTopic(b, tp); }));
    });
  },

  // ================================================================ send

  openSend(pre = {}) {
    const dlg = $('send-dlg');
    const mine = State.me.write_areas || [];
    $('send-broker').innerHTML = mine.map(b => `<option value="${esc(b)}">${esc(areaLabel(b))}</option>`).join('');
    $('send-broker').value = pre.broker && mine.includes(pre.broker) ? pre.broker : mine[0];
    $('send-topic').value = pre.topic || '';
    $('send-payload').value = pre.payload ?? '';
    $('send-retain').checked = !!pre.retain;
    $('send-qos').value = String(pre.qos ?? 0);
    $('send-error').hidden = true;
    this.paintTemplates();
    this.fillTopicList();
    this.checkJSON();
    dlg.showModal();
    ($('send-topic').value ? $('send-payload') : $('send-topic')).focus();
  },

  fillTopicList() {
    const b = $('send-broker').value;
    const topics = new Set();
    for (const t of this.items.values()) {
      if (t.broker !== b || t.topic.startsWith('$SYS')) continue;
      topics.add(t.topic);
      if (t.topic.startsWith('zigbee2mqtt/') && !t.topic.includes('/bridge') && t.topic.split('/').length === 2) topics.add(t.topic + '/set');
    }
    $('send-topics').innerHTML = [...topics].sort().slice(0, 3000).map(t => `<option value="${esc(t)}">`).join('');
  },

  paintTemplates() {
    const sel = $('send-template');
    sel.innerHTML = '<option value="">–</option>' + this.templates.map((t, i) => `<option value="${i}">${esc(t.name)}</option>`).join('');
    $('send-del-tpl').hidden = true;
  },

  checkJSON() {
    const v = $('send-payload').value.trim();
    const hint = $('send-json');
    if (!v || !/^[[{]/.test(v)) { hint.textContent = ''; return; }
    const ok = parseJSON(v) !== undefined;
    hint.textContent = ok ? '✓ ' + t('fk.json.ok') : '⚠ ' + t('fk.json.bad');
    hint.className = 'set-hint ' + (ok ? 'is-ok' : 'is-warn');
  },

  async send(ev) {
    ev.preventDefault();
    const body = { broker: $('send-broker').value, topic: $('send-topic').value.trim(), payload: $('send-payload').value,
      qos: +$('send-qos').value, retain: $('send-retain').checked };
    if (!body.topic) return;
    if (/[+#]/.test(body.topic)) { $('send-error').textContent = t('fk.send.wild'); $('send-error').hidden = false; return; }
    if (body.retain && !body.payload && !confirm(t('fk.send.emptyretain'))) return;
    try {
      await api('publish', { method: 'POST', body: JSON.stringify(body) });
      $('send-dlg').close();
      toast(t('fk.send.done', { topic: esc(body.topic) }), null, 3000);
    } catch (e) { $('send-error').textContent = errText(e); $('send-error').hidden = false; }
  },

  async saveTemplate() {
    const r = await ask({ title: t('fk.tpl.title'), ok: t('fk.tpl.ok'),
      fields: [{ key: 'name', label: t('fk.tpl.name'), value: $('send-topic').value.split('/').slice(-2).join(' ') }],
      run: async v => {
        const tpl = { name: v.name.trim(), broker: $('send-broker').value, topic: $('send-topic').value.trim(),
          payload: $('send-payload').value, qos: +$('send-qos').value, retain: $('send-retain').checked };
        if (!tpl.name || !tpl.topic) throw new Error(t('fk.tpl.missing'));
        const list = this.templates.filter(x => x.name !== tpl.name).concat([tpl]).sort((a, b) => a.name.localeCompare(b.name, LANG));
        return api('templates', { method: 'PUT', body: JSON.stringify(list) });
      } });
    if (r) { this.templates = r; this.paintTemplates(); }
  },

  // ================================================================ ask the AI

  openAsk(pre = '') {
    $('ai-q').value = pre;
    $('ai-answer').hidden = true;
    $('ai-at').value = localInput(Date.now() / 1000);
    $('ask-ai-dlg').showModal();
    $('ai-q').focus();
  },

  async askAI(ev) {
    ev.preventDefault();
    const q = $('ai-q').value.trim();
    if (!q) return;
    const box = $('ai-answer');
    box.hidden = false;
    box.innerHTML = `<p class="set-hint">${t('fk.ai.wait')}</p>`;
    $('ai-go').disabled = true;
    const body = { question: q, language: LANG };
    if ($('ai-use-at').checked) body.at = fromInput($('ai-at').value);
    try {
      const r = await api('ask', { method: 'POST', body: JSON.stringify(body) });
      const broker = State.areas[0] ? State.areas[0].name : '';
      box.innerHTML = answerHTML(r.answer, broker) +
        `<p class="set-hint">${r.moment ? t('fk.ai.moment', { when: dayTime(r.moment) }) + ' · ' : ''}${esc(r.model)} · ${r.seconds} s</p>`;
      box.querySelectorAll('a.fk-code').forEach(a => a.addEventListener('click', () => $('ask-ai-dlg').close()));
    } catch (e) { box.innerHTML = `<p class="is-warn">${esc(errText(e))}</p>`; }
    $('ai-go').disabled = false;
  },

  // ================================================================ settings

  pane(p) {
    if (p === 'brokers') this.loadBrokers();
    if (p === 'retention') this.loadRetention();
    if (p === 'watch') this.loadWatch();
    if (p === 'general') $('gen-start').value = store.get('start', isNarrow() ? 'devices' : 'topics');
    if (p === 'system') $('sys-msg').textContent = '';
  },

  refresh() { this.start(); },

  async loadAI() {
    const k = await api('ai');
    $('ki-on').checked = k.enabled; $('ki-provider').value = k.provider; $('ki-url').value = k.base_url;
    $('ki-model').value = k.model; $('ki-key').value = '';
    $('ki-key').placeholder = k.key_set ? t('fk.ki.saved', { hint: k.key_hint }) : '';
    $('ki-limit').value = k.monthly_limit_usd;
    $('ki-usage').textContent = t('fk.ki.usage', { n: k.month_usage.calls, cost: k.month_usage.cost.toFixed(2) });
    syncNeeds();
  },

  async loadConnections() {
    const s = await api('system/settings');
    $('mcp-on').checked = s.mcp;
    $('mcp-url').textContent = location.origin + '/api/mcp';
    syncNeeds();
  },

  async saveKI(ev) {
    ev.preventDefault();
    const body = { enabled: $('ki-on').checked, provider: $('ki-provider').value, base_url: $('ki-url').value,
      model: $('ki-model').value, monthly_limit_usd: Number($('ki-limit').value) || 0 };
    if ($('ki-key').value.trim()) body.api_key = $('ki-key').value.trim();
    try {
      await api('ai', { method: 'PUT', body: JSON.stringify(body) });
      await this.loadAI();
      setMsg($('ki-msg'), t('sec.saved'), true);
      loadStatus();
    } catch (e) { setMsg($('ki-msg'), errText(e), false); }
  },

  // ---- brokers

  brokers: [],
  editingBroker: null,

  async loadBrokers() {
    this.brokers = await api('brokers');
    $('br-list').innerHTML = this.brokers.map(b => {
      const st = b.state || {};
      const state = !b.enabled ? `<span class="fk-pill">${t('fk.off')}</span>` : st.ok ? `<span class="fk-pill fk-pill--ok">${t('fk.connected')}</span>`
        : `<span class="fk-pill fk-pill--bad" title="${esc(st.error || '')}">${t('fk.disconnected')}${st.error ? ': ' + esc(st.error) : ''}</span>`;
      return `<div class="card fk-broker"><span class="area-dot" style="--dot:${esc(b.color || '#0070f2')}"></span>` +
        `<div class="fk-broker-main"><b>${esc(b.label)}</b> <span class="fk-muted">${esc(b.name)}</span>` +
        `<div class="fk-muted">${esc(b.username ? b.username + '@' : '')}${esc(b.host)}:${b.port}${b.tls ? ' · TLS' : ''} · ${t('fk.br.listens', { subs: esc(b.subscribe.join(', ')) })}</div></div>` +
        `${state}<button type="button" class="fd-button fd-button--transparent" data-edit="${esc(b.name)}">${t('btn.edit')}</button>` +
        `<button type="button" class="fd-button fd-button--transparent fd-button--negative" data-del="${esc(b.name)}">${t('btn.delete')}</button></div>`;
    }).join('') || `<p class="set-hint">${t('fk.br.none')}</p>`;
    $('br-list').querySelectorAll('[data-edit]').forEach(x => x.addEventListener('click', () => this.editBroker(this.brokers.find(b => b.name === x.dataset.edit))));
    $('br-list').querySelectorAll('[data-del]').forEach(x => x.addEventListener('click', () => this.deleteBroker(x.dataset.del)));
  },

  editBroker(b) {
    this.editingBroker = b ? b.name : null;
    $('br-form').hidden = false;
    $('br-msg').textContent = '';
    $('br-form-title').textContent = b ? t('fk.br.edit', { name: b.label }) : t('fk.br.new');
    $('br-name').value = b ? b.name : '';
    $('br-name').disabled = !!b;
    $('br-label').value = b ? b.label : '';
    $('br-host').value = b ? b.host : '';
    $('br-port').value = b ? b.port : 1883;
    $('br-user').value = b ? b.username : '';
    $('br-pass').value = '';
    $('br-pass').placeholder = b && b.password_set ? t('fk.br.passkept') : '';
    $('br-clearpass').hidden = !(b && b.password_set);
    $('br-tls').checked = b ? b.tls : false;
    $('br-insecure').checked = b ? b.tls_insecure : false;
    $('br-subs').value = b ? b.subscribe.join(', ') : '#';
    $('br-sys').checked = b ? b.system_topics : true;
    $('br-color').value = b && /^#[0-9a-f]{6}$/i.test(b.color) ? b.color : ['#0070f2', '#e9730c', '#3aa35d', '#925ace', '#d04343'][this.brokers.length % 5];
    $('br-on').checked = b ? b.enabled : true;
    (b ? $('br-label') : $('br-name')).focus();
    $('br-form').scrollIntoView({ block: 'nearest' });
  },

  async saveBroker(ev, clearPassword = false) {
    ev?.preventDefault();
    const body = { name: $('br-name').value.trim().toLowerCase(), label: $('br-label').value.trim(), host: $('br-host').value.trim(),
      port: +$('br-port').value || 1883, username: $('br-user').value.trim(), tls: $('br-tls').checked, tls_insecure: $('br-insecure').checked,
      subscribe: $('br-subs').value.split(',').map(s => s.trim()).filter(Boolean), system_topics: $('br-sys').checked,
      color: $('br-color').value, enabled: $('br-on').checked };
    if ($('br-pass').value) body.password = $('br-pass').value;
    if (clearPassword) body.clear_password = true;
    try {
      if (this.editingBroker) await api('brokers/' + enc(this.editingBroker), { method: 'PUT', body: JSON.stringify(body) });
      else await api('brokers', { method: 'POST', body: JSON.stringify(body) });
      $('br-form').hidden = true;
      State.me = await api('me');
      await this.loadBrokers();
      setTimeout(() => this.loadBrokers().then(loadStatus), 2500);   // the connection needs a moment
      loadStatus();
    } catch (e) { setMsg($('br-msg'), errText(e), false); }
  },

  async deleteBroker(name) {
    const b = this.brokers.find(x => x.name === name);
    const r = await ask({ title: t('fk.br.del', { name: b.label }), ok: t('fk.br.del.ok'),
      text: t('fk.br.del.text'),
      fields: [{ key: 'forget', type: 'checkbox', label: t('fk.br.del.forget') }],
      run: async v => api('brokers/' + enc(name) + (v.forget ? '?forget=true' : ''), { method: 'DELETE' }) });
    if (!r) return;
    State.me = await api('me');
    this.loadBrokers();
    loadStatus();
    this.start();
  },

  // ---- retention

  retention: null,

  async loadRetention() {
    const r = this.retention = await api('retention');
    $('rt-raw').value = r.raw_days;
    $('rt-series').value = r.series_days;
    $('rt-bucket').value = String(r.bucket);
    $('rt-t-raw').textContent = r.raw_days ? t('fk.days', { n: r.raw_days }) : t('fk.off');
    $('rt-t-series').textContent = r.series_days ? (r.series_days % 365 === 0 ? t(r.series_days > 365 ? 'fk.years.other' : 'fk.years.one', { n: r.series_days / 365 }) : t('fk.days', { n: r.series_days })) : t('fk.off');
    const mb = b => b < 1048576 ? Math.round(b / 1024) + ' KB' : (b / 1048576).toFixed(b > 104857600 ? 0 : 1) + ' MB';
    const s = r.sizes;
    const total = s.raw + s.series + s.state || 1;
    $('rt-bar').innerHTML = `<i style="width:${100 * s.raw / total}%;background:#5899da" title="${t('fk.rt.raw')}"></i>` +
      `<i style="width:${100 * s.series / total}%;background:#e8743b" title="${t('fk.rt.series')}"></i><i style="width:${100 * s.state / total}%;background:#19a979" title="${t('fk.rt.state')}"></i>`;
    const perDay = s.days ? s.raw / Math.max(1, s.days) : 0;
    $('rt-sizes').innerHTML = t(perDay ? 'fk.rt.sizes.day' : 'fk.rt.sizes', { raw: mb(s.raw), days: s.days, perday: perDay ? mb(perDay) : '', series: mb(s.series), state: mb(s.state), rate: r.per_second });
    this.paintRules();
    api('retention/busiest').then(rows => {
      $('rt-busy').innerHTML = rows.length ? `<table class="fk-table fk-rules"><thead><tr><th>Topic</th><th>${t('fk.rt.messages')}</th><th>${t('fk.rt.share')}</th><th>${t('fk.rt.size')}</th><th></th></tr></thead><tbody>${rows.map(x =>
        `<tr><td class="fk-mono">${esc(x.topic)}</td><td>${x.messages.toLocaleString(LANG)}</td><td>${x.share} %</td><td>${mb(x.bytes)}</td>` +
        `<td><button type="button" class="fd-button fd-button--transparent" data-rule="${esc(x.topic)}">${t('fk.rt.except')}</button></td></tr>`).join('')}</tbody></table>`
        : t('fk.rt.nothing');
      $('rt-busy').querySelectorAll('[data-rule]').forEach(b => b.addEventListener('click', () => {
        const parts = b.dataset.rule.split('/');
        const pattern = parts.length > 2 ? [parts[0], '+', ...parts.slice(2)].join('/') : b.dataset.rule;
        this.retention.exceptions.push({ pattern, raw_days: 1, series_days: null, changes_only: true });
        this.paintRules();
        toast(t('fk.rt.added'), null, 3000);
      }));
    }).catch(() => { $('rt-busy').textContent = '–'; });
  },

  paintRules() {
    const rows = this.retention.exceptions;
    $('rt-rows').innerHTML = rows.map((e, i) =>
      `<tr data-i="${i}"><td><input class="fd-input fk-mono fk-w100" data-f="pattern" value="${esc(e.pattern)}" spellcheck="false"></td>` +
      `<td><input class="fd-input set-num" data-f="raw_days" type="number" min="0" placeholder="${t('fk.rt.asabove')}" value="${e.raw_days ?? ''}"></td>` +
      `<td><input class="fd-input set-num" data-f="series_days" type="number" min="0" placeholder="${t('fk.rt.asabove')}" value="${e.series_days ?? ''}"></td>` +
      `<td><input type="checkbox" data-f="changes_only"${e.changes_only ? ' checked' : ''}></td>` +
      `<td><button type="button" class="fd-button fd-button--transparent" data-x="${i}" title="${t('fk.remove')}">✕</button></td></tr>`).join('') ||
      `<tr><td colspan="5" class="set-hint">${t('fk.rt.noex')}</td></tr>`;
    $('rt-rows').querySelectorAll('[data-x]').forEach(b => b.addEventListener('click', () => { this.readRules(); rows.splice(+b.dataset.x, 1); this.paintRules(); }));
  },

  readRules() {
    $('rt-rows').querySelectorAll('tr[data-i]').forEach(tr => {
      const e = this.retention.exceptions[+tr.dataset.i];
      tr.querySelectorAll('[data-f]').forEach(inp => {
        const f = inp.dataset.f;
        e[f] = f === 'pattern' ? inp.value.trim() : f === 'changes_only' ? inp.checked : (inp.value === '' ? null : +inp.value);
      });
    });
  },

  async saveRetention(ev, exceptions = false) {
    ev?.preventDefault();
    const body = exceptions ? (this.readRules(), { exceptions: this.retention.exceptions.filter(e => e.pattern) })
      : { raw_days: +$('rt-raw').value, series_days: +$('rt-series').value, bucket: +$('rt-bucket').value };
    const msg = exceptions ? $('rt-ex-msg') : $('rt-msg');
    try {
      await api('retention', { method: 'PUT', body: JSON.stringify(body) });
      setMsg(msg, t('sec.saved'), true);
      this.loadRetention();
    } catch (e) { setMsg(msg, errText(e), false); }
  },

  // ---- watchman

  async loadWatch() {
    const w = await api('watch');
    $('wa-on').checked = w.enabled; $('wa-battery').value = w.battery; $('wa-factor').value = w.silence_factor;
    $('wa-min').value = w.silence_min; $('wa-regular').value = Math.round(w.regular_max / 3600); $('wa-notify').checked = w.notify;
    const sec = await api('security').catch(() => null);
    $('wa-ntfy').textContent = sec && !sec.ntfy_url ? t('fk.wa.nontfy') : '';
    $('wa-ignored').innerHTML = w.ignored.length ? w.ignored.map(k => `<span class="fk-pill fk-ign">${esc(k.split('|').pop())} <button type="button" data-k="${esc(k)}" title="${t('fk.m.watchagain')}">✕</button></span>`).join(' ') : t('fk.none');
    $('wa-ignored').querySelectorAll('[data-k]').forEach(b => b.addEventListener('click', async () => {
      await api('watch/ignore', { method: 'POST', body: JSON.stringify({ key: b.dataset.k, on: false }) });
      this.loadWatch();
    }));
    syncNeeds();
  },

  async saveWatch(ev) {
    ev.preventDefault();
    const body = { enabled: $('wa-on').checked, battery: +$('wa-battery').value, silence_factor: +$('wa-factor').value,
      silence_min: +$('wa-min').value, regular_max: Math.round(+$('wa-regular').value * 3600), notify: $('wa-notify').checked };
    try {
      await api('watch', { method: 'PUT', body: JSON.stringify(body) });
      setMsg($('wa-msg'), t('sec.saved'), true);
    } catch (e) { setMsg($('wa-msg'), errText(e), false); }
  },

  // ================================================================ splitters

  initSplitters() {
    const root = document.documentElement.style;
    const wire = (id, name, key, edge, min) => {
      const handle = $(id);
      let width = store.get(key, null);
      if (width) root.setProperty(name, width + 'px');
      handle.addEventListener('pointerdown', ev => {
        ev.preventDefault();
        handle.setPointerCapture(ev.pointerId);
        handle.classList.add('is-dragging');
        document.body.classList.add('is-resizing');
        const box = handle.parentElement.getBoundingClientRect();
        const move = e => {
          const raw = edge === 'left' ? e.clientX - box.left : box.right - e.clientX;
          width = Math.round(Math.min(Math.max(raw, min), window.innerWidth * 0.7));
          root.setProperty(name, width + 'px');
        };
        const up = () => {
          handle.releasePointerCapture(ev.pointerId);
          handle.classList.remove('is-dragging');
          document.body.classList.remove('is-resizing');
          handle.removeEventListener('pointermove', move);
          handle.removeEventListener('pointerup', up);
          handle.removeEventListener('pointercancel', up);
          store.set(key, width);
        };
        handle.addEventListener('pointermove', move);
        handle.addEventListener('pointerup', up);
        handle.addEventListener('pointercancel', up);
      });
      handle.addEventListener('dblclick', () => { width = null; store.set(key, null); root.removeProperty(name); });
    };
    wire('split-tree', '--tree-w', 'treeWidth', 'left', 200);
    wire('split-side', '--side-w', 'sideWidth', 'right', 260);
  },

  // ================================================================ wiring

  init() {
    $('pg-topics').querySelector('.fk-layout').id = 'fk-layout-topics';
    this.initSplitters();

    // tree
    const treeClick = ev => {
      const row = ev.target.closest('.fk-row');
      if (!row) return;
      if (ev.target.closest('[data-caret]') && row.dataset.path) { this.toggle(row.dataset.path); return; }
      if (row.dataset.key) { this.select(row.dataset.key); return; }
      if (row.dataset.path) this.toggle(row.dataset.path);
    };
    $('fk-tree').addEventListener('click', treeClick);
    $('fk-favs').addEventListener('click', treeClick);
    $('fk-tree').addEventListener('contextmenu', ev => {
      const row = ev.target.closest('.fk-row');
      const key = row && (row.dataset.key || row.dataset.path);
      if (!key || !key.includes('|')) return;          // a broker on its own has no menu
      ev.preventDefault();
      const [b, topic] = splitKey(key);
      const t = this.items.get(key);
      const branch = row.getAttribute('aria-expanded') !== null;
      this.topicMenu(ev.clientX, ev.clientY, { broker: b, topic, branch, retain: t && t.retain, write: (State.me.write_areas || []).includes(b) });
    });
    $('fk-expand').addEventListener('click', () => {
      const walk = (level, depth) => { for (const n of level.values()) if (n.kids.size && depth < 3) { this.open.add(n.path); walk(n.kids, depth + 1); } };
      walk(this.buildTree(), 0);
      this.toggle('', false);
    });
    $('fk-collapse').addEventListener('click', () => { this.open.clear(); store.set('open', []); this.renderTree(); });
    $('fk-chips').addEventListener('click', ev => {
      const c = ev.target.closest('[data-b]');
      if (!c) return;
      if (this.hidden.has(c.dataset.b)) this.hidden.delete(c.dataset.b); else this.hidden.add(c.dataset.b);
      store.set('hiddenBrokers', [...this.hidden]);
      this.paintChips();
      this.renderTree();
    });
    for (const id of ['fk-retonly', 'fk-sys']) $(id).addEventListener('change', () => this.renderTree());
    $('fk-q').addEventListener('input', debounce(() => {
      if (this.page === 'devices' || this.page === 'live') {
        if (this.page === 'live') { $('lv-filter').value = $('fk-q').value; this.paintLive(); }
        else { this.devQuery = $('fk-q').value.trim().toLowerCase(); this.paintDevices(); }
        return;
      }
      if (this.page !== 'topics') location.hash = '#/';
      this.renderTree();
    }, 200));
    document.addEventListener('keydown', ev => {
      if (ev.key === '/' && !ev.target.closest('input, textarea, select, dialog') && $('settings').hidden) { ev.preventDefault(); $('fk-q').focus(); }
    });

    // devices
    $('dv-chips').addEventListener('click', ev => {
      const c = ev.target.closest('[data-f]');
      if (!c) return;
      this.devFilter = c.dataset.f;
      $('dv-chips').querySelectorAll('.chip').forEach(x => x.classList.toggle('is-active', x === c));
      this.paintDevices();
    });
    $('dv-group').value = store.get('devGroup', 'state');
    $('dv-group').addEventListener('change', () => { store.set('devGroup', $('dv-group').value); this.paintDevices(); });
    const devOf = el => this.devices.find(d => d.key === el.dataset.dev);
    $('dv-list').addEventListener('click', ev => {
      const card = ev.target.closest('[data-dev]');
      if (card) { const d = devOf(card); if (d) this.openTopic(d.broker, d.state_topic); }
    });
    $('dv-list').addEventListener('contextmenu', ev => {
      const card = ev.target.closest('[data-dev]');
      if (!card) return;
      ev.preventDefault();
      this.deviceMenu(ev.clientX, ev.clientY, devOf(card));
    });
    longPress($('dv-list'), (x, y) => {
      const el = document.elementFromPoint(x, y)?.closest('[data-dev]');
      if (el) this.deviceMenu(x, y, devOf(el));
    });

    // live
    $('lv-pause').addEventListener('click', () => {
      this.live.paused = !this.live.paused;
      $('lv-pause').textContent = this.live.paused ? '▶ ' + t('fk.lv.resume') : '⏸ ' + t('fk.lv.pause');
      $('lv-pause').classList.toggle('fd-button--emphasized', this.live.paused);
    });
    $('lv-filter').addEventListener('input', debounce(() => this.paintLive(), 200));
    $('lv-changes').addEventListener('click', () => { this.live.onlyChanges = !this.live.onlyChanges; $('lv-changes').classList.toggle('is-active', this.live.onlyChanges); this.paintLive(); });
    $('lv-retained').addEventListener('click', () => { this.live.retained = !this.live.retained; $('lv-retained').classList.toggle('is-active', this.live.retained); this.paintLive(); });
    $('lv-at').value = localInput(Date.now() / 1000 - 600);
    $('lv-go').addEventListener('click', () => this.timeTravel());
    $('lv-now').addEventListener('click', () => this.backToLive());
    $('lv-rows').addEventListener('click', ev => {
      const tr = ev.target.closest('tr[data-i]');
      if (tr) this.liveDetail(this.live.rows[+tr.dataset.i]);
    });

    // send
    $('btn-send').addEventListener('click', () => {
      const d = this.detail && this.selected ? this.detail : null;
      this.openSend(d && d.write ? { broker: d.broker, topic: d.topic, payload: d.payload } : {});
    });
    $('send-form').addEventListener('submit', ev => this.send(ev));
    $('send-cancel').addEventListener('click', () => $('send-dlg').close());
    $('send-payload').addEventListener('input', debounce(() => this.checkJSON(), 200));
    $('send-broker').addEventListener('change', () => this.fillTopicList());
    $('send-template').addEventListener('change', () => {
      const tpl = this.templates[+$('send-template').value];
      $('send-del-tpl').hidden = !tpl;
      if (!tpl) return;
      if (tpl.broker && [...$('send-broker').options].some(o => o.value === tpl.broker)) $('send-broker').value = tpl.broker;
      $('send-topic').value = tpl.topic; $('send-payload').value = tpl.payload;
      $('send-qos').value = String(tpl.qos); $('send-retain').checked = tpl.retain;
      this.checkJSON();
    });
    $('send-save-tpl').addEventListener('click', () => this.saveTemplate());
    $('send-del-tpl').addEventListener('click', async () => {
      const i = +$('send-template').value;
      const list = this.templates.filter((_, j) => j !== i);
      this.templates = await api('templates', { method: 'PUT', body: JSON.stringify(list) });
      this.paintTemplates();
    });

    // ask
    $('btn-ask').addEventListener('click', () => this.openAsk());
    $('ai-form').addEventListener('submit', ev => this.askAI(ev));
    $('ai-close').addEventListener('click', () => $('ask-ai-dlg').close());
    $('ai-use-at').addEventListener('change', () => { $('ai-at').disabled = !$('ai-use-at').checked; });
    $('ai-q').addEventListener('keydown', ev => { if (ev.key === 'Enter' && !ev.shiftKey) { ev.preventDefault(); $('ai-form').requestSubmit(); } });

    // settings
    $('gen-start').addEventListener('change', () => store.set('start', $('gen-start').value));
    $('br-new').addEventListener('click', () => this.editBroker(null));
    $('br-cancel').addEventListener('click', () => { $('br-form').hidden = true; });
    $('br-form').addEventListener('submit', ev => this.saveBroker(ev));
    $('br-clearpass').addEventListener('click', () => this.saveBroker(null, true));
    $('rt-form').addEventListener('submit', ev => this.saveRetention(ev));
    $('rt-add').addEventListener('click', () => { this.readRules(); this.retention.exceptions.push({ pattern: '', raw_days: null, series_days: null }); this.paintRules(); });
    $('rt-save').addEventListener('click', () => this.saveRetention(null, true));
    $('wa-form').addEventListener('submit', ev => this.saveWatch(ev));
    $('ki-form').addEventListener('submit', ev => this.saveKI(ev));
    $('ki-test').addEventListener('click', async () => {
      setMsg($('ki-msg'), t('fk.ki.asking'), true);
      const r = await api('ai/test', { method: 'POST' });
      setMsg($('ki-msg'), r.ok ? t('fk.ki.answer', { model: r.model, s: r.seconds, text: r.text }) : t('fk.ki.error', { error: errText({ message: r.error }) }), r.ok);
    });
    $('mcp-form').addEventListener('submit', async ev => {
      ev.preventDefault();
      try {
        await api('system/settings', { method: 'PUT', body: JSON.stringify({ mcp: $('mcp-on').checked }) });
        setMsg($('mcp-msg'), t('sec.saved'), true);
      } catch (e) { setMsg($('mcp-msg'), errText(e), false); }
    });
    $('sys-purge').addEventListener('click', async () => {
      setMsg($('sys-msg'), t('fk.sys.purging'), true);
      try {
        const r = await api('retention/purge', { method: 'POST' });
        setMsg($('sys-msg'), t('fk.sys.purged', { days: r.days ?? 0, n: (r.raw ?? 0).toLocaleString(LANG) }), true);
        loadSystem();
      } catch (e) { setMsg($('sys-msg'), errText(e), false); }
    });

    // ages in the tree tick along
    setInterval(() => { if (!document.hidden && (this.page === 'topics' || this.page === 'favs')) this.renderTree(); }, 15000);
    document.addEventListener('visibilitychange', () => { if (!document.hidden && State.me) { this.poll(); if (this.page === 'live') this.pollLive(); } });
  },
};
