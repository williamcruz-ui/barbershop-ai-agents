"""
AGENTE DE CONTRATOS MEI — validade e conformidade dos parceiros.

Escopo do cliente atendido:
  "Gestão de pessoal (barbeiros): controle de validade e conformidade dos
   contratos MEI dos profissionais parceiros."

Verifica, para cada barbeiro:
  - se o certificado digital do MEI está vencido ou prestes a vencer;
  - se a situação cadastral está regular na Receita.
Gera uma lista priorizada de pendências.
"""
from __future__ import annotations

from datetime import date

import config
from core import tools
from core.agent import Agente


class AgenteContratos(Agente):
    nome = "Agente de Contratos MEI"
    emoji = "📄"
    papel = "Você fiscaliza a validade e a regularidade dos contratos MEI."

    def analisar(self) -> dict:
        hoje = date.today()
        vencidos, a_vencer, irregulares, ok = [], [], [], 0

        for b in tools.barbeiros():
            mei = b["mei"]
            validade = date.fromisoformat(mei["validade_certificado"])
            dias = (validade - hoje).days
            registro = {
                "barbeiro": b["nome"],
                "loja": tools.nome_loja(b["loja_id"]),
                "cnpj": mei["cnpj"],
                "validade_certificado": mei["validade_certificado"],
                "dias_para_vencer": dias,
                "situacao_cadastral": mei["situacao_cadastral"],
            }

            problema = False
            if mei["situacao_cadastral"] != "regular":
                irregulares.append(registro)
                problema = True
            if dias < 0:
                vencidos.append(registro)
                problema = True
            elif dias <= config.DIAS_ALERTA_MEI:
                a_vencer.append(registro)
                problema = True
            if not problema:
                ok += 1

        vencidos.sort(key=lambda x: x["dias_para_vencer"])
        a_vencer.sort(key=lambda x: x["dias_para_vencer"])

        return {
            "resumo": {
                "total_barbeiros": len(tools.barbeiros()),
                "regulares": ok,
                "certificados_vencidos": len(vencidos),
                "a_vencer_em_30d": len(a_vencer),
                "cadastro_irregular": len(irregulares),
            },
            "certificados_vencidos": vencidos,
            "a_vencer": a_vencer,
            "irregulares": irregulares,
        }

    def narrar_offline(self, a: dict) -> str:
        r = a["resumo"]
        linhas = ["RELATÓRIO DE CONTRATOS MEI (modo offline)"]
        if not (a["certificados_vencidos"] or a["a_vencer"] or a["irregulares"]):
            linhas.append("Todos os MEIs regulares e em dia. ✅")
            return "\n".join(linhas)
        for c in a["certificados_vencidos"]:
            linhas.append(
                f"  🔴 VENCIDO: {c['barbeiro']} ({c['loja']}) — "
                f"certificado venceu há {abs(c['dias_para_vencer'])} dias"
            )
        for c in a["irregulares"]:
            linhas.append(
                f"  🔴 IRREGULAR na Receita: {c['barbeiro']} ({c['loja']})"
            )
        for c in a["a_vencer"]:
            linhas.append(
                f"  🟡 Vence em {c['dias_para_vencer']} dias: "
                f"{c['barbeiro']} ({c['loja']})"
            )
        return "\n".join(linhas)
