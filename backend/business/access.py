from django.shortcuts import get_object_or_404
from rest_framework.exceptions import NotFound, ValidationError

from .models import Business


def get_business(request):
    """Estabelecimento da requisição: ?business=<id> (sempre do próprio usuário) ou o primeiro cadastrado."""
    qs = Business.objects.filter(owner=request.user)
    raw = request.query_params.get("business")
    if raw:
        if not raw.isdigit():
            raise ValidationError({"detail": "Estabelecimento inválido."})
        return get_object_or_404(qs, pk=int(raw))  # filtrar por dono evita acesso a dados de outros (IDOR)
    business = qs.order_by("id").first()
    if business is None:
        raise NotFound({"detail": "Cadastre os dados do seu negócio primeiro.", "code": "no_business"})
    return business
