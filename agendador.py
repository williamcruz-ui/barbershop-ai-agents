"""
AGENDADOR — roda a equipe virtual no piloto automático.

Este script mantém o sistema rodando como um serviço. Ele:
  1) Executa o orquestrador no horário configurado (ex: todo dia às 7h)
  2) Envia o resultado pelo canal de notificação (e-mail/WhatsApp)
  3) Fica em loop aguardando o próximo horário

Uso:
    python agendador.py               # roda com horário padrão (07:00)
    python agendador.py 06:30         # roda todo dia às 06:30
    python agendador.py 07:00 19:00   # roda 2x por dia (manhã e noite)

Em produção, você NÃO precisa deste script se estiver usando n8n —
o n8n tem seu próprio cron/schedule. Este agendador é pra quem quer
rodar standalone num VPS (ex: Hetzner/Contabo/DigitalOcean).

Para rodar como serviço no Windows:
    - Agendador de Tarefas do Windows (Task Scheduler)
    - Ou NSSM (https://nssm.cc/) pra transformar em serviço Windows

Para rodar como serviço no Linux:
    - systemd (criar um .service)
    - ou simplesmente: nohup python agendador.py &
"""
from __future__ import annotations

import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

import schedule

from notificador import Notificador
from orchestrator import Orquestrador


def tarefa_diaria() -> None:
    """A tarefa que roda a cada disparo do agendador."""
    print(f"\n{'=' * 60}")
    print("  🤖 Equipe Virtual iniciando execução automática...")
    print(f"{'=' * 60}\n")

    try:
        saida = Orquestrador().rodar()
        Notificador().enviar(saida)
        print("\n✅ Execução concluída com sucesso.")
    except Exception as e:
        print(f"\n❌ Erro na execução: {e}")
        import traceback
        traceback.print_exc()


def main() -> None:
    horarios = sys.argv[1:] if len(sys.argv) > 1 else ["07:00"]

    print("╔══════════════════════════════════════════════════╗")
    print("║  🤖 AGENDADOR — Equipe Virtual de Back-Office   ║")
    print("╠══════════════════════════════════════════════════╣")
    for h in horarios:
        print(f"║  ⏰ Execução agendada para: {h:20s}     ║")
        schedule.every().day.at(h).do(tarefa_diaria)
    print("╠══════════════════════════════════════════════════╣")
    print("║  Ctrl+C para parar                              ║")
    print("╚══════════════════════════════════════════════════╝")

    # Primeira execução imediata (pra testar se tudo funciona)
    print("\n🚀 Executando agora para validação inicial...")
    tarefa_diaria()

    # Loop infinito — dorme entre os checks
    print(f"\n⏳ Aguardando próximos horários: {', '.join(horarios)}")
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    main()
