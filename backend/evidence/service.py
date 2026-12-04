from django.utils import timezone

from .images import make_thumb
from .models import Evidence
from .report import build_report

MAX_REPORT_ITEMS = 60


def build_business_report(business):
    """Monta o PDF do estabelecimento. Devolve (bytes_pdf, total_itens, valor_total)."""
    evidences = list(Evidence.objects.filter(business=business).order_by("created_at", "id")[:MAX_REPORT_ITEMS])
    items = []
    for ev in evidences:
        with ev.image.open("rb") as fh:
            thumb, tw, th = make_thumb(fh.read(), side=640, quality=70)
        items.append({
            "title": ev.title, "category": ev.get_category_display(), "value": ev.estimated_value, "note": ev.note,
            "created_at": timezone.localtime(ev.created_at).strftime("%d/%m/%Y %H:%M"),
            "lat": ev.latitude, "lon": ev.longitude, "sha256": ev.sha256,
            "thumb": thumb, "thumb_w": tw, "thumb_h": th,
        })
    info = {
        "name": business.name, "sector": business.get_sector_display(), "street": business.street,
        "city": business.city, "state": business.state,
        "owner_name": business.owner.full_name or business.owner.email,
    }
    pdf = build_report(info, items, timezone.localtime().strftime("%d/%m/%Y %H:%M"))
    return pdf, len(items), sum(e.estimated_value for e in evidences)
