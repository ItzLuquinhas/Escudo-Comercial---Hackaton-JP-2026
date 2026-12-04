from datetime import timedelta

from django.test import override_settings
from django.utils import timezone

from billing.models import Subscription
from billing.plans import current_plan
from core.testing import BaseTestCase as TestCase
from core.testing import api_for, make_user


class BillingTests(TestCase):
    def test_default_free_then_sandbox_checkout_then_cancel(self):
        user = make_user()
        client = api_for(user)
        self.assertEqual(client.get("/api/billing/plan/").json()["plan"], "free")
        self.assertEqual(client.post("/api/billing/checkout/").json()["plan"], "pro")
        data = client.post("/api/billing/cancel/").json()
        self.assertEqual((data["plan"], data["status"]), ("pro", "canceled"))  # vale até o fim do período

    def test_expired_subscription_is_free(self):
        user = make_user()
        Subscription.objects.create(user=user, plan="pro", current_period_end=timezone.now() - timedelta(days=1))
        self.assertEqual(current_plan(user), "free")

    @override_settings(BILLING_PROVIDER="stripe")
    def test_checkout_without_gateway_is_not_implemented(self):
        r = api_for(make_user()).post("/api/billing/checkout/")
        self.assertEqual((r.status_code, r.json()["code"]), (501, "billing_not_configured"))
