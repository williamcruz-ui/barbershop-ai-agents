"""
Ferramentas (tools) de acesso a dados.

Aqui ficam as funções que LEEM a "fonte de verdade". Hoje a fonte são os
JSON gerados pelo generate_data.py. Amanhã, pra plugar no sistema real do
cliente, você troca SÓ ESTE ARQUIVO: em vez de ler JSON, faz um GET na API
dele, lê um OFX do banco, ou roda um RPA. O resto do sistema nem percebe.

Isso é desacoplamento: os agentes dependem de FUNÇÕES, não de arquivos.
"""
from __future__ import annotations

import json
from functools import lru_cache

from config import PASTA_DADOS


@lru_cache(maxsize=None)
def _carregar(nome: str) -> list[dict]:
    caminho = PASTA_DADOS / nome
    if not caminho.exists():
        raise FileNotFoundError(
            f"'{nome}' não encontrado. Rode primeiro: python generate_data.py"
        )
    return json.loads(caminho.read_text(encoding="utf-8"))


# --- Tools de leitura (a "API" interna que os agentes consomem) -------------
def lojas() -> list[dict]:
    return _carregar("lojas.json")


def barbeiros() -> list[dict]:
    return _carregar("barbeiros.json")


def vendas() -> list[dict]:
    return _carregar("vendas.json")


def caixa() -> list[dict]:
    return _carregar("caixa.json")


def extrato_bancario() -> list[dict]:
    return _carregar("extrato_bancario.json")


def equipamentos() -> list[dict]:
    return _carregar("equipamentos.json")


def escalas() -> list[dict]:
    return _carregar("escalas.json")


# --- Helpers de apoio -------------------------------------------------------
def nome_loja(loja_id: str) -> str:
    for l in lojas():
        if l["id"] == loja_id:
            return l["nome"]
    return loja_id


def nome_barbeiro(barbeiro_id: str) -> str:
    for b in barbeiros():
        if b["id"] == barbeiro_id:
            return b["nome"]
    return barbeiro_id
