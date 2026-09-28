/* delta - apoio de IA em todas as telas (Claude ou Codex).
 *
 * - Painel lateral aberto pelo botao IA da barra do topo: acoes da tela atual, pergunta livre e historico da conversa.
 * - ROUTE_ACTIONS (Strategy por rota): cada tela declara as acoes de IA que fazem sentido nela e o contexto que o chat
 *   livre leva. As tarefas em si ficam no servidor (studio/ai/tasks.py); aqui so se escolhe qual e com que dados.
 * - Aba IA (#/ai): provedores, modelo/esforco de cada um, provedor padrao, o que a IA faz em cada tela e historico. */
'use strict';
(() => {
  const A = window.App;
  const { $, $$, esc, api, icon } = A;
  const md = (text) => (window.marked ? window.marked.parse(text || '') : `<pre>${esc(text || '')}</pre>`);
  const hashId = (re) => decodeURIComponent((location.hash.match(re) || [])[1] || '');
  const exIndex = (id) => A.exIndex(id) || {};
  const codeNow = () => A.S.editor?.getValue?.() || '';
  const state = { info: null, provider: null, threads: {}, open: false, polling: new Set() };

  /* ---------------------------------------------------------------- acoes por rota (Strategy) */
  const exerciseActions = (id) => {
    const ex = exIndex(id);
    if (ex.engine === 'text') {
      return [{ task: 'chat', title: 'Como estruturar a resposta?', payload: () => ({ question: 'Como estruturar a minha resposta para este exercício e o que o entrevistador mais cobra?' }) }];
    }
    const acts = [{ task: 'exercise.hint', title: 'Dica', payload: () => ({ exercise_id: id, code: codeNow() }) }];
    const last = A.S.lastCheck?.exercise_id === id ? A.S.lastCheck : null;
    if (last && !last.result.passed) acts.push({ task: 'exercise.explain_error', title: 'Explicar o erro', payload: () => ({ exercise_id: id, code: last.code, result: last.result }) });
    acts.push({ task: 'exercise.review_code', title: 'Revisar meu código', payload: () => ({ exercise_id: id, code: codeNow() }) });
    return acts;
  };
  const exerciseContext = (id) => {
    const ex = exIndex(id);
    return { page: `Exercício ${id}: ${ex.title || ''} (${ex.track || ''}, ${ex.engine || ''})`, context: `Conteúdo do editor:\n${codeNow().slice(0, 6000)}` };
  };
  const ROUTE_ACTIONS = [
    { re: /^#\/(?:today)?$/, label: 'Hoje', actions: () => [{ task: 'coach.plan', title: 'O que priorizar hoje' }] },
    { re: /^#\/progress$/, label: 'Progresso', actions: () => [{ task: 'coach.plan', title: 'Plano da semana' }] },
    { re: /^#\/(?:ex|review)\/(.+)$/, label: 'Exercício', actions: (id) => exerciseActions(id), context: (id) => exerciseContext(id) },
    { re: /^#\/track\/([\w-]+)$/, label: 'Trilha', actions: (t) => [{ task: 'chat', title: 'Por onde começo?', payload: () => ({ question: `Estou na trilha ${t}. Por onde começo e em que ordem estudar os exercícios?` }) }] },
    {
      re: /^#\/quiz(?:\/([\w-]+))?$/, label: 'Teoria',
      actions: (deck) => (A.S.lastAnswer
        ? [{ task: 'quiz.explain', title: 'Explicar a última pergunta', payload: () => ({ ...A.S.lastAnswer }) }]
        : [{ task: 'chat', title: 'O que mais cai deste tema', payload: () => ({ page: `Quiz ${deck || ''}`, question: `Quais conceitos ${deck ? `do deck ${deck} ` : ''}mais caem em entrevistas de DE e como revisá-los rápido?` }) }]),
    },
    {
      re: /^#\/mocks$/, label: 'Simulados',
      actions: () => {
        let run = null;
        try { run = JSON.parse(sessionStorage.getItem('onsite.mockResult') || 'null'); } catch { /* ok */ }
        const id = run?.id || A.S.lastMockRun;
        return id ? [{ task: 'mock.debrief', title: 'Debrief do último simulado', payload: () => ({ run_id: id }) }]
          : [{ task: 'chat', title: 'Como me preparar para um loop', payload: () => ({ page: 'Simulados', question: 'Como devo me preparar e administrar o tempo num loop de entrevistas de Data Engineering?' }) }];
      },
    },
    {
      re: /^#\/data(?:\/(\w+))?$/, label: 'Dados',
      actions: (t) => (t ? [{ task: 'data.questions', title: `Perguntas de entrevista sobre ${t}`, payload: () => ({ table: t, sample: A.S.lastTable?.table === t ? A.S.lastTable.sample : null }) }] : []),
    },
    {
      re: /^#\/playground$/, label: 'Playground',
      actions: () => [{
        task: 'playground.explain', title: A.S.lastRun ? 'Explicar o código e o resultado' : 'Explicar o código',
        payload: () => ({ engine: A.S.lastRun?.engine || localStorage.getItem('onsite.play.engine') || 'sql', code: codeNow(), result: A.S.lastRun?.result || {} }),
      }],
      context: () => ({ page: 'Playground', context: `Código:\n${codeNow().slice(0, 6000)}` }),
    },
    { re: /^#\/guide\/(.+)$/, label: 'Guia', ask: 'guide.ask', askPayload: (id) => ({ guide_id: id }), actions: () => [] },
    { re: /^#\/study(?:\/library)?$/, label: 'Estudo', actions: () => [{ task: 'chat', title: 'Qual guia ler agora?', payload: () => ({ question: 'Com base no que costuma cair em entrevistas de DE, qual guia devo ler primeiro e por quê?' }) }] },
    {
      re: /^#\/sparklab$/, label: 'Spark Lab', ask: 'sparklab.ask', placeholder: 'Pergunte sobre o módulo atual do Spark Lab...',
      askPayload: () => ({ module_id: A.S.sparklabModule || 'm00' }), actions: () => [],
    },
    {
      re: /^#\/aws$/, label: 'AWS', ask: 'aws.tutor', askPayload: () => ({}), placeholder: 'Pergunte sobre AWS para dados...',
      actions: () => [
        { task: 'aws.tutor', title: 'Plano de estudo de AWS', payload: () => ({ question: 'Monte um plano de estudo de AWS para mim nas próximas 2 semanas, a partir do meu progresso no roteiro.' }) },
        { task: 'aws.tutor', title: 'Pergunta de entrevista', payload: () => ({ question: 'Me faça uma pergunta de entrevista de AWS para engenharia de dados, no nível sênior, e espere minha resposta.' }) },
      ],
    },
    { re: /^#\/datacamp$/, label: 'DataCamp', actions: () => [{ task: 'datacamp.advice', title: 'Sugerir próximos cursos' }] },
    { re: /^#\/(?:ai|codex)$/, label: 'IA', actions: () => [] },
  ];
  const routeOf = () => {
    const hash = location.hash || '#/today';
    for (const r of ROUTE_ACTIONS) {
      const m = hash.match(r.re);
      if (m) return { r, arg: m[1] };
    }
    return { r: { label: document.title.split(' · ')[0], actions: () => [] }, arg: null };
  };

  /* ---------------------------------------------------------------- painel */
  function panel() {
    let el = $('#ai-panel');
    if (el) return el;
    document.body.insertAdjacentHTML('beforeend', `<aside class="ai-panel" id="ai-panel" hidden aria-label="Apoio de IA">
      <div class="ai-head"><b>IA</b><span class="dim" id="ai-where"></span><span class="spacer"></span>
        <div class="ai-prov" id="ai-prov" role="group" aria-label="Provedor de IA"></div>
        <button class="btn ghost sm" id="ai-close" title="Fechar" aria-label="Fechar">${icon('x')}</button></div>
      <div class="ai-actions" id="ai-actions"></div>
      <div class="ai-thread" id="ai-thread"></div>
      <form class="ai-ask" id="ai-form"><textarea id="ai-q" rows="2" placeholder="Pergunte sobre esta tela..."></textarea>
        <button class="btn primary sm" type="submit">${icon('play')}<span>Enviar</span></button></form>
    </aside>`);
    el = $('#ai-panel');
    $('#ai-close').onclick = () => toggle(false);
    $('#ai-form').onsubmit = (e) => { e.preventDefault(); askFree(); };
    $('#ai-q').onkeydown = (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); askFree(); } };
    return el;
  }

  async function loadInfo(force = false) {
    if (!state.info || force) state.info = await api.get('/api/ai');
    state.provider = state.provider || state.info.provider;
    return state.info;
  }

  function renderProviders() {
    const box = $('#ai-prov');
    if (!box || !state.info) return;
    box.innerHTML = state.info.providers.map((p) => `<button class="${p.name === state.provider ? 'on' : ''}" data-p="${p.name}" ${p.available ? '' : 'disabled'} title="${esc(p.available ? `${p.label} · ${p.model} (${p.effort})` : p.reason || '')}">${esc(p.label)}</button>`).join('');
    $$('button', box).forEach((b) => b.onclick = async () => {
      state.provider = b.dataset.p;
      renderProviders();
      try { await api.put('/api/ai/settings', { provider: state.provider }); state.info.provider = state.provider; } catch { /* segue so nesta sessao */ }
    });
  }

  function thread() {
    const key = location.hash || '#/today';
    state.threads[key] = state.threads[key] || [];
    return state.threads[key];
  }

  function renderThread() {
    const box = $('#ai-thread');
    if (!box) return;
    const items = thread();
    box.innerHTML = items.length ? items.map((m) => (m.role === 'user'
      ? `<div class="ai-msg user">${esc(m.text)}</div>`
      : `<div class="ai-msg bot ${m.status}">${m.status === 'done' ? `<div class="md">${md(m.text)}</div><div class="ai-meta dim">${esc(m.meta || '')}</div>`
        : m.status === 'error' ? `<pre class="out err">${esc(m.text)}</pre>`
          : `<div class="empty">${A.spinner(`${esc(m.meta || 'Pensando')}... ${m.elapsed ? `${Math.round(m.elapsed)}s` : ''}`)}</div>`}</div>`)).join('')
      : '<div class="empty dim">Escolha uma ação acima ou faça uma pergunta. A IA recebe o contexto desta tela (enunciado, seu código, resultado).</div>';
    box.querySelectorAll('.md').forEach((n) => A.colorize?.(n));
    box.scrollTop = box.scrollHeight;
  }

  function renderActions() {
    const { r, arg } = routeOf();
    $('#ai-where').textContent = `· ${r.label}`;
    const acts = r.actions(arg) || [];
    $('#ai-actions').innerHTML = acts.map((a, i) => `<button class="chip" data-i="${i}">${esc(a.title)}</button>`).join('');
    $$('#ai-actions [data-i]').forEach((b) => b.onclick = () => { const a = acts[+b.dataset.i]; run(a.task, a.payload ? a.payload() : {}, a.title); });
    $('#ai-q').placeholder = r.placeholder || (r.ask ? `Pergunte sobre este ${r.label.toLowerCase()}...` : 'Pergunte sobre esta tela...');
  }

  async function toggle(open = !state.open) {
    const el = panel();
    state.open = open;
    el.hidden = !open;
    document.body.classList.toggle('ai-open', open);
    if (!open) return;
    try { await loadInfo(); } catch (e) { thread().push({ role: 'bot', status: 'error', text: e.message }); }
    renderProviders();
    renderActions();
    renderThread();
    $('#ai-q').focus();
  }

  async function run(task, payload = {}, title = '') {
    if (!state.open) await toggle(true);
    const items = thread();
    items.push({ role: 'user', text: title || payload.question || task });
    const msg = { role: 'bot', status: 'running', text: '', meta: 'Enviando' };
    items.push(msg);
    renderThread();
    try {
      const job = await api.post('/api/ai/ask', { task, provider: state.provider, ...payload });
      msg.meta = `${job.provider_label} · ${job.model}`;
      await poll(job.id, msg);
    } catch (e) {
      msg.status = 'error';
      msg.text = e.message;
      renderThread();
    }
  }

  async function poll(id, msg) {
    for (;;) {
      const job = await api.get(`/api/ai/jobs/${id}`);
      msg.elapsed = job.elapsed;
      if (job.status === 'done' || job.status === 'error') {
        msg.status = job.status;
        msg.text = job.status === 'done' ? job.response : job.error;
        msg.meta = `${job.provider_label} · ${job.model} · ${(job.ms / 1000).toFixed(1)}s`;
        renderThread();
        return;
      }
      if (state.open) renderThread();
      await new Promise((r) => setTimeout(r, 1500));
    }
  }

  function askFree() {
    const q = $('#ai-q').value.trim();
    if (!q) return;
    $('#ai-q').value = '';
    const { r, arg } = routeOf();
    if (r.ask) { run(r.ask, { ...r.askPayload(arg), question: q }, q); return; }
    const ctx = r.context ? r.context(arg) : { page: `${r.label} (${location.hash || '#/today'})`, context: (document.querySelector('.page, #exl')?.innerText || '').slice(0, 4000) };
    run('chat', { ...ctx, question: q }, q);
  }

  window.addEventListener('hashchange', () => { if (state.open) { renderActions(); renderThread(); } });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && state.open) toggle(false); });

  /* ---------------------------------------------------------------- aba IA */
  async function viewAI() {
    A.crumbs(['IA']);
    const V = A.V;
    V.innerHTML = `<div class="page">${A.spinner('Verificando Claude e Codex...')}</div>`;
    const info = await loadInfo(true);
    let codex = null;
    try { codex = await api.get('/api/codex'); } catch { /* aba Codex opcional */ }
    const lim = codex?.limits;
    const provCard = (p) => `<section class="panel"><div class="panel-head"><h2>${esc(p.label)}</h2><span style="color:${p.available ? 'var(--ok)' : 'var(--bad)'}">${p.available ? 'disponível' : 'indisponível'}</span></div>
      ${p.available ? `<div class="row"><select data-model="${p.name}">${p.models.map((m) => `<option value="${esc(m.slug)}" ${m.slug === p.model ? 'selected' : ''}>${esc(m.name)}</option>`).join('')}</select>
        <select data-effort="${p.name}">${((p.models.find((m) => m.slug === p.model) || p.models[0] || {}).efforts || []).map((e) => `<option ${e === p.effort ? 'selected' : ''}>${esc(e)}</option>`).join('')}</select>
        <button class="btn sm" data-save="${p.name}">Salvar</button></div>
        <p class="dim" style="font-size:12.5px">${esc((p.models.find((m) => m.slug === p.model) || {}).description || '')}</p>
        ${p.name === 'codex' && lim ? `<p class="dim" style="font-size:12.5px">Cota: ${Math.round(100 - (lim.primary?.reset_passed ? 0 : lim.primary?.used_percent || 0))}% da janela de 5 h e ${Math.round(100 - (lim.secondary?.reset_passed ? 0 : lim.secondary?.used_percent || 0))}% da semana livres. <a href="#/codex">Detalhes</a></p>` : ''}
        ${p.name === 'claude' ? '<p class="dim" style="font-size:12.5px">Usa o Claude Code desta máquina, com a sua assinatura; sem ferramentas e sem guardar sessão.</p>' : ''}`
      : `<p class="dim">${esc(p.reason || '')}</p>`}
      <div class="dim" style="font-size:12px">${info.usage[p.name] || 0} resposta(s) pelo delta</div></section>`;
    const features = {};
    info.tasks.forEach((t) => { (features[t.feature] = features[t.feature] || []).push(t.title); });
    V.innerHTML = `<div class="page">
      <div><div class="eyebrow">Apoio de IA</div><h1>IA</h1><p class="lead">Toda tela tem apoio de IA pelo botão <b>IA</b> no topo: dicas, explicação de erros, revisão de código, feedback de entrevistador, debrief de simulado, plano de estudo e perguntas livres. Escolha quem responde: Claude ou Codex, os dois pelo CLI já logado nesta máquina.</p></div>
      <section class="panel"><div class="panel-head"><h2>Provedor padrão</h2></div><div class="lang-toggle" id="ai-default">${info.providers.map((p) => `<button class="${p.name === info.provider ? 'on' : ''}" data-p="${p.name}" ${p.available ? '' : 'disabled'}>${esc(p.label)}</button>`).join('')}</div>
        <p class="dim" style="font-size:12.5px;margin-bottom:0">Vale para todas as telas e para o feedback de system design e comportamental; no painel dá para trocar a qualquer momento.</p></section>
      <div class="grid-2">${info.providers.map(provCard).join('')}</div>
      <div class="grid-2">
        <section class="panel"><div class="panel-head"><h2>O que a IA faz em cada tela</h2></div>${Object.entries(features).map(([f, ts]) => `<div class="row" style="justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border)"><span>${esc(f)}</span><span class="dim" style="font-size:12.5px;text-align:right">${esc(ts.join(' · '))}</span></div>`).join('')}
          <div class="row" style="justify-content:space-between;padding:6px 0"><span>System Design e Comportamental</span><span class="dim" style="font-size:12.5px">Feedback de entrevistador (rubrica item a item)</span></div></section>
        <section class="panel"><div class="panel-head"><h2>Histórico</h2><span class="dim">${info.history.length}</span></div>${info.history.length ? info.history.map((h) => `<div style="padding:6px 0;border-bottom:1px solid var(--border)"><div class="row" style="justify-content:space-between"><b style="font-weight:600">${esc((info.tasks.find((t) => t.name === h.task) || {}).title || h.task)}</b><span class="dim" style="font-size:12px">${esc(h.provider || '')} · ${esc(A.ago(h.ts))}</span></div><div class="dim" style="font-size:12px">${esc(h.context_key || '')}${h.status === 'error' ? ` · erro: ${esc((h.error || '').slice(0, 80))}` : ''}</div></div>`).join('') : '<div class="empty">Nenhum pedido ainda.</div>'}</section>
      </div></div>`;
    $$('#ai-default button').forEach((b) => b.onclick = async () => {
      await api.put('/api/ai/settings', { provider: b.dataset.p });
      state.provider = b.dataset.p;
      A.toast(`Provedor padrão: <b>${esc(b.textContent)}</b>.`, 'ok');
      viewAI();
    });
    $$('[data-model]', V).forEach((sel) => sel.onchange = () => {
      const p = info.providers.find((x) => x.name === sel.dataset.model);
      const m = p.models.find((x) => x.slug === sel.value) || {};
      $(`[data-effort="${p.name}"]`, V).innerHTML = (m.efforts || []).map((e) => `<option ${e === (m.default_effort || 'medium') ? 'selected' : ''}>${esc(e)}</option>`).join('');
    });
    $$('[data-save]', V).forEach((b) => b.onclick = async () => {
      const name = b.dataset.save;
      try {
        await api.put('/api/ai/settings', { [name]: { model: $(`[data-model="${name}"]`, V).value, effort: $(`[data-effort="${name}"]`, V).value } });
        A.toast('Configuração salva.', 'ok');
        viewAI();
      } catch (e) { A.toast(esc(e.message), 'err'); }
    });
  }

  A.registerView(/^#\/ai$/, viewAI);
  A.ai = { toggle, run, open: () => toggle(true) };
  document.addEventListener('DOMContentLoaded', () => {
    const btn = $('#ai-toggle');
    if (btn) btn.onclick = () => toggle();
  });
  /* botoes de IA dentro do conteudo (ex.: no resultado da verificacao): data-ai-task + data-ai-payload (JSON) */
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-ai-task]');
    if (!b) return;
    let payload = {};
    try { payload = JSON.parse(b.dataset.aiPayload || '{}'); } catch { /* ok */ }
    if (b.dataset.aiFrom === 'lastCheck' && A.S.lastCheck) payload = { exercise_id: A.S.lastCheck.exercise_id, code: A.S.lastCheck.code, result: A.S.lastCheck.result };
    if (b.dataset.aiFrom === 'editor') payload = { ...payload, code: codeNow() };
    if (b.dataset.aiFrom === 'lastRun' && A.S.lastRun) payload = { ...A.S.lastRun };
    run(b.dataset.aiTask, payload, b.dataset.aiTitle || b.textContent.trim());
  });
})();
