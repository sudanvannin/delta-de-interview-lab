/* delta - aba AWS: roteiro de AWS para engenharia de dados (modulos com servicos, guias e exercicios), equivalentes
 * open source, dominios da certificacao, quiz e recursos oficiais. Dados de /api/aws; IA pelo painel (aws.tutor). */
'use strict';
(() => {
  const A = window.App;
  const { $$, esc, api, icon } = A;
  const V = A.V;
  const bar = (done, total, cls = '') => `<div class="bar ${cls}"><i style="width:${total ? Math.round((100 * done) / total) : 0}%"></i></div>`;
  const ask = (question, moduleId) => A.ai?.run('aws.tutor', { question, module_id: moduleId }, question);

  function moduleHtml(m, i) {
    const guides = m.guides.map((g) => `<a class="lab-ex" href="#/guide/${encodeURIComponent(g.id)}"><span class="state ${g.read ? 'done' : 'new'}" title="${g.read ? 'lido' : 'não lido'}"></span><span>${esc(g.title)}</span><span class="dim" style="margin-left:auto;font-size:12px">${g.minutes || ''} min</span></a>`).join('');
    const exs = m.exercises.map((e) => `<a class="lab-ex" href="#/ex/${encodeURIComponent(e.id)}"><span class="state ${e.state}"></span><span>${esc(e.title)}</span><span class="chip" style="margin-left:auto">${esc(A.ENGINE_LABEL[e.engine] || e.engine)}</span></a>`).join('');
    return `<section class="panel aws-module" id="aws-${esc(m.id)}">
      <div class="row" style="justify-content:space-between;align-items:flex-start;gap:14px">
        <div style="min-width:0"><div class="eyebrow">Módulo ${i + 1} · domínio ${esc(m.domain.toUpperCase())}</div><h2 style="margin-top:3px">${esc(m.title)}</h2></div>
        <span class="tnum dim">${m.done}/${m.total}</span></div>
      <p class="dim" style="margin:8px 0 10px">${esc(m.summary)}</p>
      <div class="row" style="flex-wrap:wrap;gap:6px;margin-bottom:10px">${(m.services || []).map((s) => `<span class="chip">${esc(s)}</span>`).join('')}</div>
      ${bar(m.done, m.total, 'cyan')}
      <div class="grid-2" style="margin-top:12px">
        <div><h3 class="aws-sub">Guias</h3>${guides || '<div class="empty dim">Em breve.</div>'}</div>
        <div><h3 class="aws-sub">Exercícios</h3>${exs || '<div class="empty dim">Em breve.</div>'}</div>
      </div>
      <div class="aws-interview"><span class="dim">Pergunta de entrevista:</span> ${esc(m.interview || '')}
        <button class="btn sm" data-aws-ask="${esc(m.id)}">${icon('study')} Treinar com a IA</button></div>
    </section>`;
  }

  async function viewAws() {
    A.crumbs(['AWS']);
    V.innerHTML = `<div class="page">${A.spinner('Montando o roteiro de AWS...')}</div>`;
    const d = await api.get('/api/aws');
    const next = d.modules.find((m) => m.done < m.total) || d.modules[0];
    const exam = d.exam || {};
    V.innerHTML = `<div class="page">
      <div class="row" style="justify-content:space-between;align-items:flex-end;gap:16px">
        <div><div class="eyebrow">Nuvem · trilha dedicada</div><h1>${esc(d.title || 'AWS')}</h1><p class="lead">${esc(d.summary || '')}</p></div>
        <div style="min-width:220px;display:grid;gap:8px">
          <div class="row" style="justify-content:space-between"><span class="dim">Progresso</span><b class="tnum">${d.done}/${d.total}</b></div>
          ${bar(d.done, d.total)}
          <div class="row" style="gap:8px">${next ? `<button class="btn primary sm" data-aws-go="${esc(next.id)}">Continuar: ${esc(next.title)}</button>` : ''}
            <a class="btn sm" href="#/quiz/aws">Quiz (${d.quiz.count})</a></div>
        </div>
      </div>
      <section class="panel hud-frame"><div class="panel-head"><h2>O que você já sabe, na AWS</h2><span class="dim">${d.analogs.length} equivalências</span></div>
        <div class="aws-analogs">${d.analogs.map((a) => `<div class="aws-analog"><b>${esc(a.aws)}</b><span class="dim">≈ ${esc(a.oss)}</span><p>${esc(a.note)}</p></div>`).join('')}</div>
      </section>
      <div class="row" style="gap:8px;flex-wrap:wrap">
        <button class="btn sm" data-aws-q="Monte um plano de estudo de AWS para mim nas próximas 2 semanas, a partir do meu progresso no roteiro.">${icon('study')} Plano de estudo com a IA</button>
        <button class="btn sm" data-aws-q="Me faça uma pergunta de entrevista de AWS para engenharia de dados, no nível sênior, e espere minha resposta.">${icon('study')} Pergunta de entrevista</button>
        <button class="btn sm" data-aws-q="Explique a diferença entre Kinesis Data Streams, Firehose e MSK comparando com Kafka e Kafka Connect.">${icon('study')} Kinesis x Firehose x MSK</button>
      </div>
      ${d.modules.map(moduleHtml).join('')}
      <div class="grid-2">
        <section class="panel"><div class="panel-head"><h2>Certificação</h2><span class="dim">${esc(exam.name || '')}</span></div>
          ${(exam.domains || []).map((dm) => `<div style="padding:8px 0;border-bottom:1px solid var(--border)"><div class="row" style="justify-content:space-between"><span><b>${esc(dm.id.toUpperCase())}</b> ${esc(dm.title)}</span><span class="tnum">${dm.weight}%</span></div>
            <div class="dim" style="font-size:12px;margin:4px 0">${dm.modules.map((id) => esc((d.modules.find((m) => m.id === id) || {}).title || id)).join(' · ')}</div>${bar(dm.done, dm.total)}</div>`).join('')}
          ${exam.source ? `<p class="dim" style="font-size:12.5px">Domínios e pesos do <a href="${esc(exam.source.url)}" target="_blank" rel="noopener">guia oficial do exame</a>.</p>` : ''}
          <p class="dim" style="font-size:12.5px;margin-bottom:0">Quiz de AWS: ${d.quiz.correct}/${d.quiz.answered} acertos. <a href="#/quiz/aws">Praticar</a></p></section>
        <section class="panel"><div class="panel-head"><h2>Recursos oficiais</h2><span class="dim">${d.library.length}</span></div>
          ${d.library.length ? d.library.slice(0, 14).map((it) => `<a class="lab-ex" href="${esc(it.url)}" target="_blank" rel="noopener"><span>${esc(it.title)}</span>${it.level === 'essential' ? '<span class="chip" style="margin-left:auto">essencial</span>' : ''}</a>`).join('') : '<div class="empty dim">Em breve.</div>'}
          ${d.library.length > 14 ? '<p class="dim" style="font-size:12.5px"><a href="#/study/library">Ver todos na biblioteca</a></p>' : ''}</section>
      </div>
    </div>`;
    $$('[data-aws-q]', V).forEach((b) => b.onclick = () => ask(b.dataset.awsQ));
    /* rolagem ate o modulo (um href #aws-x seria tratado como rota pelo roteador) */
    $$('[data-aws-go]', V).forEach((b) => b.onclick = () => document.getElementById(`aws-${b.dataset.awsGo}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' }));
    $$('[data-aws-ask]', V).forEach((b) => b.onclick = () => {
      const m = d.modules.find((x) => x.id === b.dataset.awsAsk);
      ask(`Me faça esta pergunta de entrevista e avalie minha resposta depois: ${m.interview}`, m.id);
    });
  }

  A.registerView(/^#\/aws$/, viewAws);
})();
