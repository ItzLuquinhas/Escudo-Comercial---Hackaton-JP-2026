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
