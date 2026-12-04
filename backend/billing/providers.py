"""Gateways de pagamento. Hoje só existe o 'sandbox' (simulação para demonstração).

Para cobrar de verdade, crie uma classe com o mesmo método `activate` que chame o gateway escolhido
(Asaas, Mercado Pago, Stripe...) e confirme o pagamento por webhook assinado antes de ativar o Pro.
"""
import secrets
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import Subscription


class SandboxProvider:
    name = "sandbox"

    def activate(self, user):
        return Subscription.objects.update_or_create(
            user=user,
            defaults={
                "plan": "pro", "status": "active",
                "current_period_end": timezone.now() + timedelta(days=30),
                "provider": self.name, "provider_ref": f"sbx-{secrets.token_hex(4)}",
            },
        )[0]


def get_provider():
    return SandboxProvider() if settings.BILLING_PROVIDER == "sandbox" else None
