from django.conf import settings
from django.db import models


class NotificationPrefs(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_prefs")
    email_enabled = models.BooleanField(default=True)
    push_enabled = models.BooleanField(default=True)  # só vale se o aparelho estiver inscrito
    whatsapp_enabled = models.BooleanField(default=False)  # precisa de consentimento explícito
    whatsapp_number = models.CharField(max_length=15, blank=True)
    whatsapp_consent_at = models.DateTimeField(null=True, blank=True)


class PushSubscription(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="push_subscriptions")
    endpoint_hash = models.CharField(max_length=64, unique=True)  # SQL Server não indexa texto longo
    endpoint = models.TextField()
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    user_agent = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class AlertEvent(models.Model):
    """Um alerta enviado a um estabelecimento. Base das métricas da hipótese do projeto."""

    business = models.ForeignKey("business.Business", on_delete=models.CASCADE, related_name="alert_events")
    level = models.CharField(max_length=10)
    hazards = models.CharField(max_length=40, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    top_steps = models.CharField(max_length=200, blank=True)  # códigos dos 3 passos sugeridos no alerta
    created_at = models.DateTimeField(auto_now_add=True)
    notified_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)  # a pessoa abriu o app depois do alerta
    enough_weather_app = models.BooleanField(null=True, blank=True)  # "o app de clima comum já bastava?"

    class Meta:
        ordering = ["-created_at"]


class Notification(models.Model):
    class Kind(models.TextChoices):
        ALERT = "alert", "Alerta"
        ANNOUNCEMENT = "announcement", "Comunicado"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    business = models.ForeignKey("business.Business", null=True, blank=True, on_delete=models.CASCADE)
    event = models.ForeignKey(AlertEvent, null=True, blank=True, on_delete=models.SET_NULL)
    kind = models.CharField(max_length=14, choices=Kind.choices, default=Kind.ALERT)
    title = models.CharField(max_length=160)
    body = models.CharField(max_length=800)
    url = models.CharField(max_length=200, default="/")
    deliveries = models.CharField(max_length=120, blank=True)  # ex.: "email:ok push:falhou"
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
