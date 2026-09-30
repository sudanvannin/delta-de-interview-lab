/* delta - nucleo do front: API, layout, roteador, editor e as telas principais.
   Telas secundarias ficam em views.js e usam o objeto global App (ver "App API" no fim deste arquivo). */
'use strict';

const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const V = document.getElementById('view');

async function http(method, url, body) {
  if (method === 'GET' && S.lang === 'pt' && url.startsWith('/api/')) url += `${url.includes('?') ? '&' : '?'}lang=pt`;
  const r = await fetch(url, { method, headers: body ? { 'Content-Type': 'application/json' } : {}, body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).detail || msg; } catch { /* sem corpo */ }
    throw new Error(msg);
  }
  return r.json();
}
const api = {
  get: (u) => http('GET', u),
  post: (u, b = {}) => http('POST', u, b),
  put: (u, b = {}) => http('PUT', u, b),
  del: (u) => http('DELETE', u),
};

const S = { boot: null, status: null, cleanups: [], timer: null, mock: null, today: null, lang: 'en', onLang: null, drafts: {}, returnTo: null, lastHash: null };
try { S.lang = localStorage.getItem('onsite.lang') === 'pt' ? 'pt' : 'en'; } catch { /* sem storage */ }
const LEVEL = { easy: 'Facil', medium: 'Medio', hard: 'Dificil' };
const LEVEL_PT = { easy: 'Fácil', medium: 'Médio', hard: 'Difícil' };

/* ------------------------------------------------------------------ motores de execucao (Strategy)
 * Espelha studio/engines no servidor. Cada motor diz como aparece (label, linguagem do editor, nota do enunciado)
 * e como se comporta (executa codigo? runtime pesado com estado proprio? aba de plano?). As telas perguntam ao
 * motor em vez de testar o nome dele. Campos opcionais: note(ex), state(), ready(), waitHtml(). */
const NOTE = (html) => `<p class="dim" style="font-size:12.5px">${html}</p>`;
const ENGINES = {
  sql: {
    label: 'DuckDB SQL', monaco: 'sql', executes: true,
    note: (ex) => NOTE(`Dialeto DuckDB (parecido com PostgreSQL). Cada execução começa num banco limpo com as tabelas mockadas; ${ex.check_mode === 'state' ? 'a verificação consulta as tabelas que o seu script criar' : 'a verificação compara o resultado do último SELECT (nomes de coluna não importam, ordem das colunas sim' + (ex.ordered ? ', ordem das linhas também' : '') + ')'}.`),
  },
  python: {
    label: 'Python 3.12', monaco: 'python', executes: true,
    note: () => NOTE('Python 3.12, só biblioteca padrão. <b>Executar</b> roda o arquivo (o bloco <code>if __name__ == "__main__"</code> também). <b>Verificar</b> roda os testes escondidos.'),
  },
  spark: {
    label: 'PySpark 4.0', monaco: 'python', executes: true, heavy: true, planTab: true,
    note: () => NOTE('Spark local de verdade. Prontos no editor: <code>spark</code>, <code>F</code> (functions), <code>W</code> (Window), <code>T</code> (types), <code>WORK</code> (pasta temporária) e cada tabela como DataFrame (<code>orders</code>, <code>trips</code>...). Atribua o DataFrame final a <code>result</code>.'),
    state() {
      const sp = S.status.spark || { state: 'off' };
      return {
        led: { ready: 'ok', busy: 'busy', starting: 'starting', error: 'error' }[sp.state] || '',
        label: { ready: 'pronto', busy: 'executando', starting: `iniciando (${Math.round(sp.elapsed || 0)}s)`, error: 'erro', off: 'desligado' }[sp.state] || 'desligado',
      };
    },
    ready: () => S.status?.spark?.state === 'ready',
    waitHtml: () => sparkWaitHtml(),
  },
  text: { label: 'Markdown', monaco: 'markdown', executes: false, prose: true },
};
/** Estrategia do motor pelo nome (SQL quando desconhecido). */
const engineOf = (name) => ENGINES[name] || ENGINES.sql;
const ENGINE_LABEL = Object.fromEntries(Object.entries(ENGINES).map(([k, e]) => [k, e.label]));
/** HTML de espera enquanto o motor trabalha: o do proprio motor (Spark mostra a subida da JVM) ou um spinner. */
const waitHtml = (engine, label) => engineOf(engine).waitHtml?.() ?? `<div class="empty">${spinner(label)}</div>`;
const TRACK_ICON = { sql: 'sql', python: 'python', spark: 'spark', streaming: 'mocks', aws: 'aws', etl: 'etl', modeling: 'modeling', design: 'design', behavioral: 'behavioral' };

/* ------------------------------------------------------------------ icones (24x24, traco) */
const ICONS = {
  today: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.5"/><path d="M12 1.5v4M12 18.5v4M1.5 12h4M18.5 12h4"/>',
  progress: '<path d="M3 20.5h18M6 16.5v-5M11 16.5V5.5M16 16.5v-8M21 16.5v-3"/>',
  sql: '<ellipse cx="12" cy="5.5" rx="7.5" ry="2.8"/><path d="M4.5 5.5v6c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8v-6M4.5 11.5V18c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8v-6.5"/>',
  python: '<path d="M8 6l-5 6 5 6M16 6l5 6-5 6M13.5 4l-3 16"/>',
  spark: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
  etl: '<rect x="3" y="4" width="6" height="6" rx="1.5"/><rect x="15" y="14" width="6" height="6" rx="1.5"/><path d="M9 7h4a3 3 0 0 1 3 3v4M13.5 11.5L16 14l2.5-2.5"/>',
  modeling: '<circle cx="12" cy="12" r="3"/><circle cx="4.5" cy="5" r="2"/><circle cx="19.5" cy="5" r="2"/><circle cx="4.5" cy="19" r="2"/><circle cx="19.5" cy="19" r="2"/><path d="M6.2 6.3l3.6 3.5M17.8 6.3l-3.6 3.5M6.2 17.7l3.6-3.5M17.8 17.7l-3.6-3.5"/>',
  design: '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 12.5l9 5 9-5"/><path d="M3 16.5l9 5 9-5" opacity=".55"/>',
  behavioral: '<path d="M20.5 12a8 8 0 0 1-11.6 7.1L3.5 20.5l1.4-4.6A8 8 0 1 1 20.5 12z"/><path d="M8.5 12h.01M12 12h.01M15.5 12h.01"/>',
  theory: '<path d="M2 8.5l10-5 10 5-10 5z"/><path d="M6 10.5V16c0 1.5 2.7 3 6 3s6-1.5 6-3v-5.5M22 8.5v6"/>',
  mocks: '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2.5M9.5 2h5M12 2v3"/>',
  playground: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M13 15h4"/>',
  aws: '<path d="M7 18.5h10.5a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.6 9.1 4.75 4.75 0 0 0 7 18.5z"/>',
  ai: '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/><path d="M18.5 15l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z"/>',
  codex: '<path d="M12 2.5l8.2 4.75v9.5L12 21.5l-8.2-4.75v-9.5z"/><path d="M8.5 10l2.5 2-2.5 2M12.5 14h3"/>',
  data: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M3 14.5h18M9 9v11"/>',
  phone: '<rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M10.5 18.5h3"/>',
  sparklab: '<path d="M5 3h12a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5z"/><path d="M9 3v18M12.5 8h3M12.5 12h3"/>',
  datacamp: '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M10 8.5v7l6-3.5z"/>',
  study: '<path d="M3 5.5A1.5 1.5 0 0 1 4.5 4H10a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2H3z"/><path d="M21 5.5A1.5 1.5 0 0 0 19.5 4H14a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h7z"/>',
  play: '<path d="M7 5l12 7-12 7z"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  reset: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
  left: '<path d="M15 5l-7 7 7 7"/>',
  right: '<path d="M9 5l7 7-7 7"/>',
  external: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
  eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  bulb: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
  flame: '<path d="M12 21c4 0 7-2.7 7-6.7 0-3.6-2.6-6-4.2-8.3-.4 2.2-1.6 3.4-2.8 4-.2-2.8-1.6-5.4-4-7 .2 3.2-3 5.8-3 10.7C5 18.3 8 21 12 21z"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',
  save: '<path d="M5 3h11l5 5v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M7 3v5h8M7 21v-7h10v7"/>',
};
function icon(name, cls = '') {
  return `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ''}</svg>`;
}

/* ------------------------------------------------------------------ utilidades de UI */
function toast(msg, kind = '') {
  const el = document.createElement('div');
  el.className = `toast ${kind}`;
  el.innerHTML = msg;
  $('#toasts').appendChild(el);
  setTimeout(() => el.remove(), 3800);
}
function crumbs(parts) {
  const html = parts.map((p, i) => {
    const last = i === parts.length - 1;
    const label = esc(p.label ?? p);
    return last ? `<span class="cur">${label}</span>` : (p.href ? `<a href="${p.href}">${label}</a>` : `<span>${label}</span>`);
  }).join('<span class="sep">/</span>');
  $('#crumbs').innerHTML = html;
  document.title = `${parts.length ? (parts[parts.length - 1].label ?? parts[parts.length - 1]) + ' · ' : ''}delta`;
}
function levelChip(level) { return `<span class="chip ${level}">${LEVEL_PT[level] || level}</span>`; }
function companyChips(list = [], max = 3) { return list.slice(0, max).map((c) => `<span class="chip co">${esc(c)}</span>`).join(''); }
function trackOf(id) { return (S.boot?.tracks || []).find((t) => t.id === id); }
function exIndex(id) { return (S.boot?.exercises || []).find((e) => e.id === id); }
function fmtMs(ms) { return ms == null ? '' : ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`; }
function ago(ts) {
  if (!ts) return '';
  const s = (Date.now() - new Date(ts).getTime()) / 1000;
  if (s < 60) return 'agora';
  if (s < 3600) return `há ${Math.floor(s / 60)} min`;
  if (s < 86400) return `há ${Math.floor(s / 3600)} h`;
  return `há ${Math.floor(s / 86400)} d`;
}
function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }
function onCleanup(fn) { S.cleanups.push(fn); }
function spinner(text = '') { return `<span class="spinner"></span> ${esc(text)}`; }
function ring(done, total) {
  const r = 7.5, c = 2 * Math.PI * r, pct = total ? done / total : 0;
  return `<svg class="ring" viewBox="0 0 20 20"><circle class="track" cx="10" cy="10" r="${r}"/><circle class="fill" cx="10" cy="10" r="${r}" stroke-dasharray="${c}" stroke-dashoffset="${c * (1 - pct)}"/></svg>`;
}

/* ------------------------------------------------------------------ tabelas de resultado */
function cell(v) {
  if (v === null || v === undefined) return '<td><span class="null">NULL</span></td>';
  if (typeof v === 'number') return `<td class="num">${Number.isInteger(v) ? v : +v.toFixed(6)}</td>`;
  if (typeof v === 'boolean') return `<td class="bool">${v}</td>`;
  if (typeof v === 'object') return `<td title="${esc(JSON.stringify(v))}">${esc(JSON.stringify(v))}</td>`;
  const s = String(v);
  return `<td${s.length > 60 ? ` title="${esc(s)}"` : ''}>${esc(s)}</td>`;
}
function renderTable(t, opts = {}) {
  if (!t) return '';
  const head = t.columns.map((c, i) => `<th${typeof t.rows.find((r) => r[i] != null)?.[i] === 'number' ? ' class="num"' : ''}>${esc(c)}</th>`).join('');
  const body = t.rows.map((r) => `<tr>${r.map(cell).join('')}</tr>`).join('');
  const meta = opts.meta === false ? '' : `<div class="tbl-meta"><span>${t.row_count} linha${t.row_count === 1 ? '' : 's'}</span>${t.rows.length < t.row_count ? `<span>mostrando ${t.rows.length}</span>` : ''}${opts.ms != null ? `<span>${fmtMs(opts.ms)}</span>` : ''}</div>`;
  return `${meta}<div class="tbl-wrap" ${opts.maxHeight ? `style="max-height:${opts.maxHeight}"` : ''}><table class="data"><thead><tr>${head}</tr></thead><tbody>${body || `<tr><td colspan="${t.columns.length}" class="dim">sem linhas</td></tr>`}</tbody></table></div>`;
}

/* ------------------------------------------------------------------ editor (Monaco com fallback) */
const MONACO_BASE = 'https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min';
let monacoReady = null;
function loadMonaco() {
  if (monacoReady) return monacoReady;
  monacoReady = new Promise((resolve) => {
    if (!window.require) { resolve(null); return; }
    window.MonacoEnvironment = {
      getWorkerUrl: () => URL.createObjectURL(new Blob([
        `self.MonacoEnvironment={baseUrl:'${MONACO_BASE}/'};importScripts('${MONACO_BASE}/vs/base/worker/workerMain.js');`,
      ], { type: 'text/javascript' })),
    };
    window.require.config({ paths: { vs: `${MONACO_BASE}/vs` } });
    const t = setTimeout(() => resolve(null), 15000);
    window.require(['vs/editor/editor.main'], () => { clearTimeout(t); setupMonaco(window.monaco); resolve(window.monaco); },
      () => { clearTimeout(t); resolve(null); });
  });
  return monacoReady;
}

const PYSPARK_FUNCS = 'col lit when expr sum count countDistinct approx_count_distinct avg mean min max round floor ceil abs sqrt first last collect_list collect_set array_sort array_join array_contains size explode explode_outer posexplode from_json to_json get_json_object struct array map_keys map_values row_number rank dense_rank percent_rank ntile lag lead broadcast coalesce isnull isnan concat concat_ws split substring regexp_replace regexp_extract upper lower trim length to_date to_timestamp date_trunc date_format datediff date_add date_sub add_months months_between year month dayofmonth dayofweek hour minute unix_timestamp from_unixtime current_date current_timestamp window session_window percentile_approx median stddev variance corr desc asc desc_nulls_last asc_nulls_first sha2 md5 monotonically_increasing_id greatest least nvl ifnull pandas_udf udf'.split(' ');
const SQL_WORDS = 'SELECT FROM WHERE GROUP BY ORDER HAVING LIMIT JOIN LEFT RIGHT FULL OUTER INNER CROSS ON USING AS WITH RECURSIVE UNION ALL INTERSECT EXCEPT DISTINCT CASE WHEN THEN ELSE END AND OR NOT IN IS NULL LIKE ILIKE BETWEEN EXISTS OVER PARTITION ROWS RANGE PRECEDING FOLLOWING UNBOUNDED CURRENT ROW QUALIFY CREATE TABLE VIEW INSERT INTO VALUES UPDATE SET DELETE MERGE MATCHED DROP REPLACE CAST INTERVAL DATE TIMESTAMP COUNT SUM AVG MIN MAX ROUND COALESCE NULLIF ROW_NUMBER RANK DENSE_RANK LAG LEAD FIRST_VALUE LAST_VALUE NTILE date_trunc date_diff percentile_cont median lower upper trim length strftime generate_series unnest list string_agg FILTER ASOF'.split(' ');

/* Autocomplete por contexto: o que aparece depois do ponto. */
const WINDOW_MEMBERS = 'partitionBy orderBy rowsBetween rangeBetween unboundedPreceding unboundedFollowing currentRow'.split(' ');
const DF_METHODS = 'select selectExpr filter where groupBy agg join crossJoin withColumn withColumns withColumnRenamed drop dropDuplicates dropDuplicatesWithinWatermark distinct orderBy sort limit union unionByName intersect exceptAll alias count collect show head take first toPandas cache persist unpersist repartition coalesce explain createOrReplaceTempView withWatermark na fillna dropna describe sample columns dtypes schema printSchema write writeStream rdd isStreaming transform unpivot hint'.split(' ');
const COL_METHODS = 'alias cast isNull isNotNull isin between desc asc desc_nulls_last asc_nulls_first over otherwise contains startswith endswith like rlike substr getItem getField eqNullSafe'.split(' ');
const PY_MODULES = {
  collections: 'Counter defaultdict deque OrderedDict namedtuple ChainMap',
  heapq: 'heappush heappop heapify heappushpop heapreplace nlargest nsmallest merge',
  itertools: 'groupby accumulate chain combinations permutations product islice pairwise zip_longest count cycle',
  math: 'ceil floor sqrt log log2 log10 exp inf isclose fsum prod gcd comb',
  datetime: 'datetime date timedelta timezone',
  re: 'match search fullmatch findall finditer sub split compile escape IGNORECASE',
  statistics: 'mean median mode stdev pstdev variance quantiles',
  functools: 'reduce lru_cache cache partial cmp_to_key',
  json: 'loads dumps load dump',
};
const PY_MEMBERS = Object.fromEntries(Object.entries({
  ...PY_MODULES,
  spark: 'read readStream sql table createDataFrame range catalog conf sparkContext stop streams udf',
  read: 'table parquet csv json format option options schema load',
  readStream: 'format option options schema load table parquet json csv',
  write: 'mode format option options partitionBy bucketBy saveAsTable insertInto save parquet csv json',
  writeStream: 'format outputMode option options trigger foreachBatch queryName partitionBy start toTable',
  na: 'drop fill replace',
  catalog: 'listTables tableExists isCached cacheTable uncacheTable clearCache dropTempView',
  conf: 'get set unset',
  T: 'StructType StructField StringType IntegerType LongType DoubleType BooleanType TimestampType DateType ArrayType MapType DecimalType',
}).map(([k, v]) => [k, v.split(' ')]));
const PY_OBJ_METHODS = 'append extend insert pop remove sort reverse index count copy clear keys values items get setdefault update add discard union intersection difference split rsplit join strip lstrip rstrip lower upper title replace startswith endswith find format isdigit isalpha most_common elements appendleft popleft total fromkeys isoformat strftime weekday'.split(' ');
const PY_WORDS = 'def return for in while if elif else import from as with try except finally lambda yield None True False and or not is class pass break continue sorted len range enumerate zip map filter sum min max abs set dict list tuple str int float print isinstance'.split(' ');
const SQL_NOT_ALIAS = new Set('on where join left right inner outer full cross natural using group order limit union window having qualify as select lateral asof positional semi anti'.split(' '));
/** Motor de cada editor aberto (o autocomplete do Python muda entre Python puro e PySpark). */
const MODEL_ENGINE = new Map();

function setupMonaco(monaco) {
  monaco.editor.defineTheme('onsite', {
    base: 'vs-dark', inherit: true,
    rules: [
      { token: '', foreground: 'DADCE0' },
      { token: 'keyword', foreground: '8EA2FF' },
      { token: 'string', foreground: '9AD8B6' },
      { token: 'number', foreground: 'E5B25D' },
      { token: 'comment', foreground: '6F757F' },
      { token: 'operator', foreground: 'DADCE0' },
      { token: 'delimiter', foreground: 'DADCE0' },
      { token: 'predefined', foreground: 'D2B4FF' },
      { token: 'function', foreground: 'D2B4FF' },
      { token: 'type', foreground: 'D2B4FF' },
    ],
    colors: {
      'editor.background': '#121316', 'editor.foreground': '#DADCE0',
      'editor.lineHighlightBackground': '#FFFFFF08', 'editorLineNumber.foreground': '#4A4F57',
      'editorLineNumber.activeForeground': '#A1A6AE', 'editorCursor.foreground': '#8EA2FF', 'editor.selectionBackground': '#2A3250',
      'editorIndentGuide.background1': '#25282D', 'editorWidget.background': '#16181B', 'editorSuggestWidget.background': '#16181B',
      'editorSuggestWidget.selectedBackground': '#1E2125', 'scrollbarSlider.background': '#25282D88',
      'widget.shadow': '#00000000',
    },
  });
  const K = monaco.languages.CompletionItemKind;
  const rangeOf = (word, pos) => ({ startLineNumber: pos.lineNumber, endLineNumber: pos.lineNumber, startColumn: word.startColumn, endColumn: word.endColumn });
  const items = (list, kind, range, detail) => list.map((f) => ({ label: f, kind, insertText: f, detail, range }));
  const colItem = (table, c, range, sort) => ({ label: c.name, kind: K.Field, insertText: c.name, detail: `${table}.${c.name} ${c.type}`, sortText: sort + c.name, range });
  const uniq = (list) => { const seen = new Set(); return list.filter((i) => (seen.has(i.label + i.kind) ? false : seen.add(i.label + i.kind))); };

  monaco.languages.registerCompletionItemProvider('sql', {
    triggerCharacters: ['.', ' '],
    provideCompletionItems(model, pos) {
      const word = model.getWordUntilPosition(pos);
      const range = rangeOf(word, pos);
      const schema = S.boot?.schema || {};
      const aliases = sqlAliases(model.getValue(), schema);
      const inQuery = [...new Set(Object.values(aliases))];
      const before = model.getLineContent(pos.lineNumber).slice(0, word.startColumn - 1);
      const dot = before.match(/([a-z_]\w*)\.$/i);
      if (dot) {  // alias.coluna: so as colunas da tabela daquele alias
        const name = dot[1].toLowerCase();
        const table = aliases[name] || (schema[name] ? name : null);
        const tables = table ? [table] : (inQuery.length ? inQuery : Object.keys(schema));
        return { suggestions: uniq(tables.flatMap((t) => schema[t].columns.map((c) => colItem(t, c, range, '0')))) };
      }
      const all = [];
      Object.entries(schema).forEach(([t, info]) => {
        all.push({ label: t, kind: K.Class, insertText: t, detail: `${info.domain} · ${info.rows} linhas`, sortText: `2${t}`, range });
        info.columns.forEach((c) => all.push(colItem(t, c, range, inQuery.includes(t) ? '1' : '4')));  // colunas das tabelas da consulta primeiro
      });
      SQL_WORDS.forEach((w) => all.push({ label: w, kind: K.Keyword, insertText: w, sortText: `3${w}`, range }));
      return { suggestions: uniq(all.sort((a, b) => a.sortText.localeCompare(b.sortText))) };
    },
  });

  monaco.languages.registerCompletionItemProvider('python', {
    triggerCharacters: ['.', '"', "'"],
    provideCompletionItems(model, pos) {
      const word = model.getWordUntilPosition(pos);
      const range = rangeOf(word, pos);
      const before = model.getLineContent(pos.lineNumber).slice(0, word.startColumn - 1);
      const spark = MODEL_ENGINE.get(model.id) === 'spark';
      const schema = S.boot?.schema || {};
      if (spark && /(?:\bcol\(|\[)\s*["']$/.test(before)) {  // F.col("..."), df["..."]: nomes de coluna
        return { suggestions: uniq(Object.entries(schema).flatMap(([t, info]) => info.columns.map((c) => colItem(t, c, range, '0')))) };
      }
      if (/["']$/.test(before)) return { suggestions: [] };
      const dot = before.match(/(?:([A-Za-z_]\w*)|(\)|\]))\.$/);
      if (dot) {
        const name = dot[1];
        if (name === 'F' || name === 'functions') return { suggestions: items(PYSPARK_FUNCS, K.Function, range) };
        if (name === 'W' || name === 'Window') return { suggestions: items(WINDOW_MEMBERS, K.Method, range) };
        if (name && PY_MEMBERS[name]) return { suggestions: items(PY_MEMBERS[name], name in PY_MODULES ? K.Module : K.Method, range) };
        if (!spark) return { suggestions: items(PY_OBJ_METHODS, K.Method, range) };
        const cols = name && schema[name] ? schema[name].columns.map((c) => colItem(name, c, range, '1')) : [];  // orders.<coluna>
        return { suggestions: uniq([...items(DF_METHODS, K.Method, range), ...items(COL_METHODS, K.Method, range), ...cols]) };
      }
      if (!spark) return { suggestions: items(PY_WORDS, K.Keyword, range) };
      return { suggestions: [...Object.keys(schema).map((t) => ({ label: t, kind: K.Variable, insertText: t, detail: 'DataFrame', range })),
        ...items(['spark', 'F', 'W', 'T', 'WORK', 'result'], K.Variable, range), ...items(PY_WORDS, K.Keyword, range)] };
    },
  });
}

/** Tabelas e aliases da consulta (``FROM/JOIN tabela [AS] alias``); CTEs e subconsultas ficam de fora. */
function sqlAliases(text, schema) {
  const map = {};
  for (const m of text.matchAll(/\b(?:from|join)\s+([a-z_]\w*)(?:\s+(?:as\s+)?([a-z_]\w*))?/gi)) {
    const table = m[1].toLowerCase();
    if (!schema[table]) continue;
    map[table] = table;
    const alias = (m[2] || '').toLowerCase();
    if (alias && !SQL_NOT_ALIAS.has(alias)) map[alias] = table;
  }
  return map;
}

async function createEditor(host, { value = '', engine = 'sql', onChange, onRun, onCheck, readOnly = false } = {}) {
  const monaco = await loadMonaco();
  if (!host.isConnected) return null;
  if (!monaco) {
    host.innerHTML = '<textarea class="fallback" spellcheck="false"></textarea>';
    const ta = host.firstChild;
    ta.value = value;
    ta.readOnly = readOnly;
    ta.addEventListener('input', () => onChange && onChange(ta.value));
    ta.addEventListener('keydown', (e) => {
      if (e.key === 'Tab') { e.preventDefault(); const s = ta.selectionStart; ta.setRangeText('    ', s, ta.selectionEnd, 'end'); }
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); (e.shiftKey ? onCheck : onRun)?.(); }
    });
    return { getValue: () => ta.value, setValue: (v) => { ta.value = v; }, focus: () => ta.focus(), dispose() {}, layout() {}, fallback: true };
  }
  const prose = !!engineOf(engine).prose;
  const ed = monaco.editor.create(host, {
    value, language: engineOf(engine).monaco, theme: 'onsite', automaticLayout: true, readOnly,
    fontFamily: '"Geist Mono", Consolas, monospace', fontSize: 13.5, lineHeight: 21, fontLigatures: true,
    minimap: { enabled: false }, scrollBeyondLastLine: false, padding: { top: 14, bottom: 14 }, tabSize: 4,
    renderLineHighlight: 'all', smoothScrolling: !matchMedia('(prefers-reduced-motion: reduce)').matches,
    cursorBlinking: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'solid' : 'smooth', wordWrap: prose ? 'on' : 'off',
    bracketPairColorization: { enabled: true }, guides: { indentation: true }, quickSuggestions: !prose,
    suggest: { showWords: prose || engineOf(engine).monaco === 'python' }, stickyScroll: { enabled: false },
    fixedOverflowWidgets: true,  // sem isso o overflow:hidden do painel corta a lista de sugestoes perto da borda
  });
  const modelId = ed.getModel().id;
  MODEL_ENGINE.set(modelId, engine);
  ed.onDidChangeModelContent(() => onChange && onChange(ed.getValue()));
  if (onRun) ed.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => onRun());
  if (onCheck) ed.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.Enter, () => onCheck());
  return { getValue: () => ed.getValue(), setValue: (v) => ed.setValue(v), focus: () => ed.focus(), dispose: () => { MODEL_ENGINE.delete(modelId); ed.dispose(); }, layout: () => ed.layout(), raw: ed };
}

async function colorize(root) {
  const monaco = await loadMonaco();
  if (!monaco) return;
  monaco.editor.setTheme('onsite');  // sem editor aberto o Monaco colore com o tema claro padrao
  for (const code of $$('pre code', root)) {
    if (code.dataset.colored) continue;
    const cls = code.className || '';
    let lang = /sql/.test(cls) ? 'sql' : /python|py/.test(cls) ? 'python' : /json/.test(cls) ? 'json' : null;
    if (!lang) continue;
    code.dataset.colored = '1';
    code.innerHTML = await monaco.editor.colorize(code.textContent, lang, { tabSize: 4 });
  }
}

/* ------------------------------------------------------------------ divisores arrastaveis */
function makeResizable(gutter, container, varName, axis = 'x', min = 0.2, max = 0.8) {
  const key = `onsite.split.${varName}`;
  try { const saved = localStorage.getItem(key); if (saved) container.style.setProperty(varName, saved); } catch { /* sem storage */ }
  gutter.addEventListener('mousedown', (e) => {
    e.preventDefault();
    gutter.classList.add('drag');
    const rect = container.getBoundingClientRect();
    const move = (ev) => {
      let frac = axis === 'x' ? (ev.clientX - rect.left) / rect.width : (rect.bottom - ev.clientY) / rect.height;
      frac = Math.min(max, Math.max(min, frac));
      const val = `${(frac * 100).toFixed(1)}%`;
      container.style.setProperty(varName, val);
      try { localStorage.setItem(key, val); } catch { /* sem storage */ }
    };
    const up = () => { gutter.classList.remove('drag'); window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); };
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', up);
  });
}

/* ------------------------------------------------------------------ timer (modo entrevista) */
const Timer = {
  start(seconds, label = '') {
    this.stop();
    const end = Date.now() + seconds * 1000;
    const el = $('#timer');
    el.hidden = false;
    const tick = () => {
      const left = Math.round((end - Date.now()) / 1000);
      const a = Math.abs(left);
      const txt = `${left < 0 ? '+' : ''}${String(Math.floor(a / 60)).padStart(2, '0')}:${String(a % 60).padStart(2, '0')}`;
      el.classList.toggle('late', left < 0);
      el.innerHTML = `${icon('mocks')}<span class="tnum">${txt}</span><span class="dim" style="font: 500 12px var(--font-ui);letter-spacing: normal">${esc(label)}</span><button class="btn ghost sm" id="timer-stop" title="Parar">${icon('x')}</button>`;
      $('#timer-stop').onclick = () => this.stop();
    };
    tick();
    S.timer = setInterval(tick, 1000);
  },
  stop() { clearInterval(S.timer); S.timer = null; $('#timer').hidden = true; },
};

/* ------------------------------------------------------------------ navegacao lateral e HUD */
function renderNav() {
  $('.brand').title = 'delta';
  $('.brand').setAttribute('aria-label', 'delta, ir para Hoje');
  const tracks = S.boot.tracks;
  const groups = [
    { label: 'Painel', items: [['today', 'Hoje', '#/today'], ['progress', 'Progresso', '#/progress']] },
    { label: 'Trilhas', items: tracks.map((t) => [TRACK_ICON[t.id], t.title, `#/track/${t.id}`, `${t.done}/${t.total}`]) },
    { label: 'Estudo', items: [['study', 'Guias e biblioteca', '#/study', S.boot.study ? `${S.boot.study.read}/${S.boot.study.total}` : ''], ['aws', 'AWS', '#/aws']] },
    { label: 'Treino', items: [['theory', 'Teoria', '#/quiz', `${S.boot.decks.reduce((a, d) => a + d.count, 0)}`], ['mocks', 'Simulados', '#/mocks'], ['playground', 'Playground', '#/playground'], ['data', 'Dados', '#/data']] },
    { label: 'Recursos', items: [['sparklab', 'Spark Lab', '#/sparklab'], ['datacamp', 'DataCamp', '#/datacamp'], ['ai', 'IA', '#/ai'], ['codex', 'Codex', '#/codex'], ['phone', 'Celular', '#/celular']] },
  ];
  $('#nav').innerHTML = groups.map((g) => `
    <div class="nav-group"><div class="nav-label">${g.label}</div>
      ${g.items.map(([ic, label, href, count]) => `<a class="nav-item" href="${href}" title="${esc(label)}" aria-label="${esc(label)}">${icon(ic)}<span>${esc(label)}</span>${count ? `<span class="nav-count">${count}</span>` : ''}</a>`).join('')}
    </div>`).join('');
  markNav();
}
function markNav() {
  const h = location.hash || '#/today';
  let key = h;
  const ex = h.match(/^#\/ex\/(.+)$/);
  if (ex) { const e = exIndex(decodeURIComponent(ex[1])); if (e) key = `#/track/${e.track}`; }
  if (h.startsWith('#/quiz')) key = '#/quiz';
  if (h.startsWith('#/data')) key = '#/data';
  $$('.nav-item').forEach((a) => a.classList.toggle('active', a.getAttribute('href') === key));
}
async function refreshBoot() {
  S.boot = await api.get('/api/bootstrap');
  renderNav();
}
async function refreshHud(todayData) {
  try {
    const t = todayData || await api.get('/api/today');
    S.today = t;
    $('#hud-today').innerHTML = `${ring(t.done, t.total)}<span class="tnum">${t.done}/${t.total}</span>`;
    const p = S.progressLite || await api.get('/api/progress');
    S.progressLite = p;
    $('#hud-streak').innerHTML = `${icon('flame')}<span class="big tnum">${p.streak}</span><small>${p.streak === 1 ? 'dia' : 'dias'}</small>`;
    $('#hud-streak svg').style.cssText = 'width:16px;height:16px;color:var(--accent)';
  } catch { /* HUD e opcional */ }
}

function engineState(engine) {
  if (!S.status) return { led: '', label: 'aguardando status' };
  const e = engineOf(engine);
  return e.state ? e.state() : { led: 'ok', label: 'pronto' };
}
function engineBadge(engine) {
  const state = engineState(engine);
  return `<span class="engine-badge" data-engine-status="${engine}" title="${ENGINE_LABEL[engine]}: ${state.label}"><i class="led ${state.led}" aria-hidden="true"></i><span class="engine-name">${ENGINE_LABEL[engine]}</span></span>`;
}
function renderEngines() {
  const st = S.status || {};
  const sp = st.spark || { state: 'off' };
  const status = engineState('spark');
  const summary = sp.state === 'ready' ? 'DuckDB, Python e Spark prontos' : `DuckDB e Python prontos · Spark ${status.label}`;
  const detail = sp.error ? `${summary}: ${sp.error}` : summary;
  const start = sp.state === 'off' || sp.state === 'error';
  $('#engines').innerHTML = `
    <div class="engine" title="${esc(detail)}" aria-label="${esc(detail)}"><span class="engine-dots" aria-hidden="true"><i class="led ok"></i><i class="led ok"></i><i class="led ${status.led}"></i></span><span class="engine-text">${esc(summary)}</span>${start ? `<button class="btn sm ghost" id="spark-on" title="Ligar Spark" aria-label="Ligar Spark">${icon('play', 'engine-action-icon')}<span class="engine-action-label">Ligar</span></button>` : ''}</div>
    <div class="engine" title="Jupyter ${st.jupyter ? 'pronto' : 'desligado'}"><i class="led ${st.jupyter ? 'ok' : ''}" aria-hidden="true"></i>${st.jupyter ? '<a class="engine-link" href="http://localhost:8888/lab" target="_blank" rel="noopener" title="Abrir Jupyter" aria-label="Abrir Jupyter"><span class="engine-text">Jupyter pronto</span>' + icon('external', 'engine-action-icon') + '</a>' : '<span class="engine-text">Jupyter desligado</span>'}</div>`;
  $$('[data-engine-status]').forEach((badge) => {
    const engine = badge.dataset.engineStatus;
    const state = engineState(engine);
    badge.title = `${ENGINE_LABEL[engine]}: ${state.label}`;
    $('.led', badge).className = `led ${state.led}`;
  });
  const on = $('#spark-on');
  if (on) on.onclick = async () => { await api.post('/api/spark/start'); pollStatus(true); };
}
let statusTimer = null;
async function pollStatus(fast = false) {
  clearTimeout(statusTimer);
  try { S.status = await api.get('/api/status'); renderEngines(); } catch { /* servidor reiniciando */ }
  const busy = ['starting', 'busy'].includes(S.status?.spark?.state);
  statusTimer = setTimeout(() => pollStatus(), busy || fast ? 1500 : 6000);
}

/* ------------------------------------------------------------------ simulado ativo (barra superior) */
function loadMock() { try { return JSON.parse(localStorage.getItem('onsite.mock') || 'null'); } catch { return null; } }
function saveMock(m) { S.mock = m; try { m ? localStorage.setItem('onsite.mock', JSON.stringify(m)) : localStorage.removeItem('onsite.mock'); } catch { /* sem storage */ } }
let mockTick = null;
function renderMockBar() {
  const bar = $('#mockbar');
  clearInterval(mockTick);
  const m = S.mock;
  if (!m) { bar.hidden = true; return; }
  bar.hidden = false;
  const cur = decodeURIComponent((location.hash.match(/^#\/ex\/(.+)$/) || [])[1] || '');
  bar.innerHTML = `<span class="title">${icon('mocks', '')} Simulado · ${esc(m.title)}</span>
    <div class="items">${m.items.map((id, i) => { const e = exIndex(id); return `<a class="chip ${id === cur ? 'on' : ''}" href="#/ex/${encodeURIComponent(id)}" title="${esc(e?.title || id)}">${i + 1}. ${esc((e?.title || id).slice(0, 22))}</a>`; }).join('')}</div>
    <span class="clock tnum" id="mock-clock"></span>
    <button class="btn sm primary" id="mock-finish">Encerrar</button>`;
  $('.title svg', bar)?.setAttribute('style', 'width:14px;height:14px;vertical-align:-2px');
  const tick = () => {
    const left = Math.round((m.startedAt + m.minutes * 60000 - Date.now()) / 1000);
    const a = Math.abs(left);
    const el = $('#mock-clock');
    if (!el) return;
    el.textContent = `${left < 0 ? '+' : ''}${String(Math.floor(a / 60)).padStart(2, '0')}:${String(a % 60).padStart(2, '0')}`;
    el.style.color = left < 0 ? 'var(--bad)' : '';
  };
  tick();
  mockTick = setInterval(tick, 1000);
  $('#mock-finish').onclick = async () => {
    const res = await api.post(`/api/mocks/run/${m.runId}/finish`);
    saveMock(null);
    renderMockBar();
    sessionStorage.setItem('onsite.mockResult', JSON.stringify(res));
    location.hash = '#/mocks';
  };
}

/* ------------------------------------------------------------------ tipos de item do plano (Strategy)
 * Espelha studio/plan_items.py: cada tipo sabe seu rotulo, a linha de detalhes e o que abrir ao clicar. */
const PLAN_KINDS = {
  exercise: {
    label: (it) => trackOf(it.track)?.short || it.track,
    meta: (it) => `${levelChip(it.level)}${companyChips(it.companies, 2)}${it.review ? '<span class="chip">revisão</span>' : ''}`,
    open: (it) => { location.hash = `#/ex/${encodeURIComponent(it.ref)}`; },
  },
  review: {
    label: () => 'Revisão',
    meta: (it) => `${levelChip(it.level)}<span>${it.relapse ? 'Você errou depois de ter acertado: refaça hoje' : `Refazer do zero · ${it.stage}ª revisão · acertou em ${esc(new Date(`${it.last_pass}T12:00:00`).toLocaleDateString('pt-BR'))}`}</span>`,
    open: (it) => { location.hash = `#/review/${encodeURIComponent(it.ref)}`; },
  },
  quiz: {
    label: () => 'Teoria',
    meta: (it) => `<span class="tnum">${Math.min(it.progress || 0, it.size)}/${it.size} respondidas</span>`,
    open: (it) => { location.hash = `#/quiz/${it.ref}`; },
  },
  guide: {
    label: () => 'Estudo',
    meta: (it) => `<span>${esc(it.reason || 'Guia de estudo')}</span>`,
    open: (it) => { location.hash = `#/guide/${encodeURIComponent(it.ref)}`; },
  },
  mock: {
    label: () => 'Simulado',
    meta: () => '<span>Loop cronometrado</span>',
    open: () => { location.hash = '#/mocks'; },
  },
  sparklab: {
    label: () => 'Spark Lab',
    meta: () => '<span>Notebook no JupyterLab (exercícios corrigidos por check())</span>',
    open: (it) => window.open(it.notebook, '_blank', 'noopener'),
  },
  datacamp: {
    label: () => 'DataCamp',
    meta: (it) => (it.course ? `<span>${esc(it.course.title)}</span><span class="chip">${esc(it.course.area)}</span>` : '<span>Escolha um curso na aba DataCamp</span>'),
    open: () => { location.hash = '#/datacamp'; },
  },
};
const PLAN_KIND_FALLBACK = { label: (it) => it.kind, meta: () => '', open: () => {} };
/** Estrategia do tipo do item (tipos desconhecidos so exibem o nome). */
const planKind = (it) => PLAN_KINDS[it.kind] || PLAN_KIND_FALLBACK;

/* ------------------------------------------------------------------ HOJE */
async function viewToday() {
  crumbs(['Hoje']);
  V.innerHTML = `<div class="page">${spinner('Montando o plano do dia...')}</div>`;
  const [t, p] = await Promise.all([api.get('/api/today'), api.get('/api/progress')]);
  S.progressLite = p;
  refreshHud(t);
  const ph = t.phase;
  const weekNum = Math.min(ph.week, 4);
  const dayLabel = new Date(`${t.day}T12:00:00`).toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' });
  const pct = t.total ? Math.round((100 * t.done) / t.total) : 0;
  const itemHtml = (it) => {
    const kind = planKind(it);
    return `<div class="plan-item ${it.done ? 'done' : ''}" data-key="${esc(it.key)}">
      <button class="check" title="Marcar como feito" data-check="${esc(it.key)}">${icon('check')}</button>
      <div><div class="pi-title">${esc(it.title)}</div><div class="pi-meta"><span class="pi-kind k-${esc(it.kind)}">${esc(kind.label(it))}</span>${kind.meta(it)}</div></div>
      <div class="pi-right"><span>${it.minutes} min</span>${icon('right')}</div>
    </div>`;
  };
  const heatDays = p.heatmap.slice(-7 * 14);
  const lvl = (n) => (n === 0 ? '' : n < 3 ? 'l1' : n < 6 ? 'l2' : n < 10 ? 'l3' : 'l4');
  const todayIso = t.day;
  V.innerHTML = `<div class="page">
    <div class="row" style="justify-content:space-between;align-items:flex-end">
      <div>
        <div class="eyebrow">Dia ${ph.day_index} · ${ph.week <= 4 ? `Semana ${weekNum} de 4` : 'Manutenção'} · ${esc(dayLabel)}</div>
        <h1>${esc(ph.title)}</h1>
        <p class="lead">${esc(ph.focus)}</p>
      </div>
      <div style="min-width:220px;display:grid;gap:8px">
        <div class="row" style="justify-content:space-between"><span class="dim" style="font: 500 12px var(--font-ui);letter-spacing: normal;text-transform:none">Progresso do dia</span><b class="tnum">${t.done}/${t.total}</b></div>
        <div class="bar"><i style="width:${pct}%"></i></div>
        <span class="dim mono" style="font-size:12px">~${Math.round(t.minutes / 60 * 10) / 10} h de estudo planejadas</span>
      </div>
    </div>
    <div class="phase-strip">${t.phases.map((x) => `<div class="phase ${x.week === ph.week ? 'cur' : x.week < ph.week ? 'past' : ''}"><b>Semana ${x.week}</b><span>${esc(x.title)}</span></div>`).join('')}</div>
    <div class="grid-2">
      <section class="panel hud-frame">
        <div class="panel-head"><h2>Plano de hoje</h2><button class="btn ghost sm" id="regen" title="Gera o plano de novo com os próximos exercícios">${icon('reset')} Regerar</button></div>
        <div class="plan">${t.items.map(itemHtml).join('')}</div>
      </section>
      <div class="stack">
        <section class="panel">
          <div class="row" style="justify-content:space-between;align-items:flex-start">
            <div><div class="bignum tnum">${p.streak}<small>${p.streak === 1 ? 'dia' : 'dias'}</small></div><div class="dim" style="margin-top:6px">de sequência · ${p.active_days} dias ativos no total</div></div>
            <span style="color:var(--accent)">${icon('flame').replace('<svg', '<svg style="width:34px;height:34px"')}</span>
          </div>
          <div class="heat" style="margin-top:16px">${heatDays.map((d) => `<i class="${lvl(d.n)} ${d.day === todayIso ? 'today' : ''}" title="${d.day}: ${d.n} atividade(s)"></i>`).join('')}</div>
        </section>
        <section class="panel">
          <h2 style="margin-bottom:12px">Trilhas</h2>
          <div style="display:grid;gap:10px">${p.tracks.map((tr) => `<a href="#/track/${tr.id}" style="color:inherit;text-decoration:none;display:grid;gap:4px">
            <div class="row" style="justify-content:space-between"><span>${esc(tr.title)}</span><span class="dim mono tnum">${tr.done}/${tr.total}</span></div>
            <div class="bar cyan"><i style="width:${tr.total ? (100 * tr.done) / tr.total : 0}%"></i></div></a>`).join('')}</div>
        </section>
        <section class="panel">
          <h2 style="margin-bottom:10px">Início do plano</h2>
          <p class="dim" style="margin:0 0 10px;font-size:13px">O plano de 4 semanas conta a partir desta data (SQL e modelagem, depois Spark e ETL, system design, simulados).</p>
          <div class="row"><input type="date" id="start-date" value="${t.start_date}"><button class="btn sm" id="save-start">Salvar</button></div>
        </section>
      </div>
    </div>
  </div>`;
  $$('.plan-item', V).forEach((row) => {
    const it = t.items.find((x) => x.key === row.dataset.key);
    row.addEventListener('click', (e) => {
      if (e.target.closest('[data-check]')) return;
      planKind(it).open(it);
    });
  });
  $$('[data-check]', V).forEach((b) => b.addEventListener('click', async () => {
    const row = b.closest('.plan-item');
    const val = !row.classList.contains('done');
    await api.post('/api/today/check', { key: b.dataset.check, value: val });
    viewToday();
  }));
  $('#regen').onclick = async () => { await api.post('/api/today/regenerate'); viewToday(); };
  $('#save-start').onclick = async () => { await api.put('/api/settings', { start_date: $('#start-date').value }); toast('Data de início salva. Plano de hoje recalculado.', 'ok'); viewToday(); };
}

/* ------------------------------------------------------------------ TRILHA */
async function viewTrack(trackId) {
  await refreshBoot();
  const tr = trackOf(trackId);
  if (!tr) { location.hash = '#/today'; return; }
  crumbs([{ label: 'Trilhas' }, tr.title]);
  const all = S.boot.exercises.filter((e) => e.track === trackId);
  const companies = [...new Set(all.flatMap((e) => e.companies || []))].sort();
  const f = { level: '', company: '', state: '', q: '' };
  try { Object.assign(f, JSON.parse(sessionStorage.getItem(`onsite.f.${trackId}`) || '{}')); } catch { /* ok */ }
  const pct = tr.total ? Math.round((100 * tr.done) / tr.total) : 0;
  V.innerHTML = `<div class="page">
    <div class="track-head">
      <div><div class="eyebrow">Trilha · ${all.length} exercícios</div><h1>${esc(tr.title)}</h1><p class="lead">${esc(tr.blurb)}</p></div>
      <div style="display:grid;gap:8px"><div class="row" style="justify-content:space-between"><span class="dim" style="font: 500 12px var(--font-ui);letter-spacing: normal;text-transform:none">Concluídos</span><b class="tnum">${tr.done}/${tr.total}</b></div><div class="bar"><i style="width:${pct}%"></i></div></div>
    </div>
    <div class="filters">
      ${['', 'easy', 'medium', 'hard'].map((l) => `<button class="chip ${f.level === l ? 'on' : ''}" data-level="${l}">${l ? LEVEL_PT[l] : 'Todos'}</button>`).join('')}
      <span style="width:12px"></span>
      ${[['', 'Qualquer status'], ['new', 'Novos'], ['tried', 'Tentados'], ['done', 'Feitos']].map(([v, l]) => `<button class="chip ${f.state === v ? 'on' : ''}" data-state="${v}">${l}</button>`).join('')}
      <span style="flex:1"></span>
      <select id="f-company"><option value="">Todas as empresas</option>${companies.map((c) => `<option ${f.company === c ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select>
      <input type="search" id="f-q" placeholder="Buscar título ou tag" value="${esc(f.q)}">
    </div>
    <section class="panel" style="padding:4px 0"><div class="ex-list" id="exlist"></div></section>
  </div>`;
  const draw = () => {
    sessionStorage.setItem(`onsite.f.${trackId}`, JSON.stringify(f));
    const q = f.q.toLowerCase();
    const rows = all.filter((e) => (!f.level || e.level === f.level) && (!f.state || e.state === f.state)
      && (!f.company || (e.companies || []).includes(f.company))
      && (!q || e.title.toLowerCase().includes(q) || (e.tags || []).join(' ').toLowerCase().includes(q)));
    $('#exlist').innerHTML = rows.map((e) => `<a class="ex-row" href="#/ex/${encodeURIComponent(e.id)}">
        <span class="state ${e.state}" title="${{ done: 'Feito', tried: 'Tentado', new: 'Novo' }[e.state]}"></span>
        <div style="min-width:0"><div class="t">${esc(e.title)}</div><div class="tags">${esc((e.tags || []).join(' · '))}</div></div>
        <div>${levelChip(e.level)}</div>
        <div class="cos">${companyChips(e.companies, 3)}</div>
        <div class="min">${e.minutes}m</div></a>`).join('') || '<div class="empty" style="padding:24px">Nenhum exercício com esses filtros.</div>';
  };
  $$('[data-level]', V).forEach((b) => b.onclick = () => { f.level = b.dataset.level; $$('[data-level]', V).forEach((x) => x.classList.toggle('on', x === b)); draw(); });
  $$('[data-state]', V).forEach((b) => b.onclick = () => { f.state = b.dataset.state; $$('[data-state]', V).forEach((x) => x.classList.toggle('on', x === b)); draw(); });
  $('#f-company').onchange = (e) => { f.company = e.target.value; draw(); };
  $('#f-q').oninput = debounce((e) => { f.q = e.target.value; draw(); }, 150);
  draw();
}

/* ------------------------------------------------------------------ EXERCICIO (codigo) */
function problemHead(ex) {
  const tr = trackOf(ex.track);
  return `<div class="problem-head">
    <div class="row">${tr ? `<a class="chip track" href="#/track/${tr.id}">${esc(tr.short)}</a>` : ''}${levelChip(ex.level)}${companyChips(ex.companies, 4)}<span class="dim mono" style="font-size:12px">~${ex.minutes} min</span>${S.lang === 'pt' ? (ex.translated ? '<span class="chip lang-chip" title="Enunciado traduzido. Tabelas, colunas e código continuam em inglês, como na entrevista.">PT</span>' : '<span class="chip" title="Este exercício ainda não tem tradução">EN · sem tradução</span>') : ''}</div>
    <h1>${esc(ex.title)}</h1>
    <div class="dim" style="font-size:12.5px">${esc((ex.tags || []).join(' · '))}</div>
  </div>`;
}

function engineNote(ex) {
  return engineOf(ex.engine).note?.(ex) || '';
}

function studyTab(ex) {
  const n = (ex.study?.guides?.length || 0) + (ex.study?.library?.length || 0);
  return n ? [['study', 'Estudo', ex.study.guides.length || ex.study.library.length]] : [];
}

function renderStudyTab(ex, body) {
  const s = ex.study || { guides: [], library: [] };
  body.innerHTML = `<div class="study-tab">
    ${s.guides.length ? `<p class="dim" style="margin-top:0">Guias que explicam o que este exercício cobra:</p>
    <div class="study-list">${s.guides.map((g) => `<a class="study-row" href="#/guide/${encodeURIComponent(g.id)}" data-guide="${esc(g.id)}" title="Abre aqui mesmo, ao lado do seu código">
      <span class="state ${g.read ? 'done' : ''}"></span>
      <span class="study-row-main"><b>${esc(g.title)}</b><span class="dim">${esc(g.summary)}</span></span>
      <span class="dim mono" style="font-size:12px">${g.minutes} min</span></a>`).join('')}</div>` : ''}
    ${s.library.length ? `<p class="dim" style="margin:${s.guides.length ? '22px' : '0'} 0 8px">Para ir além:</p>
    <div class="study-list">${s.library.map((it) => `<a class="study-row" href="${esc(it.url)}" target="_blank" rel="noopener">
      <span class="lib-kind">${esc(LIB_KIND[it.kind] || it.kind)}</span>
      <span class="study-row-main"><b>${esc(it.title)}</b><span class="dim">${esc(it.why)}</span></span>
      <span class="dim" style="font-size:12px">${it.free ? 'grátis' : 'pago'} ${icon('external', 'ext')}</span></a>`).join('')}</div>` : ''}
  </div>`;
  $$('[data-guide]', body).forEach((a) => a.addEventListener('click', (e) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;  // Ctrl+clique continua abrindo a pagina do guia
    e.preventDefault();
    renderGuideInline(ex, a.dataset.guide, body);
  }));
}

/** Guia lido dentro da aba Estudo do exercicio: o editor e o codigo ficam onde estao. */
async function renderGuideInline(ex, gid, body) {
  body.innerHTML = `<div class="empty">${spinner('Abrindo guia...')}</div>`;
  let g;
  try { g = await api.get(`/api/guide/${encodeURIComponent(gid)}`); } catch (e) { body.innerHTML = `<pre class="out err">${esc(e.message)}</pre>`; return; }
  if (!body.isConnected) return;
  const box = (title, list, cls) => (list.length ? `<div class="guide-box ${cls}"><h2>${title}</h2><ul>${list.map((t) => `<li>${t}</li>`).join('')}</ul></div>` : '');
  const back = `<button class="btn ghost sm" data-back>${icon('left')}<span>Voltar ao estudo do exercício</span></button>`;
  body.innerHTML = `<div class="guide-inline">
    <div class="guide-inline-bar">${back}<a class="btn ghost sm" href="#/guide/${encodeURIComponent(g.id)}" title="Abre o guia inteiro, com os exemplos para rodar">Página completa ${icon('external', 'ext')}</a></div>
    <span class="dim guide-inline-meta">${esc(g.track_title)} · ${g.minutes} min de leitura</span>
    <h2 class="guide-inline-title">${esc(g.title)}</h2>
    <p class="dim">${esc(g.summary)}</p>
    <div class="md">${g.body_html}</div>
    ${g.examples.length ? `<h3>Exemplos</h3>${g.examples.map((x) => `<div class="md"><p><b>${esc(x.title)}</b></p><pre><code class="language-${engineOf(x.engine).monaco}">${esc(x.code)}</code></pre></div>`).join('')}` : ''}
    <div class="guide-boxes">${box('Leve para a entrevista', g.takeaways, '')}${box('Pegadinhas', g.pitfalls, 'warn')}</div>
    <div class="guide-inline-foot"><button class="btn sm ${g.read ? '' : 'primary'}" data-read>${icon('check')}<span>${g.read ? 'Lido' : 'Marcar como lido'}</span></button>${back}</div>
  </div>`;
  body.scrollTop = 0;
  colorize(body);
  $$('[data-back]', body).forEach((b) => { b.onclick = () => { renderStudyTab(ex, body); body.scrollTop = 0; }; });
  $('[data-read]', body).onclick = async (e) => {
    const b = e.currentTarget;
    await api.post(`/api/guide/${encodeURIComponent(g.id)}/read`);
    b.classList.remove('primary');
    $('span', b).textContent = 'Lido';
    const item = ex.study?.guides?.find((x) => x.id === g.id);
    if (item) item.read = true;
    refreshBoot().catch(() => {});
    refreshHud().catch(() => {});
  };
}
const LIB_KIND = { docs: 'Docs', book: 'Livro', paper: 'Paper', course: 'Curso', practice: 'Prática', video: 'Vídeo', article: 'Artigo', guide: 'Guia', tool: 'Ferramenta' };

function renderProblemTab(ex, tab, body) {
  if (tab === 'study') { renderStudyTab(ex, body); return; }
  if (tab === 'prompt') {
    body.innerHTML = `<div class="md">${ex.prompt_html}</div>${engineNote(ex)}${ex.setup ? `<details style="margin-top:12px"><summary class="dim" style="cursor:pointer">Setup do exercício (roda antes do seu código)</summary><div class="md"><pre><code class="language-sql">${esc(ex.setup)}</code></pre></div></details>` : ''}`;
    colorize(body);
  }
  if (tab === 'tables') {
    body.innerHTML = ex.tables.map((t) => `<div class="schema-card" data-t="${t.name}">
      <header><b>${t.name}</b><span class="chip">${esc(t.domain)}</span><span class="dim tnum">${t.rows.toLocaleString('pt-BR')} linhas · clique p/ amostra</span></header>
      <div class="dim" style="padding:0 12px 8px;font-size:12.5px">${esc(t.description)}</div>
      <div class="cols">${t.columns.map((c) => `<span class="col">${c.name}<i>${c.type}</i></span>`).join('')}</div>
      <div class="sample" hidden></div></div>`).join('') || '<div class="empty">Este exercício não usa tabelas do catálogo.</div>';
    $$('.schema-card header', body).forEach((h) => h.onclick = async () => {
      const card = h.parentElement;
      const box = $('.sample', card);
      if (!box.hidden) { box.hidden = true; return; }
      box.hidden = false;
      box.innerHTML = `<div style="padding:10px">${spinner()}</div>`;
      const data = await api.get(`/api/table/${card.dataset.t}?limit=8`);
      box.innerHTML = renderTable(data, { meta: false });
    });
  }
  if (tab === 'hints') {
    const shown = S.hintsShown?.[ex.id] || 0;
    body.innerHTML = ex.hints.length ? `${ex.hints.slice(0, shown).map((hh, i) => `<div class="hint"><b>Dica ${i + 1}</b><div class="md">${hh}</div></div>`).join('')}
      ${shown < ex.hints.length ? `<button class="btn" id="more-hint">${icon('bulb')} Mostrar dica ${shown + 1} de ${ex.hints.length}</button>` : '<p class="dim">Sem mais dicas. A próxima é a solução.</p>'}` : '<div class="empty">Sem dicas para este exercício.</div>';
    const b = $('#more-hint', body);
    if (b) b.onclick = () => { S.hintsShown = { ...(S.hintsShown || {}), [ex.id]: shown + 1 }; renderProblemTab(ex, 'hints', body); };
  }
  if (tab === 'solution') {
    if (!S.solutions?.[ex.id]) {
      body.innerHTML = `<div class="reveal">${icon('eye').replace('<svg', '<svg style="width:28px;height:28px;color:var(--accent)"')}
        <div><b>Tente mais um pouco antes.</b><br><span class="dim">Ver a solução não desmarca o exercício, mas fica registrado.</span></div>
        <button class="btn primary" id="reveal">Ver solução</button></div>`;
      $('#reveal', body).onclick = async () => {
        S.solutions = { ...(S.solutions || {}), [ex.id]: await api.get(`/api/exercise/${encodeURIComponent(ex.id)}/solution`) };
        renderProblemTab(ex, 'solution', body);
      };
      return;
    }
    const sol = S.solutions[ex.id];
    const lang = engineOf(ex.engine).monaco;
    body.innerHTML = `<div class="md"><div class="row" style="justify-content:space-between"><h3>Solução de referência</h3><button class="btn sm" id="use-sol">${icon('copy')} Copiar para o editor</button></div>
      <pre><code class="language-${lang}">${esc(sol.solution)}</code></pre>
      ${sol.explain_html ? `<h3>Como pensar</h3>${sol.explain_html}` : ''}</div>`;
    colorize(body);
    $('#use-sol', body).onclick = () => { S.editor?.setValue(sol.solution); toast('Solução copiada para o editor.'); };
  }
}

function problemPane(ex, tabs) {
  return `<section class="pane problem">${problemHead(ex)}
    <div class="tabs" id="ptabs">${tabs.map(([k, label, n], i) => `<button class="tab ${i === 0 ? 'on' : ''}" data-t="${k}">${label}${n != null ? `<span class="n">${n}</span>` : ''}</button>`).join('')}</div>
    <div class="problem-body" id="pbody"></div></section>`;
}
function wireTabs(container, onTab) {
  $$('.tab', container).forEach((b) => b.onclick = () => { $$('.tab', container).forEach((x) => x.classList.toggle('on', x === b)); onTab(b.dataset.t || b.dataset.c); });
}

function consoleHtml(engine) {
  return `<div class="console"><div class="tabs" id="ctabs">
      <button class="tab on" data-c="result">Resultado</button><button class="tab" data-c="output">Saída</button>
      <button class="tab" data-c="check">Verificação</button>${engineOf(engine).planTab ? '<button class="tab" data-c="plan">Plano</button>' : ''}
      <span class="console-status" id="cstat"></span></div>
    <div class="console-body" id="cbody"></div></div>`;
}

function makeConsole(engine) {
  const state = { result: '<div class="empty"><span>Nada executado ainda.</span><span><span class="kbd">Ctrl ↵</span> executa · <span class="kbd">Ctrl ⇧ ↵</span> verifica</span></div>', output: '<div class="empty">Sem saída (print / show aparecem aqui).</div>', check: '<div class="empty">Clique em Verificar para corrigir.</div>', plan: '<div class="empty">Execute para ver o plano físico (explain formatted).</div>', cur: 'result' };
  const show = (tab) => {
    state.cur = tab;
    $$('#ctabs .tab').forEach((b) => b.classList.toggle('on', b.dataset.c === tab));
    const body = $('#cbody');
    if (body) body.innerHTML = state[tab];
  };
  wireTabs($('#ctabs'), show);
  show('result');
  return { state, show, set(tab, html, focus = false) { state[tab] = html; if (focus || state.cur === tab) show(tab); }, status(txt) { const s = $('#cstat'); if (s) s.innerHTML = txt; } };
}

/** Botao que abre o painel de IA com uma tarefa (ai.js cuida do clique). ``from`` pega o contexto do estado da tela. */
function aiButton(task, title, { from = '', payload = {} } = {}) {
  return `<div class="ai-inline"><button class="btn sm" data-ai-task="${task}" data-ai-title="${esc(title)}" data-ai-from="${from}" data-ai-payload='${esc(JSON.stringify(payload))}'>${icon('study')} ${esc(title)}</button></div>`;
}

function verdictHtml(res, engine) {
  const pass = !!res.passed;
  let html = `<div class="verdict ${pass ? 'pass' : 'fail'}"><span class="icon">${icon(pass ? 'check' : 'x')}</span><div>
    <b>${pass ? 'Aprovado' : 'Ainda não'}</b>${res.ms != null ? ` <span class="dim mono" style="font-size:12px">${fmtMs(res.ms)}</span>` : ''}
    ${res.reason ? `<p>${esc(res.reason)}</p>` : pass ? '<p>Resultado igual ao da solução de referência.</p>' : ''}
    ${(res.warnings || []).map((w) => `<p class="dim">${esc(w)}</p>`).join('')}</div></div>`;
  if (res.tests && res.tests.length) {
    html += `<div class="tests">${res.tests.map((t) => `<div class="test"><div class="row"><span class="state ${t.passed ? 'done' : ''}" style="${t.passed ? '' : 'border-color:var(--bad)'}"></span><b style="font-weight:600">${esc(t.name)}</b><span class="dim mono" style="margin-left:auto;font-size:11px">${t.ms ?? ''} ms</span></div>${t.message ? `<pre>${esc(t.message)}</pre>` : ''}</div>`).join('')}</div>`;
  }
  if (!pass && !res.plan_failed && res.expected && res.got) {
    html += `<div class="compare" style="margin-top:12px"><div><h4>Esperado (${res.expected.row_count} linhas)</h4>${renderTable(res.expected, { meta: false, maxHeight: '260px' })}</div>
      <div><h4>Seu resultado (${res.got.row_count} linhas)</h4>${renderTable(res.got, { meta: false, maxHeight: '260px' })}</div></div>`;
  }
  if (res.stdout) html += `<h4 class="dim" style="font: 500 12px var(--font-ui);letter-spacing: normal;text-transform:none;margin:14px 0 6px">Saída</h4><pre class="out">${esc(res.stdout)}</pre>`;
  return html;
}

function sparkWaitHtml() {
  const sp = S.status?.spark || {};
  if (sp.state === 'error') return `<pre class="out err">${esc(sp.error || 'Spark com erro.')}</pre>`;
  return `<div class="warmup">${spinner(sp.state === 'starting' ? `Ligando o Spark local (JVM + Delta)... ${Math.round(sp.elapsed || 0)}s` : 'Executando no Spark...')}
    <span class="dim" style="font-size:12.5px">${sp.state === 'starting' ? 'A primeira subida leva uns 30 segundos. Depois cada execução leva menos de 1s.' : 'Jobs pequenos levam de 0,5 a 3 segundos.'}</span></div>`;
}

async function runEngine({ engine, code, id, cons, buttons }) {
  buttons.forEach((b) => { b.disabled = true; });
  cons.set('result', waitHtml(engine, 'Executando...'), true);
  const wait = engineOf(engine).heavy ? setInterval(() => cons.state.cur === 'result' && cons.set('result', waitHtml(engine, 'Executando...')), 1000) : null;
  try {
    const res = await api.post('/api/run', { id, engine, code });
    S.lastRun = { engine, code, result: res };
    let main;
    if (!res.ok) main = `<pre class="out err">${esc(res.error)}</pre>${aiButton('playground.explain', 'Explicar o erro com IA', { from: 'lastRun' })}`;
    else if (res.result) main = renderTable(res.result, { ms: res.ms });
    else if (res.text) main = `<pre class="out">${esc(res.text)}</pre>`;
    else main = `<div class="empty">${esc(res.notice || 'Executado.')}${res.ms != null ? ` <span class="mono">(${fmtMs(res.ms)})</span>` : ''}</div>`;
    if (res.notice && res.result) main = `<p class="dim" style="margin:0 0 8px">${esc(res.notice)}</p>${main}`;
    cons.set('output', res.stdout ? `<pre class="out">${esc(res.stdout)}</pre>` : '<div class="empty">Sem saída.</div>');
    if (res.plan) cons.set('plan', `<pre class="out">${esc(res.plan)}</pre>`);
    const onlyStdout = res.ok && !res.result && !res.text && res.stdout;
    cons.set('result', main, !onlyStdout);
    if (onlyStdout) cons.show('output');
    cons.status(res.ok ? `ok · ${fmtMs(res.ms)}` : 'erro');
  } catch (e) {
    cons.set('result', `<pre class="out err">${esc(e.message)}</pre>`, true);
  } finally {
    clearInterval(wait);
    buttons.forEach((b) => { b.disabled = false; });
  }
}

/** Tela do exercicio. Com ``review``, e uma revisao espacada: o editor comeca do codigo inicial (o rascunho antigo
 * fica guardado ate voce digitar) para refazer sem olhar. */
async function viewExercise(rawId, { review = false } = {}) {
  const id = decodeURIComponent(rawId);
  const ex = await api.get(`/api/exercise/${encodeURIComponent(id)}`);
  if (!S.boot) await refreshBoot();
  const tr = trackOf(ex.track);
  crumbs([{ label: tr?.title || ex.track, href: `#/track/${ex.track}` }, review ? `Revisão · ${ex.title}` : ex.title]);
  markNav();
  if (!engineOf(ex.engine).executes) return viewTextExercise(ex);
  V.classList.add('full');
  const tabs = [['prompt', 'Enunciado'], ...(ex.tables.length ? [['tables', 'Tabelas', ex.tables.length]] : []), ['hints', 'Dicas', ex.hints.length], ...studyTab(ex), ['solution', 'Solução']];
  V.innerHTML = `<div class="ex-layout" id="exl">${problemPane(ex, tabs)}<div class="gutter" id="gut"></div>
    <section class="pane ide" id="ide">
      <div class="toolbar">
        ${engineBadge(ex.engine)}
        <span class="state ${ex.state}" id="ex-state"></span><span class="dim" id="ex-state-l" style="font-size:12.5px">${{ done: 'Feito', tried: `${ex.attempts} tentativa(s)`, new: 'Novo' }[ex.state]}</span>
        <span class="spacer"></span>
        ${ex.prev ? `<a class="btn ghost sm" href="#/ex/${encodeURIComponent(ex.prev)}" title="Anterior">${icon('left')}</a>` : ''}${ex.next ? `<a class="btn ghost sm" href="#/ex/${encodeURIComponent(ex.next)}" title="Próximo">${icon('right')}</a>` : ''}
        <button class="btn ghost sm" id="b-reset" title="Voltar ao código inicial" aria-label="Voltar ao código inicial">${icon('reset')}</button>
        <button class="btn sm" id="b-timer" title="Cronômetro com o tempo de entrevista">${icon('mocks')} ${ex.minutes}m</button>
        <button class="btn sm" data-ai-task="exercise.hint" data-ai-title="Dica" data-ai-from="editor" data-ai-payload='${esc(JSON.stringify({ exercise_id: ex.id }))}' title="Dica da IA sem entregar a solução">${icon('study')}<span class="lbl">Dica IA</span></button>
        <button class="btn" id="b-run" title="Executar (Ctrl+Enter)">${icon('play')}<span class="lbl">Executar</span></button>
        <button class="btn primary" id="b-check" title="Verificar (Ctrl+Shift+Enter)">${icon('check')}<span class="lbl">Verificar</span></button>
      </div>
      <div class="editor-host" id="editor"></div>
      <div class="gutter h" id="gut2"></div>
      ${consoleHtml(ex.engine)}
    </section></div>`;
  const pbody = $('#pbody');
  wireTabs($('#ptabs'), (t) => renderProblemTab(ex, t, pbody));
  renderProblemTab(ex, 'prompt', pbody);
  S.onLang = () => relocalize(ex, (t) => renderProblemTab(ex, t, pbody));
  onCleanup(() => { S.onLang = null; });
  makeResizable($('#gut'), $('#exl'), '--left', 'x', 0.22, 0.7);
  makeResizable($('#gut2'), $('#ide'), '--console', 'y', 0.15, 0.75);
  const cons = makeConsole(ex.engine);
  const putDraft = debounce((code) => api.put(`/api/exercise/${encodeURIComponent(ex.id)}/draft`, { code }).catch(() => {}), 700);
  const saveDraft = (code) => { S.drafts[ex.id] = code; putDraft(code); };  // a volta do guia nao espera o servidor
  const btnRun = $('#b-run');
  const btnCheck = $('#b-check');
  const run = () => runEngine({ engine: ex.engine, code: S.editor.getValue(), id: ex.id, cons, buttons: [btnRun, btnCheck] });
  const check = async () => {
    btnRun.disabled = btnCheck.disabled = true;
    cons.set('check', waitHtml(ex.engine, 'Corrigindo...'), true);
    try {
      const code = S.editor.getValue();
      const res = await api.post('/api/check', { id: ex.id, code });
      S.lastCheck = { exercise_id: ex.id, code, result: res };
      cons.set('check', verdictHtml(res, ex.engine) + (res.passed
        ? aiButton('exercise.review_code', 'Revisar meu código com IA', { from: 'editor', payload: { exercise_id: ex.id } })
        : aiButton('exercise.explain_error', 'Explicar o erro com IA', { from: 'lastCheck' })), true);
      cons.status(res.passed ? '<span style="color:var(--ok)">aprovado</span>' : '<span style="color:var(--bad)">reprovado</span>');
      $('#ex-state').className = `state ${res.passed ? 'done' : ex.state === 'done' ? 'done' : 'tried'}`;
      if (res.passed) {
        toast(`<b style="color:var(--ok)">Aprovado.</b> ${esc(ex.title)}`, 'ok');
        $('#ex-state-l').textContent = 'Feito';
        ex.state = 'done';
        refreshBoot();
        refreshHud();
      }
    } catch (e) {
      cons.set('check', `<pre class="out err">${esc(e.message)}</pre>`, true);
    } finally { btnRun.disabled = btnCheck.disabled = false; }
  };
  S.editor = await createEditor($('#editor'), { value: review ? ex.starter : (S.drafts[ex.id] ?? ex.draft ?? ex.starter), engine: ex.engine, onChange: saveDraft, onRun: run, onCheck: check });
  if (!S.editor) return;
  onCleanup(() => { S.editor?.dispose(); S.editor = null; });
  btnRun.onclick = run;
  btnCheck.onclick = check;
  $('#b-reset').onclick = async () => { S.editor.setValue(ex.starter); await api.del(`/api/exercise/${encodeURIComponent(ex.id)}/draft`); toast('Código inicial restaurado.'); };
  $('#b-timer').onclick = () => Timer.start(ex.minutes * 60, ex.title.slice(0, 24));
  const keys = (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && !e.target.closest('.monaco-editor, textarea')) { e.preventDefault(); (e.shiftKey ? check : run)(); } };
  window.addEventListener('keydown', keys);
  onCleanup(() => window.removeEventListener('keydown', keys));
  const eng = engineOf(ex.engine);
  if (eng.heavy && !eng.ready()) cons.status(`${eng.label} ligando...`);
  if (review) {
    cons.status('Revisão: refaça sem olhar a solução');
    toast('<b>Revisão espaçada.</b> O editor começou do zero; tente resolver sem abrir a solução.');
  }
  S.editor.focus();
}

/* ------------------------------------------------------------------ EXERCICIO (texto: design, comportamental, modelagem conceitual) */
/* Feedback de entrevistador (studio/reviewers.py): veredito, rubrica item a item, lacunas e follow-ups. */
const VERDICT = { strong_hire: ['Strong hire', 'var(--ok)'], hire: ['Hire', 'var(--ok)'], lean_hire: ['Lean hire', 'var(--medium)'], lean_no_hire: ['Lean no hire', 'var(--bad)'], no_hire: ['No hire', 'var(--bad)'] };
const MET = { yes: ['Cobriu', 'var(--ok)', 'check'], partial: ['Parcial', 'var(--medium)', 'eye'], no: ['Faltou', 'var(--bad)', 'x'] };
function reviewHtml(last, stale) {
  const r = last.review;
  const [verdict, color] = VERDICT[r.verdict] || [r.verdict, 'var(--text)'];
  const list = (title, items) => (items?.length ? `<h3>${title}</h3><ul>${items.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : '');
  return `<div class="md">
    <div class="row" style="justify-content:space-between;align-items:baseline"><h3 style="margin:0;color:${color}">${esc(verdict)} · ${r.score}/5</h3><span class="dim" style="font-size:12px">${esc(last.model)} · ${esc(ago(last.ts))}</span></div>
    ${stale ? '<p class="dim" style="font-size:12.5px">Sua resposta mudou depois deste feedback. Peça de novo para avaliar a versão atual.</p>' : ''}
    <p>${esc(r.summary)}</p>
    <h3>Rubrica</h3><div class="rubric">${r.rubric.map((it) => { const [label, c, ic] = MET[it.met] || MET.no; return `<div style="display:grid;grid-template-columns:auto 1fr;gap:8px;padding:6px 0"><span title="${label}" style="color:${c}">${icon(ic)}</span><div><b style="font-weight:600">${esc(it.item)}</b><div class="dim" style="font-size:12.5px">${esc(it.comment)}</div></div></div>`; }).join('')}</div>
    ${list('Pontos fortes', r.strengths)}${list('O que faltou', r.missing)}${list('Perguntas de follow-up (treine a resposta)', r.follow_ups)}${list('Próximos passos', r.next_steps)}
  </div>`;
}

async function viewTextExercise(ex) {
  V.classList.add('full');
  const w = ex.writeup || {};
  const state = { content: S.drafts[`w:${ex.id}`] ?? w.content ?? ex.template ?? '', rubric: new Set(w.rubric || []), score: w.self_score || null, done: !!w.done, mode: 'edit', tab: 'prompt', poll: null };
  const tabs = [['prompt', 'Enunciado'], ['rubric', 'Rubrica', ex.rubric.length], ['hints', 'Dicas', ex.hints.length], ...studyTab(ex), ['feedback', 'Feedback'], ['solution', 'Resposta modelo']];
  V.innerHTML = `<div class="ex-layout" id="exl">${problemPane(ex, tabs)}<div class="gutter" id="gut"></div>
    <section class="pane" id="ide" style="display:grid;grid-template-rows:auto minmax(0,1fr) auto">
      <div class="toolbar">
        <span class="engine-badge">${ex.track === 'behavioral' ? 'STAR' : 'Design doc'}</span>
        <button class="btn sm" id="b-mode">${icon('eye')}<span class="lbl">Preview</span></button>
        <span class="spacer"></span>
        <span class="dim mono" id="saved" style="font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0"></span>
        ${ex.prev ? `<a class="btn ghost sm" href="#/ex/${encodeURIComponent(ex.prev)}">${icon('left')}</a>` : ''}${ex.next ? `<a class="btn ghost sm" href="#/ex/${encodeURIComponent(ex.next)}">${icon('right')}</a>` : ''}
        <button class="btn sm" id="b-timer">${icon('mocks')} ${ex.minutes} min</button>
        <button class="btn sm" id="b-review" title="Feedback de entrevistador pelo Codex (1 a 3 min)">${icon('study')}<span class="lbl">Pedir feedback</span></button>
        <button class="btn primary" id="b-done" title="Marcar como feito">${icon('check')}<span class="lbl">${state.done ? 'Feito' : 'Marcar como feito'}</span></button>
      </div>
      <div style="position:relative;min-height:0"><div class="editor-host" id="editor" style="position:absolute;inset:0"></div><div class="preview md" id="preview" hidden style="position:absolute;inset:0"></div></div>
      <div class="toolbar" style="border-top:1px solid var(--border);border-bottom:0">
        <span class="dim" style="font: 500 12px var(--font-ui);letter-spacing: normal;text-transform:none">Autoavaliação</span>
        <div class="score">${[1, 2, 3, 4, 5].map((n) => `<button data-s="${n}" class="${state.score === n ? 'on' : ''}">${n}</button>`).join('')}</div>
        <span class="dim" id="rub-count" style="font-size:12.5px"></span>
        <span class="dim fill-note" style="font-size:12px">${ex.track === 'behavioral' ? 'Depois de escrever, conte a história em voz alta, em inglês, em 2 minutos.' : 'Compare com a rubrica antes de abrir a resposta modelo.'}</span>
      </div>
    </section></div>`;
  const pbody = $('#pbody');
  const save = debounce(async () => {
    await api.put(`/api/writeup/${encodeURIComponent(ex.id)}`, { content: state.content, rubric: [...state.rubric], self_score: state.score, done: state.done });
    $('#saved').textContent = `salvo ${new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}`;
  }, 900);
  const rubCount = () => { $('#rub-count').textContent = `rubrica ${state.rubric.size}/${ex.rubric.length}`; };
  const feedbackUrl = `/api/writeup/${encodeURIComponent(ex.id)}/review`;
  const renderFeedback = async () => {
    clearTimeout(state.poll);
    const st = await api.get(feedbackUrl);
    if (state.tab !== 'feedback') return;
    if (st.status === 'running') {
      pbody.innerHTML = `<div class="warmup">${spinner(`O entrevistador está lendo sua resposta... ${Math.round(Date.now() / 1000 - st.started)}s`)}<span class="dim" style="font-size:12.5px">${esc(st.reviewer)}. Leva de 1 a 3 minutos; pode continuar escrevendo.</span></div>`;
      state.poll = setTimeout(renderFeedback, 3000);
      return;
    }
    const error = st.status === 'error' ? `<pre class="out err">${esc(st.error)}</pre>` : '';
    if (st.last) { pbody.innerHTML = error + reviewHtml(st.last, st.stale); return; }
    pbody.innerHTML = `${error}<div class="reveal">${icon('study').replace('<svg', '<svg style="width:28px;height:28px;color:var(--accent)"')}<div><b>Feedback de entrevistador</b><br><span class="dim">${st.available ? `Escreva sua resposta e clique em <b>Pedir feedback</b>. ${esc(st.reviewer)} avalia cada item da rubrica, aponta o que faltou e faz perguntas de follow-up.` : esc(st.reviewer)}</span></div></div>`;
  };
  onCleanup(() => clearTimeout(state.poll));
  const renderTab = (t) => {
    state.tab = t;
    if (t === 'feedback') { renderFeedback(); return; }
    if (t === 'rubric') {
      pbody.innerHTML = `<p class="dim" style="margin-top:0">O que o entrevistador procura. Marque o que a sua resposta cobre.</p><div class="rubric">${ex.rubric.map((r, i) => `<label class="${state.rubric.has(i) ? 'on' : ''}"><input type="checkbox" data-i="${i}" ${state.rubric.has(i) ? 'checked' : ''}><span>${esc(r)}</span></label>`).join('')}</div>`;
      $$('input', pbody).forEach((cb) => cb.onchange = () => { const i = +cb.dataset.i; cb.checked ? state.rubric.add(i) : state.rubric.delete(i); cb.parentElement.classList.toggle('on', cb.checked); rubCount(); save(); });
      return;
    }
    if (t === 'solution') {
      if (!S.solutions?.[ex.id]) {
        pbody.innerHTML = `<div class="reveal">${icon('eye').replace('<svg', '<svg style="width:28px;height:28px;color:var(--accent)"')}<div><b>Escreva a sua versão primeiro.</b><br><span class="dim">A resposta modelo é um exemplo forte, não a única resposta certa.</span></div><button class="btn primary" id="reveal">Ver resposta modelo</button></div>`;
        $('#reveal', pbody).onclick = async () => { S.solutions = { ...(S.solutions || {}), [ex.id]: await api.get(`/api/exercise/${encodeURIComponent(ex.id)}/solution`) }; renderTab('solution'); };
        return;
      }
      const sol = S.solutions[ex.id];
      pbody.innerHTML = `<div class="md">${sol.reference_html}${sol.explain_html ? `<hr style="border-color:var(--border)"><h3>O que estão avaliando</h3>${sol.explain_html}` : ''}</div>`;
      colorize(pbody);
      return;
    }
    renderProblemTab(ex, t, pbody);
  };
  wireTabs($('#ptabs'), renderTab);
  renderTab('prompt');
  S.onLang = () => relocalize(ex, renderTab);
  onCleanup(() => { S.onLang = null; });
  rubCount();
  makeResizable($('#gut'), $('#exl'), '--left', 'x', 0.22, 0.7);
  S.editor = await createEditor($('#editor'), { value: state.content, engine: 'text', onChange: (v) => { state.content = v; S.drafts[`w:${ex.id}`] = v; save(); } });
  if (!S.editor) return;
  onCleanup(() => { S.editor?.dispose(); S.editor = null; });
  $('#b-mode').onclick = () => {
    state.mode = state.mode === 'edit' ? 'preview' : 'edit';
    const pv = $('#preview');
    pv.hidden = state.mode === 'edit';
    $('#editor').style.visibility = state.mode === 'edit' ? 'visible' : 'hidden';
    if (state.mode === 'preview') { pv.innerHTML = window.marked ? window.marked.parse(state.content) : `<pre>${esc(state.content)}</pre>`; colorize(pv); }
    $('#b-mode').innerHTML = state.mode === 'edit' ? `${icon('eye')}<span class="lbl">Preview</span>` : `${icon('reset')}<span class="lbl">Editar</span>`;
  };
  $$('.score button').forEach((b) => b.onclick = () => { state.score = +b.dataset.s; $$('.score button').forEach((x) => x.classList.toggle('on', x === b)); save(); });
  $('#b-timer').onclick = () => Timer.start(ex.minutes * 60, ex.title.slice(0, 24));
  $('#b-review').onclick = async () => {
    try {
      await api.put(`/api/writeup/${encodeURIComponent(ex.id)}`, { content: state.content, rubric: [...state.rubric], self_score: state.score, done: state.done });
      await api.post(feedbackUrl, { content: state.content });
      $('#ptabs [data-t="feedback"]').click();
    } catch (e) { toast(esc(e.message), 'err'); }
  };
  $('#b-done').onclick = async () => {
    state.done = !state.done;
    $('#b-done span').textContent = state.done ? 'Feito' : 'Marcar como feito';
    save();
    if (state.done) { toast(`<b style="color:var(--ok)">Registrado.</b> ${esc(ex.title)}`, 'ok'); setTimeout(() => { refreshBoot(); refreshHud(); }, 1200); }
  };
}

/* ------------------------------------------------------------------ PLAYGROUND */
const PLAY_DEFAULTS = {
  sql: '-- DuckDB em memória com todas as tabelas mockadas (veja a aba Dados)\nSELECT city, status, COUNT(*) AS trips, ROUND(AVG(fare), 2) AS avg_fare\nFROM trips\nGROUP BY ALL\nORDER BY city, trips DESC;\n',
  python: '# Python 3.12, biblioteca padrão\nfrom collections import Counter\n\nwords = "spark sql spark python sql spark".split()\nprint(Counter(words).most_common(2))\n',
  spark: '# spark, F, W, T e todas as tabelas como DataFrames\nresult = (\n    trips.filter(F.col("status") == "completed")\n    .groupBy("city")\n    .agg(F.count("*").alias("trips"), F.round(F.avg("fare"), 2).alias("avg_fare"))\n    .orderBy(F.desc("trips"))\n)\n',
};
async function viewPlayground() {
  crumbs(['Playground']);
  V.classList.add('full');
  let engine = 'sql';
  try { engine = localStorage.getItem('onsite.play.engine') || 'sql'; } catch { /* ok */ }
  const getCode = (e) => { try { return localStorage.getItem(`onsite.play.${e}`) || PLAY_DEFAULTS[e]; } catch { return PLAY_DEFAULTS[e]; } };
  const draw = async () => {
    S.editor?.dispose();
    V.innerHTML = `<section class="pane ide" id="ide" style="height:100%">
      <div class="toolbar">
        ${Object.keys(ENGINES).filter((e) => ENGINES[e].executes).map((e) => `<button class="chip ${e === engine ? 'on' : ''}" data-e="${e}" aria-pressed="${e === engine}" title="${ENGINE_LABEL[e]}">${engineBadge(e)}</button>`).join('')}
        <span class="spacer"></span>
        <button class="btn ghost sm" id="b-reset" title="Restaurar exemplo" aria-label="Restaurar exemplo">${icon('reset')}</button>
        <button class="btn" id="b-run" title="Executar (Ctrl+Enter)">${icon('play')}<span class="lbl">Executar</span></button>
      </div>
      <div class="editor-host" id="editor"></div><div class="gutter h" id="gut2"></div>${consoleHtml(engine)}</section>`;
    makeResizable($('#gut2'), $('#ide'), '--console', 'y', 0.15, 0.8);
    const cons = makeConsole(engine);
    const run = () => runEngine({ engine, code: S.editor.getValue(), cons, buttons: [$('#b-run')] });
    S.editor = await createEditor($('#editor'), { value: getCode(engine), engine, onRun: run, onChange: debounce((v) => { try { localStorage.setItem(`onsite.play.${engine}`, v); } catch { /* ok */ } }, 400) });
    if (!S.editor) return;
    $('#b-run').onclick = run;
    $('#b-reset').onclick = () => S.editor.setValue(PLAY_DEFAULTS[engine]);
    $$('[data-e]', V).forEach((b) => b.onclick = () => { engine = b.dataset.e; try { localStorage.setItem('onsite.play.engine', engine); } catch { /* ok */ } draw(); });
    S.editor.focus();
  };
  onCleanup(() => { S.editor?.dispose(); S.editor = null; });
  await draw();
}

/* ------------------------------------------------------------------ idioma (EN/PT) */
async function relocalize(ex, renderTab) {
  const fresh = await api.get(`/api/exercise/${encodeURIComponent(ex.id)}`);
  Object.assign(ex, { title: fresh.title, prompt_html: fresh.prompt_html, rubric: fresh.rubric, translated: fresh.translated });
  if (S.solutions) delete S.solutions[ex.id];
  const head = $('.problem-head');
  if (head) head.outerHTML = problemHead(ex);
  const tr = trackOf(ex.track);
  crumbs([{ label: tr?.title || ex.track, href: `#/track/${ex.track}` }, ex.title]);
  renderTab($('#ptabs .tab.on')?.dataset.t || 'prompt');
}
function renderLang() {
  const box = $('#lang');
  box.innerHTML = ['en', 'pt'].map((l) => `<button class="${S.lang === l ? 'on' : ''}" data-l="${l}" aria-pressed="${S.lang === l}" title="${l === 'pt' ? 'Mostrar enunciados em português' : 'Enunciados em inglês, como na entrevista'}">${l.toUpperCase()}</button>`).join('');
  $$('button', box).forEach((b) => b.onclick = async () => {
    if (b.dataset.l === S.lang) return;
    S.lang = b.dataset.l;
    try { localStorage.setItem('onsite.lang', S.lang); } catch { /* sem storage */ }
    renderLang();
    await refreshBoot();
    if (S.onLang) await S.onLang(); else route();
  });
}

/* ------------------------------------------------------------------ roteador */
const ROUTES = [
  [/^#\/today$/, viewToday],
  [/^#\/track\/([\w-]+)$/, viewTrack],
  [/^#\/ex\/(.+)$/, (id) => viewExercise(id)],
  [/^#\/review\/(.+)$/, (id) => viewExercise(id, { review: true })],
  [/^#\/playground$/, viewPlayground],
];
function registerView(re, fn) { ROUTES.push([re, fn]); }

let routing = 0;
async function route() {
  const my = ++routing;
  S.cleanups.splice(0).forEach((fn) => { try { fn(); } catch { /* ok */ } });
  V.classList.remove('full');
  V.scrollTop = 0;
  const hash = location.hash || '#/today';
  const prev = S.lastHash;
  S.lastHash = hash;
  if (/^#\/guide\//.test(hash)) { if (prev && /^#\/(ex|review)\//.test(prev)) S.returnTo = prev; } else S.returnTo = null;  // guia -> guia mantem a volta
  document.body.classList.toggle('focus-mode', /^#\/(ex|review)\//.test(hash) || hash === '#/playground');
  markNav();
  renderMockBar();
  for (const [re, fn] of ROUTES) {
    const m = hash.match(re);
    if (m) {
      try { await fn(...m.slice(1)); } catch (e) {
        if (my === routing) V.innerHTML = `<div class="page"><div class="panel"><h2>Algo deu errado</h2><pre class="out err">${esc(e.message)}</pre><p class="dim">O servidor está rodando? (start.ps1)</p></div></div>`;
      }
      return;
    }
  }
  location.hash = '#/today';
}

async function boot() {
  S.mock = loadMock();
  try { await refreshBoot(); } catch (e) {
    V.innerHTML = `<div class="page"><div class="panel hud-frame"><h2>Servidor fora do ar</h2><p class="lead">Não consegui falar com a API do delta. Rode <code>start.ps1</code> na pasta spark-lab e recarregue.</p><pre class="out err">${esc(e.message)}</pre></div></div>`;
    return;
  }
  if (S.boot.content_errors?.length) console.warn('Erros de conteúdo:', S.boot.content_errors);
  renderLang();
  pollStatus();
  refreshHud();
  window.addEventListener('hashchange', route);
  loadMonaco();
  route();
}

/* ------------------------------------------------------------------ App API (usada por views.js) */
window.App = {
  LIB_KIND, renderStudyTab,
  $, $$, esc, api, S, V, icon, toast, crumbs, levelChip, companyChips, trackOf, exIndex, fmtMs, ago, debounce, spinner, ring,
  renderTable, createEditor, colorize, makeResizable, Timer, registerView, onCleanup, refreshBoot, refreshHud, saveMock,
  renderMockBar, LEVEL_PT, ENGINE_LABEL, ENGINES, engineOf, consoleHtml, makeConsole, runEngine,
};
document.addEventListener('DOMContentLoaded', () => setTimeout(boot, 0));
