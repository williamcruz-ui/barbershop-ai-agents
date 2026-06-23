"""
ORQUESTRADOR — a "gerência" da equipe virtual de agentes.

O que é orquestração?
---------------------
É a peça que COORDENA vários agentes: decide quem roda, junta os resultados
e produz uma visão consolidada para o dono. No mundo real, frameworks como
CrewAI, LangGraph ou n8n fazem esse papel. Aqui implementamos a versão
enxuta e transparente, pra você enxergar o mecanismo por dentro:

  1) roda cada agente da EQUIPE (cada um faz analisar() + narrar());
  2) coleta os "achados" estruturados de todos;
  3) pede ao Claude um RESUMO EXECUTIVO que cruza tudo e prioriza as ações
     do dia (ou usa um resumo-template se estiver offline).

Esse padrão "vários especialistas + um sintetizador" é o coração de um time
de agentes de back-office.
"""
from __future__ import annotations

import json
from datetime import datetime

from agents import EQUIPE
from core.llm import llm


class Orquestrador:
    def __init__(self) -> None:
        self.agentes = [cls() for cls in EQUIPE]

    def rodar(self) -> dict:
        resultados = []
        for agente in self.agentes:
            print(f"  {agente.emoji}  rodando {agente.nome}...")
            resultados.append(agente.executar())
        resumo = self._resumo_executivo(resultados)
        return {
            "gerado_em": datetime.now().isoformat(timespec="seconds"),
            "resumo_executivo": resumo,
            "resultados": resultados,
        }

    # ---- síntese de gerência (cruza os achados de todos os agentes) ----
    def _resumo_executivo(self, resultados: list[dict]) -> str:
        # Monta um "painel" só com os números-chave de cada agente.
        painel = {r["agente"]: r["achados"].get("resumo", r["achados"])
                  for r in resultados}

        system = (
            "Você é o Gerente Virtual de uma rede de barbearias. Recebe os "
            "achados consolidados de toda a equipe de agentes e escreve um "
            "RESUMO EXECUTIVO de no máximo 8 linhas para o dono ler ao acordar. "
            "Priorize por impacto: dinheiro e conformidade legal primeiro. "
            "Liste no máximo as 5 ações mais urgentes do dia, cada uma em uma "
            "linha começando com '→'. Português do Brasil, direto, sem floreio."
        )
        prompt = (
            "Painel consolidado dos agentes (JSON):\n\n"
            f"{json.dumps(painel, ensure_ascii=False, indent=2)}\n\n"
            "Escreva o resumo executivo do dia."
        )
        texto = llm.gerar(system, prompt, max_tokens=600)
        if texto:
            return texto
        return self._resumo_offline(resultados)

    def _resumo_offline(self, resultados: list[dict]) -> str:
        linhas = ["RESUMO EXECUTIVO DO DIA (modo offline)", ""]
        for r in resultados:
            res = r["achados"].get("resumo", {})
            destaques = []
            for chave, valor in res.items():
                if isinstance(valor, (int, float)) and valor and (
                    "vencid" in chave or "furo" in chave or "divergenc" in chave
                    or "irregular" in chave or "falta" in chave or "atraso" in chave
                ):
                    destaques.append(f"{chave}={valor}")
            marca = "⚠️ " if destaques else "✅ "
            resumo_txt = ", ".join(destaques) if destaques else "tudo certo"
            linhas.append(f"{marca}{r['emoji']} {r['agente']}: {resumo_txt}")
        return "\n".join(linhas)
