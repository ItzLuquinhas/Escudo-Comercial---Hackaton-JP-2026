import time

import pyotp
from django.core.cache import cache
from rest_framework.test import APIClient

from core.testing import BaseTestCase as TestCase
from core.testing import PASSWORD, api_for, make_user


class AuthTests(TestCase):
    def setUp(self):
        super().setUp()

    def test_register_requires_terms(self):
        payload = {"email": "n@example.com", "full_name": "N", "password": PASSWORD, "accept_terms": False}
        self.assertEqual(APIClient().post("/api/auth/register/", payload, format="json").status_code, 400)

    def test_register_then_login(self):
        payload = {"email": "n@example.com", "full_name": "N", "password": PASSWORD, "accept_terms": True}
        self.assertEqual(APIClient().post("/api/auth/register/", payload, format="json").status_code, 201)
        r = APIClient().post("/api/auth/login/", {"email": "n@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_weak_password_rejected(self):
        payload = {"email": "n@example.com", "full_name": "N", "password": "12345678", "accept_terms": True}
        self.assertEqual(APIClient().post("/api/auth/register/", payload, format="json").status_code, 400)

    def test_lockout_after_five_failures(self):
        make_user()
        client = APIClient()
        for _ in range(5):
            r = client.post("/api/auth/login/", {"email": "a@example.com", "password": "errada"}, format="json")
            self.assertEqual(r.status_code, 400)
        r = client.post("/api/auth/login/", {"email": "a@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 429)

    def test_two_factor_flow_and_replay_protection(self):
        user = make_user()
        setup = api_for(user).post("/api/auth/2fa/setup/").json()
        totp = pyotp.TOTP(setup["secret"])
        r = api_for(user).post("/api/auth/2fa/confirm/", {"code": totp.now()}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["two_factor"])

        creds = {"email": "a@example.com", "password": PASSWORD}
        r = APIClient().post("/api/auth/login/", creds, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (400, "otp_required"))

        code = totp.at(int(time.time()) + 30)  # janela seguinte: o código usado na confirmação não vale mais
        self.assertEqual(APIClient().post("/api/auth/login/", {**creds, "otp": code}, format="json").status_code, 200)
        r = APIClient().post("/api/auth/login/", {**creds, "otp": code}, format="json")  # repetir o mesmo código
        self.assertEqual(r.status_code, 400)

    def test_delete_account_requires_password(self):
        user = make_user()
        client = api_for(user)
        self.assertEqual(client.delete("/api/auth/me/", {"password": "errada"}, format="json").status_code, 400)
        self.assertEqual(client.delete("/api/auth/me/", {"password": PASSWORD}, format="json").status_code, 204)
        from django.contrib.auth import get_user_model
        self.assertFalse(get_user_model().objects.filter(pk=user.pk).exists())

    def test_bearer_token(self):
        make_user()
        client = APIClient()
        r = client.post("/api/auth/token/", {"email": "a@example.com", "password": PASSWORD, "device": "teste"}, format="json")
        self.assertEqual(r.status_code, 201)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['token']}")
        self.assertEqual(client.get("/api/auth/me/").status_code, 200)
        client.credentials(HTTP_AUTHORIZATION="Bearer token-falso")
        self.assertIn(client.get("/api/auth/me/").status_code, (401, 403))

    def test_requires_login(self):
        self.assertIn(APIClient().get("/api/businesses/").status_code, (401, 403))
