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
=================  ==============================================================
"""
from __future__ import annotations

from studio.api import exercises, plan, practice, quiz, study, system

ROUTERS = [system.router, exercises.router, quiz.router, plan.router, practice.router, study.router]
