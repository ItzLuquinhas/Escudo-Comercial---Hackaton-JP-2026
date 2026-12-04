from types import SimpleNamespace

from django.core.management.base import BaseCommand

from business.rules import build_items

SECTORS = {"alimentacao": "padaria/restaurante", "mercado": "mercadinho", "vestuario": "loja de roupas", "oficina": "oficina"}


class Command(BaseCommand):
    help = ("Gera a mensagem de 3 passos para o teste piloto no WhatsApp (sem programar o app). "
            "Ex.: python manage.py pilot_message --sector mercado --freezers --floor-stock")

    def add_arguments(self, parser):
        parser.add_argument("--sector", choices=list(SECTORS), required=True)
        parser.add_argument("--freezers", action="store_true")
        parser.add_argument("--floor-stock", action="store_true")
        parser.add_argument("--machines", action="store_true")
        parser.add_argument("--glass-front", action="store_true")
        parser.add_argument("--when", default="nas próximas horas", help='ex.: "hoje às 18h"')

    def handle(self, *args, **o):
        business = SimpleNamespace(sector=o["sector"], team_size=2, has_floor_stock=o["floor_stock"],
                                   has_freezers=o["freezers"], has_machines=o["machines"], has_glass_front=o["glass_front"])
        steps = build_items(business)
        # Pessoas primeiro, depois bens específicos do ramo: mantém a ordem das regras.
        chosen = sorted(steps, key=lambda s: (s["priority"], s["order"]))[:3]
        self.stdout.write(f"Escudo Comercial: temporal previsto {o['when']}. Para a sua {SECTORS[o['sector']]}, faça AGORA:\n")
        for i, s in enumerate(chosen, 1):
            self.stdout.write(f"{i}) {s['title']}")
        self.stdout.write("\nResponda FEITO quando terminar. Em risco de vida, ligue 193 (Bombeiros) ou 199 (Defesa Civil).")
