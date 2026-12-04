from django.core.management.base import BaseCommand

from directory.models import Partner
from organizations.models import Membership, Organization


class Command(BaseCommand):
    help = "Cria parceiros e organizações de demonstração (dados fictícios, marcados como demo)."

    def add_arguments(self, parser):
        parser.add_argument("--state", default="SC", help="UF dos parceiros de demonstração")
        parser.add_argument("--city", default="Cidade Demo")
        parser.add_argument("--lat", type=float, help="latitude do centro (opcional, para testar a distância)")
        parser.add_argument("--lon", type=float, help="longitude do centro (opcional)")
        parser.add_argument("--manager", help="e-mail de um usuário que será gestor da organização demo")

    def handle(self, *args, **o):
        def at(dlat, dlon):
            if o["lat"] is None or o["lon"] is None:
                return {}
            return {"latitude": round(o["lat"] + dlat, 6), "longitude": round(o["lon"] + dlon, 6)}

        base = {"state": o["state"], "city": o["city"], "demo": True}
        partners = [
            dict(kind="generator", name="DEMO Geradores Força Sul", phone="(00) 90000-0001", whatsapp="(00) 90000-0001",
                 description="Locação de geradores de 5 a 50 kVA. Dados fictícios.", featured=True, **at(0.02, 0.01)),
            dict(kind="generator", name="DEMO Locadora Energia Já", phone="(00) 90000-0002",
                 description="Geradores portáteis para pequenos comércios. Dados fictícios.", **at(0.05, -0.03)),
            dict(kind="cold_room", name="DEMO Câmaras Frias São José", phone="(00) 90000-0003", whatsapp="(00) 90000-0003",
                 description="Aluguel de espaço refrigerado por dia. Dados fictícios.", **at(-0.03, 0.02)),
            dict(kind="cold_room", name="DEMO Frigorífico do Povo", phone="(00) 90000-0004",
                 description="Armazenagem emergencial de perecíveis. Dados fictícios.", **at(0.08, 0.06)),
            dict(kind="insurer", name="DEMO Seguradora Vento Norte", contact_email="parceiro-demo@example.com",
                 description="Seguro empresarial para pequenos negócios. Ambiente de teste.", featured=True),
            dict(kind="insurer", name="DEMO Mútua Comerciantes",
                 description="Seguro patrimonial. Ambiente de teste."),
            dict(kind="credit", name="DEMO Cooperativa de Crédito Local",
                 description="Crédito emergencial para retomada. Ambiente de teste."),
        ]
        for p in partners:
            Partner.objects.update_or_create(name=p["name"], defaults={**base, **p})
        self.stdout.write(self.style.SUCCESS(f"{len(partners)} parceiros de demonstração prontos."))

        orgs = [("DEMO Associação Comercial", "association"), ("DEMO Defesa Civil Municipal", "civil_defense")]
        for name, kind in orgs:
            org, _ = Organization.objects.get_or_create(name=name, defaults={"kind": kind, "city": o["city"], "state": o["state"]})
            self.stdout.write(f"Organização '{org.name}': código de convite {org.invite_code}")
            if o["manager"]:
                from accounts.models import User
                user = User.objects.filter(email=o["manager"].lower()).first()
                if user:
                    Membership.objects.update_or_create(user=user, organization=org, defaults={"role": "manager"})
                    self.stdout.write(f"  {user.email} agora é gestor desta organização.")
                else:
                    self.stdout.write(self.style.WARNING(f"  Usuário {o['manager']} não encontrado."))
