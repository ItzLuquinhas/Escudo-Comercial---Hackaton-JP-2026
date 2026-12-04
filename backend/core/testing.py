"""Apoio para os testes automáticos."""
import io
import tempfile

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

PASSWORD = "Senha-muito-forte-123"
BUSINESS = {
    "name": "Padaria Central", "sector": "alimentacao", "street": "Rua A, 10", "city": "Lages", "state": "SC",
    "team_size": 3, "latitude": "-27.8", "longitude": "-50.3",
    "has_floor_stock": True, "has_freezers": True, "has_machines": False, "has_glass_front": False,
}


def make_user(email="a@example.com", **extra):
    return get_user_model().objects.create_user(email=email, password=PASSWORD, full_name="Teste", **extra)


def api_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def make_business(user, **extra):
    from business.models import Business
    from business.services import sync_checklist

    business = Business.objects.create(owner=user, **{**BUSINESS, **extra})
    sync_checklist(business)
    return business


def make_pro(user):
    from billing.providers import SandboxProvider

    SandboxProvider().activate(user)


def png_bytes(size=(120, 80), color=(200, 30, 30)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


class BaseTestCase(TestCase):
    """Zera o cache entre os testes: os limites de requisição (throttle) não podem acumular de um teste para outro."""

    def setUp(self):
        super().setUp()
        cache.clear()


class MediaTestCase(BaseTestCase):
    """Cada teste grava fotos e laudos em uma pasta temporária."""

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=self._tmp.name)
        self._override.enable()

    def tearDown(self):
        self._override.disable()
        self._tmp.cleanup()
