"""
Camada de acesso ao LLM (Claude).

CONCEITO IMPORTANTE PARA APRENDER:
----------------------------------
Num bom sistema de agentes, o LLM NÃO faz a conta. Quem faz a conta é o
código Python (determinístico, auditável, sem alucinação). O LLM entra
depois, recebendo os NÚMEROS JÁ CALCULADOS, e faz o que ele faz de melhor:
explicar em linguagem natural, priorizar, sugerir ação, redigir o relatório.

Esse padrão se chama "tools + reasoning": ferramentas confiáveis fazem o
trabalho pesado; o modelo raciocina e comunica por cima. É o que mantém o
sistema confiável o bastante pra um dono de barbearia confiar nele.

Esta classe ainda tem um "modo offline": se não houver chave de API, ela
devolve None e cada agente usa um narrador-template simples. Assim o projeto
roda pra qualquer um estudar, mesmo sem gastar 1 centavo de API.
"""
from __future__ import annotations

import config


class LLMClient:
    def __init__(self) -> None:
        self._client = None
        if config.USAR_LLM:
            try:
                from anthropic import Anthropic

                self._client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
            except Exception as e:  # SDK não instalado ou chave inválida
                print(f"[LLM] Aviso: rodando offline ({e})")

    @property
    def online(self) -> bool:
        return self._client is not None

    def gerar(self, system: str, prompt: str, max_tokens: int = 1200) -> str | None:
        """
        Envia um prompt ao Claude e devolve o texto.
        Retorna None se estiver offline — o agente trata esse caso.
        """
        if not self._client:
            return None
        try:
            msg = self._client.messages.create(
                model=config.MODELO,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": prompt}],
            )
            return msg.content[0].text
        except Exception as e:
            print(f"[LLM] Erro na chamada, caindo pro modo offline: {e}")
            return None


# Instância única compartilhada por todos os agentes (barato de reutilizar).
llm = LLMClient()
