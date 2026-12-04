from .models import ChecklistItem
from .rules import build_items


def sync_checklist(business):
    """Recria o checklist conforme o perfil, preservando o que já foi marcado como feito."""
    items = build_items(business)
    business.checklist.exclude(code__in=[i["code"] for i in items]).delete()
    for item in items:
        ChecklistItem.objects.update_or_create(
            business=business,
            code=item["code"],
            defaults={k: item[k] for k in ("priority", "order", "title", "description")},
        )


def next_steps(business, n=3):
    """Os próximos n passos ainda não feitos (pessoas primeiro): a 'ação de 3 passos' da hipótese."""
    return list(business.checklist.filter(done=False).order_by("priority", "order", "id")[:n])
