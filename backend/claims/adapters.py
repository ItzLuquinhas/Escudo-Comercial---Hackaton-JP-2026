"""Entrega do dossiê ao parceiro. O PDF nunca vai anexado: o parceiro recebe um link assinado que expira em 72 h."""
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from urllib.parse import urlparse

import requests
from django.conf import settings
from django.core.mail import EmailMessage


@dataclass
class Result:
    ok: bool
    protocol: str = ""
    note: str = ""


def sign(secret, timestamp, body):
    """HMAC-SHA256 de '<timestamp>.<corpo>'. O parceiro refaz a conta para validar."""
    return hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()


def _sandbox(partner, summary):
    return Result(True, f"SBX-{secrets.token_hex(4).upper()}", "Ambiente de teste: nenhum dado saiu do sistema.")


def _webhook(partner, summary):
    if not partner.webhook_url:
        return Result(False, note="Parceiro sem URL de webhook configurada.")
    if urlparse(partner.webhook_url).scheme != "https" and not settings.DEBUG:
        return Result(False, note="O webhook precisa usar HTTPS.")
    body = json.dumps(summary, ensure_ascii=False, separators=(",", ":"), default=str).encode()
    ts = str(int(time.time()))
    headers = {
        "Content-Type": "application/json",
        "X-Escudo-Timestamp": ts,
        "X-Escudo-Signature": "sha256=" + sign(partner.signing_secret, ts, body),
    }
    try:
        resp = requests.post(partner.webhook_url, data=body, headers=headers, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as exc:
        return Result(False, note=f"Falha ao contatar o parceiro: {type(exc).__name__}")
    try:
        protocol = str(resp.json().get("protocol", ""))[:40]
    except (ValueError, AttributeError):
        protocol = ""
    return Result(True, protocol or f"ESC-{secrets.token_hex(4).upper()}", "Entregue ao parceiro.")


def _email(partner, summary):
    if not partner.contact_email:
        return Result(False, note="Parceiro sem e-mail de contato.")
    lines = [
        f"Solicitação de {summary['kind_label']} via Escudo Comercial",
        "",
        f"Estabelecimento: {summary['business']['name']} ({summary['business']['city']}/{summary['business']['state']})",
        f"Itens registrados: {summary['totals']['items']}",
        f"Valor total estimado: R$ {summary['totals']['estimated_value']}",
        f"Solicitante: {summary['requester']['name']} <{summary['requester']['email']}>",
        "",
        f"Laudo em PDF (link válido por 72 horas): {summary['report_url']}",
        f"SHA-256 do PDF: {summary['report_sha256']}",
        "",
        "O solicitante autorizou o compartilhamento destes dados com a sua empresa.",
    ]
    try:
        EmailMessage(subject=f"[Escudo Comercial] {summary['kind_label']}: {summary['business']['name']}",
                     body="\n".join(lines), to=[partner.contact_email]).send(fail_silently=False)
    except Exception as exc:  # noqa: BLE001  (qualquer falha de SMTP vira "falhou" para o usuário)
        return Result(False, note=f"Falha no envio do e-mail: {type(exc).__name__}")
    return Result(True, f"ESC-{secrets.token_hex(4).upper()}", "E-mail enviado ao parceiro.")


ADAPTERS = {"sandbox": _sandbox, "webhook": _webhook, "email": _email}


def deliver(partner, summary):
    return ADAPTERS[partner.integration](partner, summary)
