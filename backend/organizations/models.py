import secrets

from django.conf import settings
from django.db import models


def new_invite_code():
    return secrets.token_urlsafe(6).replace("-", "A").replace("_", "B").upper()


class Organization(models.Model):
    """Associação comercial, prefeitura ou Defesa Civil que distribui o app aos seus comerciantes."""

    class Kind(models.TextChoices):
        ASSOCIATION = "association", "Associação comercial"
        CITY_HALL = "city_hall", "Prefeitura"
        CIVIL_DEFENSE = "civil_defense", "Defesa Civil"
        SUPPORT = "support", "Entidade de apoio a pequenos negócios"

    name = models.CharField(max_length=120)
    kind = models.CharField(max_length=14, choices=Kind.choices)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=2, blank=True)
    invite_code = models.CharField(max_length=16, unique=True, default=new_invite_code)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Membership(models.Model):
    class Role(models.TextChoices):
        MEMBER = "member", "Comerciante"
        MANAGER = "manager", "Gestor"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=8, choices=Role.choices, default=Role.MEMBER)
    share_stats = models.BooleanField(default=False)  # só entra nas estatísticas se a pessoa autorizar
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "organization"], name="uniq_member_per_org")]


class Announcement(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="announcements")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=120)
    body = models.CharField(max_length=600)
    recipients = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
