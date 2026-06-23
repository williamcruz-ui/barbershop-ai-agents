"""
AGENTE FINANCEIRO — conciliação bancária + conferência de caixa.

Escopo do cliente atendido:
  "Financeiro e caixa: conciliação bancária diária e conferência rigorosa
   de caixa."

O que ele faz, de verdade:
  1) CONFERÊNCIA DE CAIXA: compara o dinheiro esperado (vendas em espécie)
     com o que foi efetivamente contado na gaveta. Aponta furos.
  2) CONCILIAÇÃO BANCÁRIA: confere se o que o banco depositou de cartão bate
     com as vendas de cartão, já considerando a taxa da maquininha.

Tudo isto é matemática determinística — o tipo de tarefa em que o LLM NÃO
deve dar palpite no número. Ele só explica o resultado depois.
"""
from __future__ import annotations

from collections import defaultdict

import config
from core import tools
from core.agent import Agente


class AgenteFinanceiro(Agente):
    nome = "Agente Financeiro"
    emoji = "💰"
    papel = "Você concilia o caixa e o banco, e aponta divergências de dinheiro."

    def analisar(self) -> dict:
        furos_caixa = []
        total_furo = 0.0
        for c in tools.caixa():
            diff = round(c["valor_conferido"] - c["valor_esperado"], 2)
            if diff < -config.TOLERANCIA_CAIXA_REAIS:
                total_furo += -diff
                furos_caixa.append({
                    "data": c["data"],
                    "loja": tools.nome_loja(c["loja_id"]),
                    "esperado": c["valor_esperado"],
                    "conferido": c["valor_conferido"],
                    "diferenca": diff,
                })

        # Conciliação bancária: vendas de cartão (bruto) x depósito (líquido).
        vendas_cartao: dict[tuple[str, str], float] = defaultdict(float)
        for v in tools.vendas():
            if v["forma_pagamento"] in ("credito", "debito"):
                vendas_cartao[(v["data"], v["loja_id"])] += v["valor"]

        divergencias_banco = []
        total_div = 0.0
        for t in tools.extrato_bancario():
            chave = (t["data_venda"], t["loja_id"])
            bruto = vendas_cartao.get(chave, 0.0)
            esperado_liquido = round(bruto * (1 - config.TAXA_CARTAO_PADRAO), 2)
            diff = round(t["valor"] - esperado_liquido, 2)
            if abs(diff) > config.TOLERANCIA_BANCO_REAIS:
                total_div += abs(diff)
                divergencias_banco.append({
                    "data_venda": t["data_venda"],
                    "loja": tools.nome_loja(t["loja_id"]),
                    "vendas_cartao_bruto": round(bruto, 2),
                    "esperado_liquido": esperado_liquido,
                    "depositado": t["valor"],
                    "diferenca": diff,
                })

        # mostra só as divergências mais recentes/relevantes no resumo
        furos_caixa.sort(key=lambda x: x["data"], reverse=True)
        divergencias_banco.sort(key=lambda x: x["data_venda"], reverse=True)

        return {
            "resumo": {
                "furos_de_caixa": len(furos_caixa),
                "valor_total_furos": round(total_furo, 2),
                "divergencias_bancarias": len(divergencias_banco),
                "valor_total_divergencias": round(total_div, 2),
            },
            "furos_de_caixa": furos_caixa[:10],
            "divergencias_bancarias": divergencias_banco[:10],
        }

    def narrar_offline(self, a: dict) -> str:
        r = a["resumo"]
        linhas = ["RELATÓRIO FINANCEIRO (modo offline)"]
        if r["furos_de_caixa"] == 0 and r["divergencias_bancarias"] == 0:
            linhas.append("Caixa e banco conciliados. Nenhuma divergência. ✅")
            return "\n".join(linhas)
        linhas.append(
            f"- Furos de caixa: {r['furos_de_caixa']} dia(s), "
            f"total R$ {r['valor_total_furos']:.2f}"
        )
        for f in a["furos_de_caixa"][:3]:
            linhas.append(
                f"    • {f['data']} {f['loja']}: faltou R$ {abs(f['diferenca']):.2f}"
            )
        linhas.append(
            f"- Divergências bancárias: {r['divergencias_bancarias']}, "
            f"total R$ {r['valor_total_divergencias']:.2f}"
        )
        for d in a["divergencias_bancarias"][:3]:
            linhas.append(
                f"    • {d['data_venda']} {d['loja']}: "
                f"esperado R$ {d['esperado_liquido']:.2f}, "
                f"depositado R$ {d['depositado']:.2f} (dif {d['diferenca']:.2f})"
            )
        return "\n".join(linhas)
