"""
PONTO DE ENTRADA — a "equipe virtual" rodando.

Uso:
    python generate_data.py     # 1x: cria os dados mock do sistema de gestão
    python main.py              # roda todos os agentes + resumo executivo
    python main.py financeiro   # roda só um agente (financeiro, bi, contratos,
                                #                     manutencao, escalas)

Gera também um relatório em Markdown em relatorios/.
"""
from __future__ import annotations

import sys
from datetime import datetime

# Windows: o console costuma usar cp1252 e quebra com emoji/acentos.
# Forçamos UTF-8 na saída para o relatório sair bonito em qualquer terminal.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

import config
from agents import EQUIPE
from orchestrator import Orquestrador


LINHA = "═" * 70


def _banner() -> None:
    modo = "ONLINE (Claude)" if config.USAR_LLM else "OFFLINE (sem API)"
    print(LINHA)
    print("  EQUIPE VIRTUAL DE BACK-OFFICE — Rede de Barbearias")
    print(f"  Modo: {modo}   |   Modelo: {config.MODELO}")
    print(LINHA)


def _rodar_um(nome: str) -> None:
    mapa = {c().nome.lower(): c for c in EQUIPE}
    # permite chamar por palavra-chave (financeiro, bi, contratos...)
    alvo = None
    for cls in EQUIPE:
        if nome.lower() in cls().nome.lower():
            alvo = cls
            break
    if not alvo:
        print(f"Agente '{nome}' não encontrado. Opções:")
        for cls in EQUIPE:
            print(f"  - {cls().nome}")
        return
    inst = alvo()
    print(f"\n{inst.emoji}  {inst.nome}\n{'-' * 70}")
    resultado = inst.executar()
    print(resultado["relatorio"])


def _salvar_markdown(saida: dict) -> str:
    config.PASTA_RELATORIOS.mkdir(parents=True, exist_ok=True)
    nome = f"relatorio_{datetime.now():%Y-%m-%d_%H%M}.md"
    caminho = config.PASTA_RELATORIOS / nome

    md = [f"# Relatório da Equipe Virtual — {saida['gerado_em']}\n"]
    md.append("## 📋 Resumo Executivo\n")
    md.append(saida["resumo_executivo"] + "\n")
    for r in saida["resultados"]:
        md.append(f"\n## {r['emoji']} {r['agente']}\n")
        md.append(r["relatorio"] + "\n")
    caminho.write_text("\n".join(md), encoding="utf-8")
    return str(caminho)


def main() -> None:
    _banner()

    # Rodar um agente específico?
    if len(sys.argv) > 1:
        _rodar_um(sys.argv[1])
        return

    # Rodar a equipe inteira via orquestrador.
    print("\nIniciando a equipe virtual...\n")
    saida = Orquestrador().rodar()

    print("\n" + LINHA)
    print("  📋  RESUMO EXECUTIVO DO DIA")
    print(LINHA)
    print(saida["resumo_executivo"])

    print("\n" + LINHA)
    print("  📑  RELATÓRIOS DETALHADOS POR AGENTE")
    print(LINHA)
    for r in saida["resultados"]:
        print(f"\n{r['emoji']}  {r['agente']}\n{'-' * 70}")
        print(r["relatorio"])

    caminho = _salvar_markdown(saida)
    print(f"\n{LINHA}")
    print(f"  💾  Relatório salvo em: {caminho}")
    print(LINHA)


if __name__ == "__main__":
    main()
