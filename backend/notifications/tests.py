from datetime import timedelta
from unittest.mock import patch

from django.core import mail
from django.utils import timezone

from core.testing import BaseTestCase as TestCase
from core.testing import api_for, make_business, make_user
from notifications.jobs import run_alert_cycle
from notifications.metrics import hypothesis_report
from notifications.models import AlertEvent, Notification


def fake_risk(level="attention", starts_in=3600):
    return {"level": level, "hazards": ["chuva"], "starts_at": int(timezone.now().timestamp()) + starts_in,
            "power_outage_risk": False, "alerts": [], "sources": ["Open-Meteo"]}


class AlertCycleTests(TestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user()
        self.business = make_business(self.user)

    def test_alerts_once_and_escalates(self):
        with patch("notifications.jobs.evaluate", return_value=fake_risk("attention")):
            self.assertEqual(run_alert_cycle()["alerted"], 1)
            self.assertEqual(run_alert_cycle()["alerted"], 0)  # sem repetir no mesmo nível
        self.assertEqual(Notification.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        event = AlertEvent.objects.get()
        self.assertEqual(len(event.top_steps.split(",")), 3)
        with patch("notifications.jobs.evaluate", return_value=fake_risk("severe")):
            self.assertEqual(run_alert_cycle()["alerted"], 1)  # piorou: avisa de novo
        self.assertEqual(AlertEvent.objects.count(), 2)

    def test_no_alert_without_risk(self):
        with patch("notifications.jobs.evaluate", return_value=fake_risk("none")):
            self.assertEqual(run_alert_cycle()["alerted"], 0)
        self.assertEqual(Notification.objects.count(), 0)

    def test_email_can_be_disabled(self):
        client = api_for(self.user)
        self.assertEqual(client.put("/api/notifications/prefs/", {"email_enabled": False}, format="json").status_code, 200)
        with patch("notifications.jobs.evaluate", return_value=fake_risk()):
            run_alert_cycle()
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(Notification.objects.count(), 1)  # continua na caixa de entrada do app

    def test_whatsapp_needs_valid_number(self):
        client = api_for(self.user)
        r = client.put("/api/notifications/prefs/", {"whatsapp_enabled": True, "whatsapp_number": "123"}, format="json")
        self.assertEqual(r.status_code, 400)
        r = client.put("/api/notifications/prefs/", {"whatsapp_enabled": True, "whatsapp_number": "(49) 99999-9999"}, format="json")
        self.assertEqual((r.status_code, r.json()["whatsapp_number"]), (200, "5549999999999"))

    def test_inbox_mark_read_is_private(self):
        with patch("notifications.jobs.evaluate", return_value=fake_risk()):
            run_alert_cycle()
        note = Notification.objects.get()
        other = api_for(make_user("b@example.com"))
        other.post(f"/api/notifications/{note.pk}/read/")
        note.refresh_from_db()
        self.assertIsNone(note.read_at)
        client = api_for(self.user)
        self.assertEqual(client.get("/api/notifications/").json()["unread"], 1)
        client.post(f"/api/notifications/{note.pk}/read/")
        self.assertEqual(client.get("/api/notifications/").json()["unread"], 0)


class HypothesisMetricsTests(TestCase):
    def make_event(self, business, done_in_time, past=True):
        steps = list(business.checklist.order_by("priority", "order")[:3])
        starts = timezone.now() - timedelta(hours=1) if past else timezone.now() + timedelta(hours=1)
        event = AlertEvent.objects.create(business=business, level="severe", starts_at=starts,
                                          top_steps=",".join(s.code for s in steps), opened_at=timezone.now())
        for step in steps[:done_in_time]:
            step.done, step.done_at = True, starts - timedelta(minutes=30)
            step.save()
        return event

    def test_adherence_and_verdict(self):
        users = [make_user(f"u{i}@example.com") for i in range(3)]
        events = [self.make_event(make_business(u), done) for u, done in zip(users, (3, 3, 1))]
        report = hypothesis_report(events)
        self.assertAlmostEqual(report["adherence_all_steps"], 0.667, places=3)
        self.assertEqual(report["adherence_at_least_one"], 1.0)
        self.assertEqual(report["opened_rate"], 1.0)
        self.assertIn("intermediário", report["verdict"])

    def test_late_steps_do_not_count(self):
        business = make_business(make_user())
        event = self.make_event(business, 0)
        for step in business.checklist.filter(code__in=event.top_steps.split(",")):
            step.done, step.done_at = True, timezone.now()  # feito DEPOIS da tempestade
            step.save()
        self.assertEqual(hypothesis_report([event])["adherence_all_steps"], 0.0)

    def test_metrics_endpoint_is_staff_only(self):
        self.assertEqual(api_for(make_user()).get("/api/notifications/metrics/hypothesis/").status_code, 403)
        staff = make_user("staff@example.com", is_staff=True)
        self.assertEqual(api_for(staff).get("/api/notifications/metrics/hypothesis/").status_code, 200)

    def test_feedback_only_for_own_event(self):
        business = make_business(make_user())
        event = self.make_event(business, 0)
        self.assertEqual(api_for(make_user("b@example.com")).post(
            f"/api/notifications/events/{event.pk}/feedback/", {"enough_weather_app": True}, format="json").status_code, 404)
        owner = api_for(business.owner)
        self.assertEqual(owner.get("/api/notifications/pending-feedback/").json()["event"]["id"], event.pk)
        self.assertEqual(owner.post(f"/api/notifications/events/{event.pk}/feedback/",
                                    {"enough_weather_app": False}, format="json").status_code, 204)
        self.assertIsNone(owner.get("/api/notifications/pending-feedback/").json()["event"])
