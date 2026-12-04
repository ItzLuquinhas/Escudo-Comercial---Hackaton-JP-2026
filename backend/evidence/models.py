import uuid

from django.db import models


def evidence_path(instance, filename):
    return f"evidence/{instance.business_id}/{uuid.uuid4().hex}.jpg"


class Evidence(models.Model):
    class Category(models.TextChoices):
        STOCK = "stock", "Estoque"
        EQUIPMENT = "equipment", "Equipamento"
        FACILITY = "facility", "Instalações"
        DOCUMENTS = "documents", "Documentos"
        OTHER = "other", "Outro"

    business = models.ForeignKey("business.Business", on_delete=models.CASCADE, related_name="evidence")
    category = models.CharField(max_length=12, choices=Category.choices, default=Category.STOCK)
    title = models.CharField(max_length=120)
    estimated_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    note = models.CharField(max_length=300, blank=True)
    image = models.FileField(upload_to=evidence_path, max_length=200)
    sha256 = models.CharField(max_length=64)  # hash do arquivo guardado: prova de integridade, não perícia
    size_bytes = models.PositiveIntegerField(default=0)
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title
