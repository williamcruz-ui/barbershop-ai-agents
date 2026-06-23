"""
AGENTE DE MANUTENÇÃO — calendário preventivo de equipamentos.

Escopo do cliente atendido:
  "Gestão de ativos: criação e acompanhamento do calendário de manutenção
   preventiva e corretiva de máquinas e equipamentos."

Para cada equipamento, calcula a próxima manutenção (última + intervalo) e
sinaliza o que está vencido ou perto de vencer.
"""
from __future__ import annotations

from datetime import date, timedelta

from core import tools
from core.agent import Agente

DIAS_ALERTA = 7  # avisa quando a manutenção vence em até 7 dias


class AgenteManutencao(Agente):
    nome = "Agente de Manutenção"
    emoji = "🔧"
    papel = "Você cuida do calendário de manutenção preventiva dos equipamentos."

    def analisar(self) -> dict:
        hoje = date.today()
        vencidas, proximas, em_dia = [], [], 0

        for e in tools.equipamentos():
            ultima = date.fromisoformat(e["ultima_manutencao"])
            proxima = ultima + timedelta(days=e["intervalo_dias"])
            dias = (proxima - hoje).days
            registro = {
                "equipamento": e["nome"],
                "loja": tools.nome_loja(e["loja_id"]),
                "ultima_manutencao": e["ultima_manutencao"],
                "proxima_manutencao": proxima.isoformat(),
                "dias_restantes": dias,
            }
            if dias < 0:
                vencidas.append(registro)
            elif dias <= DIAS_ALERTA:
                proximas.append(registro)
            else:
                em_dia += 1

        vencidas.sort(key=lambda x: x["dias_restantes"])
        proximas.sort(key=lambda x: x["dias_restantes"])

        return {
            "resumo": {
                "total_equipamentos": len(tools.equipamentos()),
                "em_dia": em_dia,
                "vencidas": len(vencidas),
                "proximas_7d": len(proximas),
            },
            "manutencoes_vencidas": vencidas,
            "proximas_manutencoes": proximas,
        }

    def narrar_offline(self, a: dict) -> str:
        r = a["resumo"]
        linhas = ["RELATÓRIO DE MANUTENÇÃO (modo offline)"]
        if not a["manutencoes_vencidas"] and not a["proximas_manutencoes"]:
            linhas.append("Todos os equipamentos em dia. ✅")
            return "\n".join(linhas)
        for m in a["manutencoes_vencidas"]:
            linhas.append(
                f"  🔴 VENCIDA há {abs(m['dias_restantes'])}d: "
                f"{m['equipamento']} ({m['loja']})"
            )
        for m in a["proximas_manutencoes"]:
            linhas.append(
                f"  🟡 Em {m['dias_restantes']}d: "
                f"{m['equipamento']} ({m['loja']})"
            )
        return "\n".join(linhas)
