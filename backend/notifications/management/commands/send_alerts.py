import time

from django.core.management.base import BaseCommand

from notifications.jobs import run_alert_cycle


class Command(BaseCommand):
    help = "Avalia o risco de todos os estabelecimentos e envia alertas. Use --loop 600 para repetir a cada 10 minutos."

    def add_arguments(self, parser):
        parser.add_argument("--loop", type=int, default=0, help="repete a cada N segundos (0 = roda uma vez)")

    def handle(self, *args, **options):
        while True:
            try:
                self.stdout.write(f"Alertas: {run_alert_cycle()}")
            except Exception as exc:  # noqa: BLE001  (o trabalhador não pode cair por um erro pontual)
                self.stderr.write(f"Erro no ciclo de alertas: {type(exc).__name__}: {exc}")
            if not options["loop"]:
                break
            time.sleep(options["loop"])
