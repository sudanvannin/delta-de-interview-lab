/* delta - aba Codex: o Codex desta maquina (conta, plano, limites de uso, modelos) e o revisor do feedback de
 * entrevistador. Tudo vem de /api/codex, que le arquivos locais do Codex e nao gasta cota. */
'use strict';
(() => {
  const A = window.App;
  const { $, $$, esc, api, icon } = A;
  const V = A.V;
  const PLAN = { plus: 'Plus', pro: 'Pro', team: 'Team', business: 'Business', enterprise: 'Enterprise', edu: 'Edu', free: 'Free' };
  const LEVEL = { ok: ['Disponível', 'var(--ok)'], low: ['Cota baixa', 'var(--medium)'], out: ['Limite atingido', 'var(--bad)'], unknown: ['Sem dados', 'var(--muted)'] };
  const VERDICT = { strong_hire: 'Strong hire', hire: 'Hire', lean_hire: 'Lean hire', lean_no_hire: 'Lean no hire', no_hire: 'No hire' };

  const when = (iso) => new Date(iso).toLocaleString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });

  function windowCard(title, w) {
    if (!w) return `<div class="panel stat"><b>—</b><span>${title}</span></div>`;
    const used = w.reset_passed ? 0 : Math.round(w.used_percent);
    const color = used >= 80 ? 'var(--bad)' : used >= 50 ? 'var(--medium)' : 'var(--ok)';
    const reset = w.reset_passed ? 'já reiniciou desde o último uso' : `reinicia ${esc(when(w.resets_at))}`;
    return `<div class="panel stat"><b class="tnum" style="color:${color}">${100 - used}%</b><span>${title} livre · ${used}% usado</span>
      <div class="bar" style="margin-top:8px"><i style="width:${used}%;background:${color}"></i></div><span class="dim" style="font-size:12px;margin-top:6px">${reset}</span></div>`;
  }

  function reviewerForm(data) {
    const models = data.models || [];
    if (!models.length) return '<div class="empty">Nenhum modelo encontrado no cache do Codex.</div>';
    const cur = data.reviewer;
    const efforts = (models.find((m) => m.slug === cur.model) || models[0]).efforts;
    return `<p class="dim" style="margin-top:0">Modelo e esforço usados no botão <b>Pedir feedback</b> de system design e comportamental. Esforço maior avalia com mais profundidade e gasta mais cota.</p>
      <div class="row"><select id="rv-model">${models.map((m) => `<option value="${esc(m.slug)}" ${m.slug === cur.model ? 'selected' : ''}>${esc(m.name)}</option>`).join('')}</select>
      <select id="rv-effort">${efforts.map((e) => `<option ${e === cur.effort ? 'selected' : ''}>${esc(e)}</option>`).join('')}</select>
      <button class="btn sm primary" id="rv-save">Salvar</button></div>`;
  }

  function modelsTable(models, reviewer) {
    return `<div style="display:grid;gap:8px">${models.map((m) => `<div class="row" style="justify-content:space-between;align-items:flex-start;padding:8px 0;border-bottom:1px solid var(--border)">
      <div><b>${esc(m.name)}</b>${m.slug === reviewer.model ? ' <span class="chip">revisor</span>' : ''}<div class="dim" style="font-size:12.5px">${esc(m.description || '')}</div></div>
      <span class="dim mono" style="font-size:11.5px;text-align:right">${esc(m.efforts.join(' · '))}</span></div>`).join('')}</div>`;
  }

  function usageList(usage) {
    if (!usage.recent.length) return '<div class="empty">Nenhum feedback pedido ainda. Abra um exercício de System Design ou Comportamental e clique em Pedir feedback.</div>';
    return `<div style="display:grid;gap:6px">${usage.recent.map((r) => `<div class="row" style="justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border)">
      <a href="#/ex/${encodeURIComponent(r.exercise_id)}">${esc(r.title)}</a>
      <span class="dim" style="font-size:12px">${esc(VERDICT[r.verdict] || r.verdict || '')} · ${r.score ?? '—'}/5 · ${esc(r.model || '')} · ${esc(A.ago(r.ts))}</span></div>`).join('')}</div>`;
  }

  async function viewCodex(refresh = false) {
    A.crumbs(['Codex']);
    V.innerHTML = `<div class="page">${A.spinner('Lendo o Codex desta máquina...')}</div>`;
    let data;
    try {
      data = await api.get(`/api/codex${refresh ? '?refresh=true' : ''}`);
    } catch (e) {
      V.innerHTML = `<div class="page"><section class="panel"><h2>Não consegui ler o Codex</h2><pre class="out err">${esc(e.message)}</pre></section></div>`;
      return;
    }
    const cli = data.cli;
    const lim = data.limits;
    const [levelLabel, levelColor] = LEVEL[data.availability.level] || LEVEL.unknown;
    const plan = lim?.plan_type ? (PLAN[lim.plan_type] || lim.plan_type) : '—';
    V.innerHTML = `<div class="page">
      <div class="row" style="justify-content:space-between;align-items:flex-end">
        <div><div class="eyebrow">Integração</div><h1>Codex</h1>
          <p class="lead">O Codex desta máquina dá o feedback de entrevistador em system design e comportamental. Esta tela lê os arquivos locais do Codex; abrir ou atualizar não gasta cota.</p></div>
        <button class="btn ghost sm" id="cx-refresh">${icon('reset')} Atualizar</button>
      </div>
      <section class="statgrid">
        <div class="panel stat"><b style="color:${cli.logged_in ? 'var(--ok)' : 'var(--bad)'}">${cli.installed ? (cli.logged_in ? 'Conectado' : 'Sem login') : 'Não instalado'}</b><span>${esc(cli.login || 'Instale com npm i -g @openai/codex e rode codex login')}</span></div>
        <div class="panel stat"><b>${esc(plan)}</b><span>plano da conta · <span style="color:${levelColor}">${levelLabel}</span></span></div>
        ${windowCard('Janela de 5 h', lim?.primary)}
        ${windowCard('Semana', lim?.secondary)}
      </section>
      <p class="dim" style="font-size:12.5px;margin:0">${esc(data.availability.message)} ${lim ? `Retrato do último uso registrado pelo Codex em ${esc(when(lim.captured_at))}; o uso de outras máquinas e do app do ChatGPT só aparece aqui depois da próxima execução local.` : ''}</p>
      <div class="grid-2">
        <section class="panel"><div class="panel-head"><h2>Revisor do feedback</h2></div>${reviewerForm(data)}</section>
        <section class="panel"><div class="panel-head"><h2>Instalação</h2></div>
          <div class="row" style="justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border)"><span>Versão</span><b class="mono">${esc(cli.version || '—')}</b></div>
          <div class="row" style="justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border)"><span>Última publicada</span><b class="mono">${esc(data.latest_version || '—')}</b></div>
          <div class="row" style="justify-content:space-between;padding:6px 0"><span>Dados do Codex</span><code style="font-size:12px">${esc(data.home)}</code></div>
          ${data.update_available ? '<p class="dim" style="font-size:12.5px">Há uma versão nova do CLI: <code>npm i -g @openai/codex</code>.</p>' : ''}</section>
      </div>
      <div class="grid-2">
        <section class="panel"><div class="panel-head"><h2>Modelos da conta</h2><span class="dim">${data.models.length}</span></div>${modelsTable(data.models, data.reviewer)}</section>
        <section class="panel"><div class="panel-head"><h2>Feedbacks pedidos pelo delta</h2><span class="dim tnum">${data.usage.reviews}</span></div>${usageList(data.usage)}</section>
      </div>
    </div>`;
    $('#cx-refresh').onclick = () => viewCodex(true);
    const model = $('#rv-model');
    if (model) {
      model.onchange = () => {
        const m = data.models.find((x) => x.slug === model.value);
        $('#rv-effort').innerHTML = m.efforts.map((e) => `<option ${e === (m.default_effort || 'medium') ? 'selected' : ''}>${esc(e)}</option>`).join('');
      };
      $('#rv-save').onclick = async () => {
        try {
          const saved = await api.put('/api/codex/settings', { model: model.value, effort: $('#rv-effort').value });
          A.toast(`Revisor: <b>${esc(saved.model)}</b> (${esc(saved.effort)}).`, 'ok');
          viewCodex();
        } catch (e) { A.toast(esc(e.message), 'err'); }
      };
    }
    $$('.stat > span', V).forEach((s) => { s.style.display = 'block'; });
  }

  A.registerView(/^#\/codex$/, () => viewCodex());
})();
