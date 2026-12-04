from django.conf import settings
from django.db import models


class Sector(models.TextChoices):
    FOOD = "alimentacao", "Alimentação"
    MARKET = "mercado", "Mercado"
    CLOTHING = "vestuario", "Vestuário"
    WORKSHOP = "oficina", "Oficina"


class Business(models.Model):
    """Estabelecimento (endereço). O plano gratuito permite um; o Pro permite vários."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="businesses")
    name = models.CharField("nome", max_length=120)
    sector = models.CharField("ramo", max_length=20, choices=Sector.choices, default=Sector.FOOD)
    street = models.CharField("endereço", max_length=160)
    city = models.CharField("cidade", max_length=80)
    state = models.CharField("UF", max_length=2)
    postal_code = models.CharField("CEP", max_length=9, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    team_size = models.PositiveSmallIntegerField("equipe", default=1)

    # Itens críticos do espaço: definem quais passos aparecem no checklist.
    has_floor_stock = models.BooleanField(default=False)
    has_freezers = models.BooleanField(default=False)
    has_machines = models.BooleanField(default=False)
    has_glass_front = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class ChecklistItem(models.Model):
    """Passo do plano de ação. priority 1 = proteger pessoas, 2 = proteger bens."""

    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="checklist")
    code = models.CharField(max_length=40)
    priority = models.PositiveSmallIntegerField()
    order = models.PositiveSmallIntegerField(default=0)
    title = models.CharField(max_length=200)
    description = models.CharField(max_length=300, blank=True)
    done = models.BooleanField(default=False)
    done_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["priority", "order", "id"]
        constraints = [models.UniqueConstraint(fields=["business", "code"], name="uniq_checklist_code_per_business")]

    def __str__(self):
        return self.title
