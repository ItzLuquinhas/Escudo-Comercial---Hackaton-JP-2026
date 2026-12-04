"""Regras do modelo freemium. Toda checagem de plano passa por aqui."""
from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import APIException

from .models import Subscription


class PaymentRequired(APIException):
    """HTTP 402: o recurso existe, mas é do plano Pro."""

    status_code = 402
    default_detail = "Este recurso faz parte do plano Pro."
    default_code = "upgrade_required"

    def __init__(self, feature, detail=None):
        super().__init__({"detail": detail or self.default_detail, "code": "upgrade_required", "feature": feature})


def current_plan(user):
    sub = Subscription.objects.filter(user=user).first()
    if sub and sub.plan == "pro" and sub.current_period_end and sub.current_period_end > timezone.now():
        return "pro"  # cancelada mas dentro do período pago continua Pro
    return "free"


def limits(user):
    return settings.PLANS[current_plan(user)]


def require_feature(user, feature, detail=None):
    if not limits(user).get(feature):
        raise PaymentRequired(feature, detail)
