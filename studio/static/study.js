/* delta - area de Estudo: guias por trilha, leitura com exemplos rodaveis e biblioteca curada. */
'use strict';
(() => {
  const A = window.App;
  const { $, $$, esc, api, icon } = A;
  const V = A.V;
  const TRACK_ICON = { sql: 'sql', python: 'python', spark: 'spark', etl: 'etl', modeling: 'modeling', streaming: 'mocks', design: 'design', behavioral: 'behavioral' };

  function errorPanel(e) {
    V.innerHTML = `<div class="page"><section class="panel"><h2>Não consegui carregar</h2><pre class="out err">${esc(e.message)}</pre></section></div>`;
  }

  function studyTabs(active) {
    return `<nav class="seg-tabs" aria-label="Estudo">
      <a class="${active === 'guides' ? 'on' : ''}" href="#/study">Guias</a>
      <a class="${active === 'library' ? 'on' : ''}" href="#/study/library">Biblioteca</a>
    </nav>`;
  }

  /* ---------------------------------------------------------------- indice de guias */
  async function viewStudy() {
    A.crumbs(['Estudo']);
    V.innerHTML = `<div class="page">${A.spinner('Carregando guias...')}</div>`;
    let data;
    try { data = await api.get('/api/guides'); } catch (e) { errorPanel(e); return; }
    const all = data.tracks.flatMap((t) => t.guides.map((g) => ({ ...g, track: t.id, trackTitle: t.title })));
    const next = all.find((g) => !g.read);
    const pct = data.total ? Math.round((100 * data.read) / data.total) : 0;
    V.innerHTML = `<div class="page">
      <div class="row" style="justify-content:space-between;align-items:flex-end;gap:24px">
        <div style="display:grid;gap:6px">
          <span class="dim" style="font-size:13px">${data.total} guias · ${data.library} recursos na biblioteca</span>
          <h1>Estudo</h1>
          <p class="lead">Teoria em português, com exemplos que rodam aqui mesmo nos dados do app. Cada guia aponta os exercícios que praticam o assunto.</p>
        </div>
        ${studyTabs('guides')}
      </div>
      <div class="grid-2">
        <div class="stack">
          ${data.tracks.map((t) => `<section class="panel study-track">
            <div class="panel-head"><h2 class="row" style="gap:10px">${icon(TRACK_ICON[t.id] || 'study', 'track-ic')}${esc(t.title)}</h2>
              <span class="dim mono" style="font-size:12px">${t.guides.filter((g) => g.read).length}/${t.guides.length} lidos</span></div>
            <div class="study-list">${t.guides.map((g) => `<a class="study-row" href="#/guide/${encodeURIComponent(g.id)}">
              <span class="state ${g.read ? 'done' : ''}" title="${g.read ? 'Lido' : 'Não lido'}"></span>
              <span class="study-row-main"><b>${esc(g.title)}</b><span class="dim">${esc(g.summary)}</span></span>
              <span class="study-row-meta"><span class="mono">${g.minutes} min</span>${g.examples ? `<span>${g.examples} exemplos</span>` : ''}</span>
            </a>`).join('')}</div>
          </section>`).join('')}
        </div>
        <aside class="stack">
          <section class="panel">
            <div style="display:flex;align-items:baseline;gap:8px"><span class="bignum">${data.read}</span><span class="dim">de ${data.total} guias lidos</span></div>
            <div class="bar" style="margin-top:14px"><i style="width:${pct}%"></i></div>
          </section>
          ${next ? `<section class="panel">
            <span class="dim" style="font-size:12.5px">Próximo da fila</span>
            <h3 style="margin:6px 0 4px">${esc(next.title)}</h3>
            <p class="dim" style="margin:0 0 14px;font-size:13.5px">${esc(next.trackTitle)} · ${next.minutes} min</p>
            <a class="btn primary" href="#/guide/${encodeURIComponent(next.id)}">${icon('study')}<span>Começar a ler</span></a>
          </section>` : ''}
          <section class="panel">
            <h2 style="margin-bottom:8px">Como usar</h2>
            <p class="dim" style="margin:0;font-size:13.5px;line-height:1.6">Leia o guia, rode os exemplos, depois faça os exercícios ligados a ele. Quando você erra um exercício, o plano do dia seguinte traz o guia que explica aquele assunto.</p>
          </section>
        </aside>
      </div>
    </div>`;
  }

  /* ---------------------------------------------------------------- biblioteca */
  async function viewLibrary() {
    A.crumbs([{ label: 'Estudo', href: '#/study' }, 'Biblioteca']);
    V.innerHTML = `<div class="page">${A.spinner('Carregando biblioteca...')}</div>`;
    let data;
    try { data = await api.get('/api/library'); } catch (e) { errorPanel(e); return; }
    const f = { track: '', kind: '', free: false, q: '' };
    try { Object.assign(f, JSON.parse(sessionStorage.getItem('onsite.lib.f') || '{}')); } catch { /* ok */ }
    const tracks = Object.entries(data.tracks);
    V.innerHTML = `<div class="page">
      <div class="row" style="justify-content:space-between;align-items:flex-end;gap:24px">
        <div style="display:grid;gap:6px">
          <span class="dim" style="font-size:13px">${data.total} recursos, todos com o link testado</span>
          <h1>Biblioteca</h1>
          <p class="lead">Documentação oficial, livros, prática, cursos gratuitos e guias de entrevista, escolhidos para DE. Os marcados como essenciais são o mínimo recomendado.</p>
        </div>
        ${studyTabs('library')}
      </div>
      <div class="filters">
        <button class="chip ${!f.track ? 'on' : ''}" data-track="">Todas</button>
        ${tracks.map(([id, t]) => `<button class="chip ${f.track === id ? 'on' : ''}" data-track="${id}">${esc(t)}</button>`).join('')}
        <span style="flex:1"></span>
        <select id="lib-kind" aria-label="Tipo"><option value="">Todos os tipos</option>${data.kinds.map((k) => `<option value="${k}" ${f.kind === k ? 'selected' : ''}>${esc(A.LIB_KIND[k] || k)}</option>`).join('')}</select>
        <label class="row" style="gap:6px;font-size:13px;color:var(--muted)"><input type="checkbox" id="lib-free" ${f.free ? 'checked' : ''}> Só grátis</label>
        <input type="search" id="lib-q" placeholder="Buscar" value="${esc(f.q)}" aria-label="Buscar na biblioteca">
      </div>
      <section class="panel" style="padding:4px 0"><div class="study-list" id="lib-list"></div></section>
    </div>`;
    const draw = () => {
      sessionStorage.setItem('onsite.lib.f', JSON.stringify(f));
      const q = f.q.toLowerCase();
      const rows = data.items.filter((it) => (!f.track || it.tracks.includes(f.track)) && (!f.kind || it.kind === f.kind)
        && (!f.free || it.free) && (!q || `${it.title} ${it.author || ''} ${it.why} ${(it.topics || []).join(' ')}`.toLowerCase().includes(q)));
      $('#lib-list').innerHTML = rows.map((it) => `<a class="study-row lib-row" href="${esc(it.url)}" target="_blank" rel="noopener">
        <span class="lib-kind">${esc(A.LIB_KIND[it.kind] || it.kind)}</span>
        <span class="study-row-main"><b>${esc(it.title)}${it.level === 'essential' ? ' <span class="essential">essencial</span>' : ''}</b>
          <span class="dim">${it.author ? `${esc(it.author)} · ` : ''}${esc(it.why)}</span>
          <span class="lib-tracks">${it.tracks.map((t) => esc(data.tracks[t] || t)).join(' · ')}</span></span>
        <span class="study-row-meta"><span class="${it.free ? 'free' : ''}">${it.free ? 'grátis' : 'pago'}</span>${icon('external', 'ext')}</span>
      </a>`).join('') || '<div class="empty" style="padding:24px">Nenhum recurso com esses filtros.</div>';
    };
    $$('[data-track]', V).forEach((b) => b.addEventListener('click', () => { f.track = b.dataset.track; $$('[data-track]', V).forEach((x) => x.classList.toggle('on', x === b)); draw(); }));
    $('#lib-kind').addEventListener('change', (e) => { f.kind = e.target.value; draw(); });
    $('#lib-free').addEventListener('change', (e) => { f.free = e.target.checked; draw(); });
    $('#lib-q').addEventListener('input', A.debounce((e) => { f.q = e.target.value; draw(); }, 150));
    draw();
  }

  /* ---------------------------------------------------------------- leitura de um guia */
  async function viewGuide(rawId) {
    const id = decodeURIComponent(rawId);
    V.innerHTML = `<div class="page">${A.spinner('Abrindo guia...')}</div>`;
    let g;
    try { g = await api.get(`/api/guide/${encodeURIComponent(id)}`); } catch (e) { errorPanel(e); return; }
    A.crumbs([{ label: 'Estudo', href: '#/study' }, { label: g.track_title }, g.title]);
    const back = A.S.returnTo;
    const from = back && A.exIndex(decodeURIComponent(back.replace(/^#\/(ex|review)\//, '')));
    V.innerHTML = `<div class="guide-page">
      ${back ? `<a class="return-bar" href="${esc(back)}">${icon('left')}<span>Voltar ao exercício${from ? `: <b>${esc(from.title)}</b>` : ''}</span></a>` : ''}
      <article class="guide">
        <header class="guide-head">
          <span class="dim" style="font-size:13px">${esc(g.track_title)} · ${g.minutes} min de leitura${g.read ? ' · lido' : ''}</span>
          <h1>${esc(g.title)}</h1>
          <p class="lead">${esc(g.summary)}</p>
        </header>
        <div class="md guide-body">${g.body_html}</div>

        ${g.examples.length ? `<section class="guide-section"><h2>Rode os exemplos</h2>
          ${g.examples.map((ex, i) => `<div class="example" data-i="${i}">
            <div class="example-head"><b>${esc(ex.title)}</b><span class="dim" style="font-size:12px">${esc(A.engineOf(ex.engine).label)}</span></div>
            <div class="md"><pre><code class="language-${A.engineOf(ex.engine).monaco}">${esc(ex.code)}</code></pre></div>
            ${ex.note ? `<p class="dim example-note">${esc(ex.note)}</p>` : ''}
            <div class="row" style="gap:8px">
              <button class="btn sm cyan" data-run="${i}">${icon('play')}<span>Rodar aqui</span></button>
              <button class="btn sm ghost" data-play="${i}">Abrir no Playground</button>
            </div>
            <div class="example-out" id="ex-out-${i}" hidden></div>
          </div>`).join('')}
        </section>` : ''}

        <section class="guide-section guide-boxes">
          ${g.takeaways.length ? `<div class="guide-box"><h2>Leve para a entrevista</h2><ul>${g.takeaways.map((t) => `<li>${t}</li>`).join('')}</ul></div>` : ''}
          ${g.pitfalls.length ? `<div class="guide-box warn"><h2>Pegadinhas</h2><ul>${g.pitfalls.map((t) => `<li>${t}</li>`).join('')}</ul></div>` : ''}
        </section>

        ${g.references.length ? `<section class="guide-section"><h2>Referências</h2>
          <p class="dim" style="margin:0;font-size:13.5px">As fontes de onde este guia parte, com o trecho exato para ler.</p>
          <ol class="refs-list">${g.references.map((r) => `<li>
            <div class="ref-line"><a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.title)}</a>${icon('external', 'ext')}</div>
            <div class="ref-meta">${r.author ? `<span>${esc(r.author)}</span>` : ''}<span class="lib-kind">${esc(A.LIB_KIND[r.kind] || r.kind)}</span>${r.free ? '<span class="free">grátis</span>' : ''}</div>
            ${r.where ? `<div class="ref-where">${esc(r.where)}</div>` : ''}
          </li>`).join('')}</ol>
        </section>` : ''}

        <footer class="guide-foot">
          <button class="btn" onclick="App.ai.open()" title="Perguntar à IA sobre este guia">${icon('study')}<span>Perguntar à IA</span></button>
          <button class="btn ${g.read ? '' : 'primary'}" id="mark-read">${icon('check')}<span>${g.read ? 'Lido' : 'Marcar como lido'}</span></button>
          <span style="flex:1"></span>
          ${g.prev ? `<a class="btn ghost" href="#/guide/${encodeURIComponent(g.prev)}">${icon('left')}<span>Anterior</span></a>` : ''}
          ${g.next ? `<a class="btn ghost" href="#/guide/${encodeURIComponent(g.next)}"><span>Próximo</span>${icon('right')}</a>` : ''}
        </footer>
      </article>

      <aside class="guide-side">
        ${g.exercises.length ? `<section class="panel"><h2 style="margin-bottom:10px">Pratique</h2><div class="study-list">
          ${g.exercises.map((e) => `<a class="study-row compact" href="#/ex/${encodeURIComponent(e.id)}">
            <span class="state ${e.state}"></span>
            <span class="study-row-main"><b>${esc(e.title)}</b><span class="dim">${esc(A.trackOf(e.track)?.title || e.track)} · ${A.LEVEL_PT[e.level] || e.level}</span></span>
          </a>`).join('')}</div></section>` : ''}
        ${g.library.length ? `<section class="panel"><h2 style="margin-bottom:10px">Para ir além</h2><div class="study-list">
          ${g.library.map((it) => `<a class="study-row compact" href="${esc(it.url)}" target="_blank" rel="noopener">
            <span class="lib-kind">${esc(A.LIB_KIND[it.kind] || it.kind)}</span>
            <span class="study-row-main"><b>${esc(it.title)}</b><span class="dim">${it.free ? 'grátis' : 'pago'}</span></span>
            ${icon('external', 'ext')}
          </a>`).join('')}</div>
          <a class="btn ghost sm" style="margin-top:10px" href="#/study/library">Ver biblioteca completa</a></section>` : ''}
        ${g.tags.length ? `<section class="panel"><h2 style="margin-bottom:10px">Assuntos</h2><div class="row" style="gap:6px">${g.tags.map((t) => `<span class="chip">${esc(t)}</span>`).join('')}</div></section>` : ''}
      </aside>
    </div>`;
    A.colorize(V);

    const markRead = async () => {
      await api.post(`/api/guide/${encodeURIComponent(g.id)}/read`);
      g.read = true;
      const b = $('#mark-read');
      b.classList.remove('primary');
      $('span', b).textContent = 'Lido';
      A.toast(`<b style="color:var(--ok-text)">Guia lido.</b> ${esc(g.title)}`, 'ok');
      A.refreshBoot().catch(() => {});
      A.refreshHud().catch(() => {});
    };
    $('#mark-read').addEventListener('click', markRead);

    $$('[data-run]', V).forEach((b) => b.addEventListener('click', async () => {
      const i = +b.dataset.run;
      const ex = g.examples[i];
      const out = $(`#ex-out-${i}`);
      out.hidden = false;
      b.disabled = true;
      const engine = A.engineOf(ex.engine);
      out.innerHTML = engine.heavy && !engine.ready()
        ? `<div class="empty">${A.spinner(`Ligando ${engine.label} (~30 s na primeira vez)...`)}</div>` : `<div class="empty">${A.spinner('Rodando...')}</div>`;
      try {
        const res = await api.post('/api/run', { engine: ex.engine, code: ex.code });
        let html = '';
        if (!res.ok) html = `<pre class="out err">${esc(res.error)}</pre>`;
        else if (res.result) html = A.renderTable(res.result, { ms: res.ms, maxHeight: '320px' });
        else if (res.text) html = `<pre class="out">${esc(res.text)}</pre>`;
        if (res.stdout) html += `<pre class="out">${esc(res.stdout)}</pre>`;
        out.innerHTML = html || `<div class="empty">${esc(res.notice || 'Executado.')}</div>`;
      } catch (e) {
        out.innerHTML = `<pre class="out err">${esc(e.message)}</pre>`;
      } finally { b.disabled = false; }
    }));
    $$('[data-play]', V).forEach((b) => b.addEventListener('click', () => {
      const ex = g.examples[+b.dataset.play];
      try {
        localStorage.setItem('onsite.play.engine', ex.engine);
        localStorage.setItem(`onsite.play.${ex.engine}`, ex.code);
      } catch { /* sem storage */ }
      location.hash = '#/playground';
    }));
  }

  A.registerView(/^#\/study$/, viewStudy);
  A.registerView(/^#\/study\/library$/, viewLibrary);
  A.registerView(/^#\/guide\/(.+)$/, viewGuide);
})();
