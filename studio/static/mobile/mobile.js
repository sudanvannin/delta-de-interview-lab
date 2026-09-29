/* delta mobile: tudo que nao e codar, no celular.
 *
 * Fala com o mesmo servidor do PC pela rede local (porta 8765), com o token do pareamento no cabecalho
 * X-Delta-Token. Sem service worker (a rede local e http), o modo offline vem de um cache em localStorage
 * (GET: rede primeiro, cache se falhar) e de uma fila de envios (respostas do quiz, cartoes, guias lidos e
 * respostas escritas) reenviada quando a conexao volta.
 */
'use strict';
(() => {
  const APP = document.getElementById('app');
  const KEY = { token: 'delta.m.token', cache: 'delta.m.cache:', queue: 'delta.m.queue', provider: 'delta.m.provider',
    chat: 'delta.m.chat', draft: 'delta.m.draft:' };
  const TRACK = { sql: 'SQL', python: 'Python', spark: 'Spark', streaming: 'Streaming', etl: 'ETL / ELT', modeling: 'Modelagem',
    aws: 'AWS', design: 'System Design', behavioral: 'Comportamental', theory: 'Teoria', datacamp: 'DataCamp', mock: 'Simulado' };
  const VERDICT = { strong_hire: ['Strong hire', 'var(--ok)'], hire: ['Hire', 'var(--ok)'], lean_hire: ['Lean hire', 'var(--warn)'],
    lean_no_hire: ['Lean no hire', 'var(--bad)'], no_hire: ['No hire', 'var(--bad)'] };
  const MET = { yes: ['✓', 'var(--ok)'], partial: ['½', 'var(--warn)'], no: ['✗', 'var(--bad)'] };

  /* ---------------------------------------------------------------- utilidades */
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const enc = encodeURIComponent;
  const local = {
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) {
      try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch {
        pruneCache();  // cota cheia: descarta o cache (o que importa, fila e rascunhos, fica)
        try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; }
      }
    },
    del(k) { try { localStorage.removeItem(k); } catch { /* sem armazenamento */ } },
  };
  function pruneCache() {
    try { Object.keys(localStorage).filter((k) => k.startsWith(KEY.cache)).forEach((k) => localStorage.removeItem(k)); } catch { /* idem */ }
  }
  let toastTimer;
  function toast(msg) {
    const t = document.getElementById('toast');
    t.textContent = msg; t.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 2600);
  }
  function setOffline(off) { document.getElementById('net').hidden = !off; }
  const pct = (a, b) => (b ? Math.round((100 * a) / b) : 0);
  const bar = (a, b) => `<div class="bar"><i style="width:${pct(a, b)}%"></i></div>`;
  const spinner = '<div class="spinner" aria-label="Carregando"></div>';

  /* ---------------------------------------------------------------- rede */
  class Unpaired extends Error {}
  class Offline extends Error {}
  /** Recusa do servidor; ``retry`` quando vale tentar de novo depois (erro interno ou sobrecarga). */
  class HttpError extends Error {
    constructor(msg, status) { super(msg); this.status = status; this.retry = status >= 500 || status === 429; }
  }
  /** Id aleatorio (crypto.randomUUID so existe em https, e a rede local e http). */
  const uid = () => [...crypto.getRandomValues(new Uint8Array(12))].map((b) => b.toString(16).padStart(2, '0')).join('');

  async function api(method, path, body, timeout = 10000) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), timeout);
    const headers = { 'X-Delta-Token': local.get(KEY.token, '') };
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    let res;
    try {
      // URL absoluta: um <base> que escape para a pagina nao desvia a chave para outro servidor
      res = await fetch(new URL(path, location.origin), { method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: ctl.signal, cache: 'no-store' });
    } catch {
      setOffline(true);
      throw new Offline('sem conexão com o PC');
    } finally { clearTimeout(timer); }
    setOffline(false);
    if (res.status === 401) throw new Unpaired('celular não pareado');
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new HttpError(typeof data.detail === 'string' ? data.detail : `erro ${res.status}`, res.status);
    return data;
  }

  /** GET com rede primeiro e cache local se o PC nao responder. */
  async function get(path) {
    try {
      const data = await api('GET', path);
      local.set(KEY.cache + path, data);
      flush();
      return data;
    } catch (e) {
      const cached = e instanceof Offline ? local.get(KEY.cache + path, null) : null;
      if (cached) return cached;
      throw e;
    }
  }

  const queue = () => local.get(KEY.queue, []);
  /** Apaga o rascunho local so se ele ainda for o que foi enviado (o aluno pode ter escrito mais depois). */
  function settleDraft(it) {
    if (it.draft && JSON.stringify(local.get(it.draft, null)) === JSON.stringify(it.body)) local.del(it.draft);
  }

  /** Envio que pode esperar: se o PC nao responder, entra na fila e vai depois.
   *
   * POST leva um ``event_id`` fixo, e o servidor ignora o reenvio do que ja gravou. PUT vale o ultimo: um PUT novo
   * tira da fila os antigos do mesmo recurso. ``draft`` e a chave do rascunho local que este envio salva. */
  async function send(method, path, body, { draft } = {}) {
    const it = { id: uid(), method, path, body: method === 'POST' ? { ...(body || {}), event_id: uid() } : body, draft };
    const others = () => queue().filter((x) => !(method === 'PUT' && x.method === 'PUT' && x.path === path));
    try {
      const res = await api(method, path, it.body);
      if (method === 'PUT') local.set(KEY.queue, others());
      settleDraft(it);
      return res;
    } catch (e) {
      if (!(e instanceof Offline) && !(e instanceof HttpError && e.retry)) throw e;
      if (!local.set(KEY.queue, [...others(), it])) throw new Error('sem espaço no celular para guardar isso offline');
      return { queued: true };
    }
  }

  let flushing = false;
  /** Reenvia a fila em ordem. A fila e relida a cada passo e cada item sai pelo id (envios novos nao se perdem). */
  async function flush() {
    if (flushing) return;
    flushing = true;
    try {
      for (let it = queue()[0]; it; it = queue()[0]) {
        try {
          await api(it.method, it.path, it.body);
          settleDraft(it);
        } catch (e) {
          if (e instanceof Offline || e instanceof Unpaired || (e instanceof HttpError && e.retry)) break;
          toast(`O PC recusou um envio guardado: ${e.message}`);  // recusa definitiva: repetir nao adianta
        }
        if (!local.set(KEY.queue, queue().filter((x) => x.id !== it.id))) break;
      }
    } finally { flushing = false; }
  }
  window.addEventListener('online', flush);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) flush(); });
  // atalhos sem JS inline (a CSP da pagina bloqueia onclick e javascript:)
  document.addEventListener('click', (ev) => {
    if (ev.target.closest('[data-back]')) { ev.preventDefault(); if (history.length > 1) history.back(); else location.hash = '#/'; }
    if (ev.target.closest('[data-reload]')) location.reload();
  });

  /* ---------------------------------------------------------------- IA */
  /** Remove scripts, handlers e links javascript: do HTML gerado a partir da resposta do modelo. */
  function clean(html) {
    const t = document.createElement('template');
    t.innerHTML = html || '';
    t.content.querySelectorAll('script,style,iframe,frame,object,embed,link,meta,base,form').forEach((el) => el.remove());
    t.content.querySelectorAll('*').forEach((el) => [...el.attributes].forEach((a) => {
      if (/^on/i.test(a.name) || (/^(href|src|xlink:href|action)$/i.test(a.name) && /^\s*(javascript|data):/i.test(a.value))) el.removeAttribute(a.name);
    }));
    t.content.querySelectorAll('a[href]').forEach((a) => { a.target = '_blank'; a.rel = 'noopener'; });
    return t.innerHTML;
  }
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));

  /** Pede uma tarefa de IA e escreve a resposta em ``el`` quando o PC terminar. */
  async function askAI(task, payload, el) {
    el.innerHTML = `<div class="card"><div class="row"><div class="spinner" style="margin:0"></div><span class="muted small">Pensando no PC… costuma levar de 10 a 60 s.</span></div></div>`;
    try {
      const provider = local.get(KEY.provider, null);
      const job = await api('POST', '/api/ai/ask', { task, ...payload, ...(provider ? { provider } : {}) }, 20000);
      const t0 = Date.now();
      while (Date.now() - t0 < 300000) {
        await wait(1500);
        const j = await api('GET', `/api/ai/jobs/${enc(job.id)}`);
        if (j.status === 'done') {
          el.innerHTML = `<div class="card"><div class="md">${clean(j.response_html)}</div><p class="faint small" style="margin:8px 0 0">${esc(j.provider_label || j.provider)} · ${esc(j.model || '')} · ${Math.round((j.ms || 0) / 1000)} s</p></div>`;
          return j;
        }
        if (j.status === 'error') throw new Error(j.error || 'a IA falhou');
      }
      throw new Error('a IA demorou demais; tente de novo');
    } catch (e) {
      el.innerHTML = `<div class="card err">${esc(e instanceof Offline ? 'A IA roda no PC: conecte-se de novo para perguntar.' : e.message)}</div>`;
      return null;
    }
  }

  /** Caixa de pergunta livre ligada a uma tarefa de IA. */
  function askBox(task, payload, placeholder) {
    const id = `ask-${Math.random().toString(36).slice(2, 8)}`;
    setTimeout(() => {
      const form = document.getElementById(id);
      if (!form) return;
      form.addEventListener('submit', (ev) => {
        ev.preventDefault();
        const q = form.q.value.trim();
        if (!q) return;
        askAI(task, { ...payload, question: q }, form.nextElementSibling);
      });
    });
    return `<form id="${id}" class="composer" style="position:static;padding:0;margin-top:8px"><textarea name="q" rows="2" placeholder="${esc(placeholder)}"></textarea><button class="btn primary">Enviar</button></form><div style="margin-top:10px"></div>`;
  }

  /* ---------------------------------------------------------------- telas */
  const routes = [];
  const route = (re, tab, fn) => routes.push({ re, tab, fn });
  let renderId = 0;

  async function render() {
    const hash = location.hash || '#/';
    const pair = hash.match(/^#pair=([\w-]+)/);
    if (pair) {
      local.set(KEY.token, pair[1]);
      history.replaceState(null, '', `${location.pathname}#/`);
      toast('Celular pareado com o PC.');
      return render();
    }
    const path = hash.slice(1);
    const r = routes.find((x) => x.re.test(path)) || routes[0];
    const m = path.match(r.re) || [];
    document.querySelectorAll('.tabs a').forEach((a) => a.classList.toggle('on', a.dataset.tab === r.tab));
    document.body.classList.toggle('no-fab', r.tab === 'ai');
    const id = ++renderId;
    const hooks = [];
    const ctx = { after: (fn) => hooks.push(fn), alive: () => id === renderId };
    APP.innerHTML = spinner;
    window.scrollTo(0, 0);
    try {
      const html = await r.fn(ctx, ...m.slice(1).map((x) => (x === undefined ? x : decodeURIComponent(x))));
      if (id !== renderId) return;
      if (typeof html === 'string') APP.innerHTML = html;
      hooks.forEach((fn) => fn());
    } catch (e) {
      if (id !== renderId) return;
      APP.innerHTML = e instanceof Unpaired ? unpairedView() : `<div class="empty"><p class="err">${esc(e.message)}</p>
        ${e instanceof Offline ? '<p>Essa tela ainda não foi aberta com o PC ligado, então não tem cópia offline.</p>' : ''}
        <button class="btn" data-reload>Tentar de novo</button></div>`;
    }
  }
  window.addEventListener('hashchange', render);

  function unpairedView() {
    return `<h1>Parear com o PC</h1>
      <div class="card"><p>Este celular ainda não tem acesso ao delta do seu PC.</p>
      <ol class="md" style="padding-left:20px;margin:0">
        <li>No PC, abra o delta e vá em <b>Recursos › Celular</b>.</li>
        <li>Ligue o acesso pelo celular.</li>
        <li>Leia o QR code com a câmera deste celular (mesmo Wi-Fi do PC).</li>
      </ol></div>
      <p class="muted small">O QR code carrega uma chave só sua. Se você trocou a chave no PC, leia o QR code de novo.</p>`;
  }

  function itemRow({ href, title, sub, done, dim, right, attrs }) {
    const tag = href ? 'a' : 'div';
    return `<${tag} class="item${done ? ' done' : ''}${dim ? ' dim' : ''}"${href ? ` href="${href}"` : ''}${attrs || ''}>
      <span class="dot${done ? ' done' : ''}"></span><div class="grow"><div class="title">${title}</div>${sub ? `<div class="sub">${sub}</div>` : ''}</div>
      ${right ?? (href ? '<span class="chev">›</span>' : '')}</${tag}>`;
  }

  /* Hoje */
  route(/^\/?$/, 'home', async ({ after }) => {
    const h = await get('/api/mobile/home?lang=pt');
    after(() => APP.querySelectorAll('[data-check]').forEach((el) => el.addEventListener('click', async () => {
      const done = !el.classList.contains('done');
      el.classList.toggle('done', done); el.querySelector('.dot').classList.toggle('done', done);
      await send('POST', '/api/today/check', { key: el.dataset.check, value: done });
    })));
    const row = (it) => {
      const sub = [it.minutes ? `${it.minutes} min` : '', TRACK[it.track] || it.track || ''].filter(Boolean).join(' · ');
      const title = it.kind === 'quiz' ? `Quiz: ${(h.decks.find((d) => d.id === it.ref) || {}).title || it.ref}` : it.title;
      if (it.link) return itemRow({ href: it.link, title: esc(title), sub: it.mobile ? sub : `${sub} · ler o enunciado`, done: it.done });
      if (it.mobile) return itemRow({ title: esc(title), sub: `${sub} · toque para marcar`, done: it.done, attrs: ` data-check="${esc(it.key)}" role="button"` });
      return itemRow({ title: esc(title), sub, done: it.done, dim: true });
    };
    const here = h.items.filter((it) => it.mobile), pc = h.items.filter((it) => !it.mobile);
    const weak = (h.weak_topics || []).map((w) => `<span class="chip">${esc(w.tag)} · ${Math.round(w.accuracy * 100)}%</span>`).join(' ');
    const cardsLeft = h.cards.due + Math.min(h.cards.new, 20);
    return `<div class="eyebrow">Semana ${h.phase.week ?? '?'} · ${esc(h.phase.title || '')}</div>
      <h1>Hoje</h1>
      <div class="card"><div class="row between"><span>${h.done} de ${h.total} itens</span><span class="muted small">🔥 ${h.streak} ${h.streak === 1 ? 'dia seguido' : 'dias seguidos'}</span></div>
        <div style="margin-top:8px">${bar(h.done, h.total)}</div>
        ${h.phase.focus ? `<p class="muted small" style="margin:10px 0 0">${esc(h.phase.focus)}</p>` : ''}</div>
      ${here.length ? `<h3>Dá para fazer aqui</h3><div class="list">${here.map(row).join('')}</div>` : ''}
      ${pc.length ? `<h3>No PC <span class="chip pc">código</span></h3><div class="list">${pc.map(row).join('')}</div>` : ''}
      ${h.items.length ? '' : '<div class="empty">Nada no plano de hoje.</div>'}
      <h3>Revisão rápida</h3>
      <div class="grid2">
        <a class="card stat" href="#/cards" style="margin:0;color:var(--text)"><b>${cardsLeft}</b><span>cartões para hoje</span></a>
        <a class="card stat" href="#/quiz" style="margin:0;color:var(--text)"><b>${h.decks.reduce((a, d) => a + d.answered, 0)}</b><span>respostas no quiz</span></a>
        <a class="card stat" href="#/study" style="margin:0;color:var(--text)"><b>${h.study.read}/${h.study.total}</b><span>guias lidos</span></a>
        <div class="card stat" style="margin:0"><b>${h.reviews_due}</b><span>exercícios para revisar (no PC)</span></div>
      </div>
      ${weak ? `<h3>Pontos fracos</h3><div class="row wrap">${weak}</div>` : ''}`;
  });

  /* Quiz */
  route(/^\/quiz$/, 'quiz', async () => {
    const h = await get('/api/mobile/home?lang=pt');
    const deck = (d) => itemRow({ href: `#/quiz/${enc(d.id)}`, title: esc(d.title),
      sub: `${d.count} perguntas · ${d.answered ? `${pct(d.correct, d.answered)}% de acerto em ${d.answered}` : 'ainda não respondido'}` });
    return `<h1>Quiz</h1><p class="muted">Rodadas de 8 perguntas. As que você errou voltam primeiro.</p>
      <div class="list">
        ${itemRow({ href: '#/quiz/review', title: 'Revisar as que errei', sub: 'só perguntas com a última resposta errada' })}
        ${itemRow({ href: '#/quiz/mix', title: 'Misturado', sub: 'todas as trilhas' })}
        ${h.decks.map(deck).join('')}
      </div>`;
  });

  route(/^\/quiz\/([\w-]+)$/, 'quiz', async ({ after }, deck) => {
    const data = await get(`/api/quiz/${enc(deck)}?n=8&lang=pt`);
    const qs = data.questions;
    if (!qs.length) return `<h1>Quiz</h1><div class="empty">${deck === 'review' ? 'Nenhuma pergunta errada para revisar. 🎉' : 'Sem perguntas aqui.'}</div><a class="btn block" href="#/quiz">Voltar</a>`;
    let i = 0, right = 0;
    const show = () => {
      const q = qs[i];
      APP.innerHTML = `<div class="row between"><a href="#/quiz" class="small">‹ Decks</a><span class="muted small">${i + 1} de ${qs.length}</span></div>
        <div class="progress-dots">${qs.map((_, k) => `<i class="${k <= i ? 'on' : ''}"></i>`).join('')}</div>
        <div class="card md" style="margin-top:10px">${q.q_html}</div>
        <div class="options">${q.options.map((o, k) => `<button class="option" data-k="${k}">${o}</button>`).join('')}</div>
        <div id="after"></div>`;
      APP.querySelectorAll('.option').forEach((b) => b.addEventListener('click', () => answer(q, Number(b.dataset.k)), { once: true }));
    };
    const answer = (q, k) => {
      const ok = k === q.answer;
      if (ok) right += 1;
      APP.querySelectorAll('.option').forEach((b, n) => {
        b.disabled = true;
        if (n === q.answer) b.classList.add('right'); else if (n === k) b.classList.add('wrong');
      });
      send('POST', '/api/quiz/answer', { qid: q.id, choice: k });
      const last = i === qs.length - 1;
      const box = document.getElementById('after');
      box.innerHTML = `<div class="card" style="margin-top:12px"><b style="color:${ok ? 'var(--ok)' : 'var(--bad)'}">${ok ? 'Acertou' : 'Errou'}</b>
        ${q.explain_html ? `<div class="md" style="margin-top:6px">${q.explain_html}</div>` : ''}</div>
        <div class="actions"><button class="btn primary" id="next">${last ? 'Ver resultado' : 'Próxima'}</button>
        <button class="btn ghost" id="why">Explicar com IA</button></div><div id="ai" style="margin-top:10px"></div>`;
      document.getElementById('next').onclick = () => { if (last) finish(); else { i += 1; show(); window.scrollTo(0, 0); } };
      document.getElementById('why').onclick = (ev) => { ev.target.disabled = true; askAI('quiz.explain', { question_id: q.id, choice: k }, document.getElementById('ai')); };
      box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    };
    const finish = () => {
      APP.innerHTML = `<h1>${right} de ${qs.length}</h1><div class="card">${bar(right, qs.length)}
        <p class="muted" style="margin:10px 0 0">${right === qs.length ? 'Rodada perfeita.' : 'As erradas voltam primeiro na próxima rodada.'}</p></div>
        <div class="actions"><a class="btn primary" href="#/quiz/${enc(deck)}?r=${Date.now()}">Nova rodada</a><a class="btn" href="#/quiz">Outros decks</a></div>`;
    };
    after(show);
    return '';
  });
  // "Nova rodada" usa ?r= para mudar o hash e forcar outra rodada
  route(/^\/quiz\/([\w-]+)\?r=\d+$/, 'quiz', (_, deck) => { location.replace(`#/quiz/${enc(deck)}`); return ''; });

  /* Cartoes */
  route(/^\/cards(?:\/([\w-]+))?$/, 'cards', async ({ after }, deck) => {
    const data = await get(`/api/mobile/cards?limit=30${deck ? `&deck=${enc(deck)}` : ''}`);
    const filters = `<div class="row wrap" style="margin:6px 0 12px">
      <a class="chip${deck ? '' : ' ok'}" href="#/cards">todos</a>
      ${Object.entries(data.decks).map(([d, n]) => `<a class="chip${d === deck ? ' ok' : ''}" href="#/cards/${enc(d)}">${esc(TRACK[d] || d)} ${n}</a>`).join('')}</div>`;
    const head = `<h1>Cartões</h1><p class="muted small">${data.due} vencidos · ${data.new} novos · ${data.total} no total. Revisão espaçada: lembrou, o cartão volta daqui a alguns dias; esqueceu, volta ainda hoje.</p>${filters}`;
    const cards = data.cards;
    if (!cards.length) return `${head}<div class="empty">Nada para revisar agora. Volte amanhã.</div>`;
    let i = 0, knew = 0;
    const show = () => {
      const c = cards[i];
      const box = c.state ? `caixa ${c.state.box}` : 'novo';
      document.getElementById('deck').innerHTML = `<div class="row between"><span class="chip">${esc(c.kind)}</span><span class="faint small">${i + 1}/${cards.length} · ${box}</span></div>
        <div class="card flash" id="flash" style="margin-top:10px"><div class="front">${esc(c.front)}</div>
        <div class="faint small" style="margin-top:14px" id="tap">toque para ver a resposta</div></div><div id="grade"></div>`;
      document.getElementById('flash').addEventListener('click', reveal, { once: true });
    };
    const reveal = () => {
      const c = cards[i];
      document.getElementById('tap').remove();
      const back = document.createElement('div');
      back.className = 'back md'; back.innerHTML = c.back_html;
      document.getElementById('flash').appendChild(back);
      document.getElementById('flash').style.cursor = 'default';
      document.getElementById('grade').innerHTML = `<div class="grade"><button class="btn no">Não lembrei</button><button class="btn yes">Lembrei</button></div>
        ${c.source ? `<p class="small" style="margin-top:10px;text-align:center"><a href="${esc(c.source)}">abrir a origem</a></p>` : ''}`;
      document.querySelector('.grade .no').onclick = () => grade(false);
      document.querySelector('.grade .yes').onclick = () => grade(true);
    };
    const grade = (ok) => {
      if (ok) knew += 1;
      send('POST', '/api/mobile/cards/review', { card_id: cards[i].id, knew: ok });
      i += 1;
      if (i < cards.length) { show(); window.scrollTo(0, 0); return; }
      document.getElementById('deck').innerHTML = `<div class="card"><h2>Sessão feita</h2><p class="muted" style="margin:6px 0 10px">Lembrou de ${knew} de ${cards.length}.</p>${bar(knew, cards.length)}</div>
        <div class="actions"><a class="btn primary" href="#/cards${deck ? `/${enc(deck)}` : ''}?r=${Date.now()}">Mais cartões</a><a class="btn" href="#/">Voltar ao início</a></div>`;
    };
    after(show);
    return `${head}<div id="deck"></div>`;
  });
  route(/^\/cards(?:\/([\w-]+))?\?r=\d+$/, 'cards', (_, deck) => { location.replace(`#/cards${deck ? `/${enc(deck)}` : ''}`); return ''; });

  /* Estudo */
  route(/^\/study$/, 'study', async () => {
    const data = await get('/api/guides');
    const tracks = data.tracks.map((t) => {
      const read = t.guides.filter((g) => g.read).length;
      return `<details class="card" style="padding:0"><summary style="padding:14px 16px;cursor:pointer;list-style:none" class="row between">
          <b>${esc(t.title)}</b><span class="muted small">${read}/${t.guides.length} lidos ›</span></summary>
        <div class="list" style="padding:0 10px 10px">${t.guides.map((g) => itemRow({ href: `#/guide/${enc(g.id)}`, title: esc(g.title),
          sub: `${g.minutes || 10} min · ${esc(g.summary)}`, done: g.read })).join('')}</div></details>`;
    }).join('');
    return `<h1>Estudo</h1><div class="card"><div class="row between"><span>${data.read} de ${data.total} guias lidos</span></div>
      <div style="margin-top:8px">${bar(data.read, data.total)}</div></div>
      <div class="list">${itemRow({ href: '#/text', title: 'Treinar respostas escritas', sub: 'system design, comportamental, arquitetura AWS, com feedback de IA' })}
      ${itemRow({ href: '#/aws', title: 'Roteiro AWS', sub: 'módulos, equivalentes open source e tutor' })}</div>
      <h3>Guias por trilha</h3>${tracks}`;
  });

  route(/^\/guide\/([\w.-]+)$/, 'study', async ({ after }, gid) => {
    const g = await get(`/api/guide/${enc(gid)}?lang=pt`);
    after(() => {
      const btn = document.getElementById('read');
      btn.onclick = async () => {
        btn.disabled = true;
        const r = await send('POST', `/api/guide/${enc(gid)}/read`);
        btn.textContent = r.queued ? 'Lido (envia quando conectar)' : 'Lido ✓';
      };
    });
    const list = (title, items) => (items.length ? `<h3>${title}</h3><div class="card md"><ul>${items.map((x) => `<li>${x}</li>`).join('')}</ul></div>` : '');
    const examples = g.examples.map((e) => `<div class="card"><div class="row between"><b>${esc(e.title)}</b><span class="chip">${esc(e.engine)}</span></div>
      <div class="md"><pre><code>${esc(e.code)}</code></pre>${e.note ? `<p class="muted small">${esc(e.note)}</p>` : ''}</div></div>`).join('');
    const exercises = g.exercises.map((e) => itemRow({ href: e.engine === 'text' ? `#/text/${enc(e.id)}` : `#/read/${enc(e.id)}`,
      title: esc(e.title), sub: `${esc(e.level)}${e.engine === 'text' ? '' : ' · no PC'}`, done: e.state === 'done' })).join('');
    const refs = g.references.map((r) => `<li><a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.title)}</a>${r.where ? ` <span class="muted small">(${esc(r.where)})</span>` : ''}</li>`).join('');
    return `<a href="#/study" class="small">‹ ${esc(g.track_title)}</a>
      <h1>${esc(g.title)}</h1><p class="muted">${esc(g.summary)} · ${g.minutes || 10} min</p>
      <div class="md">${g.body_html}</div>
      ${list('Pontos-chave', g.takeaways)}${list('Pegadinhas', g.pitfalls)}
      ${examples ? `<h3>Exemplos (rode no PC)</h3>${examples}` : ''}
      ${exercises ? `<h3>Exercícios</h3><div class="list">${exercises}</div>` : ''}
      ${refs ? `<h3>Referências</h3><div class="card md"><ul>${refs}</ul></div>` : ''}
      <div class="actions"><button class="btn primary" id="read" ${g.read ? 'disabled' : ''}>${g.read ? 'Lido ✓' : 'Marcar como lido'}</button></div>
      <h3>Dúvida sobre o guia?</h3>${askBox('guide.ask', { guide_id: gid }, 'Pergunte à IA sobre este guia')}
      <div class="row between" style="margin-top:16px">${g.prev ? `<a class="btn ghost" href="#/guide/${enc(g.prev)}">‹ Anterior</a>` : '<span></span>'}
        ${g.next ? `<a class="btn ghost" href="#/guide/${enc(g.next)}">Próximo ›</a>` : ''}</div>`;
  });

  /* Exercicios de texto */
  route(/^\/text$/, 'more', async () => {
    const data = await get('/api/mobile/texts?lang=pt');
    const groups = {};
    data.items.forEach((e) => { (groups[e.track] ||= []).push(e); });
    return `<h1>Respostas escritas</h1><p class="muted">Escreva como falaria na entrevista e peça o feedback de um entrevistador (IA).</p>
      ${Object.entries(groups).map(([t, items]) => `<h3>${esc(TRACK[t] || t)}</h3><div class="list">${items.map((e) => itemRow({
        href: `#/text/${enc(e.id)}`, title: esc(e.title), sub: [e.level, e.minutes ? `${e.minutes} min` : '', (e.companies || []).slice(0, 3).join(', ')].filter(Boolean).map(esc).join(' · '),
        done: e.state === 'done' })).join('')}</div>`).join('')}`;
  });

  function reviewHtml(last, stale) {
    const r = last.review;
    const [verdict, color] = VERDICT[r.verdict] || [r.verdict, 'var(--text)'];
    const list = (title, items) => (items?.length ? `<h3>${title}</h3><ul>${items.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : '');
    return `<div class="card md"><div class="row between"><b style="color:${color};font-size:18px">${esc(verdict)} · ${r.score}/5</b><span class="faint small">${esc(last.model || '')}</span></div>
      ${stale ? '<p class="muted small">Sua resposta mudou depois deste feedback. Peça de novo para avaliar a versão atual.</p>' : ''}
      <p>${esc(r.summary)}</p><h3>Rubrica</h3>
      ${r.rubric.map((it) => { const [mark, c] = MET[it.met] || MET.no; return `<div class="check" style="border:0;padding:6px 0"><b style="color:${c};width:18px">${mark}</b><div><b>${esc(it.item)}</b><div class="muted small">${esc(it.comment)}</div></div></div>`; }).join('')}
      ${list('Pontos fortes', r.strengths)}${list('O que faltou', r.missing)}${list('Perguntas de follow-up', r.follow_ups)}${list('Próximos passos', r.next_steps)}</div>`;
  }

  route(/^\/text\/([\w.-]+)$/, 'more', async ({ after, alive }, eid) => {
    const ex = await get(`/api/exercise/${enc(eid)}?lang=pt`);
    const w = ex.writeup || {};
    const pending = local.get(KEY.draft + eid, null);  // rascunho ainda nao enviado ao PC
    const st = { content: pending ? pending.content : (w.content ?? ex.template ?? ''), rubric: new Set(pending ? pending.rubric : (w.rubric || [])),
      score: pending ? pending.self_score : (w.self_score || null), done: pending ? pending.done : !!w.done, tab: 'prompt' };
    let saveTimer, poll;
    const body = () => ({ content: st.content, rubric: [...st.rubric], self_score: st.score, done: st.done });
    const save = async () => {
      clearTimeout(saveTimer);
      const sent = body();
      local.set(KEY.draft + eid, sent);
      const r = await send('PUT', `/api/writeup/${enc(eid)}`, sent, { draft: KEY.draft + eid }).catch((e) => ({ error: e.message }));
      const s = document.getElementById('saved');
      if (s) s.textContent = r.error ? `erro: ${r.error}` : r.queued ? 'salvo no celular (envia quando conectar)' : 'salvo no PC';
    };
    const rubric = (ex.rubric || []).map((it, k) => `<label class="check"><input type="checkbox" data-r="${k}" ${st.rubric.has(k) ? 'checked' : ''}><span>${esc(it)}</span></label>`).join('');
    const tabs = { prompt: 'Enunciado', answer: 'Resposta', review: 'Feedback' };
    const paint = () => {
      clearTimeout(poll);
      const pane = document.getElementById('pane');
      document.querySelectorAll('.seg button').forEach((b) => b.classList.toggle('on', b.dataset.t === st.tab));
      if (st.tab === 'prompt') {
        pane.innerHTML = `<div class="md">${ex.prompt_html}</div>
          ${ex.hints.length ? `<h3>Dicas</h3>${ex.hints.map((h, k) => `<details class="card"><summary>Dica ${k + 1}</summary><div class="md" style="margin-top:8px">${h}</div></details>`).join('')}` : ''}
          <div class="actions"><button class="btn primary" data-go="answer">Escrever a resposta</button></div>`;
      } else if (st.tab === 'answer') {
        pane.innerHTML = `<textarea id="txt" placeholder="Estruture como na entrevista: requisitos, estimativas, arquitetura, trade-offs…">${esc(st.content)}</textarea>
          <div class="row between small" style="margin:6px 0 10px"><span class="faint" id="count"></span><span class="faint" id="saved">${pending ? 'rascunho do celular ainda não enviado' : ''}</span></div>
          ${rubric ? `<h3>O que o entrevistador procura (marque o que cobriu)</h3><div class="card" style="padding:4px 14px">${rubric}</div>` : ''}
          <h3>Autoavaliação</h3><div class="seg" id="score">${[1, 2, 3, 4, 5].map((n) => `<button data-s="${n}" class="${st.score === n ? 'on' : ''}">${n}</button>`).join('')}</div>
          <label class="check" style="border:0"><input type="checkbox" id="done" ${st.done ? 'checked' : ''}><span>Concluída (conta no progresso)</span></label>
          <div class="actions"><button class="btn primary" id="save">Salvar</button><button class="btn" data-go="review">Pedir feedback</button></div>`;
        const txt = document.getElementById('txt');
        const count = () => { document.getElementById('count').textContent = `${st.content.trim().split(/\s+/).filter(Boolean).length} palavras`; };
        count();
        txt.addEventListener('input', () => {
          st.content = txt.value; count();
          local.set(KEY.draft + eid, body());
          clearTimeout(saveTimer); saveTimer = setTimeout(save, 2500);
        });
        pane.querySelectorAll('[data-r]').forEach((c) => c.addEventListener('change', () => { const k = Number(c.dataset.r); if (c.checked) st.rubric.add(k); else st.rubric.delete(k); save(); }));
        pane.querySelectorAll('[data-s]').forEach((b) => b.addEventListener('click', () => { st.score = Number(b.dataset.s); pane.querySelectorAll('[data-s]').forEach((x) => x.classList.toggle('on', x === b)); save(); }));
        document.getElementById('done').addEventListener('change', (ev) => { st.done = ev.target.checked; save(); });
        document.getElementById('save').onclick = save;
      } else {
        pane.innerHTML = spinner;
        loadReview();
      }
      pane.querySelectorAll('[data-go]').forEach((b) => b.addEventListener('click', () => { st.tab = b.dataset.go; paint(); window.scrollTo(0, 0); }));
    };
    const loadReview = async () => {
      const pane = document.getElementById('pane');
      let r;
      try { r = await get(`/api/writeup/${enc(eid)}/review`); } catch (e) { if (alive()) pane.innerHTML = `<div class="card err">${esc(e.message)}</div>`; return; }
      if (!alive() || st.tab !== 'review') return;
      const running = r.status === 'running';
      pane.innerHTML = `${running ? `<div class="card"><div class="row"><div class="spinner" style="margin:0"></div><span class="muted small">O entrevistador (${esc(r.reviewer || 'IA')}) está lendo sua resposta… leva de 30 s a 2 min.</span></div></div>` : ''}
        ${r.status === 'error' ? `<div class="card err">${esc(r.error || 'o feedback falhou')}</div>` : ''}
        ${r.last ? reviewHtml(r.last, r.stale) : running ? '' : '<div class="empty">Ainda sem feedback para esta resposta.</div>'}
        <div class="actions">${running ? '' : `<button class="btn primary" id="ask" ${r.available ? '' : 'disabled'}>${r.last ? 'Pedir feedback de novo' : 'Pedir feedback'}</button>`}
          ${r.available ? '' : `<p class="muted small">${esc(r.reviewer || 'revisor indisponível no PC')}</p>`}
          <button class="btn ghost" id="model">Ver resposta modelo</button></div><div id="ref"></div>`;
      if (running) { poll = setTimeout(loadReview, 3000); return; }
      const ask = document.getElementById('ask');
      if (ask) ask.onclick = async () => {
        if (st.content.trim().length < 200) { toast('Escreva pelo menos alguns parágrafos antes.'); return; }
        ask.disabled = true;
        try {
          const sent = body();
          await api('PUT', `/api/writeup/${enc(eid)}`, sent);
          settleDraft({ draft: KEY.draft + eid, body: sent });
          await api('POST', `/api/writeup/${enc(eid)}/review`, {});
          loadReview();
        } catch (e) { ask.disabled = false; toast(e instanceof Offline ? 'O feedback roda no PC: conecte-se de novo.' : e.message); }
      };
      document.getElementById('model').onclick = async (ev) => {
        if (!confirm('Ver a resposta modelo? Tente escrever a sua antes.')) return;
        ev.target.disabled = true;
        try {
          const s = await get(`/api/exercise/${enc(eid)}/solution?lang=pt`);
          document.getElementById('ref').innerHTML = `<h3>Resposta modelo</h3><div class="card md">${s.reference_html || ''}</div>`;
        } catch (e) { toast(e.message); ev.target.disabled = false; }
      };
    };
    after(() => {
      document.querySelectorAll('.seg button').forEach((b) => b.addEventListener('click', () => { st.tab = b.dataset.t; paint(); }));
      paint();
      if (pending) save();
      window.addEventListener('hashchange', () => { clearTimeout(poll); if (saveTimer) save(); }, { once: true });
    });
    return `<a href="#/text" class="small">‹ Respostas escritas</a><h1>${esc(ex.title)}</h1>
      <div class="row wrap" style="margin-bottom:12px"><span class="chip">${esc(TRACK[ex.track] || ex.track)}</span><span class="chip">${esc(ex.level)}</span>
        ${(ex.companies || []).map((c) => `<span class="chip">${esc(c)}</span>`).join('')}</div>
      <div class="seg" style="margin-bottom:14px">${Object.entries(tabs).map(([k, v]) => `<button data-t="${k}">${v}</button>`).join('')}</div>
      <div id="pane"></div>`;
  });

  /* Exercicio de codigo: so leitura */
  route(/^\/read\/([\w.-]+)$/, 'more', async (_, eid) => {
    const ex = await get(`/api/exercise/${enc(eid)}?lang=pt`);
    if (ex.engine === 'text') { location.replace(`#/text/${enc(eid)}`); return ''; }
    const tables = (ex.tables || []).map((t) => `<div class="card"><b class="mono">${esc(t.name)}</b>
      <div class="muted small mono" style="margin-top:4px">${(t.columns || []).map((c) => `${esc(c.name)} ${esc(c.type)}`).join(', ')}</div></div>`).join('');
    return `<a href="#/" data-back class="small">‹ Voltar</a><h1>${esc(ex.title)}</h1>
      <div class="row wrap" style="margin-bottom:12px"><span class="chip">${esc(TRACK[ex.track] || ex.track)}</span><span class="chip">${esc(ex.level)}</span><span class="chip pc">resolver no PC</span></div>
      <div class="card muted small">Exercício de código: leia, pense na abordagem e resolva no PC, onde o delta roda e corrige.</div>
      <div class="md">${ex.prompt_html}</div>
      ${tables ? `<h3>Tabelas</h3>${tables}` : ''}
      ${ex.hints.length ? `<h3>Dicas</h3>${ex.hints.map((h, k) => `<details class="card"><summary>Dica ${k + 1}</summary><div class="md" style="margin-top:8px">${h}</div></details>`).join('')}` : ''}
      <h3>Pensar a abordagem com a IA</h3>
      ${askBox('chat', { page: `Exercício ${ex.id} (no celular, sem editor)`, context: `${ex.title}\n${ex.id}` }, 'Ex.: que janela eu uso aqui? Qual a pegadinha?')}`;
  });

  /* AWS */
  route(/^\/aws$/, 'more', async () => {
    const a = await get('/api/aws?lang=pt');
    const mod = (m) => `<details class="card"><summary class="row between" style="list-style:none;cursor:pointer"><b>${esc(m.title)}</b><span class="muted small">${m.done}/${m.total}</span></summary>
      <p class="muted small" style="margin:8px 0">${esc(m.summary || '')}</p>
      <div class="row wrap">${(m.services || []).map((s) => `<span class="chip">${esc(s)}</span>`).join('')}</div>
      ${m.interview ? `<p class="small" style="margin:10px 0 0"><b>Pergunta típica:</b> ${esc(m.interview)}</p>` : ''}
      <div class="list" style="margin-top:10px">${m.guides.map((g) => itemRow({ href: `#/guide/${enc(g.id)}`, title: esc(g.title), sub: `guia · ${g.minutes || 10} min`, done: g.read })).join('')}
        ${m.exercises.map((e) => itemRow({ href: e.engine === 'text' ? `#/text/${enc(e.id)}` : `#/read/${enc(e.id)}`, title: esc(e.title), sub: `exercício · ${esc(e.level)}`, done: e.state === 'done' })).join('')}</div></details>`;
    const analogs = (a.analogs || []).map((x) => `<tr><td>${esc(x.aws)}</td><td>${esc(x.oss)}</td></tr>`).join('');
    return `<h1>AWS</h1><p class="muted">${esc(a.summary || '')}</p>
      <div class="card"><div class="row between"><span>${a.done} de ${a.total} feitos</span><a href="#/quiz/aws" class="small">quiz AWS (${a.quiz.answered}/${a.quiz.count}) ›</a></div><div style="margin-top:8px">${bar(a.done, a.total)}</div></div>
      <h3>Roteiro</h3>${a.modules.map(mod).join('')}
      ${analogs ? `<h3>AWS ↔ open source</h3><div class="md"><table><tr><th>AWS</th><th>Open source</th></tr>${analogs}</table></div>` : ''}
      <h3>Tutor de AWS</h3>${askBox('aws.tutor', {}, 'Ex.: me faça uma pergunta de entrevista sobre Glue')}`;
  });

  /* IA */
  route(/^\/ai$/, 'ai', async ({ after }) => {
    let info = { providers: [], provider: null };
    try { info = await api('GET', '/api/ai'); } catch (e) { if (e instanceof Unpaired) throw e; }
    const avail = info.providers.filter((p) => p.available && p.tool_free);  // pelo celular, so IA sem ferramentas
    const chosen = local.get(KEY.provider, null) || info.provider;
    const history = local.get(KEY.chat, []);
    after(() => {
      const form = document.getElementById('chat');
      const log = document.getElementById('log');
      document.querySelectorAll('[data-p]').forEach((b) => b.addEventListener('click', () => {
        local.set(KEY.provider, b.dataset.p);
        document.querySelectorAll('[data-p]').forEach((x) => x.classList.toggle('on', x === b));
      }));
      document.getElementById('clear').onclick = () => { local.del(KEY.chat); log.innerHTML = ''; };
      form.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const q = form.q.value.trim();
        if (!q) return;
        form.q.value = '';
        log.insertAdjacentHTML('beforeend', `<div class="msg me">${esc(q)}</div><div class="msg bot"></div>`);
        const slot = log.lastElementChild;
        slot.scrollIntoView({ behavior: 'smooth' });
        const recent = local.get(KEY.chat, []).slice(-4).map((m) => `Aluno: ${m.q}\nTutor: ${m.text}`).join('\n\n');
        const j = await askAI('chat', { question: q, page: 'App no celular (conversa livre)', context: recent ? `Conversa até aqui:\n${recent}` : '' }, slot);
        if (j) {
          slot.innerHTML = `<div class="md">${clean(j.response_html)}</div>`;
          const all = local.get(KEY.chat, []);
          all.push({ q, html: clean(j.response_html), text: (j.response || '').slice(0, 1200) });
          local.set(KEY.chat, all.slice(-20));
        } else slot.classList.remove('msg', 'bot');
      });
    });
    return `<h1>Tutor de IA</h1>
      <div class="row between wrap" style="margin-bottom:12px"><div class="seg">${avail.map((p) => `<button data-p="${esc(p.name)}" class="${p.name === chosen ? 'on' : ''}">${esc(p.label)}</button>`).join('') || '<button disabled>IA indisponível</button>'}</div>
        <button class="btn ghost" id="clear" style="min-height:36px">Limpar</button></div>
      <p class="muted small">Roda no PC com a sua conta do Claude Code, sem acesso aos arquivos do PC (o Codex fica só no PC). Pergunte sobre conceitos, peça uma pergunta de entrevista ou treine uma resposta.</p>
      <div id="log">${history.map((m) => `<div class="msg me">${esc(m.q)}</div><div class="msg bot"><div class="md">${clean(m.html)}</div></div>`).join('')}</div>
      <form id="chat" class="composer"><textarea name="q" rows="2" placeholder="Pergunte qualquer coisa de Data Engineering"></textarea><button class="btn primary">Enviar</button></form>`;
  });

  /* Progresso */
  route(/^\/progress$/, 'more', async () => {
    const h = await get('/api/mobile/home?lang=pt');
    const done = h.tracks.reduce((a, t) => a + t.done, 0), total = h.tracks.reduce((a, t) => a + t.total, 0);
    const answered = h.decks.reduce((a, d) => a + d.answered, 0), correct = h.decks.reduce((a, d) => a + d.correct, 0);
    return `<h1>Progresso</h1>
      <div class="grid2"><div class="card stat" style="margin:0"><b>${done}/${total}</b><span>exercícios resolvidos</span></div>
        <div class="card stat" style="margin:0"><b>${h.streak}</b><span>dias seguidos</span></div>
        <div class="card stat" style="margin:0"><b>${pct(correct, answered)}%</b><span>acerto no quiz (${answered})</span></div>
        <div class="card stat" style="margin:0"><b>${h.study.read}/${h.study.total}</b><span>guias lidos</span></div></div>
      <h3>Trilhas</h3><div class="card">${h.tracks.map((t) => `<div style="margin:0 0 12px"><div class="row between small"><span>${esc(TRACK[t.id] || t.id)}</span><span class="muted">${t.done}/${t.total}</span></div>${bar(t.done, t.total)}</div>`).join('')}</div>
      <h3>Quiz por deck</h3><div class="card">${h.decks.map((d) => `<div style="margin:0 0 12px"><div class="row between small"><span>${esc(d.title)}</span><span class="muted">${d.answered ? `${pct(d.correct, d.answered)}% em ${d.answered}` : '—'}</span></div>${bar(d.correct, d.answered || 1)}</div>`).join('')}</div>
      <h3>Cartões</h3><div class="card small">${h.cards.total} cartões · ${h.cards.due} vencidos · ${h.cards.new} ainda não vistos</div>`;
  });

  /* Mais */
  route(/^\/more$/, 'more', async ({ after }) => {
    const queued = local.get(KEY.queue, []).length;
    after(() => {
      document.getElementById('sync').onclick = async () => { await flush(); toast(local.get(KEY.queue, []).length ? 'O PC ainda não respondeu.' : 'Tudo enviado ao PC.'); render(); };
      document.getElementById('clear-cache').onclick = () => { pruneCache(); toast('Cópias offline apagadas.'); };
      document.getElementById('unpair').onclick = () => { if (confirm('Desparear este celular? Para voltar, leia o QR code no PC.')) { local.del(KEY.token); render(); } };
    });
    let online = true;
    try { await api('GET', '/api/mobile/ping', undefined, 5000); } catch (e) { if (e instanceof Unpaired) throw e; online = false; }
    return `<h1>Mais</h1>
      <div class="list">
        ${itemRow({ href: '#/text', title: 'Respostas escritas', sub: 'system design, comportamental, AWS' })}
        ${itemRow({ href: '#/aws', title: 'AWS', sub: 'roteiro, equivalentes open source e tutor' })}
        ${itemRow({ href: '#/progress', title: 'Progresso', sub: 'trilhas, quiz, cartões' })}
        ${itemRow({ href: '#/ai', title: 'Tutor de IA', sub: 'conversa livre com Claude ou Codex' })}
      </div>
      <h3>Conexão com o PC</h3>
      <div class="card"><p style="margin:0 0 6px"><b style="color:${online ? 'var(--ok)' : 'var(--warn)'}">${online ? 'Conectado' : 'Sem conexão'}</b> <span class="muted small">${esc(location.host)}</span></p>
        <p class="muted small">${queued ? `${queued} envio(s) esperando o PC.` : 'Nada pendente.'} Sem conexão, o app mostra o que já foi aberto e guarda suas respostas para enviar depois.</p>
        <div class="actions"><button class="btn" id="sync">Sincronizar agora</button><button class="btn ghost" id="clear-cache">Apagar cópias offline</button>
        <button class="btn ghost" id="unpair" style="color:var(--bad)">Desparear este celular</button></div></div>
      <p class="faint small">Programar (SQL, Python, Spark) fica no PC: aqui os exercícios de código aparecem só para leitura.</p>`;
  });

  render();
  flush();
})();
