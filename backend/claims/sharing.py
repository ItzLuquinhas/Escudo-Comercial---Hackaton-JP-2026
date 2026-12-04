from django.conf import settings
from django.core import signing

SALT = "claim-report"
MAX_AGE_SECONDS = 72 * 3600  # o link do parceiro vale 72 horas


def make_token(submission):
    return signing.dumps({"s": submission.pk}, salt=SALT)


def read_token(token):
    """Devolve o id do envio ou levanta signing.BadSignature (inclui SignatureExpired)."""
    return signing.loads(token, salt=SALT, max_age=MAX_AGE_SECONDS)["s"]


def report_url(submission):
    return f"{settings.PUBLIC_BASE_URL}/api/claims/share/{make_token(submission)}/"
