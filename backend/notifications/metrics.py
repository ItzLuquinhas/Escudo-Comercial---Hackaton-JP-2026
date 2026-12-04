"""Métricas da hipótese do projeto: 70% executam os 3 passos antes da tempestade; desistir se <30% leem/seguem."""
from datetime import timedelta

from django.utils import timezone

from business.models import ChecklistItem

TARGET_ADHERENCE = 0.70
DISCARD_BELOW = 0.30


def event_adherence(event):
    """(passos feitos antes da tempestade, total de passos sugeridos)."""
    codes = [c for c in event.top_steps.split(",") if c]
    if not codes:
        return 0, 0
    done = ChecklistItem.objects.filter(business=event.business, code__in=codes, done=True, done_at__isnull=False)
    if event.starts_at:
        done = done.filter(done_at__lte=event.starts_at)
    return done.count(), len(codes)


def hypothesis_report(events, now=None):
    now = now or timezone.now()
    events = list(events)
    total = len(events)
    opened = sum(1 for e in events if e.opened_at)
    past = [e for e in events if e.starts_at and e.starts_at <= now]  # já passou a hora prevista
    at_least_one = all_steps = 0
    for e in past:
        done, steps = event_adherence(e)
        if steps == 0 or done == steps:
            all_steps += 1
        if steps == 0 or done >= 1:
            at_least_one += 1
    answered = [e for e in events if e.enough_weather_app is not None]
    enough_yes = sum(1 for e in answered if e.enough_weather_app)

    def rate(n, d):
        return round(n / d, 3) if d else None

    adherence = rate(all_steps, len(past))
    opened_rate = rate(opened, total)
    if adherence is None:
        verdict = "Ainda não há alertas que já tenham passado da hora prevista."
    elif adherence >= TARGET_ADHERENCE:
        verdict = "Meta atingida: 70% ou mais executaram os 3 passos antes da tempestade."
    elif adherence < DISCARD_BELOW or (opened_rate is not None and opened_rate < DISCARD_BELOW):
        verdict = "Critério de desistência: menos de 30% leram ou seguiram. Ajuste a ideia antes de investir mais."
    else:
        verdict = "Resultado intermediário: entre 30% e 70%. Ajuste mensagens e passos e teste de novo."
    return {
        "alerts_sent": total, "alerts_opened": opened, "opened_rate": opened_rate,
        "alerts_past": len(past), "adherence_all_steps": adherence,
        "adherence_at_least_one": rate(at_least_one, len(past)),
        "feedback_answered": len(answered), "said_weather_app_enough": rate(enough_yes, len(answered)),
        "target": TARGET_ADHERENCE, "discard_below": DISCARD_BELOW, "verdict": verdict,
    }
