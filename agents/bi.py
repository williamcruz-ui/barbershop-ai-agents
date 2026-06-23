"""
AGENTE DE BI — relatórios de vendas, ranking e projeção.

Escopo do cliente atendido:
  "Inteligência de Negócios (BI): relatórios automáticos de vendas por loja,
   projeções financeiras e comparativo de desempenho entre os barbeiros."

Este é o agente que MAIS conversa com o teu perfil (Dados/BI). Toda a
agregação é feita em Python; o LLM transforma os números em narrativa de
gestão ("a Zona Sul caiu 12% na semana, atenção").
"""
from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import date, timedelta

from core import tools
from core.agent import Agente


class AgenteBI(Agente):
    nome = "Agente de BI"
    emoji = "📊"
    papel = "Você gera relatórios de vendas, ranking de barbeiros e projeções."

    def analisar(self) -> dict:
        vendas = tools.vendas()

        # ---- Faturamento por loja ----
        fat_loja: dict[str, float] = defaultdict(float)
        qtd_loja: dict[str, int] = defaultdict(int)
        for v in vendas:
            fat_loja[v["loja_id"]] += v["valor"]
            qtd_loja[v["loja_id"]] += 1

        por_loja = sorted(
            (
                {
                    "loja": tools.nome_loja(lid),
                    "faturamento": round(fat, 2),
                    "atendimentos": qtd_loja[lid],
                    "ticket_medio": round(fat / qtd_loja[lid], 2),
                }
                for lid, fat in fat_loja.items()
            ),
            key=lambda x: x["faturamento"],
            reverse=True,
        )

        # ---- Ranking de barbeiros ----
        fat_barb: dict[str, float] = defaultdict(float)
        qtd_barb: dict[str, int] = defaultdict(int)
        for v in vendas:
            fat_barb[v["barbeiro_id"]] += v["valor"]
            qtd_barb[v["barbeiro_id"]] += 1

        ranking = sorted(
            (
                {
                    "barbeiro": tools.nome_barbeiro(bid),
                    "faturamento": round(fat, 2),
                    "atendimentos": qtd_barb[bid],
                    "ticket_medio": round(fat / qtd_barb[bid], 2),
                }
                for bid, fat in fat_barb.items()
            ),
            key=lambda x: x["faturamento"],
            reverse=True,
        )

        # ---- Projeção do faturamento do mês corrente ----
        # média diária dos últimos 30 dias * dias úteis restantes do mês.
        hoje = date.today()
        corte = hoje - timedelta(days=30)
        fat_por_dia: dict[str, float] = defaultdict(float)
        for v in vendas:
            d = date.fromisoformat(v["data"])
            if d >= corte:
                fat_por_dia[v["data"]] += v["valor"]

        media_diaria = (
            statistics.mean(fat_por_dia.values()) if fat_por_dia else 0.0
        )
        # faturamento já realizado no mês corrente
        realizado_mes = sum(
            v["valor"]
            for v in vendas
            if date.fromisoformat(v["data"]).month == hoje.month
            and date.fromisoformat(v["data"]).year == hoje.year
        )
        # dias úteis (não-domingo) restantes até o fim do mês
        dias_restantes = 0
        d = hoje + timedelta(days=1)
        while d.month == hoje.month:
            if d.weekday() != 6:
                dias_restantes += 1
            d += timedelta(days=1)
        projecao_mes = round(realizado_mes + media_diaria * dias_restantes, 2)

        return {
            "faturamento_total": round(sum(fat_loja.values()), 2),
            "por_loja": por_loja,
            "top3_barbeiros": ranking[:3],
            "pior_barbeiro": ranking[-1] if ranking else None,
            "projecao_mes_corrente": {
                "realizado_ate_hoje": round(realizado_mes, 2),
                "media_diaria_30d": round(media_diaria, 2),
                "dias_uteis_restantes": dias_restantes,
                "projecao_fechamento": projecao_mes,
            },
        }

    def narrar_offline(self, a: dict) -> str:
        linhas = ["RELATÓRIO DE BI (modo offline)"]
        linhas.append(f"Faturamento total (90d): R$ {a['faturamento_total']:.2f}")
        linhas.append("Por loja:")
        for l in a["por_loja"]:
            linhas.append(
                f"    • {l['loja']}: R$ {l['faturamento']:.2f} "
                f"({l['atendimentos']} atend., ticket R$ {l['ticket_medio']:.2f})"
            )
        linhas.append("Top 3 barbeiros:")
        for i, b in enumerate(a["top3_barbeiros"], 1):
            linhas.append(
                f"    {i}. {b['barbeiro']}: R$ {b['faturamento']:.2f} "
                f"({b['atendimentos']} atend.)"
            )
        p = a["projecao_mes_corrente"]
        linhas.append(
            f"Projeção do mês: R$ {p['projecao_fechamento']:.2f} "
            f"(realizado R$ {p['realizado_ate_hoje']:.2f} + "
            f"{p['dias_uteis_restantes']} dias úteis × "
            f"R$ {p['media_diaria_30d']:.2f}/dia)"
        )
        return "\n".join(linhas)
