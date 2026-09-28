"""Apoio de IA em todas as funcionalidades do delta, com Claude ou Codex (os CLIs ja logados na maquina).

- :mod:`studio.ai.providers`: estrategias de provedor (:class:`~studio.ai.providers.ClaudeProvider`,
  :class:`~studio.ai.providers.CodexProvider`).
- :mod:`studio.ai.tasks`: uma estrategia por funcionalidade (dica, explicar erro, revisar codigo, quiz, guia,
  simulado, coach, playground, dados, Spark Lab, DataCamp, chat livre).
- :mod:`studio.ai.settings`: provedor padrao e modelo/esforco de cada provedor.
- :mod:`studio.ai.service`: roda os pedidos em segundo plano e guarda o historico.

O feedback de entrevistador de system design e comportamental (:mod:`studio.reviewers`) usa os mesmos provedores.
"""
