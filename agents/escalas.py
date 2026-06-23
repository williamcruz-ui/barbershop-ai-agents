"""
AGENTE DE ESCALAS — fiscalização do cumprimento das escalas.

Escopo do cliente atendido:
  "Operacional: fiscalização do cumprimento de escalas de trabalho."

Compara a escala prevista com a batida de ponto real dos últimos 30 dias,
contabiliza faltas e atrasos por barbeiro e aponta os casos críticos.

OBS sobre o agente de câmeras (CFTV): o item de "análise de câmeras de
segurança" do escopo do cliente seguiria EXATAMENTE este mesmo padrão de
agente (analisar -> narrar), só que a etapa analisar() chamaria um modelo
de visão computacional sobre os frames em vez de ler JSON. Por isso ele
NÃO entra no MVP: é um subprojeto de visão computacional à parte. A
arquitetura aqui já está pronta pra receber esse agente no futuro.
"""
from __future__ import annotations

from collections import defaultdict

import config
from core import tools
from core.agent import Agente


def _minutos_atraso(prevista: str, real: str) -> int:
    ph, pm = map(int, prevista.split(":"))
    rh, rm = map(int, real.split(":"))
    return (rh * 60 + rm) - (ph * 60 + pm)


class AgenteEscalas(Agente):
    nome = "Agente de Escalas"
    emoji = "🗓️"
    papel = "Você fiscaliza faltas e atrasos no cumprimento das escalas."

    def analisar(self) -> dict:
        faltas: dict[str, int] = defaultdict(int)
        atrasos: dict[str, int] = defaultdict(int)
        min_atraso: dict[str, int] = defaultdict(int)
        total_dias: dict[str, int] = defaultdict(int)

        for e in tools.escalas():
            bid = e["barbeiro_id"]
            total_dias[bid] += 1
            if e["status"] == "falta" or e["entrada_real"] is None:
                faltas[bid] += 1
            elif e["status"] == "atraso":
                m = _minutos_atraso(e["entrada_prevista"], e["entrada_real"])
                if m > config.TOLERANCIA_ATRASO_MIN:
                    atrasos[bid] += 1
                    min_atraso[bid] += m

        relatorio = []
        for b in tools.barbeiros():
            bid = b["id"]
            if faltas[bid] == 0 and atrasos[bid] == 0:
                continue
            relatorio.append({
                "barbeiro": b["nome"],
                "loja": tools.nome_loja(b["loja_id"]),
                "dias_escalados": total_dias[bid],
                "faltas": faltas[bid],
                "atrasos": atrasos[bid],
                "minutos_atraso_acumulado": min_atraso[bid],
            })

        # ordena por gravidade: mais faltas primeiro, depois mais atrasos
        relatorio.sort(key=lambda x: (x["faltas"], x["atrasos"]), reverse=True)

        return {
            "resumo": {
                "barbeiros_com_ocorrencia": len(relatorio),
                "total_faltas": sum(faltas.values()),
                "total_atrasos": sum(atrasos.values()),
                "periodo_dias": 30,
            },
            "ocorrencias_por_barbeiro": relatorio,
        }

    def narrar_offline(self, a: dict) -> str:
        r = a["resumo"]
        linhas = ["RELATÓRIO DE ESCALAS — últimos 30 dias (modo offline)"]
        if not a["ocorrencias_por_barbeiro"]:
            linhas.append("Nenhuma falta ou atraso relevante. ✅")
            return "\n".join(linhas)
        linhas.append(
            f"Total: {r['total_faltas']} faltas, {r['total_atrasos']} atrasos."
        )
        for o in a["ocorrencias_por_barbeiro"]:
            linhas.append(
                f"  • {o['barbeiro']} ({o['loja']}): {o['faltas']} faltas, "
                f"{o['atrasos']} atrasos ({o['minutos_atraso_acumulado']} min)"
            )
        return "\n".join(linhas)
