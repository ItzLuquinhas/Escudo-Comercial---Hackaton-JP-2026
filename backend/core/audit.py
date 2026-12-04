from django.conf import settings

from .models import AuditLog


def client_ip(request):
    """IP do cliente. Atrás de UM proxy confiável que sobrescreve o X-Forwarded-For, vale o último valor."""
    if settings.BEHIND_PROXY:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            return forwarded.split(",")[-1].strip() or None
    return request.META.get("REMOTE_ADDR") or None


def audit(request, action, target=""):
    user = getattr(request, "user", None)
    AuditLog.objects.create(
        user=user if user is not None and user.is_authenticated else None,
        action=action[:60],
        target=target[:120],
        ip=client_ip(request),
    )
