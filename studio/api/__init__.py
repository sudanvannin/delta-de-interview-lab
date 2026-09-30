"""Routers da API do delta, um por dominio.

=================  ==============================================================
Modulo             Rotas
=================  ==============================================================
``system``         ``/``, bootstrap, status, recarga, configuracoes, dados
``exercises``      exercicio, solucao, rascunho, ``/api/run``, ``/api/check``
``quiz``           rodadas e respostas do quiz
``plan``           plano do dia, progresso, Spark Lab
``practice``       simulados e DataCamp
``study``          guias e biblioteca
``codex``          estado do Codex e limites de uso
``ai``             apoio de IA (Claude ou Codex): provedores, pedidos e historico
``aws``            aba AWS: roteiro, dominios do exame, quiz e recursos oficiais
``mobile``         versao do celular: pagina, pareamento, inicio, cartoes, textos
=================  ==============================================================
"""
from __future__ import annotations

from studio.api import ai, aws, codex, exercises, mobile, plan, practice, quiz, study, system

ROUTERS = [system.router, exercises.router, quiz.router, plan.router, practice.router, study.router, codex.router,
           ai.router, aws.router, mobile.router]
