from .models import AuditLog


def client_ip(request):
    # Atrás de um proxy (Nginx) o REMOTE_ADDR é o do proxy. Na Fase 4 configuramos o IP real com segurança.
    return request.META.get("REMOTE_ADDR") or None


def audit(request, action, target=""):
    user = getattr(request, "user", None)
    AuditLog.objects.create(
        user=user if user is not None and user.is_authenticated else None,
        action=action[:60],
        target=target[:120],
        ip=client_ip(request),
    )
