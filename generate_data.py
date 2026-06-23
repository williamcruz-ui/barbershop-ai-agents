"""
Gerador de dados MOCK que simula o "sistema de gestão" da rede de barbearias.

Por que isso existe?
--------------------
Na vida real, esses dados viriam da API do sistema do cliente (Trinks, Belasis,
Avec, etc.), de um extrato bancário (OFX/CSV), de uma planilha, ou de um RPA
raspando a tela. Como não temos o sistema dele, GERAMOS dados realistas — e de
propósito plantamos algumas ANOMALIAS, pra cada agente ter algo de verdade
pra encontrar. É assim que se constrói e testa uma automação antes de plugar
na fonte real.

Rode uma vez:  python generate_data.py
Gera os arquivos JSON em data/.
"""
from __future__ import annotations

import json
import random
from datetime import date, datetime, timedelta

from config import PASTA_DADOS

random.seed(42)  # determinístico: todo mundo gera os mesmos dados

HOJE = date.today()
INICIO = HOJE - timedelta(days=90)  # 90 dias de histórico

# --- Catálogos --------------------------------------------------------------
LOJAS = [
    {"id": "L1", "nome": "Barbearia Centro"},
    {"id": "L2", "nome": "Barbearia Zona Sul"},
    {"id": "L3", "nome": "Barbearia Shopping"},
]

SERVICOS = [
    ("Corte", 45.0),
    ("Barba", 35.0),
    ("Corte + Barba", 70.0),
    ("Pezinho", 20.0),
    ("Sobrancelha", 15.0),
    ("Platinado", 120.0),
]

FORMAS_PAGAMENTO = ["dinheiro", "pix", "credito", "debito"]

NOMES = [
    "Rafael Souza", "Bruno Lima", "Carlos Mendes", "Diego Alves",
    "Eduardo Rocha", "Felipe Castro", "Gustavo Dias", "Henrique Pinto",
    "Igor Ramos",
]


def gerar_barbeiros() -> list[dict]:
    """9 barbeiros (3 por loja), cada um com seu contrato MEI."""
    barbeiros = []
    for i, nome in enumerate(NOMES):
        loja = LOJAS[i % 3]["id"]
        inicio_mei = HOJE - timedelta(days=random.randint(200, 1200))

        # Validade do certificado digital do MEI (1 ano após emissão típico).
        validade = HOJE + timedelta(days=random.randint(60, 300))
        situacao = "regular"

        # >>> ANOMALIAS PLANTADAS (pro agente de contratos achar) <<<
        if i == 2:  # Carlos: certificado JÁ VENCIDO
            validade = HOJE - timedelta(days=12)
            situacao = "regular"
        elif i == 5:  # Felipe: vence em poucos dias
            validade = HOJE + timedelta(days=8)
        elif i == 7:  # Henrique: MEI em situação irregular na Receita
            situacao = "irregular"

        barbeiros.append({
            "id": f"B{i + 1}",
            "nome": nome,
            "loja_id": loja,
            "mei": {
                "cnpj": f"{random.randint(10, 99)}.{random.randint(100, 999)}."
                        f"{random.randint(100, 999)}/0001-{random.randint(10, 99)}",
                "data_inicio": inicio_mei.isoformat(),
                "validade_certificado": validade.isoformat(),
                "situacao_cadastral": situacao,
            },
        })
    return barbeiros


def gerar_vendas(barbeiros: list[dict]) -> list[dict]:
    """Vendas diárias por barbeiro, ao longo de 90 dias."""
    vendas = []
    vid = 0
    dia = INICIO
    while dia <= HOJE:
        # Domingo (weekday 6) a rede fecha.
        if dia.weekday() != 6:
            for b in barbeiros:
                # cada barbeiro atende de 3 a 9 clientes por dia
                for _ in range(random.randint(3, 9)):
                    servico, preco = random.choice(SERVICOS)
                    vid += 1
                    vendas.append({
                        "id": f"V{vid}",
                        "data": dia.isoformat(),
                        "loja_id": b["loja_id"],
                        "barbeiro_id": b["id"],
                        "servico": servico,
                        "valor": preco,
                        "forma_pagamento": random.choices(
                            FORMAS_PAGAMENTO, weights=[0.25, 0.35, 0.25, 0.15]
                        )[0],
                    })
        dia += timedelta(days=1)
    return vendas


def gerar_caixa(vendas: list[dict]) -> list[dict]:
    """
    Conferência de caixa: por loja/dia, o esperado em DINHEIRO vs o conferido.
    Planta furos de caixa em alguns dias.
    """
    # soma o dinheiro esperado por (data, loja)
    esperado: dict[tuple[str, str], float] = {}
    for v in vendas:
        if v["forma_pagamento"] == "dinheiro":
            chave = (v["data"], v["loja_id"])
            esperado[chave] = esperado.get(chave, 0.0) + v["valor"]

    caixa = []
    for (data, loja), valor in sorted(esperado.items()):
        conferido = valor
        # >>> ANOMALIA: ~8% dos dias têm furo de caixa <<<
        if random.random() < 0.08:
            conferido = round(valor - random.uniform(10, 80), 2)
        caixa.append({
            "data": data,
            "loja_id": loja,
            "valor_esperado": round(valor, 2),
            "valor_conferido": round(conferido, 2),
        })
    return caixa


def gerar_extrato_bancario(vendas: list[dict]) -> list[dict]:
    """
    Extrato do banco: o adquirente (maquininha) deposita as vendas de
    cartão no dia seguinte, já descontada a taxa. O agente financeiro vai
    conciliar isto contra as vendas de cartão.
    """
    bruto: dict[tuple[str, str], float] = {}
    for v in vendas:
        if v["forma_pagamento"] in ("credito", "debito"):
            chave = (v["data"], v["loja_id"])
            bruto[chave] = bruto.get(chave, 0.0) + v["valor"]

    extrato = []
    tid = 0
    for (data, loja), valor in sorted(bruto.items()):
        liquido = valor * (1 - 0.0299)  # taxa de 2,99%
        # >>> ANOMALIA: ~6% dos depósitos divergem (valor não bate) <<<
        if random.random() < 0.06:
            liquido -= random.uniform(20, 150)
        data_deposito = (date.fromisoformat(data) + timedelta(days=1)).isoformat()
        tid += 1
        extrato.append({
            "id": f"T{tid}",
            "data": data_deposito,
            "data_venda": data,
            "loja_id": loja,
            "descricao": "Recebível cartão - adquirente",
            "valor": round(liquido, 2),
        })
    return extrato


def gerar_equipamentos() -> list[dict]:
    """Máquinas/equipamentos por loja, com calendário de manutenção."""
    tipos = [
        ("Máquina de corte Wahl", 60),
        ("Secador profissional", 120),
        ("Cadeira hidráulica", 180),
        ("Ar-condicionado", 90),
        ("Esterilizador UV", 45),
    ]
    equipamentos = []
    eid = 0
    for loja in LOJAS:
        for nome, intervalo in tipos:
            eid += 1
            # última manutenção em algum momento do passado
            dias_atras = random.randint(10, 200)
            # >>> ANOMALIA: alguns ficam VENCIDOS (dias_atras > intervalo) <<<
            ultima = HOJE - timedelta(days=dias_atras)
            equipamentos.append({
                "id": f"E{eid}",
                "loja_id": loja["id"],
                "nome": nome,
                "ultima_manutencao": ultima.isoformat(),
                "intervalo_dias": intervalo,
            })
    return equipamentos


def gerar_escalas(barbeiros: list[dict]) -> list[dict]:
    """
    Escala prevista x batida de ponto real (últimos 30 dias).
    Planta faltas e atrasos pra fiscalização de escalas.
    """
    escalas = []
    dia = HOJE - timedelta(days=30)
    while dia <= HOJE:
        if dia.weekday() != 6:  # exceto domingo
            for b in barbeiros:
                entrada_prevista = "09:00"
                status = "presente"
                entrada_real = "09:00"

                r = random.random()
                if r < 0.04:          # 4% faltas
                    status = "falta"
                    entrada_real = None
                elif r < 0.14:        # 10% atrasos
                    minutos = random.randint(5, 50)
                    h, m = 9, 0 + minutos
                    h += m // 60
                    m = m % 60
                    entrada_real = f"{h:02d}:{m:02d}"
                    status = "atraso"

                escalas.append({
                    "data": dia.isoformat(),
                    "barbeiro_id": b["id"],
                    "loja_id": b["loja_id"],
                    "entrada_prevista": entrada_prevista,
                    "entrada_real": entrada_real,
                    "status": status,
                })
        dia += timedelta(days=1)
    return escalas


def main() -> None:
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)

    barbeiros = gerar_barbeiros()
    vendas = gerar_vendas(barbeiros)

    arquivos = {
        "lojas.json": LOJAS,
        "barbeiros.json": barbeiros,
        "vendas.json": vendas,
        "caixa.json": gerar_caixa(vendas),
        "extrato_bancario.json": gerar_extrato_bancario(vendas),
        "equipamentos.json": gerar_equipamentos(),
        "escalas.json": gerar_escalas(barbeiros),
    }

    for nome, conteudo in arquivos.items():
        caminho = PASTA_DADOS / nome
        caminho.write_text(
            json.dumps(conteudo, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"  gerado: data/{nome:24s} ({len(conteudo)} registros)")

    meta = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "periodo": {"inicio": INICIO.isoformat(), "fim": HOJE.isoformat()},
    }
    (PASTA_DADOS / "_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nOK! Dados de {INICIO} a {HOJE} gerados em data/.")


if __name__ == "__main__":
    main()
