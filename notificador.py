"""
NOTIFICADOR — envia o resumo executivo pro dono via e-mail ou WhatsApp.

Este módulo é a ENTREGA do produto. O dono da barbearia não abre painel
todo dia — ele quer receber o resumo ao acordar. Este notificador transforma
o resultado do orquestrador em mensagem e envia pelo canal configurado.

CANAIS IMPLEMENTADOS:
  1) E-mail (SMTP) — funciona com Gmail, Outlook, qualquer provedor.
     Grátis, sem dependência extra.
  2) WhatsApp (Z-API) — o canal preferido do dono brasileiro.
     Precisa de conta na Z-API (~R$50/mês) ou Evolution API (grátis, self-hosted).
  3) Console — só imprime (pra teste / desenvolvimento).

COMO USAR:
  from notificador import Notificador
  n = Notificador()
  n.enviar(resultado_do_orquestrador)

  Ou direto pela CLI:
  python notificador.py           # envia pelo canal configurado
  python notificador.py console   # força saída no console (teste)
"""
from __future__ import annotations

import json
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


# ============================================================
# CONFIGURAÇÃO (tudo via .env)
# ============================================================
# Canal padrão: console (seguro pra teste). Mude pra "email" ou "whatsapp".
CANAL = os.getenv("CANAL_NOTIFICACAO", "console").strip().lower()

# E-mail (SMTP)
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")  # Gmail: use "Senha de app", não a senha normal
EMAIL_DESTINO = os.getenv("EMAIL_DESTINO", "")

# WhatsApp (Z-API)
ZAPI_INSTANCE = os.getenv("ZAPI_INSTANCE", "")
ZAPI_TOKEN = os.getenv("ZAPI_TOKEN", "")
WHATSAPP_DESTINO = os.getenv("WHATSAPP_DESTINO", "")  # ex: 5511999998888


# ============================================================
# FORMATADORES — transforma o JSON do orquestrador em texto legível
# ============================================================
def formatar_texto(saida: dict) -> str:
    """Formato texto puro (WhatsApp, console)."""
    linhas = [
        "✂️ *RELATÓRIO DIÁRIO — Rede de Barbearias*",
        f"📅 {saida['gerado_em']}",
        "",
        "━━━━━━━━━━━━━━━━━━━━━━",
        "📋 *RESUMO EXECUTIVO*",
        "━━━━━━━━━━━━━━━━━━━━━━",
        saida["resumo_executivo"],
        "",
    ]
    for r in saida["resultados"]:
        linhas.append(f"━━━━━━━━━━━━━━━━━━━━━━")
        linhas.append(f"{r['emoji']} *{r['agente']}*")
        linhas.append(f"━━━━━━━━━━━━━━━━━━━━━━")
        linhas.append(r["relatorio"])
        linhas.append("")
    linhas.append("_Gerado automaticamente pela Equipe Virtual de IA_")
    return "\n".join(linhas)


def formatar_html(saida: dict) -> str:
    """Formato HTML (e-mail bonito)."""
    html = f"""
    <html>
    <body style="font-family: 'Segoe UI', Arial, sans-serif; background: #0f0f1a;
                 color: #e0e0e0; padding: 30px; max-width: 700px; margin: auto;">
        <div style="background: linear-gradient(135deg, #1a1a2e, #16213e);
                    border-radius: 16px; padding: 30px; border-left: 5px solid #e94560;">
            <h1 style="color: #e94560; margin-top: 0;">✂️ Relatório Diário</h1>
            <p style="color: #808090; font-size: 14px;">📅 {saida['gerado_em']}</p>

            <div style="background: #0f0f1a; border-radius: 10px; padding: 20px;
                        margin: 20px 0; border: 1px solid #2a2a3e;">
                <h2 style="color: #e94560; font-size: 18px;">📋 Resumo Executivo</h2>
                <pre style="white-space: pre-wrap; color: #c0c0d0;
                            font-size: 14px; line-height: 1.6;">{saida['resumo_executivo']}</pre>
            </div>
    """
    for r in saida["resultados"]:
        html += f"""
            <div style="background: #0f0f1a; border-radius: 10px; padding: 20px;
                        margin: 15px 0; border: 1px solid #2a2a3e;">
                <h3 style="color: #e94560;">{r['emoji']} {r['agente']}</h3>
                <pre style="white-space: pre-wrap; color: #c0c0d0;
                            font-size: 13px; line-height: 1.5;">{r['relatorio']}</pre>
            </div>
        """
    html += """
            <p style="color: #505060; font-size: 12px; text-align: center;
                      margin-top: 30px;">
                Gerado automaticamente pela Equipe Virtual de IA
            </p>
        </div>
    </body>
    </html>
    """
    return html


# ============================================================
# CANAIS DE ENVIO
# ============================================================
def enviar_console(saida: dict) -> None:
    print(formatar_texto(saida))
    print("\n[console] Mensagem exibida acima. Configure CANAL_NOTIFICACAO "
          "no .env para 'email' ou 'whatsapp'.")


def enviar_email(saida: dict) -> None:
    if not all([SMTP_USER, SMTP_PASS, EMAIL_DESTINO]):
        print("[email] ERRO: configure SMTP_USER, SMTP_PASS e EMAIL_DESTINO no .env")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"✂️ Relatório Diário — Barbearia AI ({saida['gerado_em'][:10]})"
    msg["From"] = SMTP_USER
    msg["To"] = EMAIL_DESTINO

    msg.attach(MIMEText(formatar_texto(saida), "plain", "utf-8"))
    msg.attach(MIMEText(formatar_html(saida), "html", "utf-8"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, EMAIL_DESTINO, msg.as_string())

    print(f"[email] Relatório enviado para {EMAIL_DESTINO} ✅")


def enviar_whatsapp(saida: dict) -> None:
    """
    Envia via Z-API (https://z-api.io).
    A Z-API é um gateway de WhatsApp popular no Brasil (~R$50/mês).
    Alternativa grátis (self-hosted): Evolution API.
    """
    if not all([ZAPI_INSTANCE, ZAPI_TOKEN, WHATSAPP_DESTINO]):
        print("[whatsapp] ERRO: configure ZAPI_INSTANCE, ZAPI_TOKEN e "
              "WHATSAPP_DESTINO no .env")
        return

    import requests

    url = f"https://api.z-api.io/instances/{ZAPI_INSTANCE}/token/{ZAPI_TOKEN}/send-text"
    texto = formatar_texto(saida)

    # WhatsApp tem limite de ~65000 chars. Se o relatório for grande, manda o resumo.
    if len(texto) > 4000:
        texto = formatar_texto({
            "gerado_em": saida["gerado_em"],
            "resumo_executivo": saida["resumo_executivo"],
            "resultados": [],
        })
        texto += "\n\n_Relatório completo enviado por e-mail._"

    resp = requests.post(url, json={
        "phone": WHATSAPP_DESTINO,
        "message": texto,
    })

    if resp.ok:
        print(f"[whatsapp] Relatório enviado para {WHATSAPP_DESTINO} ✅")
    else:
        print(f"[whatsapp] ERRO: {resp.status_code} — {resp.text}")


# ============================================================
# CLASSE PRINCIPAL
# ============================================================
class Notificador:
    CANAIS = {
        "console": enviar_console,
        "email": enviar_email,
        "whatsapp": enviar_whatsapp,
    }

    def __init__(self, canal: str | None = None):
        self.canal = (canal or CANAL).lower()
        if self.canal not in self.CANAIS:
            raise ValueError(
                f"Canal '{self.canal}' não existe. Use: {list(self.CANAIS.keys())}"
            )

    def enviar(self, saida: dict) -> None:
        self.CANAIS[self.canal](saida)


# ============================================================
# CLI
# ============================================================
if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    from orchestrator import Orquestrador

    canal = sys.argv[1] if len(sys.argv) > 1 else None
    print("Rodando a equipe virtual...")
    saida = Orquestrador().rodar()
    print("Enviando notificação...\n")
    Notificador(canal).enviar(saida)
