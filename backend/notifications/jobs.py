import logging
from datetime import datetime, timedelta, timezone as dt_timezone

from django.utils import timezone

from business.models import Business
from business.services import next_steps
from weather.evaluate import NoLocation, WeatherUnavailable, evaluate

from .composer import compose_alert
from .models import AlertEvent
from .services import notify

log = logging.getLogger(__name__)
ORDER = {"none": 0, "attention": 1, "severe": 2}


def run_alert_cycle(now=None):
    """Avalia todos os estabelecimentos e avisa quem entrou em risco. Roda a cada ~10 min."""
    now = now or timezone.now()
    stats = {"checked": 0, "alerted": 0, "skipped": 0}
    for business in list(Business.objects.select_related("owner").filter(latitude__isnull=False, owner__is_active=True)):
        stats["checked"] += 1
        try:
            risk = evaluate(business)
        except (NoLocation, WeatherUnavailable):
            stats["skipped"] += 1
            continue
        if risk["level"] == "none":
            continue
        last = AlertEvent.objects.filter(business=business, created_at__gte=now - timedelta(hours=12)).first()
        if last and ORDER[last.level] >= ORDER[risk["level"]]:
            continue  # já avisamos neste nível (só avisa de novo se piorar)

        steps = next_steps(business, 3)
        starts = datetime.fromtimestamp(risk["starts_at"], tz=dt_timezone.utc) if risk["starts_at"] else None
        event = AlertEvent.objects.create(business=business, level=risk["level"], hazards=",".join(risk["hazards"]),
                                          starts_at=starts, top_steps=",".join(s.code for s in steps))
        title, body = compose_alert(business.name, risk, [s.title for s in steps], now.timestamp())
        notify(business.owner, title, body, url="/", kind="alert", business=business, event=event)
        event.notified_at = timezone.now()
        event.save(update_fields=["notified_at"])
        stats["alerted"] += 1
    return stats
