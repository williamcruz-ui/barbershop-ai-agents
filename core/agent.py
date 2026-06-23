"""
Classe base de TODOS os agentes.

Todo agente do sistema segue o mesmo contrato em 2 etapas:

  1) analisar()  -> roda a LÓGICA DETERMINÍSTICA (Python puro) e devolve um
                    dicionário estruturado de "achados" (findings) + números.
                    NÃO usa LLM. É auditável, testável e reproduzível.

  2) narrar()    -> pega os achados e produz o texto humano. Tenta usar o
                    Claude; se estiver offline, usa um resumo-template local.

O orquestrador chama agente.executar(), que junta os dois passos.

Por que separar assim? Porque a "verdade" (os números) nunca pode depender
de um modelo que pode alucinar. O LLM só COMUNICA a verdade — não a inventa.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from core.llm import llm


class Agente(ABC):
    nome: str = "Agente"
    papel: str = ""           # descrição curta do que ele faz
    emoji: str = "🤖"

    # ---- Etapa 1: lógica pura (cada agente implementa) ----
    @abstractmethod
    def analisar(self) -> dict:
        """Roda a automação e devolve {resumo, achados, metricas...}."""
        ...

    # ---- Etapa 2: narração (genérica, com fallback offline) ----
    def system_prompt(self) -> str:
        return (
            f"Você é o {self.nome}, um agente de back-office de uma rede de "
            f"barbearias. {self.papel} "
            "Você recebe DADOS JÁ APURADOS (não invente números). "
            "Escreva um relatório curto, direto e em português do Brasil, "
            "para o DONO da rede ler em 30 segundos. Use tom profissional e "
            "objetivo. Comece pelo que exige AÇÃO. Sem enrolação."
        )

    def narrar(self, achados: dict) -> str:
        import json

        prompt = (
            "Aqui estão os achados apurados pela automação (JSON):\n\n"
            f"{json.dumps(achados, ensure_ascii=False, indent=2)}\n\n"
            "Escreva o relatório para o dono. Destaque pendências e o que "
            "fazer. Se estiver tudo certo, diga isso em uma linha."
        )
        texto = llm.gerar(self.system_prompt(), prompt)
        if texto:
            return texto
        # Fallback offline: cada agente fornece seu próprio resumo simples.
        return self.narrar_offline(achados)

    @abstractmethod
    def narrar_offline(self, achados: dict) -> str:
        """Resumo em texto sem LLM (usado quando não há chave de API)."""
        ...

    # ---- Orquestração de um agente ----
    def executar(self) -> dict:
        achados = self.analisar()
        relatorio = self.narrar(achados)
        return {
            "agente": self.nome,
            "emoji": self.emoji,
            "achados": achados,
            "relatorio": relatorio,
        }
