"""Canais de entrega. Cada função devolve True/False e nunca derruba o envio dos demais."""
import json
import logging

import requests
from django.conf import settings
from django.core.mail import send_mail

log = logging.getLogger(__name__)


def send_email(user, title, body):
    try:
        send_mail(title, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
        return True
    except Exception as exc:  # noqa: BLE001
        log.warning("E-mail falhou: %s", type(exc).__name__)
        return False


def send_push(subscription, payload):
    if not (settings.VAPID_PRIVATE_KEY and settings.VAPID_PUBLIC_KEY):
        return False
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        return False
    try:
        webpush(
            subscription_info={"endpoint": subscription.endpoint,
                               "keys": {"p256dh": subscription.p256dh, "auth": subscription.auth}},
            data=json.dumps(payload), vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": settings.VAPID_SUBJECT}, ttl=3600,
        )
        return True
    except WebPushException as exc:
        code = getattr(getattr(exc, "response", None), "status_code", None)
        if code in (404, 410):  # inscrição expirada: remove
            subscription.delete()
        log.warning("Push falhou (%s)", code)
        return False
    except Exception as exc:  # noqa: BLE001
        log.warning("Push falhou: %s", type(exc).__name__)
        return False


def send_whatsapp(number, text):
    """WhatsApp Cloud API (Meta). Só funciona com conta Meta Business e modelo de mensagem aprovado."""
    if not (settings.WHATSAPP_TOKEN and settings.WHATSAPP_PHONE_ID):
        return False
    url = f"https://graph.facebook.com/{settings.WHATSAPP_API_VERSION}/{settings.WHATSAPP_PHONE_ID}/messages"
    payload = {
        "messaging_product": "whatsapp", "to": number, "type": "template",
        "template": {"name": settings.WHATSAPP_TEMPLATE, "language": {"code": "pt_BR"},
                     "components": [{"type": "body", "parameters": [
                         {"type": "text", "text": " | ".join(text.split("\n"))[:900]}]}]},
    }
    try:
        resp = requests.post(url, json=payload, headers={"Authorization": f"Bearer {settings.WHATSAPP_TOKEN}"}, timeout=10)
        resp.raise_for_status()
        return True
    except requests.RequestException as exc:
        log.warning("WhatsApp falhou: %s", type(exc).__name__)
        return False
