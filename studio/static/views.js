/* delta - telas secundarias: quiz, simulados, dados e recursos. */
'use strict';

(() => {
  const A = window.App;
  if (!A) return;

  function installStyles() {
    if (document.getElementById('views-css')) return;
    const style = document.createElement('style');
    style.id = 'views-css';
    style.textContent = `
      .views-error { border-color: var(--bad); background: var(--bad-soft); }
      .views-error h2 { color: var(--bad); margin-bottom: 8px; }
      .views-error .error-mark { color: var(--bad); margin-bottom: 10px; }
      .views-error .error-mark svg { width: 22px; height: 22px; }
      .views-loading { display: grid; gap: 8px; min-height: 56px; align-content: center; }
      button.deck { width: 100%; color: var(--text); font: inherit; text-align: left; }
      button.deck:disabled { cursor: not-allowed; opacity: .5; }
      .deck .deck-arrow { margin-left: auto; color: var(--accent); }
      .deck .deck-arrow svg { width: 17px; height: 17px; }
      .quiz-finish { display: grid; gap: 18px; }
      .quiz-result-list { display: grid; gap: 0; }
      .quiz-result { display: grid; grid-template-columns: 20px minmax(0, 1fr) auto; gap: 10px; align-items: start; padding: 14px 0; border-bottom: 1px solid var(--border); }
      .quiz-result .result-q { min-width: 0; color: var(--muted); }
      .quiz-result .result-q p { margin: 0; }
      .quiz-result .result-state { width: 18px; height: 18px; border-radius: 50%; display: grid; place-items: center; }
      .quiz-result.ok .result-state { color: var(--bg); background: var(--ok); }
      .quiz-result.bad .result-state { color: var(--bg); background: var(--bad); }
      .quiz-result .result-state svg { width: 12px; height: 12px; }
      .quiz-result .result-deck { color: var(--faint); font: 12px var(--font-ui); letter-spacing: normal; text-transform: none; white-space: nowrap; }
      .data-overview { margin: 0; padding: 10px 12px; border: 1px solid var(--border); border-radius: 8px; background: var(--side); }
      .data-detail { min-width: 0; }
      .data-detail .table-actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
      .module.is-next { border-color: var(--border);  }
      .module .module-main { min-width: 0; }
      .module .module-action { justify-self: end; }
      .module .module-progress { margin-top: 12px; }
      .module .module-exercises { display: grid; gap: 0; margin-top: 14px; }
      .module .lab-ex { min-width: 0; padding: 10px 0; border-bottom: 1px solid var(--border); }
      .module .lab-ex:last-child { border-bottom: 0; }
      .module .lab-ex a { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .module .refs { display: block; grid-column: 2 / -1; }
      .module .refs summary { cursor: pointer; color: var(--accent-text); font: 500 12px var(--font-ui); letter-spacing: normal; text-transform: none; }
      .module .refs .ref-links { display: flex; flex-wrap: wrap; gap: 6px 14px; margin-top: 8px; }
      .progress-track-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
      .progress-levels { display: grid; gap: 8px; margin-top: 14px; }
      .progress-level { display: grid; grid-template-columns: 72px minmax(0, 1fr) 56px; gap: 8px; align-items: center; }
      .progress-level label { font: 500 12px var(--font-ui); letter-spacing: normal; text-transform: none; color: var(--muted); }
      .progress-level .bar { height: 5px; }
      .progress-level .bar.easy > i { background: var(--easy); }
      .progress-level .bar.medium > i { background: var(--medium); }
      .progress-level .bar.hard > i { background: var(--hard); }
      .progress-level .count { color: var(--faint); font: 11px var(--font-mono); text-align: right; }
      .heat-scroll { overflow-x: auto; padding-bottom: 4px; }
      .heatmap { width: max-content; min-width: 100%; }
      .heat-months { display: grid; grid-template-columns: repeat(26, 11px); grid-auto-flow: column; gap: 3px; min-height: 18px; color: var(--faint); font: 12px var(--font-ui); letter-spacing: normal; text-transform: none; }
      .heat-month { white-space: nowrap; overflow: visible; }
      .progress-heat { grid-template-rows: repeat(7, 11px); grid-auto-columns: 11px; width: max-content; overflow: visible; }
      .heat-legend { display: flex; align-items: center; gap: 5px; margin-top: 8px; color: var(--faint); font: 12px var(--font-ui); letter-spacing: normal; text-transform: none; }
      .heat-legend i { width: 11px; height: 11px; border-radius: 2px; background: var(--heat-0); }
      .heat-legend i.l1 { background: var(--heat-1); }
      .heat-legend i.l2 { background: var(--heat-2); }
      .heat-legend i.l3 { background: var(--heat-3); }
      .heat-legend i.l4 { background: var(--accent); }
      .recent-list { display: grid; gap: 2px; }
      .recent-item { display: grid; grid-template-columns: 14px minmax(0, 1fr) auto; gap: 9px; align-items: center; padding: 9px 0; border-bottom: 1px solid var(--border); }
      .recent-item:last-child { border-bottom: 0; }
      .recent-item .recent-title { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .recent-item .recent-meta { display: flex; gap: 8px; justify-content: flex-end; flex-wrap: wrap; color: var(--faint); font: 11px var(--font-mono); }
      .recent-item .recent-fail { color: var(--bad); }
      .recent-item .recent-pass { color: var(--ok); }
      .course { grid-template-columns: minmax(0, 1fr) auto auto auto; }
      .course .ct { min-width: 0; }
      .course .ct a { display: block; overflow: hidden; text-overflow: ellipsis; }
      .course select { min-width: 108px; }
      @media (max-width: 760px) {
        .progress-track-grid { grid-template-columns: 1fr; }
        .module { grid-template-columns: 42px minmax(0, 1fr); }
        .module .module-action { grid-column: 2; justify-self: start; }
        .progress-level { grid-template-columns: 64px minmax(0, 1fr) 48px; }
      }
    `;
    document.head.appendChild(style);
  }

  installStyles();

  function errorPanel(error, title = 'Não foi possível carregar esta tela') {
    const message = error?.message || String(error || 'Erro desconhecido');
    return `<section class="panel views-error" role="alert">
      <div class="error-mark">${A.icon('x')}</div>
      <h2>${A.esc(title)}</h2>
      <p class="dim">A API respondeu com um erro. Tente novamente em alguns instantes.</p>
      <pre class="out err">${A.esc(message)}</pre>
    </section>`;
  }

  function renderPage(content) {
    A.V.innerHTML = `<div class="page">${content}</div>`;
  }

  function renderLoading(label) {
    renderPage(`<section class="panel hud-frame views-loading">${A.spinner(label)}</section>`);
  }

  function pct(value, total) {
    if (!total) return 0;
    return Math.max(0, Math.min(100, (Number(value || 0) / Number(total)) * 100));
  }

  function progressBar(value, total, className = '') {
    return `<div class="bar ${className}"><i style="width:${pct(value, total)}%"></i></div>`;
  }

  function formatDateTime(ts) {
    if (!ts) return '—';
    const d = new Date(ts);
    if (Number.isNaN(d.getTime())) return A.esc(String(ts));
    return d.toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
  }

  function formatSeconds(seconds) {
    if (seconds == null || Number.isNaN(Number(seconds))) return '—';
    const value = Math.max(0, Math.round(Number(seconds)));
    return `${Math.floor(value / 60)}min ${String(value % 60).padStart(2, '0')}s`;
  }

  function titleForDeck(id) {
    if (id === 'mix') return 'Misturado';
    if (id === 'review') return 'Revisar erros';
    return (A.S.boot?.decks || []).find((d) => d.id === id)?.title || id;
  }

  function deckStats(stats, id) {
    const source = stats?.decks?.[id] || {};
    const last = stats?.last || {};
    const lastValues = Object.values(last).filter((value) => typeof value === 'boolean');
    const isSpecial = id === 'mix' || id === 'review';
    if (id === 'review') {
      const wrong = lastValues.filter((value) => value === false).length;
      return { answered: wrong, correct: 0, distinct: wrong, total: wrong, accuracy: null };
    }
    if (id === 'mix') {
      const answered = Number(source.answered ?? 0) || lastValues.length;
      const correct = Number(source.correct ?? 0) || lastValues.filter((value) => value === true).length;
      const total = (A.S.boot?.decks || []).reduce((sum, deck) => sum + Number(deck.count || 0), 0);
      return { answered, correct, distinct: lastValues.length, total, accuracy: answered ? (100 * correct) / answered : null };
    }
    const answered = Number(source.answered ?? 0);
    const correct = Number(source.correct ?? 0);
    const distinct = Number(source.distinct ?? source.seen ?? 0);
    const total = Number((A.S.boot?.decks || []).find((d) => d.id === id)?.count || 0);
    return { answered, correct, distinct, total, accuracy: answered ? (100 * correct) / answered : null, isSpecial };
  }

  function todayAnswers(value) {
    if (typeof value === 'number') return value;
    if (!value || typeof value !== 'object') return 0;
    if (typeof value.total === 'number') return value.total;
    return Object.values(value).reduce((sum, n) => sum + (Number(n) || 0), 0);
  }

  function viewQuizHome() {
    return (async () => {
      A.crumbs(['Teoria']);
      renderLoading('Carregando seus decks...');
      try {
        const progress = await A.api.get('/api/progress');
        const quiz = progress.quiz || {};
        const decks = A.S.boot?.decks || [];
        const wrongCount = Object.values(quiz.last || {}).filter((value) => value === false).length;
        const cards = [
          ...decks.map((deck) => ({ id: deck.id, title: deck.title, count: deck.count, special: false })),
          { id: 'mix', title: 'Misturado', count: decks.reduce((sum, deck) => sum + Number(deck.count || 0), 0), special: true },
          { id: 'review', title: 'Revisar erros', count: wrongCount, special: true, disabled: wrongCount === 0 },
        ];
        const today = todayAnswers(quiz.today);
        renderPage(`<div class="row" style="justify-content:space-between;align-items:flex-end">
          <div><div class="eyebrow">Teoria · revisão espaçada</div><h1>Quiz de entrevistas</h1><p class="lead">Pratique conceitos de engenharia de dados em rodadas curtas e reveja o que ainda não fixou.</p></div>
          <div class="panel" style="padding:12px 16px;min-width:150px"><div class="eyebrow">Hoje</div><strong class="tnum" style="font:700 26px var(--font-ui);color:var(--accent)">${today}</strong><span class="dim" style="display:block;font-size:12px">respostas</span></div>
        </div>
        <section class="panel hud-frame"><div class="panel-head"><h2>Escolha um deck</h2><span class="dim">${cards.length} opções</span></div>
          <div class="decks">${cards.map((card) => {
            const s = deckStats(quiz, card.id);
            const accuracy = s.accuracy == null ? '—' : `${Math.round(s.accuracy)}%`;
            const seen = `${s.distinct}/${s.total}`;
            const caption = card.id === 'review' && card.disabled ? 'Nenhum erro recente' : `${card.count} pergunta${card.count === 1 ? '' : 's'}`;
            return `<button class="panel deck" type="button" data-deck="${A.esc(card.id)}" ${card.disabled ? 'disabled' : ''} aria-label="Abrir deck ${A.esc(card.title)}">
              <div class="row"><div><div class="eyebrow">${card.special ? 'Modo livre' : 'Deck'}</div><h3>${A.esc(card.title)}</h3></div><span class="deck-arrow">${A.icon('right')}</span></div>
              <div class="row" style="justify-content:space-between"><span class="dim">${caption}</span><b class="tnum">${accuracy}</b></div>
              ${progressBar(s.distinct, s.total)}
              <div class="row" style="justify-content:space-between;font-size:12px"><span class="dim">${seen} vistas</span><span class="mono dim">${s.answered} respondidas</span></div>
            </button>`;
          }).join('')}</div>
        </section>`);
        A.$$('.deck', A.V).forEach((button) => {
          button.onclick = () => { location.hash = `#/quiz/${encodeURIComponent(button.dataset.deck)}`; };
        });
      } catch (error) {
        renderPage(errorPanel(error));
      }
    })();
  }

  function quizEndHtml(questions, results, score, deck) {
    const total = questions.length;
    const accuracy = total ? Math.round((100 * score) / total) : 0;
    return `<section class="panel hud-frame quiz-card quiz-finish">
      <div><div class="eyebrow">Rodada concluída · ${A.esc(titleForDeck(deck))}</div><h1>Resultado</h1></div>
      <div class="row" style="align-items:flex-end;gap:18px"><div class="score-big tnum">${score}/${total}</div><div><b class="tnum" style="color:${accuracy >= 70 ? 'var(--ok)' : 'var(--accent)'}">${accuracy}%</b><div class="dim">de acerto</div></div></div>
      <div class="quiz-result-list">${questions.map((question, index) => {
        const result = results[index] || { correct: false };
        const sourceDeck = titleForDeck(question.deck);
        return `<div class="quiz-result ${result.correct ? 'ok' : 'bad'}">
          <span class="result-state">${A.icon(result.correct ? 'check' : 'x')}</span>
          <div class="result-q">${question.q_html}</div><span class="result-deck">${A.esc(sourceDeck)}</span>
        </div>`;
      }).join('')}</div>
      <div class="row"><button class="btn primary" type="button" id="quiz-more">Mais 8</button><a class="btn ghost" href="#/quiz">Outros decks</a></div>
    </section>`;
  }

  function viewQuizDeck(rawDeck) {
    return (async () => {
      const deck = decodeURIComponent(rawDeck);
      A.crumbs([{ label: 'Teoria', href: '#/quiz' }, titleForDeck(deck)]);
      renderLoading('Preparando uma rodada de 8 perguntas...');
      try {
        const data = await A.api.get(`/api/quiz/${encodeURIComponent(deck)}?n=8`);
        const questions = data.questions || [];
        if (!questions.length) {
          renderPage(`<section class="panel hud-frame quiz-card"><div class="eyebrow">${A.esc(titleForDeck(deck))}</div><h1>Deck vazio por enquanto</h1><p class="lead">Não há perguntas disponíveis neste deck. Volte para escolher outro.</p><a class="btn primary" href="#/quiz">Voltar aos decks</a></section>`);
          return;
        }
        const state = { index: 0, score: 0, results: Array(questions.length).fill(null), busy: false };
        const stage = document.createElement('div');
        stage.id = 'quiz-stage';
        A.V.innerHTML = '';
        A.V.appendChild(stage);

        const draw = () => {
          const question = questions[state.index];
          const result = state.results[state.index];
          const dots = questions.map((_, index) => {
            const outcome = state.results[index];
            return `<i class="${outcome ? (outcome.correct ? 'ok' : 'bad') : index === state.index ? 'cur' : ''}" title="Questão ${index + 1}"></i>`;
          }).join('');
          const options = (question.options || []).slice(0, 4).map((option, index) => {
            let stateClass = '';
            if (result) {
              if (index === result.answer) stateClass = 'right';
              if (!result.correct && index === result.choice) stateClass = 'wrong';
            }
            return `<button class="option ${stateClass}" type="button" data-choice="${index}" ${result ? 'disabled' : ''} aria-label="Alternativa ${String.fromCharCode(65 + index)}">
              <span class="k">${String.fromCharCode(65 + index)}</span><span>${option}</span>
            </button>`;
          }).join('');
          stage.innerHTML = `<div class="page"><section class="panel hud-frame quiz-card">
            <div class="row" style="justify-content:space-between;align-items:center"><div class="dots" aria-label="Progresso">${dots}</div><span class="dim tnum">Questão ${state.index + 1} de ${questions.length}</span></div>
            <div class="eyebrow" style="margin-top:18px">${A.esc(titleForDeck(question.deck || deck))}</div>
            <div class="q-text" style="margin-top:6px">${question.q_html}</div>
            <div class="options">${options}</div>
            <div class="quiz-answer-error" aria-live="polite"></div>
            ${result ? `<div class="explain"><b>${result.correct ? 'Resposta correta' : 'Resposta incorreta'}</b>${question.explain_html ? `<div class="md" style="margin-top:6px">${question.explain_html}</div>` : ''}</div>
              <div class="row" style="justify-content:flex-end;margin-top:14px"><button class="btn primary" type="button" id="quiz-next">${state.index + 1 === questions.length ? 'Ver resultado' : 'Próxima'} <span class="kbd">Enter</span></button></div>` : '<p class="dim" style="margin:14px 0 0;font-size:12px">Escolha uma alternativa · teclas 1–4 ou A–D</p>'}
          </section></div>`;
          A.$$('.option', stage).forEach((button) => {
            button.onclick = () => answer(Number(button.dataset.choice));
          });
          const next = A.$('#quiz-next', stage);
          if (next) {
            next.onclick = () => {
              if (state.index + 1 === questions.length) {
                stage.innerHTML = `<div class="page">${quizEndHtml(questions, state.results, state.score, deck)}</div>`;
                A.$('#quiz-more', stage).onclick = () => window.dispatchEvent(new Event('hashchange'));
              } else {
                state.index += 1;
                draw();
              }
            };
            next.focus();
          }
        };

        const answer = async (choice) => {
          if (state.busy || state.results[state.index]) return;
          state.busy = true;
          const buttons = A.$$('.option', stage);
          buttons.forEach((button) => { button.disabled = true; });
          try {
            const result = await A.api.post('/api/quiz/answer', { qid: questions[state.index].id, choice });
            state.results[state.index] = { choice, correct: !!result.correct, answer: Number(result.answer) };
            if (result.correct) state.score += 1;
            A.S.lastAnswer = { question_id: questions[state.index].id, choice };
            draw();
            const next = A.$('#quiz-next', stage);
            if (next) next.insertAdjacentHTML('beforebegin', `<button class="btn sm" data-ai-task="quiz.explain" data-ai-title="Explicar com IA" data-ai-payload='${A.esc(JSON.stringify(A.S.lastAnswer))}'>${A.icon('study')} Explicar com IA</button>`);
          } catch (error) {
            state.busy = false;
            buttons.forEach((button) => { button.disabled = false; });
            const slot = A.$('.quiz-answer-error', stage);
            if (slot) slot.innerHTML = errorPanel(error, 'Não foi possível registrar a resposta');
            A.toast(error.message || 'Não foi possível registrar a resposta.', 'err');
          }
          state.busy = false;
        };

        const onKey = (event) => {
          if (event.target.closest('input, textarea, select, [contenteditable="true"]')) return;
          if (state.results[state.index]) {
            if (event.key === 'Enter') {
              event.preventDefault();
              A.$('#quiz-next', stage)?.click();
            }
            return;
          }
          const key = String(event.key || '').toLowerCase();
          const choice = /^[1-4]$/.test(key) ? Number(key) - 1 : 'abcd'.indexOf(key);
          if (choice >= 0 && choice < 4) {
            event.preventDefault();
            A.$(`.option[data-choice="${choice}"]`, stage)?.click();
          }
        };
        window.addEventListener('keydown', onKey);
        A.onCleanup(() => window.removeEventListener('keydown', onKey));
        draw();
      } catch (error) {
        renderPage(errorPanel(error));
      }
    })();
  }

  function mockResultPanel(run, mocks) {
    if (!run) return '';
    const result = run.result || {};
    const mock = mocks.find((item) => item.id === run.mock_id);
    const items = mock?.items || Object.keys(result.items || {});
    const itemResults = result.items || {};
    return `<section class="panel hud-frame"><div class="panel-head"><div><div class="eyebrow">Último simulado</div><h2>${A.esc(mock?.title || run.mock_id || 'Simulado')}</h2></div><span class="chip ${Number(result.score || 0) === Number(result.total || 0) ? 'easy' : 'medium'}">Resultado</span></div>
      <div class="row" style="align-items:flex-end;gap:24px"><div><div class="score-big tnum">${Number(result.score || 0)}/${Number(result.total || items.length || 0)}</div><span class="dim">questões aprovadas</span></div><div><b class="tnum">${formatSeconds(result.elapsed_s)}</b><div class="dim">de ${formatSeconds(result.limit_s)}</div></div></div>
      <div class="row" style="margin-top:16px;gap:6px">${items.map((id) => {
        const exercise = A.exIndex(id);
        const passed = !!itemResults[id];
        return `<a class="chip ${passed ? 'easy' : 'hard'}" href="#/ex/${encodeURIComponent(id)}" title="${A.esc(exercise?.title || id)}">${A.icon(passed ? 'check' : 'x')} ${A.esc((exercise?.title || id).slice(0, 25))}</a>`;
      }).join('')}</div></section>`;
  }

  function mockBest(runs, mockId) {
    const completed = runs.filter((run) => run.mock_id === mockId && run.finished_at && run.result);
    if (!completed.length) return '—';
    const best = completed.sort((a, b) => {
      const ap = (a.result?.total || 0) ? a.result.score / a.result.total : 0;
      const bp = (b.result?.total || 0) ? b.result.score / b.result.total : 0;
      return bp - ap || new Date(b.finished_at) - new Date(a.finished_at);
    })[0];
    return `${Number(best.result.score || 0)}/${Number(best.result.total || 0)}`;
  }

  function viewMocks() {
    return (async () => {
      A.crumbs(['Simulados']);
      renderLoading('Carregando simulados...');
      let savedResult = null;
      try {
        const raw = sessionStorage.getItem('onsite.mockResult');
        if (raw) savedResult = JSON.parse(raw);
        sessionStorage.removeItem('onsite.mockResult');
      } catch {
        try { sessionStorage.removeItem('onsite.mockResult'); } catch { /* storage indisponível */ }
      }
      try {
        const data = await A.api.get('/api/mocks');
        const mocks = data.mocks || [];
        const runs = data.runs || [];
        const active = A.S.mock;
        const activeBanner = active ? `<section class="panel" style="border-color:var(--border);background:var(--accent-soft)"><div class="row" style="justify-content:space-between"><div><div class="eyebrow">Sessão ativa</div><h2>Simulado em andamento</h2><p class="dim" style="margin:4px 0 0">${A.esc(active.title)} · ${active.minutes} min</p></div><a class="btn primary" href="#/ex/${encodeURIComponent(active.items[0])}">Continuar ${A.icon('right')}</a></div></section>` : '';
        const cards = mocks.map((mock) => `<section class="panel mock-card"><div class="row" style="justify-content:space-between;align-items:flex-start"><div><div class="row">${A.companyChips(Array.isArray(mock.company) ? mock.company : [mock.company].filter(Boolean), 2)}<span class="chip">${mock.minutes} min</span></div><h2 style="margin-top:9px">${A.esc(mock.title)}</h2></div><span class="dim mono">melhor ${A.esc(mockBest(runs, mock.id))}</span></div>
          <p class="lead" style="font-size:13px">${A.esc(mock.description || '')}</p>
          <ol>${(mock.items || []).map((id) => { const exercise = A.exIndex(id); return `<li><a href="#/ex/${encodeURIComponent(id)}">${A.esc(exercise?.title || id)}</a> ${exercise?.level ? A.levelChip(exercise.level) : ''}</li>`; }).join('')}</ol>
          <div class="row" style="justify-content:space-between"><span class="dim">${(mock.items || []).length} exercícios · ordem fixa</span><button class="btn primary mock-start" type="button" data-mock="${A.esc(mock.id)}">${A.icon('play')} Começar</button></div>
          <div class="mock-error-slot" aria-live="polite"></div>
        </section>`).join('');
        const finished = runs.filter((run) => run.finished_at && run.result);
        const history = finished.length ? A.renderTable({
          columns: ['Data', 'Simulado', 'Pontuação', 'Duração'],
          rows: finished.map((run) => [formatDateTime(run.finished_at), mocks.find((mock) => mock.id === run.mock_id)?.title || run.mock_id, `${Number(run.result?.score || 0)}/${Number(run.result?.total || 0)}`, formatSeconds(run.result?.elapsed_s)]),
          row_count: finished.length,
        }) : '<div class="empty">Ainda não há simulados concluídos.</div>';
        renderPage(`${savedResult ? mockResultPanel(savedResult, mocks) : ''}${activeBanner}
          <div class="row" style="justify-content:space-between;align-items:flex-end"><div><div class="eyebrow">Treino cronometrado</div><h1>Simulados</h1><p class="lead">Resolva uma sequência curta de exercícios como em uma entrevista real. O relógio começa junto com o primeiro exercício.</p></div></div>
          <div class="decks">${cards || '<section class="panel"><div class="empty">Nenhum simulado foi configurado ainda.</div></section>'}</div>
          <section class="panel"><div class="panel-head"><h2>Histórico</h2><span class="dim">${finished.length} execução${finished.length === 1 ? '' : 'ões'}</span></div>${history}</section>`);
        A.$$('.mock-start', A.V).forEach((button) => {
          button.onclick = async () => {
            const mock = mocks.find((item) => item.id === button.dataset.mock);
            if (!mock) return;
            button.disabled = true;
            button.innerHTML = A.spinner('Iniciando...');
            try {
              const started = await A.api.post(`/api/mocks/${encodeURIComponent(mock.id)}/start`);
              A.saveMock({ runId: started.run.id, mockId: mock.id, title: mock.title, minutes: mock.minutes, items: mock.items, startedAt: Date.now() });
              A.renderMockBar();
              location.hash = `#/ex/${encodeURIComponent(mock.items[0])}`;
            } catch (error) {
              button.disabled = false;
              button.innerHTML = `${A.icon('play')} Começar`;
              const slot = A.$('.mock-error-slot', button.closest('.mock-card'));
              if (slot) slot.innerHTML = errorPanel(error, 'Não foi possível iniciar o simulado');
              A.toast(error.message || 'Não foi possível iniciar o simulado.', 'err');
            }
          };
        });
      } catch (error) {
        renderPage(errorPanel(error));
      }
    })();
  }

  function dataGroups(schema) {
    const groups = {};
    Object.entries(schema || {}).forEach(([name, info]) => {
      const domain = info.domain || 'Outros';
      (groups[domain] ||= []).push({ name, info });
    });
    return Object.entries(groups).sort((a, b) => a[0].localeCompare(b[0])).map(([domain, tables]) => [domain, tables.sort((a, b) => a.name.localeCompare(b.name))]);
  }

  function dataOverview() {
    return 'Domínios de prática: E-commerce/Amazon, Social/Meta, Rides/Uber, Stays/Airbnb, Streaming/Netflix, Ads, HR e Raw/ETL.';
  }

  function viewData(rawTable) {
    return (async () => {
      A.crumbs([{ label: 'Dados' }, rawTable || 'Explorador']);
      if (!A.S.boot) {
        try { await A.refreshBoot(); } catch (error) { renderPage(errorPanel(error)); return; }
      }
      const schema = A.S.boot?.schema || {};
      const names = Object.keys(schema);
      if (!names.length) {
        renderPage(`<section class="panel hud-frame"><h1>Dados indisponíveis</h1><p class="lead">O catálogo de tabelas ainda não foi carregado.</p></section>`);
        return;
      }
      let selected = rawTable && schema[decodeURIComponent(rawTable)] ? decodeURIComponent(rawTable) : names[0];
      let drawToken = 0;
      const draw = async (name) => {
        selected = name;
        drawToken += 1;
        const token = drawToken;
        const routeHash = location.hash;
        const info = schema[name];
        A.crumbs([{ label: 'Dados' }, name]);
        const groups = dataGroups(schema);
        renderPage(`<div><div class="eyebrow">Explorador de dados mockados</div><h1>Dados</h1><p class="data-overview dim">${dataOverview()}</p></div>
          <div class="data-layout"><aside class="panel table-list" aria-label="Tabelas do catálogo">${groups.map(([domain, tables]) => `<div class="grp">${A.esc(domain)}</div>${tables.map(({ name: tableName, info: tableInfo }) => `<button type="button" class="${tableName === name ? 'on' : ''}" data-table="${A.esc(tableName)}"><span>${A.esc(tableName)}</span><span>${Number(tableInfo.rows || 0).toLocaleString('pt-BR')}</span></button>`).join('')}`).join('')}</aside>
            <section class="panel hud-frame data-detail"><div class="panel-head"><div><div class="eyebrow">${A.esc(info.domain || 'Tabela')}</div><h2>${A.esc(name)}</h2></div><span class="chip tnum">${Number(info.rows || 0).toLocaleString('pt-BR')} linhas</span></div>
              <p class="lead">${A.esc(info.description || '')}</p><div class="cols" style="padding:14px 0 16px">${(info.columns || []).map((column) => `<span class="col">${A.esc(column.name)}<i>${A.esc(column.type)}</i></span>`).join('')}</div>
              <div class="table-actions"><button class="btn cyan" type="button" id="open-playground">${A.icon('play')} Consultar no Playground</button><span class="dim">Amostra de até 50 linhas</span></div>
              <div class="data-sample" style="margin-top:16px"><div class="views-loading">${A.spinner('Lendo a amostra...')}</div></div>
            </section></div>`);
        A.$$('[data-table]', A.V).forEach((button) => {
          button.onclick = () => {
            const nextHash = `#/data/${encodeURIComponent(button.dataset.table)}`;
            if (location.hash === nextHash) draw(button.dataset.table);
            else location.hash = nextHash;
          };
        });
        A.$('#open-playground', A.V).onclick = () => {
          try {
            localStorage.setItem('onsite.play.engine', 'sql');
            localStorage.setItem('onsite.play.sql', `SELECT *\nFROM ${name}\nLIMIT 50;\n`);
            location.hash = '#/playground';
          } catch (error) {
            A.toast(error.message || 'Não foi possível preparar o Playground.', 'err');
          }
        };
        try {
          const table = await A.api.get(`/api/table/${encodeURIComponent(name)}?limit=50`);
          A.S.lastTable = { table: name, sample: { columns: table.columns, rows: table.rows.slice(0, 5), row_count: table.row_count } };
          if (token !== drawToken || location.hash !== routeHash) return;
          const sample = A.$('.data-sample', A.V);
          if (sample) sample.innerHTML = A.renderTable(table, { maxHeight: '520px' });
        } catch (error) {
          if (token !== drawToken || location.hash !== routeHash) return;
          const sample = A.$('.data-sample', A.V);
          if (sample) sample.innerHTML = errorPanel(error, 'Não foi possível ler a tabela');
        }
      };
      await draw(selected);
    })();
  }

  function viewSparkLab() {
    return (async () => {
      A.crumbs(['Spark Lab']);
      renderLoading('Carregando o Spark Lab...');
      try {
        const data = await A.api.get('/api/sparklab');
        const modules = data.modules || [];
        const next = data.next;
        A.S.sparklabModule = next?.module || data.modules?.[0]?.id;
        const warning = data.jupyter ? '' : `<section class="panel" style="border-color:var(--border);background:var(--accent-soft)"><div class="eyebrow">JupyterLab desligado</div><h2>Inicie o ambiente do Spark Lab</h2><p class="lead">O notebook track precisa do JupyterLab na porta 8888. O comando abaixo inicia o JupyterLab e este app.</p><pre class="out">powershell -ExecutionPolicy Bypass -File .\\start.ps1</pre></section>`;
        renderPage(`<div><div class="eyebrow">Trilha de notebooks · Spark</div><h1>Spark Lab</h1><p class="lead">Esta é a trilha de notebooks do Spark Lab anterior: use o JupyterLab para estudar e resolva os exercícios autocorrigidos com <code>check()</code>.</p></div>${warning}
          <div class="stack">${modules.map((module) => `<section class="panel module ${next?.module === module.id ? 'is-next' : ''}">
            <div class="mid">${A.esc(String(module.id).replace(/^.*?([0-9]+).*$/, '$1'))}</div><div class="module-main"><div class="eyebrow">${next?.module === module.id ? 'Próximo módulo' : `Módulo ${A.esc(String(module.id))}`}</div><h2 style="margin-top:3px">${A.esc(module.title)}</h2><p class="lead" style="margin-top:6px">${A.esc(module.summary || '')}</p><div class="row" style="margin-top:10px">${(module.topics || []).map((topic) => `<span class="chip">${A.esc(topic)}</span>`).join('')}</div><div class="module-progress"><div class="row" style="justify-content:space-between;font-size:12px;margin-bottom:6px"><span class="dim">Progresso</span><span class="tnum">${module.done}/${module.total}</span></div>${progressBar(module.done, module.total, 'cyan')}</div><div class="module-exercises">${(module.exercises || []).map((exercise) => { const catalogExercise = A.exIndex(exercise.id); const label = catalogExercise ? `<a href="#/ex/${encodeURIComponent(exercise.id)}">${A.esc(exercise.title)}</a>` : `<span>${A.esc(exercise.title)}</span>`; const level = exercise.level ? `<span class="chip">Nível ${A.esc(exercise.level)}</span>` : ''; return `<div class="lab-ex"><span class="state ${A.esc(exercise.state || 'new')}" title="${A.esc(exercise.state || 'novo')}"></span>${label}${level}</div>`; }).join('')}</div></div><a class="btn cyan module-action" href="${A.esc(module.notebook || '#')}" target="_blank" rel="noopener">${A.icon('external')} Abrir notebook</a>
            ${(module.references || []).length ? `<details class="refs"><summary>Referências (${module.references.length})</summary><div class="ref-links">${module.references.map((reference) => `<a href="${A.esc(reference.url || '#')}" target="_blank" rel="noopener">${A.esc(reference.title || reference.source || reference.url || 'Fonte')}</a>`).join('')}</div></details>` : ''}
          </section>`).join('')}</div>`);
      } catch (error) {
        renderPage(errorPanel(error));
      }
    })();
  }

  const DATA_CAMP_STATUS = { todo: 'A fazer', doing: 'Fazendo', done: 'Feito', skip: 'Pular' };

  function viewDataCamp() {
    return (async () => {
      A.crumbs(['DataCamp']);
      renderLoading('Carregando cursos do DataCamp...');
      try {
        const data = await A.api.get('/api/datacamp');
        const areas = data.areas || [];
        const status = { ...(data.status || {}) };
        const allCourses = () => areas.flatMap((area) => area.courses || []);
        const counts = () => {
          const values = allCourses().map((course) => status[course.id] || 'todo');
          return { done: values.filter((value) => value === 'done').length, doing: values.filter((value) => value === 'doing').length, total: values.length };
        };
        const summaryHtml = () => {
          const current = counts();
          return `<section class="panel hud-frame" id="dc-summary"><div class="row" style="justify-content:space-between;align-items:flex-end"><div><div class="eyebrow">Plano de cursos</div><h1>DataCamp</h1><p class="lead">Acompanhe cursos externos por área. O botão Abrir leva à busca do DataCamp porque os slugs mudam com frequência.</p></div><div class="row tnum"><span style="color:var(--ok)">${current.done} feitos</span><span class="dim">·</span><span style="color:var(--accent)">${current.doing} fazendo</span><span class="dim">·</span><span class="dim">${current.total} no total</span></div></div><div style="margin-top:14px">${progressBar(current.done, current.total, 'ok')}</div></section>`;
        };
        const areaHtml = areas.map((area) => `<section class="panel"><div class="panel-head"><h2>${A.esc(area.title)}</h2><span class="dim">${(area.courses || []).length} cursos</span></div>${(area.courses || []).map((course) => {
          const current = status[course.id] || 'todo';
          const searchUrl = `https://www.datacamp.com/search?q=${encodeURIComponent(course.title)}`;
          return `<div class="course ${current === 'done' ? 'done' : ''}" data-course-row="${A.esc(course.id)}"><div class="ct"><a href="${A.esc(searchUrl)}" target="_blank" rel="noopener">${A.esc(course.title)}</a></div><span class="kind">${A.esc(course.kind || 'curso')}</span><select aria-label="Status de ${A.esc(course.title)}" data-course="${A.esc(course.id)}">${Object.entries(DATA_CAMP_STATUS).map(([value, label]) => `<option value="${value}" ${value === current ? 'selected' : ''}>${label}</option>`).join('')}</select><a class="btn ghost sm" href="${A.esc(searchUrl)}" target="_blank" rel="noopener">Abrir ${A.icon('external')}</a></div>`;
        }).join('')}</section>`).join('');
        renderPage(`${summaryHtml()}<div class="stack">${areaHtml || '<section class="panel"><div class="empty">Nenhuma área configurada.</div></section>'}</div>`);
        const messageSlot = document.createElement('div');
        messageSlot.id = 'dc-message';
        A.V.firstElementChild.insertBefore(messageSlot, A.V.firstElementChild.children[1] || null);
        const refreshSummary = () => {
          const current = A.$('#dc-summary', A.V);
          if (current) current.outerHTML = summaryHtml();
        };
        A.$$('select[data-course]', A.V).forEach((select) => {
          select.onchange = async () => {
            const courseId = select.dataset.course;
            const row = select.closest('.course');
            const previous = status[courseId] || 'todo';
            const value = select.value;
            select.disabled = true;
            try {
              await A.api.put(`/api/datacamp/${encodeURIComponent(courseId)}`, { status: value });
              status[courseId] = value;
              row.classList.toggle('done', value === 'done');
              messageSlot.innerHTML = '';
              refreshSummary();
              A.toast('Status do curso atualizado.', 'ok');
            } catch (error) {
              select.value = previous;
              messageSlot.innerHTML = errorPanel(error, 'Não foi possível atualizar o curso');
              A.toast(error.message || 'Não foi possível atualizar o curso.', 'err');
            } finally {
              select.disabled = false;
            }
          };
        });
      } catch (error) {
        renderPage(errorPanel(error));
      }
    })();
  }

  function quizAccuracy(stats) {
    let answered = Number(stats?.answered || 0);
    let correct = Number(stats?.correct || 0);
    if (stats?.decks && typeof stats.decks === 'object') {
      const values = Object.values(stats.decks);
      if (!answered) answered = values.reduce((sum, deck) => sum + Number(deck.answered || 0), 0);
      if (!correct) correct = values.reduce((sum, deck) => sum + Number(deck.correct || 0), 0);
    }
    if (!answered) {
      const last = Object.values(stats?.last || {}).filter((value) => typeof value === 'boolean');
      answered = last.length;
      correct = last.filter(Boolean).length;
    }
    return { answered, correct, pct: answered ? (100 * correct) / answered : null };
  }

  function heatLevel(n) {
    if (!n) return '';
    if (n < 2) return 'l1';
    if (n < 4) return 'l2';
    if (n < 7) return 'l3';
    return 'l4';
  }

  function heatmapHtml(days) {
    const normalized = Array.isArray(days) ? days : [];
    const weeks = Array.from({ length: 26 }, (_, index) => normalized.slice(index * 7, index * 7 + 7));
    while (weeks.length < 26) weeks.push([]);
    const segments = [];
    weeks.forEach((week, index) => {
      const day = week[0]?.day || '';
      const month = day.slice(0, 7) || '—';
      const previous = segments[segments.length - 1];
      if (previous && previous.month === month) previous.span += 1;
      else segments.push({ month, span: 1, index });
    });
    const labels = segments.filter((segment) => segment.span >= 2).map((segment) => {
      const label = segment.month === '—' ? '—' : new Date(`${segment.month}-01T12:00:00`).toLocaleDateString('pt-BR', { month: 'short' }).replace('.', '');
      return `<span class="heat-month" style="grid-column:${segment.index + 1} / span ${segment.span}">${A.esc(label)}</span>`;
    }).join('');
    const cells = weeks.map((week) => Array.from({ length: 7 }, (_, row) => {
      const day = week[row];
      if (!day) return '<i aria-hidden="true"></i>';
      const title = `${day.day}: ${day.n || 0} atividade${Number(day.n || 0) === 1 ? '' : 's'}`;
      return `<i class="${heatLevel(Number(day.n || 0))}" title="${A.esc(title)}" aria-label="${A.esc(title)}"></i>`;
    }).join('')).join('');
    return `<div class="heat-scroll"><div class="heatmap"><div class="heat-months">${labels}</div><div class="heat progress-heat">${cells}</div></div></div><div class="heat-legend"><span>Menos</span><i></i><i class="l1"></i><i class="l2"></i><i class="l3"></i><i class="l4"></i><span>Mais</span></div>`;
  }

  function progressTrackHtml(track) {
    const levels = ['easy', 'medium', 'hard'];
    return `<section class="panel"><div class="panel-head"><h2>${A.esc(track.title)}</h2><span class="tnum">${track.done}/${track.total}</span></div>${progressBar(track.done, track.total)}<div class="progress-levels">${levels.map((level) => {
      const value = track.levels?.[level] || { done: 0, total: 0 };
      return `<div class="progress-level"><label>${A.esc(A.LEVEL_PT[level] || level)}</label>${progressBar(value.done, value.total, level)}<span class="count">${value.done}/${value.total}</span></div>`;
    }).join('')}</div></section>`;
  }

  /* Assuntos (tags) com menor taxa de acerto, com exercicios e guia para atacar cada um. */
  function weakTopicsHtml(topics) {
    if (!topics.length) return '<div class="empty">Ainda sem dados: aparecem aqui os assuntos em que você mais erra (a partir de 2 tentativas).</div>';
    return `<div style="display:grid;gap:10px">${topics.map((t) => `<div class="row" style="justify-content:space-between;align-items:flex-start;padding:8px 0;border-bottom:1px solid var(--border)">
      <div><b>${A.esc(t.tag)}</b><div class="dim" style="font-size:12px">${t.solved}/${t.attempted} resolvidos · ${t.attempts} tentativas${t.guide ? ` · <a href="#/guide/${encodeURIComponent(t.guide.id)}">${A.esc(t.guide.title)}</a>` : ''}</div>
      <div class="row" style="margin-top:6px">${t.exercises.map((id) => `<a class="chip" href="#/ex/${encodeURIComponent(id)}">${A.esc(A.exIndex(id)?.title || id)}</a>`).join('')}</div></div>
      <b class="tnum" style="color:${t.accuracy < 0.5 ? 'var(--bad)' : 'var(--medium)'}">${Math.round(t.accuracy * 100)}%</b></div>`).join('')}</div>`;
  }

  function recentAttemptsHtml(recent) {
    if (!recent?.length) return '<div class="empty">Ainda não há tentativas registradas.</div>';
    return `<div class="recent-list">${recent.map((attempt) => `<div class="recent-item"><span class="state ${attempt.passed ? 'done' : 'tried'}" title="${attempt.passed ? 'Aprovado' : 'Não aprovado'}"></span><div class="recent-title"><a href="#/ex/${encodeURIComponent(attempt.exercise_id)}">${A.esc(attempt.title || attempt.exercise_id)}</a><div class="dim" style="font-size:12px">${A.esc(attempt.track || '')}${attempt.reason ? ` · ${A.esc(attempt.reason)}` : ''}</div></div><div class="recent-meta"><span class="${attempt.passed ? 'recent-pass' : 'recent-fail'}">${attempt.passed ? 'passou' : 'falhou'}</span><span>${A.esc(A.ago(attempt.ts))}</span><span>${A.esc(A.fmtMs(attempt.ms))}</span></div></div>`).join('')}</div>`;
  }

  function viewProgress() {
    return (async () => {
      A.crumbs(['Progresso']);
      renderLoading('Calculando seu progresso...');
      try {
        const data = await A.api.get('/api/progress');
        const tracks = data.tracks || [];
        const exerciseDone = tracks.reduce((sum, track) => sum + Number(track.done || 0), 0);
        const exerciseTotal = tracks.reduce((sum, track) => sum + Number(track.total || 0), 0);
        const quiz = quizAccuracy(data.quiz || {});
        const deckStatsMap = data.quiz?.decks || {};
        const deckRows = (data.decks || []).map((deck) => {
          const s = deckStatsMap[deck.id] || {};
          const answered = Number(s.answered || 0);
          const correct = Number(s.correct || 0);
          const accuracy = answered ? `${Math.round((100 * correct) / answered)}%` : '—';
          return `<div class="row" style="justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)"><span>${A.esc(deck.title)}</span><span class="tnum"><b>${accuracy}</b><span class="dim" style="margin-left:8px">${answered}/${deck.count}</span></span></div>`;
        }).join('') || '<div class="empty">Nenhum deck configurado.</div>';
        const spark = data.sparklab || { done: 0, total: 0 };
        const datacamp = data.datacamp || { done: 0, doing: 0, total: 0 };
        const mockRows = (data.mocks || []).filter((run) => run.finished_at && run.result).map((run) => [formatDateTime(run.finished_at), (A.S.boot?.mocks || []).find((mock) => mock.id === run.mock_id)?.title || run.mock_id, `${Number(run.result?.score || 0)}/${Number(run.result?.total || 0)}`, formatSeconds(run.result?.elapsed_s)]);
        const mockTable = mockRows.length ? A.renderTable({ columns: ['Data', 'Simulado', 'Pontuação', 'Duração'], rows: mockRows, row_count: mockRows.length }) : '<div class="empty">Ainda não há simulados concluídos.</div>';
        renderPage(`<div><div class="eyebrow">Painel de desempenho</div><h1>Progresso</h1><p class="lead">Uma visão compacta do que você praticou, resolveu e ainda precisa revisar.</p></div>
          <section class="statgrid"><div class="panel stat"><b class="tnum">${Number(data.streak || 0)}</b><span>dias de sequência</span></div><div class="panel stat"><b class="tnum">${Number(data.active_days || 0)}</b><span>dias ativos</span></div><div class="panel stat"><b class="tnum">${exerciseDone}/${exerciseTotal}</b><span>exercícios resolvidos</span></div><div class="panel stat"><b class="tnum">${quiz.pct == null ? '—' : `${Math.round(quiz.pct)}%`}</b><span>acerto no quiz</span></div></section>
          <section class="panel hud-frame"><div class="panel-head"><h2>Atividade · 26 semanas</h2><span class="dim">${Number(data.active_days || 0)} dias ativos</span></div>${heatmapHtml(data.heatmap)} </section>
          <div class="progress-track-grid">${tracks.map(progressTrackHtml).join('')}</div>
          <div class="grid-2"><section class="panel"><div class="panel-head"><h2>Quiz por deck</h2><span class="dim tnum">${quiz.correct}/${quiz.answered}</span></div>${deckRows}</section><section class="panel"><div class="panel-head"><h2>Trilhas extras</h2></div><div class="row" style="justify-content:space-between;padding:10px 0;border-bottom:1px solid var(--border)"><span><a href="#/sparklab">Spark Lab</a></span><b class="tnum">${spark.done}/${spark.total}</b></div><div class="row" style="justify-content:space-between;padding:10px 0"><span><a href="#/datacamp">DataCamp</a></span><b class="tnum">${datacamp.done} feitos · ${datacamp.doing} fazendo · ${datacamp.total} no total</b></div>${progressBar(spark.done, spark.total, 'cyan')}</section></div>
          <div class="grid-2"><section class="panel"><div class="panel-head"><h2>Tentativas recentes</h2><span class="dim">${(data.recent || []).length}</span></div>${recentAttemptsHtml(data.recent || [])}</section><section class="panel"><div class="panel-head"><h2>Últimos simulados</h2><a class="btn ghost sm" href="#/mocks">Abrir simulados</a></div>${mockTable}</section></div>
          <section class="panel"><div class="panel-head"><h2>Pontos fracos</h2><span class="dim">${Number(data.reviews_due || 0)} revisão(ões) pendente(s)</span></div>${weakTopicsHtml(data.weak_topics || [])}</section>
          <section class="panel" id="storage-panel"><div class="panel-head"><h2>Seus dados</h2><span class="dim" id="storage-version"></span></div><div id="storage-body" class="dim">Carregando...</div></section>`);
        wireStorage();
      } catch (error) {
        renderPage(errorPanel(error));
      }
    })();
  }

  /* Painel "Seus dados": onde o progresso fica, backups diarios, exportar e importar. */
  async function wireStorage() {
    const body = document.getElementById('storage-body');
    if (!body) return;
    const info = await A.api.get('/api/storage');
    const last = info.backups[info.backups.length - 1];
    document.getElementById('storage-version').textContent = `schema v${info.schema_version}`;
    body.innerHTML = `<p style="margin:0 0 10px">Cada verificação (acerto ou erro, tempo e motivo), rascunho, resposta do quiz, texto, simulado e guia lido fica salvo em <code>${A.esc(info.path)}</code>, fora do git.</p>
      <p style="margin:0 0 12px">Backup automático diário em <code>${A.esc(info.backup_dir)}</code> (últimos 14 dias). ${last ? `Último: <b>${A.esc(last)}</b>.` : 'Nenhum ainda.'}</p>
      <div class="row"><a class="btn sm" href="/api/export" download>${A.icon('external')} Exportar progresso (JSON)</a>
      <label class="btn ghost sm" style="cursor:pointer">Importar...<input type="file" accept="application/json,.json" id="import-file" hidden></label>
      ${window.chrome?.webview ? '<button class="btn ghost sm" data-native-open="data">Abrir pasta dos dados</button><button class="btn ghost sm" data-native-open="backups">Abrir backups</button>' : ''}</div>`;
    /* no app nativo (Delta.exe, WebView2) a pagina pede ao app para abrir a pasta no Explorer */
    body.querySelectorAll('[data-native-open]').forEach((b) => b.addEventListener('click', () => window.chrome.webview.postMessage(`open:${b.dataset.nativeOpen}`)));
    document.getElementById('import-file').addEventListener('change', async (event) => {
      const file = event.target.files[0];
      if (!file) return;
      if (!confirm('Importar substitui o progresso atual por este arquivo. O banco atual vai antes para a pasta de backups. Continuar?')) return;
      try {
        const res = await A.api.post('/api/import', JSON.parse(await file.text()));
        A.toast(`Progresso importado (${Object.values(res.tables).reduce((a, b) => a + b, 0)} registros).`, 'ok');
        A.refreshBoot();
        viewProgress();
      } catch (error) {
        A.toast(`Não consegui importar: ${A.esc(error.message)}`, 'err');
      }
    });
  }

  A.registerView(/^#\/quiz$/, viewQuizHome);
  A.registerView(/^#\/quiz\/([\w-]+)$/, viewQuizDeck);
  A.registerView(/^#\/mocks$/, viewMocks);
  A.registerView(/^#\/data(?:\/(\w+))?$/, viewData);
  A.registerView(/^#\/sparklab$/, viewSparkLab);
  A.registerView(/^#\/datacamp$/, viewDataCamp);
  A.registerView(/^#\/progress$/, viewProgress);
})();
