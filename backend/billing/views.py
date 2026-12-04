from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from business.models import Business
from core.audit import audit
from evidence.models import Evidence

from .models import Subscription
from .plans import current_plan, limits
from .providers import get_provider


def plan_payload(user):
    sub = Subscription.objects.filter(user=user).first()
    return {
        "plan": current_plan(user),
        "status": sub.status if sub else "active",
        "period_end": sub.current_period_end if sub else None,
        "limits": limits(user),
        "usage": {
            "businesses": Business.objects.filter(owner=user).count(),
            "evidence": Evidence.objects.filter(business__owner=user).count(),
        },
        "price_brl": settings.PRO_PRICE_BRL,
        "provider": settings.BILLING_PROVIDER,
    }


class PlanView(APIView):
    def get(self, request):
        return Response(plan_payload(request.user))


class CheckoutView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "checkout"

    def post(self, request):
        provider = get_provider()
        if provider is None:
            return Response({"detail": "O pagamento ainda não está configurado neste ambiente.",
                             "code": "billing_not_configured"}, status=status.HTTP_501_NOT_IMPLEMENTED)
        provider.activate(request.user)
        audit(request, "plan_pro_activated", provider.name)
        return Response(plan_payload(request.user))


class CancelView(APIView):
    def post(self, request):
        Subscription.objects.filter(user=request.user, plan="pro").update(status="canceled")
        audit(request, "plan_canceled")
        return Response(plan_payload(request.user))
