from unittest.mock import patch

from django.core.files.base import ContentFile

from core.testing import MediaTestCase, api_for, make_business, make_user, png_bytes
from claims.models import ClaimSubmission
from directory.models import Partner
from evidence.images import process_image
from evidence.models import Evidence


def add_evidence(business):
    data, w, h, digest = process_image(png_bytes())
    ev = Evidence(business=business, title="Estoque", sha256=digest, size_bytes=len(data), width=w, height=h,
                  estimated_value="900.00")
    ev.image.save("x.jpg", ContentFile(data), save=False)
    ev.save()
    return ev


class ClaimTests(MediaTestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user()
        self.business = make_business(self.user)
        self.partner = Partner.objects.create(kind="insurer", name="Seguradora Teste", integration="sandbox")

    def body(self, **extra):
        return {"business": self.business.pk, "partner": self.partner.pk, "consent": True, **extra}

    def test_requires_consent_and_evidence(self):
        client = api_for(self.user)
        r = client.post("/api/claims/", self.body(consent=False), format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (400, "consent_required"))
        r = client.post("/api/claims/", self.body(), format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (400, "no_evidence"))

    def test_sandbox_delivery_and_share_link(self):
        add_evidence(self.business)
        client = api_for(self.user)
        r = client.post("/api/claims/", self.body(note="Preciso de apoio"), format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertTrue(r.json()["protocol"].startswith("SBX-"))

        from claims import sharing
        submission = ClaimSubmission.objects.get()
        from rest_framework.test import APIClient
        public = APIClient()  # sem login: o link assinado é a credencial
        r = public.get(f"/api/claims/share/{sharing.make_token(submission)}/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(b"".join(r.streaming_content).startswith(b"%PDF"))
        submission.refresh_from_db()
        self.assertEqual(submission.access_count, 1)
        self.assertEqual(public.get("/api/claims/share/token-adulterado/").status_code, 404)
        with patch("claims.sharing.MAX_AGE_SECONDS", -1):  # link expirado
            self.assertEqual(public.get(f"/api/claims/share/{sharing.make_token(submission)}/").status_code, 404)

    def test_cannot_send_other_users_business_or_wrong_partner(self):
        add_evidence(self.business)
        intruder = api_for(make_user("b@example.com"))
        self.assertEqual(intruder.post("/api/claims/", self.body(), format="json").status_code, 404)
        generator = Partner.objects.create(kind="generator", name="Gerador")
        r = api_for(self.user).post("/api/claims/", self.body(partner=generator.pk), format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(api_for(self.user).post("/api/claims/", self.body(partner="abc"), format="json").status_code, 404)

    def test_webhook_failure_is_reported(self):
        add_evidence(self.business)
        self.partner.integration, self.partner.webhook_url = "webhook", "https://parceiro.invalid/hook"
        self.partner.save()
        r = api_for(self.user).post("/api/claims/", self.body(), format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (502, "delivery_failed"))
        self.assertEqual(ClaimSubmission.objects.get().status, "failed")
