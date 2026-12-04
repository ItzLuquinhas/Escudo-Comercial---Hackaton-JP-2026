# Integração para seguradoras e instituições de crédito

Quando o comerciante autoriza o envio, o Escudo Comercial entrega ao parceiro um **dossiê**: um resumo em JSON e um
**link seguro** para o laudo em PDF (com fotos, valores e o hash SHA-256 de cada foto). O PDF nunca vai anexado.

## Como o parceiro recebe

| Modo | Como funciona |
|---|---|
| `webhook` | O Escudo faz um `POST` em HTTPS na URL do parceiro com o JSON abaixo, assinado com HMAC. |
| `email` | O parceiro recebe um e-mail com o resumo e o link do laudo. Não exige nenhuma integração técnica. |
| `sandbox` | Ambiente de teste: nada sai do sistema (use na demonstração). |

## Conteúdo do webhook

```json
{
  "kind": "insurance",
  "kind_label": "Seguro",
  "business": {"name": "Padaria Central", "sector": "Alimentação", "city": "Lages", "state": "SC"},
  "requester": {"name": "Maria Souza", "email": "maria@example.com"},
  "note": "Mensagem opcional do comerciante",
  "totals": {"items": 12, "estimated_value": "18450.00"},
  "report_url": "https://escudo.seudominio.com.br/api/claims/share/<token>/",
  "report_sha256": "<hash do PDF>",
  "consent_at": "2026-12-03T14:05:11-03:00",
  "protocol_hint": "ESC-42"
}
```

Cabeçalhos: `X-Escudo-Timestamp` (segundos Unix) e `X-Escudo-Signature: sha256=<hex>`.

Resposta esperada: qualquer `2xx`. Se vier `{"protocol": "ABC123"}` no corpo, o protocolo aparece para o comerciante.

## Validar a assinatura (Python)

```python
import hashlib, hmac, time

def valid(secret: str, timestamp: str, raw_body: bytes, signature_header: str) -> bool:
    if abs(time.time() - int(timestamp)) > 300:        # rejeita mensagens antigas (5 min)
        return False
    expected = hmac.new(secret.encode(), timestamp.encode() + b"." + raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest("sha256=" + expected, signature_header)
```

O `secret` é exibido no painel administrativo (Parceiros > campo "signing secret") e entregue ao parceiro por canal seguro.
Para trocá-lo, aumente `secret_version` do parceiro.

## Baixar o laudo

`GET report_url` devolve o PDF. O link expira em **72 horas**, e cada acesso é contado e registrado.
Confira o hash: o SHA-256 do PDF baixado deve ser igual a `report_sha256`.

## Responsabilidades

O comerciante autorizou o compartilhamento **com este parceiro** para esta solicitação. O parceiro é o controlador dos dados
que receber (LGPD) e deve tratá-los somente para analisar o seguro ou o crédito solicitado.
