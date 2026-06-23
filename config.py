"""
Configurações centrais do projeto.

Tudo que muda de ambiente (chave de API, modelo, caminhos) fica aqui,
isolado do resto do código. Esse é o primeiro princípio de uma boa
arquitetura de automação: separar CONFIGURAÇÃO de LÓGICA.
"""
from __future__ import annotations

import os
from pathlib import Path

# Carrega variáveis do arquivo .env, se existir (não quebra se não tiver).
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# --- Caminhos ---------------------------------------------------------------
RAIZ = Path(__file__).parent
PASTA_DADOS = RAIZ / "data"
PASTA_RELATORIOS = RAIZ / "relatorios"

# --- LLM (Claude) -----------------------------------------------------------
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
MODELO = os.getenv("MODELO", "claude-sonnet-4-6").strip()

# Se True, os agentes tentam usar o Claude para narrar os achados.
# Se não houver chave, o sistema cai automaticamente no modo offline.
USAR_LLM = bool(ANTHROPIC_API_KEY)

# --- Regras de negócio (parâmetros da "rede de barbearias") -----------------
# Centralizar números de negócio facilita o cliente ajustar sem mexer no código.
DIAS_ALERTA_MEI = 30          # avisa quando o certificado MEI vence em até X dias
TOLERANCIA_CAIXA_REAIS = 2.00  # diferença de caixa aceitável (troco/arredondamento)
TOLERANCIA_BANCO_REAIS = 1.00  # diferença aceitável na conciliação bancária
TAXA_CARTAO_PADRAO = 0.0299    # 2,99% — taxa média da maquininha (crédito/débito)
TOLERANCIA_ATRASO_MIN = 10     # atraso até X minutos não conta como infração
