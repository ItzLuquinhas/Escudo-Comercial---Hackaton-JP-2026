from django.db import models


class Equipment(models.Model):
    class Kind(models.TextChoices):
        FRIDGE = "fridge", "Geladeira"
        FREEZER = "freezer", "Freezer"

    class Fill(models.TextChoices):
        FULL = "full", "Cheio"
        HALF = "half", "Meio cheio ou menos"

    business = models.ForeignKey("business.Business", on_delete=models.CASCADE, related_name="equipment")
    name = models.CharField(max_length=80)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    fill = models.CharField(max_length=10, choices=Fill.choices, default=Fill.FULL)
    content = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]


class OutageSession(models.Model):
    """Um apagão em andamento (ended_at vazio) ou já encerrado."""

    business = models.ForeignKey("business.Business", on_delete=models.CASCADE, related_name="outages")
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]
