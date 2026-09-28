"""Tarefas de IA, uma por funcionalidade do app (padrao Strategy).

Cada :class:`AITask` sabe montar o prompt da sua funcionalidade a partir do contexto do servidor (catalogo, progresso)
e do que a tela enviou (codigo, resultado, pergunta). O servico (:mod:`studio.ai.service`) escolhe o provedor e roda a
tarefa em segundo plano; a tela so conhece o nome da tarefa.

Regra comum a todas: responder em portugues do Brasil, direto ao ponto, como um mentor de entrevistas de Data
Engineering. Tarefas de exercicio nunca entregam a solucao completa enquanto o aluno ainda nao passou.
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from typing import ClassVar

import yaml

from studio import insights, planner, spaced, store
from studio.ai.providers import AIError
from studio.paths import ROOT

TUTOR = ("Você é o tutor do delta, um app de preparação para entrevistas de Data Engineering em empresas como Meta, "
         "Amazon, Airbnb, Uber, Netflix, Google e Databricks. Responda em português do Brasil, com acentuação "
         "correta, em markdown, de forma direta e específica: cite nomes de colunas, funções e trechos do código do "
         "aluno. Termos técnicos e código ficam em inglês. Não invente dados que não estão no contexto.")
MAX_CODE = 12_000
MAX_TEXT = 8_000


def _cut(text, limit: int = MAX_TEXT) -> str:
    """Texto truncado para caber no prompt."""
    text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[:limit] + "\n... (cortado)"


def _table(res: dict | None, rows: int = 8) -> str:
    """Tabela de resultado (colunas e primeiras linhas) em texto compacto."""
    if not res:
        return "(sem tabela)"
    head = " | ".join(map(str, res.get("columns") or []))
    body = "\n".join(" | ".join(map(str, r)) for r in (res.get("rows") or [])[:rows])
    return f"{head}\n{body}\n({res.get('row_count', '?')} linhas)"


@dataclass
class TaskContext:
    """Entradas de uma tarefa.

    :ivar cat: catalogo de conteudo.
    :ivar tables: schema das tabelas mockadas.
    :ivar payload: o que a tela enviou (ids, codigo, resultado, pergunta).
    :ivar lang: idioma da interface.
    """

    cat: object
    tables: dict
    payload: dict
    lang: str = "pt"

    def get(self, key: str, required: bool = True):
        """Campo do payload.

        :raises AIError: se for obrigatorio e estiver vazio.
        """
        value = self.payload.get(key)
        if required and value in (None, "", [], {}):
            raise AIError(f"faltou '{key}' para esta tarefa")
        return value

    def exercise(self) -> dict:
        """Exercicio indicado por ``exercise_id``."""
        ex = self.cat.exercises.get(self.get("exercise_id"))
        if not ex:
            raise AIError("exercicio nao encontrado")
        return ex

    def question(self) -> str:
        """Pergunta livre do aluno (obrigatoria nas tarefas de pergunta)."""
        return _cut(self.get("question"), 2000)


class AITask(ABC):
    """Estrategia de uma funcionalidade com apoio de IA.

    :cvar name: identificador usado pela interface (``exercise.hint``...).
    :cvar title: rotulo do botao/painel.
    :cvar feature: tela onde aparece.
    :cvar asks: ``True`` quando a tarefa recebe uma pergunta livre do aluno.
    :cvar system: papel do modelo.
    """

    name: ClassVar[str]
    title: ClassVar[str]
    feature: ClassVar[str]
    asks: ClassVar[bool] = False
    system: ClassVar[str] = TUTOR

    @abstractmethod
    def build(self, ctx: TaskContext) -> str:
        """Monta o prompt.

        :param ctx: contexto da tarefa.
        :returns: prompt completo.
        :raises AIError: se faltar contexto.
        """

    def context_key(self, ctx: TaskContext) -> str:
        """Chave do historico (a qual exercicio/guia/tela a conversa pertence)."""
        for key in ("exercise_id", "guide_id", "question_id", "run_id", "table", "module_id", "page"):
            if ctx.payload.get(key):
                return f"{key}:{ctx.payload[key]}"
        return self.feature

    def describe(self) -> dict:
        """Metadados para a interface."""
        return {"name": self.name, "title": self.title, "feature": self.feature, "asks": self.asks}


# ------------------------------------------------------------------ exercicios de codigo
def _exercise_block(ctx: TaskContext, ex: dict) -> str:
    tables = ""
    for t in ex.get("tables") or []:
        info = ctx.tables.get(t)
        if info:
            cols = ", ".join(f"{c['name']} {c['type']}" for c in info["columns"])
            tables += f"- {t}({cols})\n"
    return (f"## Exercicio {ex['id']} ({ex['track']}, {ex['level']}, motor {ex['engine']})\n"
            f"{_cut(ex.get('prompt', ''), 5000)}\n\n## Tabelas\n{tables or '(sem tabelas)'}")


class ExerciseHint(AITask):
    """Proxima dica, sem entregar a solucao."""

    name, title, feature = "exercise.hint", "Dica da IA", "Exercicios"

    def build(self, ctx):
        ex = ctx.exercise()
        hints = "\n".join(f"- {h}" for h in ex.get("hints") or [])
        return (f"{_exercise_block(ctx, ex)}\n\n## Dicas que o app ja oferece\n{hints or '(nenhuma)'}\n\n"
                f"## Codigo atual do aluno\n```\n{_cut(ctx.get('code', False) or '', MAX_CODE)}\n```\n\n"
                "Tarefa: de UMA proxima dica para o aluno avancar a partir do codigo atual. Aponte o conceito ou a "
                "funcao que falta e por que, com no maximo um trecho curto de codigo ilustrativo (nunca a solucao "
                "completa). Maximo 150 palavras.")


class ExerciseExplainError(AITask):
    """Explica por que a verificacao reprovou."""

    name, title, feature = "exercise.explain_error", "Explicar o erro", "Exercicios"

    def build(self, ctx):
        ex = ctx.exercise()
        res = ctx.get("result")
        detail = (f"Motivo: {res.get('reason')}\n\nEsperado:\n{_table(res.get('expected'))}\n\n"
                  f"Recebido:\n{_table(res.get('got'))}\n\nTestes: {_cut(res.get('tests') or [], 3000)}\n"
                  f"Saida: {_cut(res.get('stdout') or res.get('error') or '', 2000)}")
        return (f"{_exercise_block(ctx, ex)}\n\n## Codigo do aluno\n```\n{_cut(ctx.get('code'), MAX_CODE)}\n```\n\n"
                f"## Resultado da verificacao\n{detail}\n\n"
                "Tarefa: explique a causa mais provavel da reprovacao, apontando a linha ou o conceito do codigo do "
                "aluno, e diga como ele pode confirmar (uma consulta ou print para investigar). Nao reescreva a "
                "solucao inteira. Maximo 200 palavras.")


class ExerciseReview(AITask):
    """Revisao de codigo como entrevistador; compara com a referencia so se o aluno ja passou."""

    name, title, feature = "exercise.review_code", "Revisar meu codigo", "Exercicios"

    def build(self, ctx):
        ex = ctx.exercise()
        st = store.status().get(ex["id"], {})
        reference = ""
        if st.get("passed") or st.get("solution_seen"):
            reference = f"\n## Solucao de referencia (o aluno ja passou ou ja viu)\n```\n{_cut(ex.get('solution', ''), MAX_CODE)}\n```\n"
        return (f"{_exercise_block(ctx, ex)}\n\n## Codigo do aluno\n```\n{_cut(ctx.get('code'), MAX_CODE)}\n```\n"
                f"{reference}\nTarefa: revise como um entrevistador senior. Secoes: **Correcao** (casos de borda, "
                "nulos, empates), **Performance** (complexidade, shuffles/joins, o que muda em escala), **Clareza**, "
                "**Como o entrevistador continuaria** (2 follow-ups). Se houver referencia, compare as abordagens. "
                "Maximo 300 palavras.")


# ------------------------------------------------------------------ quiz, guias, spark lab
class QuizExplain(AITask):
    """Explica uma pergunta do quiz a fundo."""

    name, title, feature = "quiz.explain", "Explicar com IA", "Teoria"

    def build(self, ctx):
        q = ctx.cat.questions.get(ctx.get("question_id"))
        if not q:
            raise AIError("pergunta nao encontrada")
        options = "\n".join(f"{i}. {o}" for i, o in enumerate(q.get("options") or []))
        chosen = ctx.payload.get("choice")
        return (f"## Pergunta ({q['deck']})\n{q['q']}\n\n## Alternativas\n{options}\n\n"
                f"Correta: {q['answer']}. O aluno escolheu: {chosen if chosen is not None else '(nao respondeu)'}.\n"
                f"Explicacao do app: {q.get('explain', '')}\n\n"
                "Tarefa: explique o conceito por tras da resposta correta com um exemplo concreto de pipeline ou "
                "consulta, diga por que a alternativa escolhida (se errada) e tentadora e esta errada, e termine com "
                "uma frase de como responder isso numa entrevista. Maximo 220 palavras.")


class GuideAsk(AITask):
    """Perguntas sobre um guia de estudo."""

    name, title, feature, asks = "guide.ask", "Perguntar sobre o guia", "Estudo", True

    def build(self, ctx):
        g = ctx.cat.guides.get(ctx.get("guide_id"))
        if not g:
            raise AIError("guia nao encontrado")
        refs = "\n".join(f"- {ctx.cat.library[r['ref']]['title']} ({r.get('where', '')})"
                         for r in g.get("references") or [] if r.get("ref") in ctx.cat.library)
        return (f"## Guia: {g['title']}\n{_cut(g['body'], 9000)}\n\n## Referencias do guia\n{refs}\n\n"
                f"## Pergunta do aluno\n{ctx.question()}\n\n"
                "Responda com base no guia; se precisar ir alem dele, diga que esta indo alem e indique qual "
                "referencia do guia aprofunda o ponto. Maximo 250 palavras.")


class SparkLabAsk(AITask):
    """Perguntas sobre um modulo da trilha de notebooks."""

    name, title, feature, asks = "sparklab.ask", "Perguntar sobre o modulo", "Spark Lab", True

    def build(self, ctx):
        mods = yaml.safe_load((ROOT / "curriculum.yaml").read_text(encoding="utf-8"))["modules"]
        m = next((m for m in mods if m["id"] == ctx.get("module_id")), None)
        if not m:
            raise AIError("modulo nao encontrado")
        exs = "\n".join(f"- {e['id']}: {e['title']}" for e in m.get("exercises") or [])
        return (f"## Modulo {m['id']}: {m['title']}\n{m.get('summary', '')}\nTopicos: {', '.join(m.get('topics', []))}\n"
                f"Exercicios do notebook:\n{exs}\n\n## Pergunta do aluno\n{ctx.question()}\n\n"
                "Responda como tutor de PySpark, com exemplo curto quando ajudar. Maximo 250 palavras.")


# ------------------------------------------------------------------ simulados, progresso, plano
class MockDebrief(AITask):
    """Debrief de um simulado encerrado, como o entrevistador daria."""

    name, title, feature = "mock.debrief", "Debrief com IA", "Simulados"

    def build(self, ctx):
        run = store.mock_run(int(ctx.get("run_id")))
        if not run or not run.get("result"):
            raise AIError("simulado nao encontrado ou ainda nao encerrado")
        mock = next((m for m in ctx.cat.mocks if m["id"] == run["mock_id"]), {})
        res = run["result"]
        lines = []
        for eid in mock.get("items") or []:
            ex = ctx.cat.exercises.get(eid, {})
            tries = store.attempts_since([eid], run["started_at"])
            reasons = "; ".join(t["reason"] for t in tries if t.get("reason"))[:400]
            lines.append(f"- {eid} ({ex.get('track')}, {ex.get('level')}): "
                         f"{'resolvido' if res['items'].get(eid) else 'nao resolvido'}, {len(tries)} tentativa(s). {reasons}")
        return (f"## Simulado: {mock.get('title', run['mock_id'])}\nPlacar {res['score']}/{res['total']}, "
                f"tempo {res['elapsed_s'] // 60} min de {res['limit_s'] // 60} min.\n\n## Itens\n" + "\n".join(lines) +
                "\n\nTarefa: faca o debrief como o entrevistador faria depois do loop: veredito provavel (hire/no hire "
                "e por que), pontos fortes, o que mais pesou contra, e um plano de 3 acoes para a proxima semana. "
                "Maximo 300 palavras.")


def _progress_summary(ctx: TaskContext) -> str:
    """Resumo do progresso do aluno para as tarefas de coach."""
    st, history = store.status(), store.pass_history()
    tracks = []
    for t in sorted({e["track"] for e in ctx.cat.exercises.values()}):
        exs = [e for e in ctx.cat.exercises.values() if e["track"] == t]
        tracks.append(f"{t}: {sum(1 for e in exs if st.get(e['id'], {}).get('passed'))}/{len(exs)}")
    weak = insights.weak_topics(ctx.cat, history)
    due = spaced.schedule(history, date.today(), set(ctx.cat.exercises))
    quiz = store.quiz_stats()["decks"]
    decks = ", ".join(f"{d}: {v['correct']}/{v['answered']}" for d, v in quiz.items()) or "(sem respostas)"
    plan = store.get_plan(store.today()) or []
    phase = planner.phase_for(date.today())
    weak_text = ", ".join("{} ({:.0%})".format(w["tag"], w["accuracy"]) for w in weak) or "(ainda sem dados)"
    return (f"Fase: semana {phase['week']} ({phase['title']}), dia {phase['day_index']}.\n"
            f"Progresso por trilha: {', '.join(tracks)}.\n"
            f"Pontos fracos: {weak_text}.\n"
            f"Revisoes espacadas vencidas: {len(due)}.\nQuiz por deck (acertos/respostas): {decks}.\n"
            f"Plano de hoje: {', '.join(it.get('title', '') for it in plan) or '(nao gerado)'}.")


class CoachPlan(AITask):
    """Prioridades do dia e da semana a partir do progresso."""

    name, title, feature = "coach.plan", "Coach de estudo", "Hoje e Progresso"

    def build(self, ctx):
        return (f"## Progresso do aluno\n{_progress_summary(ctx)}\n\n"
                "Tarefa: como coach de preparacao para entrevistas de DE, diga (1) as 3 prioridades de hoje, com o "
                "porque de cada uma, (2) o foco da semana, e (3) um risco que o aluno esta ignorando. Use so os dados "
                "acima; se houver pouco historico, diga como comecar. Maximo 250 palavras.")


class DataCampAdvice(AITask):
    """Proximo curso do DataCamp para a fase e os pontos fracos."""

    name, title, feature = "datacamp.advice", "Sugerir proximo curso", "DataCamp"

    def build(self, ctx):
        status = store.datacamp_status()
        courses = "\n".join(f"- [{a['id']}] {c['title']}: {status.get(c['id'], 'todo')}"
                            for a in ctx.cat.datacamp for c in a["courses"])
        return (f"## Progresso\n{_progress_summary(ctx)}\n\n## Cursos do DataCamp (status)\n{_cut(courses, 5000)}\n\n"
                "Tarefa: recomende os 2 proximos cursos (apenas da lista, pelo titulo exato) e explique em uma frase "
                "cada como eles ajudam na fase atual e nos pontos fracos. Maximo 150 palavras.")


# ------------------------------------------------------------------ playground, dados, chat
class PlaygroundExplain(AITask):
    """Explica codigo, resultado ou erro do Playground."""

    name, title, feature = "playground.explain", "Explicar com IA", "Playground"

    def build(self, ctx):
        res = ctx.payload.get("result") or {}
        out = res.get("error") or res.get("text") or res.get("notice") or _table(res.get("result"))
        plan = f"\n## Plano fisico\n{_cut(res.get('plan'), 4000)}\n" if res.get("plan") else ""
        return (f"## Motor: {ctx.get('engine')}\n## Codigo\n```\n{_cut(ctx.get('code'), MAX_CODE)}\n```\n\n"
                f"## Saida\n{_cut(out, 4000)}\n{plan}\n"
                "Tarefa: explique o que o codigo faz e o que a saida (ou o erro) significa; se houver erro, a causa e "
                "a correcao; se houver plano fisico, os operadores que importam. Sugira uma melhoria. Maximo 250 palavras.")


class DataQuestions(AITask):
    """Perguntas de entrevista sobre uma tabela mockada."""

    name, title, feature = "data.questions", "Gerar perguntas com IA", "Dados"

    def build(self, ctx):
        name = ctx.get("table")
        info = ctx.tables.get(name)
        if not info:
            raise AIError("tabela desconhecida")
        cols = ", ".join(f"{c['name']} {c['type']}" for c in info["columns"])
        sample = _table(ctx.payload.get("sample"), 5) if ctx.payload.get("sample") else "(sem amostra)"
        others = ", ".join(sorted(ctx.tables))
        return (f"## Tabela {name} ({info['domain']}, {info['rows']} linhas)\n{info['description']}\nColunas: {cols}\n"
                f"Amostra:\n{sample}\n\nOutras tabelas disponiveis: {others}\n\n"
                "Tarefa: escreva 3 perguntas de entrevista (uma facil, uma media, uma dificil) que se resolvem com "
                "SQL ou PySpark sobre esta tabela (e outras, se fizer sentido), no estilo Meta/Amazon, com a saida "
                "exata esperada (colunas e ordenacao) e uma dica curta cada. Nao de as solucoes.")


class AwsTutor(AITask):
    """Tutor de AWS para dados, com o roteiro da aba AWS e o progresso do aluno em cada modulo."""

    name, title, feature, asks = "aws.tutor", "Tutor de AWS", "AWS", True

    def build(self, ctx):
        roadmap = getattr(ctx.cat, "aws", None) or {}
        st, reads = store.status(), store.guide_reads()
        lines = []
        for m in roadmap.get("modules") or []:
            guides = [g for g in m.get("guides") or [] if g in ctx.cat.guides]
            exs = [e for e in m.get("exercises") or [] if e in ctx.cat.exercises]
            done = sum(g in reads for g in guides) + sum(bool(st.get(e, {}).get("passed")) for e in exs)
            lines.append(f"- {m['id']}: {m['title']} ({', '.join(m.get('services') or [])}); feito {done}/"
                         f"{len(guides) + len(exs)}. Pergunta tipica: {m.get('interview', '')}")
        analogs = "; ".join(f"{a['aws']} = {a['oss']}" for a in roadmap.get("analogs") or [])
        focus = ctx.payload.get("module_id")
        focus_line = f"Módulo em foco: {focus}\n" if focus else ""
        roadmap_text = "\n".join(lines)
        return (f"## Roteiro AWS do aluno\n{roadmap_text}\n\nEquivalentes open source: {analogs}\n{focus_line}\n"
                f"## Pergunta do aluno\n{ctx.question()}\n\n"
                "Responda como um engenheiro de dados sênior que usa AWS em produção: ligue cada serviço ao conceito "
                "open source equivalente, cite limites e trade-offs reais e diga quando NÃO usar o serviço. Se pedirem "
                "uma pergunta de entrevista, faça uma de cada vez e espere a resposta. Máximo 300 palavras.")


class Chat(AITask):
    """Pergunta livre, com o contexto da tela onde o aluno esta."""

    name, title, feature, asks = "chat", "Perguntar a IA", "Qualquer tela", True

    def build(self, ctx):
        page = _cut(ctx.payload.get("page") or "", 200)
        context = _cut(ctx.payload.get("context") or "", 6000)
        return (f"## Tela atual\n{page}\n{context}\n\n## Pergunta do aluno\n{ctx.question()}\n\n"
                "Responda de forma direta. Se a pergunta for sobre um exercicio ainda nao resolvido, ajude a pensar "
                "sem entregar a solucao completa. Maximo 300 palavras.")


TASKS: dict[str, AITask] = {t.name: t for t in (
    ExerciseHint(), ExerciseExplainError(), ExerciseReview(), QuizExplain(), GuideAsk(), SparkLabAsk(),
    MockDebrief(), CoachPlan(), DataCampAdvice(), PlaygroundExplain(), DataQuestions(), AwsTutor(), Chat())}


def get(name: str) -> AITask:
    """Tarefa pelo nome.

    :raises AIError: se a tarefa nao existe.
    """
    if name not in TASKS:
        raise AIError(f"tarefa de IA desconhecida: {name}")
    return TASKS[name]
