import hashlib
import re
from datetime import timedelta

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from core.audit import audit

from .metrics import hypothesis_report
from .models import AlertEvent, Notification, PushSubscription
from .services import get_prefs


def _prefs_dict(prefs):
    return {"email_enabled": prefs.email_enabled, "push_enabled": prefs.push_enabled,
            "whatsapp_enabled": prefs.whatsapp_enabled, "whatsapp_number": prefs.whatsapp_number,
            "push_devices": PushSubscription.objects.filter(user=prefs.user).count(),
            "push_available": bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)}


def _normalize_number(raw):
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) in (10, 11):
        digits = "55" + digits
    if not (len(digits) in (12, 13) and digits.startswith("55")):
        raise ValueError("Informe o WhatsApp com DDD, por exemplo (49) 99999-9999.")
    return digits


class PrefsView(APIView):
    def get(self, request):
        return Response(_prefs_dict(get_prefs(request.user)))

    def put(self, request):
        prefs = get_prefs(request.user)
        for field in ("email_enabled", "push_enabled", "whatsapp_enabled"):
            if field in request.data:
                if not isinstance(request.data[field], bool):
                    return Response({field: ["Use verdadeiro ou falso."]}, status=status.HTTP_400_BAD_REQUEST)
                setattr(prefs, field, request.data[field])
        if "whatsapp_number" in request.data and request.data["whatsapp_number"]:
            try:
                prefs.whatsapp_number = _normalize_number(request.data["whatsapp_number"])
            except ValueError as exc:
                return Response({"whatsapp_number": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
        if prefs.whatsapp_enabled:
            if not prefs.whatsapp_number:
                return Response({"whatsapp_number": ["Informe o número para ativar o WhatsApp."]},
                                status=status.HTTP_400_BAD_REQUEST)
            prefs.whatsapp_consent_at = prefs.whatsapp_consent_at or timezone.now()
        else:
            prefs.whatsapp_consent_at = None
        prefs.save()
        audit(request, "notification_prefs_changed")
        return Response(_prefs_dict(prefs))


class VapidKeyView(APIView):
    def get(self, request):
        return Response({"public_key": settings.VAPID_PUBLIC_KEY})


class PushSubscribeView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "push"

    def post(self, request):
        endpoint = str(request.data.get("endpoint", ""))
        keys = request.data.get("keys") or {}
        p256dh, auth = str(keys.get("p256dh", "")), str(keys.get("auth", ""))
        if not (endpoint.startswith("https://") and len(endpoint) <= 800 and 0 < len(p256dh) <= 200 and 0 < len(auth) <= 100):
            return Response({"detail": "Inscrição de notificações inválida."}, status=status.HTTP_400_BAD_REQUEST)
        if PushSubscription.objects.filter(user=request.user).count() >= 10:
            return Response({"detail": "Limite de aparelhos atingido."}, status=status.HTTP_400_BAD_REQUEST)
        PushSubscription.objects.update_or_create(
            endpoint_hash=hashlib.sha256(endpoint.encode()).hexdigest(),
            defaults={"user": request.user, "endpoint": endpoint, "p256dh": p256dh, "auth": auth,
                      "user_agent": request.META.get("HTTP_USER_AGENT", "")[:200]})
        return Response(_prefs_dict(get_prefs(request.user)), status=status.HTTP_201_CREATED)

    def delete(self, request):
        endpoint = str(request.data.get("endpoint", ""))
        PushSubscription.objects.filter(user=request.user,
                                        endpoint_hash=hashlib.sha256(endpoint.encode()).hexdigest()).delete()
        return Response(_prefs_dict(get_prefs(request.user)))


def _note(n):
    return {"id": n.id, "kind": n.kind, "title": n.title, "body": n.body, "url": n.url,
            "created_at": n.created_at, "read": n.read_at is not None}


class InboxView(APIView):
    def get(self, request):
        qs = Notification.objects.filter(user=request.user)
        return Response({"unread": qs.filter(read_at__isnull=True).count(), "items": [_note(n) for n in qs[:40]]})


class MarkReadView(APIView):
    def post(self, request, pk=None):
        qs = Notification.objects.filter(user=request.user, read_at__isnull=True)
        if pk is not None:
            qs = qs.filter(pk=pk)
        qs.update(read_at=timezone.now())
        return Response(status=status.HTTP_204_NO_CONTENT)


class PendingFeedbackView(APIView):
    """Pergunta pós-evento: 'o app de clima comum já resolveria para você?'."""

    def get(self, request):
        now = timezone.now()
        event = (AlertEvent.objects.filter(business__owner=request.user, enough_weather_app__isnull=True,
                                           opened_at__isnull=False, starts_at__lt=now, starts_at__gt=now - timedelta(days=7))
                 .order_by("-starts_at").first())
        if event is None:
            return Response({"event": None})
        return Response({"event": {"id": event.id, "level": event.level, "starts_at": event.starts_at}})


class EventFeedbackView(APIView):
    def post(self, request, pk):
        event = get_object_or_404(AlertEvent, pk=pk, business__owner=request.user)
        answer = request.data.get("enough_weather_app")
        if not isinstance(answer, bool):
            return Response({"detail": "Responda sim ou não."}, status=status.HTTP_400_BAD_REQUEST)
        event.enough_weather_app = answer
        event.save(update_fields=["enough_weather_app"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class HypothesisMetricsView(APIView):
    """Só equipe (is_staff): resultado do teste da hipótese do projeto."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        days = min(max(int(request.query_params.get("days", 30)) if request.query_params.get("days", "30").isdigit() else 30, 1), 365)
        events = AlertEvent.objects.filter(created_at__gte=timezone.now() - timedelta(days=days)).select_related("business")
        data = hypothesis_report(events)
        data["days"] = days
        return Response(data)
