from datetime import timedelta

from django.utils import timezone

from . import channels
from .models import AlertEvent, Notification, NotificationPrefs, PushSubscription


def get_prefs(user):
    return NotificationPrefs.objects.get_or_create(user=user)[0]


def notify(user, title, body, url="/", kind="alert", business=None, event=None):
    """Cria o aviso na caixa de entrada do app e tenta os canais que a pessoa ativou."""
    note = Notification.objects.create(user=user, business=business, event=event, kind=kind,
                                       title=title[:160], body=body[:800], url=url[:200])
    prefs = get_prefs(user)
    results = []
    if prefs.email_enabled:
        results.append("email:" + ("ok" if channels.send_email(user, title, body) else "falhou"))
    if prefs.push_enabled:
        payload = {"title": title, "body": body[:200], "url": url}
        for sub in PushSubscription.objects.filter(user=user):
            results.append("push:" + ("ok" if channels.send_push(sub, payload) else "falhou"))
    if prefs.whatsapp_enabled and prefs.whatsapp_number:
        results.append("whatsapp:" + ("ok" if channels.send_whatsapp(prefs.whatsapp_number, f"{title}\n{body}") else "falhou"))
    note.deliveries = " ".join(results)[:120]
    note.save(update_fields=["deliveries"])
    return note


def mark_opened(business, hours=12):
    """Registra que a pessoa abriu o app após um alerta recente (métrica 'leu o alerta')."""
    since = timezone.now() - timedelta(hours=hours)
    AlertEvent.objects.filter(business=business, opened_at__isnull=True, created_at__gte=since).update(
        opened_at=timezone.now())
