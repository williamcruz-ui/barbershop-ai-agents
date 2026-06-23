"""Agentes especializados — a 'equipe virtual' de back-office."""
from agents.financeiro import AgenteFinanceiro
from agents.bi import AgenteBI
from agents.contratos import AgenteContratos
from agents.manutencao import AgenteManutencao
from agents.escalas import AgenteEscalas

# Ordem em que a equipe virtual roda no relatório diário.
EQUIPE = [
    AgenteFinanceiro,
    AgenteBI,
    AgenteContratos,
    AgenteManutencao,
    AgenteEscalas,
]
