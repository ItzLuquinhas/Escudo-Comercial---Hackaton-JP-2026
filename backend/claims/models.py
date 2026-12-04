import uuid

from django.db import models


def report_path(instance, filename):
    return f"claims/{instance.business_id}/{uuid.uuid4().hex}.pdf"


class ClaimSubmission(models.Model):
    """Envio do dossiê (laudo em PDF) a uma seguradora ou instituição de crédito, com consentimento."""

    class Kind(models.TextChoices):
        INSURANCE = "insurance", "Seguro"
        CREDIT = "credit", "Crédito emergencial"

    class Status(models.TextChoices):
        SENT = "sent", "Enviado"
        FAILED = "failed", "Falhou"

    business = models.ForeignKey("business.Business", on_delete=models.CASCADE, related_name="claims")
    partner = models.ForeignKey("directory.Partner", null=True, on_delete=models.SET_NULL, related_name="claims")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SENT)
    protocol = models.CharField(max_length=40, blank=True)
    note = models.CharField(max_length=500, blank=True)
    response_note = models.CharField(max_length=300, blank=True)
    consent_at = models.DateTimeField()
    report = models.FileField(upload_to=report_path, max_length=200)
    report_sha256 = models.CharField(max_length=64)
    items_count = models.PositiveIntegerField(default=0)
    total_value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    access_count = models.PositiveIntegerField(default=0)
    last_access_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
