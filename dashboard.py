"""
DASHBOARD — Painel web pro dono da rede de barbearias.

Rode com:  streamlit run dashboard.py

CONCEITO IMPORTANTE:
--------------------
Esse é o "produto" que o cliente vê. Ele não sabe que por trás tem 5 agentes
Python rodando — ele só vê um painel bonito com os números que importam.

O Streamlit transforma código Python em app web sem precisar de HTML/CSS/JS.
É o jeito mais rápido de sair de "script no terminal" pra "produto visual".
Em produção, quando o projeto crescer, esse painel migraria pra Next.js +
FastAPI — mas pro MVP, Streamlit resolve com 1/10 do esforço.
"""
from __future__ import annotations

import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

import json
from datetime import date

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from collections import defaultdict

from agents.financeiro import AgenteFinanceiro
from agents.bi import AgenteBI
from agents.contratos import AgenteContratos
from agents.manutencao import AgenteManutencao
from agents.escalas import AgenteEscalas
from core import tools
from orchestrator import Orquestrador

# ============================================================
# CONFIGURAÇÃO DA PÁGINA
# ============================================================
st.set_page_config(
    page_title="Barbearia AI — Painel de Gestão",
    page_icon="✂️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# CSS CUSTOMIZADO (visual profissional, cores de barbearia)
# ============================================================
st.markdown("""
<style>
    /* Cards de métrica */
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        padding: 16px 20px;
        border-radius: 12px;
        border-left: 4px solid #e94560;
    }
    div[data-testid="stMetric"] label {
        color: #a0a0b0 !important;
        font-size: 0.85rem !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-size: 1.6rem !important;
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0f1a 0%, #1a1a2e 100%);
    }
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: #e94560 !important;
    }

    /* Tabelas */
    .stDataFrame {
        border-radius: 8px;
        overflow: hidden;
    }

    /* Título principal */
    h1 {
        color: #e94560 !important;
        border-bottom: 2px solid #e94560;
        padding-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# CACHE DOS DADOS (roda os agentes 1x e guarda no cache)
# ============================================================
@st.cache_data(ttl=300)  # revalida a cada 5 min
def rodar_agentes():
    return Orquestrador().rodar()


@st.cache_data(ttl=300)
def carregar_vendas():
    return tools.vendas()


@st.cache_data(ttl=300)
def carregar_barbeiros():
    return tools.barbeiros()


# ============================================================
# SIDEBAR — navegação e filtros
# ============================================================
with st.sidebar:
    st.markdown("## ✂️ Barbearia AI")
    st.caption("Equipe Virtual de Back-Office")
    st.divider()

    pagina = st.radio(
        "Navegação",
        ["📋 Resumo Executivo", "💰 Financeiro", "📊 BI & Vendas",
         "📄 Contratos MEI", "🔧 Manutenção", "🗓️ Escalas"],
        label_visibility="collapsed",
    )

    st.divider()
    st.caption(f"📅 {date.today().strftime('%d/%m/%Y')}")

    if st.button("🔄 Atualizar dados", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# ============================================================
# CARREGA TUDO
# ============================================================
saida = rodar_agentes()
vendas = carregar_vendas()
resultados = {r["agente"]: r for r in saida["resultados"]}


# ============================================================
# PÁGINA: RESUMO EXECUTIVO
# ============================================================
if pagina == "📋 Resumo Executivo":
    st.title("📋 Resumo Executivo do Dia")

    # KPIs principais no topo
    fin = resultados["Agente Financeiro"]["achados"]["resumo"]
    bi = resultados["Agente de BI"]["achados"]
    cont = resultados["Agente de Contratos MEI"]["achados"]["resumo"]
    esc = resultados["Agente de Escalas"]["achados"]["resumo"]
    manut = resultados["Agente de Manutenção"]["achados"]["resumo"]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Faturamento (90d)", f"R$ {bi['faturamento_total']:,.2f}")
    with c2:
        proj = bi["projecao_mes_corrente"]["projecao_fechamento"]
        st.metric("Projeção do Mês", f"R$ {proj:,.2f}")
    with c3:
        st.metric("Furos de Caixa", fin["furos_de_caixa"],
                   delta=f"-R$ {fin['valor_total_furos']:.2f}",
                   delta_color="inverse")
    with c4:
        problemas = cont["certificados_vencidos"] + cont["cadastro_irregular"]
        st.metric("MEIs c/ Problema", problemas,
                   delta="Ação urgente" if problemas else "OK",
                   delta_color="inverse" if problemas else "normal")

    st.divider()

    # Resumo executivo escrito pelo orquestrador
    st.subheader("Visão Geral")
    st.info(saida["resumo_executivo"])

    # Status rápido de cada agente
    st.subheader("Status dos Agentes")
    for r in saida["resultados"]:
        achados = r["achados"].get("resumo", r["achados"])
        tem_problema = False
        for chave, valor in (achados.items() if isinstance(achados, dict) else []):
            if isinstance(valor, (int, float)) and valor and any(
                p in str(chave) for p in ["vencid", "furo", "divergenc", "irregular", "falta"]
            ):
                tem_problema = True
                break
        icon = "🔴" if tem_problema else "🟢"
        with st.expander(f"{icon} {r['emoji']} {r['agente']}"):
            st.write(r["relatorio"])


# ============================================================
# PÁGINA: FINANCEIRO
# ============================================================
elif pagina == "💰 Financeiro":
    st.title("💰 Painel Financeiro")
    achados = resultados["Agente Financeiro"]["achados"]
    res = achados["resumo"]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Furos de Caixa", res["furos_de_caixa"])
    with c2:
        st.metric("Total Furos", f"R$ {res['valor_total_furos']:.2f}")
    with c3:
        st.metric("Divergências Banco", res["divergencias_bancarias"])
    with c4:
        st.metric("Total Divergências", f"R$ {res['valor_total_divergencias']:.2f}")

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Furos de Caixa (últimos)")
        if achados["furos_de_caixa"]:
            import pandas as pd
            df = pd.DataFrame(achados["furos_de_caixa"])
            df["diferenca"] = df["diferenca"].apply(lambda x: f"R$ {x:.2f}")
            df["esperado"] = df["esperado"].apply(lambda x: f"R$ {x:.2f}")
            df["conferido"] = df["conferido"].apply(lambda x: f"R$ {x:.2f}")
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.success("Nenhum furo de caixa detectado! ✅")

    with col2:
        st.subheader("Divergências Bancárias (últimas)")
        if achados["divergencias_bancarias"]:
            import pandas as pd
            df = pd.DataFrame(achados["divergencias_bancarias"])
            for col in ["vendas_cartao_bruto", "esperado_liquido", "depositado", "diferenca"]:
                df[col] = df[col].apply(lambda x: f"R$ {x:.2f}")
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.success("Banco conciliado! ✅")

    # Gráfico de furos por loja
    if achados["furos_de_caixa"]:
        st.divider()
        st.subheader("Furos de Caixa por Loja")
        import pandas as pd
        df_raw = pd.DataFrame(achados["furos_de_caixa"])
        df_raw["valor_furo"] = df_raw["diferenca"].abs()
        por_loja = df_raw.groupby("loja")["valor_furo"].sum().reset_index()
        fig = px.bar(por_loja, x="loja", y="valor_furo",
                     color="loja", text_auto=".2f",
                     labels={"valor_furo": "Total (R$)", "loja": ""},
                     color_discrete_sequence=["#e94560", "#533483", "#0f3460"])
        fig.update_layout(showlegend=False, template="plotly_dark",
                         paper_bgcolor="rgba(0,0,0,0)",
                         plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)


# ============================================================
# PÁGINA: BI & VENDAS
# ============================================================
elif pagina == "📊 BI & Vendas":
    st.title("📊 Inteligência de Negócios")
    achados = resultados["Agente de BI"]["achados"]

    # KPIs
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Faturamento Total (90d)", f"R$ {achados['faturamento_total']:,.2f}")
    with c2:
        proj = achados["projecao_mes_corrente"]
        st.metric("Projeção Mês", f"R$ {proj['projecao_fechamento']:,.2f}")
    with c3:
        st.metric("Média Diária (30d)", f"R$ {proj['media_diaria_30d']:,.2f}")

    st.divider()

    col1, col2 = st.columns(2)

    # Faturamento por loja (gráfico)
    with col1:
        st.subheader("Faturamento por Loja")
        import pandas as pd
        df_lojas = pd.DataFrame(achados["por_loja"])
        fig = px.bar(df_lojas, x="loja", y="faturamento",
                     color="loja", text_auto=",.2f",
                     labels={"faturamento": "R$", "loja": ""},
                     color_discrete_sequence=["#e94560", "#533483", "#0f3460"])
        fig.update_layout(showlegend=False, template="plotly_dark",
                         paper_bgcolor="rgba(0,0,0,0)",
                         plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    # Ticket médio por loja
    with col2:
        st.subheader("Ticket Médio por Loja")
        fig2 = px.bar(df_lojas, x="loja", y="ticket_medio",
                      color="loja", text_auto=".2f",
                      labels={"ticket_medio": "R$", "loja": ""},
                      color_discrete_sequence=["#e94560", "#533483", "#0f3460"])
        fig2.update_layout(showlegend=False, template="plotly_dark",
                          paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()

    # Ranking de barbeiros
    st.subheader("🏆 Top 3 Barbeiros")
    import pandas as pd
    cols = st.columns(3)
    medalhas = ["🥇", "🥈", "🥉"]
    for i, b in enumerate(achados["top3_barbeiros"]):
        with cols[i]:
            st.markdown(f"### {medalhas[i]} {b['barbeiro']}")
            st.metric("Faturamento", f"R$ {b['faturamento']:,.2f}")
            st.metric("Atendimentos", b["atendimentos"])
            st.metric("Ticket Médio", f"R$ {b['ticket_medio']:.2f}")

    st.divider()

    # Evolução de vendas no tempo (gráfico de linha)
    st.subheader("📈 Evolução Diária de Faturamento")
    import pandas as pd
    df_vendas = pd.DataFrame(vendas)
    df_dia = df_vendas.groupby(["data", "loja_id"])["valor"].sum().reset_index()
    df_dia["loja"] = df_dia["loja_id"].apply(tools.nome_loja)
    fig3 = px.line(df_dia, x="data", y="valor", color="loja",
                   labels={"valor": "Faturamento (R$)", "data": "", "loja": "Loja"},
                   color_discrete_sequence=["#e94560", "#533483", "#0f3460"])
    fig3.update_layout(template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(dtick="M1", tickformat="%d/%m"))
    st.plotly_chart(fig3, use_container_width=True)

    # Mix de pagamento
    st.subheader("💳 Mix de Pagamento")
    import pandas as pd
    df_pag = pd.DataFrame(vendas)
    mix = df_pag.groupby("forma_pagamento")["valor"].sum().reset_index()
    nomes_pag = {"dinheiro": "Dinheiro", "pix": "PIX", "credito": "Crédito", "debito": "Débito"}
    mix["forma"] = mix["forma_pagamento"].map(nomes_pag)
    fig4 = px.pie(mix, values="valor", names="forma",
                  color_discrete_sequence=["#e94560", "#533483", "#0f3460", "#1a1a2e"])
    fig4.update_layout(template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig4, use_container_width=True)


# ============================================================
# PÁGINA: CONTRATOS MEI
# ============================================================
elif pagina == "📄 Contratos MEI":
    st.title("📄 Contratos MEI — Conformidade")
    achados = resultados["Agente de Contratos MEI"]["achados"]
    res = achados["resumo"]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total Barbeiros", res["total_barbeiros"])
    with c2:
        st.metric("Regulares", res["regulares"])
    with c3:
        st.metric("Cert. Vencidos", res["certificados_vencidos"])
    with c4:
        st.metric("Irregulares", res["cadastro_irregular"])

    st.divider()

    if achados["certificados_vencidos"]:
        st.error("🔴 Certificados VENCIDOS — ação imediata necessária:")
        import pandas as pd
        st.dataframe(pd.DataFrame(achados["certificados_vencidos"]),
                     use_container_width=True, hide_index=True)

    if achados["irregulares"]:
        st.error("🔴 Situação IRREGULAR na Receita:")
        import pandas as pd
        st.dataframe(pd.DataFrame(achados["irregulares"]),
                     use_container_width=True, hide_index=True)

    if achados["a_vencer"]:
        st.warning("🟡 Certificados próximos do vencimento:")
        import pandas as pd
        st.dataframe(pd.DataFrame(achados["a_vencer"]),
                     use_container_width=True, hide_index=True)

    if not (achados["certificados_vencidos"] or achados["irregulares"] or achados["a_vencer"]):
        st.success("Todos os MEIs regulares e em dia! ✅")


# ============================================================
# PÁGINA: MANUTENÇÃO
# ============================================================
elif pagina == "🔧 Manutenção":
    st.title("🔧 Calendário de Manutenção")
    achados = resultados["Agente de Manutenção"]["achados"]
    res = achados["resumo"]

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Total Equipamentos", res["total_equipamentos"])
    with c2:
        st.metric("Em Dia", res["em_dia"])
    with c3:
        st.metric("Manutenção Vencida", res["vencidas"])

    st.divider()

    if achados["manutencoes_vencidas"]:
        st.error("🔴 Manutenções VENCIDAS:")
        import pandas as pd
        df = pd.DataFrame(achados["manutencoes_vencidas"])
        df["atraso"] = df["dias_restantes"].apply(lambda x: f"{abs(x)} dias")
        st.dataframe(df[["equipamento", "loja", "ultima_manutencao",
                         "proxima_manutencao", "atraso"]],
                     use_container_width=True, hide_index=True)

    if achados["proximas_manutencoes"]:
        st.warning("🟡 Manutenções nos próximos 7 dias:")
        import pandas as pd
        st.dataframe(pd.DataFrame(achados["proximas_manutencoes"]),
                     use_container_width=True, hide_index=True)

    # Gráfico visual: status por equipamento
    st.divider()
    st.subheader("Visão Geral dos Equipamentos")
    import pandas as pd
    from datetime import timedelta
    todos = tools.equipamentos()
    hoje = date.today()
    registros = []
    for e in todos:
        ultima = date.fromisoformat(e["ultima_manutencao"])
        proxima = ultima + timedelta(days=e["intervalo_dias"])
        dias = (proxima - hoje).days
        status = "🟢 Em dia" if dias > 7 else ("🟡 Próxima" if dias >= 0 else "🔴 Vencida")
        registros.append({
            "Equipamento": e["nome"],
            "Loja": tools.nome_loja(e["loja_id"]),
            "Última": e["ultima_manutencao"],
            "Próxima": proxima.isoformat(),
            "Dias": dias,
            "Status": status,
        })
    df_all = pd.DataFrame(registros)
    st.dataframe(df_all, use_container_width=True, hide_index=True)


# ============================================================
# PÁGINA: ESCALAS
# ============================================================
elif pagina == "🗓️ Escalas":
    st.title("🗓️ Fiscalização de Escalas")
    achados = resultados["Agente de Escalas"]["achados"]
    res = achados["resumo"]

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Barbeiros c/ Ocorrência", res["barbeiros_com_ocorrencia"])
    with c2:
        st.metric("Total Faltas (30d)", res["total_faltas"])
    with c3:
        st.metric("Total Atrasos (30d)", res["total_atrasos"])

    st.divider()

    if achados["ocorrencias_por_barbeiro"]:
        st.subheader("Ocorrências por Barbeiro")
        import pandas as pd
        df = pd.DataFrame(achados["ocorrencias_por_barbeiro"])

        # Gráfico de barras empilhadas
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Faltas", x=df["barbeiro"], y=df["faltas"],
                            marker_color="#e94560"))
        fig.add_trace(go.Bar(name="Atrasos", x=df["barbeiro"], y=df["atrasos"],
                            marker_color="#533483"))
        fig.update_layout(barmode="stack", template="plotly_dark",
                         paper_bgcolor="rgba(0,0,0,0)",
                         plot_bgcolor="rgba(0,0,0,0)",
                         xaxis_title="", yaxis_title="Ocorrências")
        st.plotly_chart(fig, use_container_width=True)

        # Tabela detalhada
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.success("Nenhuma falta ou atraso relevante nos últimos 30 dias! ✅")


# ============================================================
# RODAPÉ
# ============================================================
st.divider()
st.caption("✂️ Barbearia AI — Equipe Virtual de Back-Office | "
           f"Dados atualizados em {saida['gerado_em']}")
