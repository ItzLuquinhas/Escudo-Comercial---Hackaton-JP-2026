import hashlib
import hmac

from django.conf import settings
from django.db import models


class Partner(models.Model):
    class Kind(models.TextChoices):
        GENERATOR = "generator", "Gerador"
        COLD_ROOM = "cold_room", "Câmara fria"
        INSURER = "insurer", "Seguradora"
        CREDIT = "credit", "Crédito"

    class Integration(models.TextChoices):
        SANDBOX = "sandbox", "Ambiente de teste (simulado)"
        WEBHOOK = "webhook", "Webhook assinado"
        EMAIL = "email", "E-mail com link seguro"

    kind = models.CharField(max_length=12, choices=Kind.choices)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20, blank=True)
    whatsapp = models.CharField(max_length=20, blank=True)
    contact_email = models.EmailField(blank=True)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=2, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    description = models.CharField(max_length=200, blank=True)
    featured = models.BooleanField("destaque (patrocinado)", default=False)
    active = models.BooleanField(default=True)
    demo = models.BooleanField("dados de demonstração", default=False)

    # Integração (seguradoras e instituições de crédito)
    integration = models.CharField(max_length=10, choices=Integration.choices, default=Integration.SANDBOX)
    webhook_url = models.URLField(blank=True)
    secret_version = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_kind_display()})"

    @property
    def signing_secret(self):
        """Segredo do webhook: calculado a partir da SECRET_KEY, nunca guardado. Troque secret_version para rodar."""
        msg = f"partner-webhook:{self.pk}:{self.secret_version}".encode()
        return hmac.new(settings.SECRET_KEY.encode(), msg, hashlib.sha256).hexdigest()
