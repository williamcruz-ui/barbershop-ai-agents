# 🤖 Equipe Virtual de Back-Office — Rede de Barbearias

Projeto de **estudo** que demonstra, ponta a ponta, como construir uma
"equipe de agentes de IA" para automatizar as rotinas de gestão de uma rede
de barbearias. Foi feito a partir de um briefing real de freelance, para
servir de **referência de arquitetura** — não como produto comercial.

> **Objetivo pedagógico:** entender *como* um sistema de agentes de IA é
> montado de verdade — onde entra a lógica determinística, onde entra o LLM,
> e como tudo isso se conecta a um sistema de gestão existente.

---

## 1. O problema de negócio

Um dono de rede de barbearias quer recuperar seu tempo, delegando o
back-office para "agentes de IA". As rotinas pedidas no briefing:

| Rotina do cliente | Vira o agente... | Dificuldade real |
|---|---|---|
| Conciliação bancária + conferência de caixa | 💰 `AgenteFinanceiro` | 🟡 Média |
| Relatórios de venda, projeção, ranking de barbeiros | 📊 `AgenteBI` | 🟢 Fácil |
| Validade/conformidade dos contratos MEI | 📄 `AgenteContratos` | 🟢 Fácil |
| Calendário de manutenção de equipamentos | 🔧 `AgenteManutencao` | 🟢 Fácil |
| Fiscalização de escalas de trabalho | 🗓️ `AgenteEscalas` | 🟡 Média |
| Análise de câmeras (CFTV) | _(fora do MVP — ver abaixo)_ | 🔴 Difícil |

**Decisão de escopo importante:** a análise de câmeras é um subprojeto de
**visão computacional** à parte e fica fora do MVP. Mas a arquitetura já está
pronta pra recebê-lo: bastaria um `AgenteCameras` seguindo o mesmo padrão,
com o `analisar()` chamando um modelo de visão em vez de ler JSON. Prometer
CFTV num MVP é o erro clássico que enrola e atrasa a entrega.

---

## 2. A grande ideia da arquitetura

> **A "verdade" (os números) é calculada por código determinístico. O LLM
> nunca inventa número — ele só EXPLICA e PRIORIZA o que o código apurou.**

Esse é o conceito mais importante do projeto. Todo agente trabalha em 2 etapas:

```
┌─────────────────────────────────────────────────────────────┐
│  AGENTE                                                       │
│                                                              │
│   1) analisar()   →  Python puro. Lê os dados, faz as contas │
│                      (conciliação, ranking, validades...).   │
│                      Resultado: um JSON de "achados".         │
│                      ✅ auditável, testável, sem alucinação.  │
│                                                              │
│   2) narrar()     →  Manda os achados pro Claude, que escreve │
│                      o relatório em linguagem natural.        │
│                      Se não há API: usa um resumo-template.   │
└─────────────────────────────────────────────────────────────┘
```

Por que isso importa? Porque um dono de barbearia **não vai confiar** num
sistema que pode errar a conta do caixa. Separar "cálculo" de "comunicação"
é o que torna um agente confiável o suficiente para a vida real.

### Fluxo completo

```
        data/*.json (simula o sistema de gestão do cliente)
                       │
                       ▼
              core/tools.py  ← a "API" interna de dados
                       │
      ┌────────┬───────┼────────┬─────────┐
      ▼        ▼       ▼        ▼         ▼
  Financeiro  BI   Contratos Manutenção Escalas   ← os 5 especialistas
      │        │       │        │         │
      └────────┴───────┼────────┴─────────┘
                       ▼
              orchestrator.py   ← junta tudo + resumo executivo (LLM)
                       │
                       ▼
        main.py  →  terminal + relatorios/*.md
```

---

## 3. Como rodar

```bash
# (opcional) ambiente virtual
python -m venv .venv && .venv\Scripts\activate    # Windows
# pip install -r requirements.txt                 # só se for usar o Claude

# 1) gere os dados mock (uma vez)
python generate_data.py

# 2) rode a equipe inteira
python main.py

# rodar um agente só:
python main.py financeiro
python main.py bi
python main.py contratos
python main.py manutencao
python main.py escalas
```

### Roda sem chave de API?
**Sim.** Sem `ANTHROPIC_API_KEY`, o sistema entra em *modo offline*: toda a
automação funciona normalmente e os relatórios saem por um narrador-template.
Para ativar os relatórios escritos pelo Claude, copie `.env.example` para
`.env` e preencha a chave (pegue em https://console.anthropic.com/).

---

## 4. Mapa dos arquivos

```
barbearia-ai-agents/
├── config.py            # configuração + regras de negócio (tolerâncias, taxas)
├── generate_data.py     # gera dados mock COM anomalias plantadas de propósito
├── orchestrator.py      # a "gerência": roda os agentes e sintetiza o resumo
├── main.py              # ponto de entrada (CLI) + salva relatório .md
│
├── core/
│   ├── llm.py           # wrapper do Claude com fallback offline
│   ├── tools.py         # acesso a dados (troque AQUI pra plugar no real)
│   └── agent.py         # classe base: o contrato analisar()+narrar()
│
├── agents/
│   ├── financeiro.py    # conciliação bancária + conferência de caixa
│   ├── bi.py            # vendas, ranking, projeção
│   ├── contratos.py     # validade/conformidade MEI
│   ├── manutencao.py    # calendário de manutenção
│   └── escalas.py       # faltas e atrasos
│
├── data/                # JSON gerados (o "banco de dados" fake)
└── relatorios/          # relatórios .md gerados a cada execução
```

---

## 5. Como isto vira PRODUÇÃO (plugar no sistema real do cliente)

O segredo do desacoplamento: **só o `core/tools.py` conhece a fonte de dados.**
Para sair do mock e ir pro mundo real, você troca só as funções de leitura:

| Fonte de dados real | Como `tools.py` mudaria |
|---|---|
| Sistema de gestão (Trinks, Belasis, Avec...) | `GET` na API REST deles |
| Extrato bancário | parser de arquivo **OFX/CSV** ou Open Finance |
| Sistema sem API | **RPA** (Playwright/Selenium) raspando a tela |
| Planilhas | leitura de Google Sheets / Excel |

Os agentes e o orquestrador **não mudam nada** — eles dependem das *funções*
de `tools.py`, não dos arquivos. Esse é o ganho de uma arquitetura desacoplada.

### Como isto rodaria sozinho ("piloto automático")
- **Agendamento:** `cron` (Linux), Agendador de Tarefas (Windows), ou um nó
  de schedule no **n8n** disparando `main.py` toda manhã.
- **Entrega:** o resumo executivo cai no **WhatsApp/Telegram/e-mail** do dono.
- **Orquestração visual:** em vez do `orchestrator.py`, dá pra usar **n8n**,
  **CrewAI** ou **LangGraph** — o conceito (especialistas + sintetizador) é o
  mesmo; aqui ele está escrito "na mão" justamente pra você ver por dentro.

---

## 6. Conceitos que este projeto ensina

1. **Tools + reasoning** — código confiável faz a conta; o LLM raciocina e
   comunica por cima. Nunca deixe o modelo "fazer matemática" sozinho.
2. **Agente especializado** — cada agente tem um papel único e um contrato
   comum (`analisar` + `narrar`). Fácil de testar e de adicionar mais um.
3. **Orquestração** — um sintetizador cruza os achados de todos e prioriza.
4. **Desacoplamento de fonte de dados** — trocar JSON por API real não toca
   na lógica dos agentes.
5. **Degradação graciosa** — sem API, o sistema não quebra; ele cai pro modo
   offline. Robustez importa em produção.
6. **Escopo de MVP** — entregar o que é viável (financeiro + BI) e tratar o
   difícil (CFTV) como fase 2.

---

## 7. Roadmap (se fosse virar produto)

- [ ] `AgenteCameras` (CFTV) com modelo de visão computacional
- [ ] Integração real via API do sistema de gestão
- [ ] Conector Open Finance para conciliação bancária automática
- [ ] Disparo de alertas no WhatsApp (ex: Z-API / Twilio)
- [ ] Memória entre execuções (o que já foi avisado ontem não repete)
- [ ] Painel web pro dono acompanhar (poderia reusar tua stack do SalesFlow!)

---

_Projeto de estudo. Dados são fictícios e gerados localmente._
