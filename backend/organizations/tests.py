
from core.testing import BaseTestCase as TestCase
from core.testing import api_for, make_business, make_user
from notifications.models import Notification
from organizations.models import Membership, Organization


class OrganizationTests(TestCase):
    def setUp(self):
        super().setUp()
        self.org = Organization.objects.create(name="Associação Teste", kind="association")
        self.manager = make_user("gestor@example.com")
        Membership.objects.create(user=self.manager, organization=self.org, role="manager")

    def test_join_with_code_and_wrong_code(self):
        client = api_for(make_user("a@example.com"))
        self.assertEqual(client.post("/api/orgs/join/", {"code": "ERRADO"}, format="json").status_code, 404)
        r = client.post("/api/orgs/join/", {"code": self.org.invite_code, "share_stats": True}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(len(client.get("/api/orgs/mine/").json()), 1)

    def test_overview_hides_averages_below_minimum_group(self):
        for i in range(2):
            user = make_user(f"m{i}@example.com")
            make_business(user)
            Membership.objects.create(user=user, organization=self.org, share_stats=True)
        data = api_for(self.manager).get(f"/api/orgs/{self.org.pk}/overview/").json()
        self.assertEqual((data["members"], data["sharing"]), (2, 2))
        self.assertIsNone(data["average_progress"])
        user = make_user("m3@example.com")
        make_business(user)
        Membership.objects.create(user=user, organization=self.org, share_stats=True)
        data = api_for(self.manager).get(f"/api/orgs/{self.org.pk}/overview/").json()
        self.assertEqual(data["average_progress"], 0)

    def test_non_sharing_members_are_not_counted(self):
        user = make_user("m@example.com")
        make_business(user)
        Membership.objects.create(user=user, organization=self.org, share_stats=False)
        data = api_for(self.manager).get(f"/api/orgs/{self.org.pk}/overview/").json()
        self.assertEqual((data["members"], data["sharing"]), (1, 0))

    def test_only_manager_can_view_or_announce(self):
        member = make_user("m@example.com")
        Membership.objects.create(user=member, organization=self.org)
        client = api_for(member)
        self.assertEqual(client.get(f"/api/orgs/{self.org.pk}/overview/").status_code, 404)
        r = client.post(f"/api/orgs/{self.org.pk}/announce/", {"title": "x", "body": "y"}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_announcement_reaches_members(self):
        member = make_user("m@example.com")
        Membership.objects.create(user=member, organization=self.org)
        r = api_for(self.manager).post(f"/api/orgs/{self.org.pk}/announce/",
                                       {"title": "Alerta de temporal", "body": "Protejam o estoque."}, format="json")
        self.assertEqual((r.status_code, r.json()["recipients"]), (201, 1))
        note = Notification.objects.get(user=member)
        self.assertEqual(note.kind, "announcement")
        self.assertIn("Alerta de temporal", note.title)

    def test_member_can_change_sharing_and_leave(self):
        member = make_user("m@example.com")
        Membership.objects.create(user=member, organization=self.org)
        client = api_for(member)
        self.assertTrue(client.patch(f"/api/orgs/{self.org.pk}/membership/", {"share_stats": True}, format="json").json()["share_stats"])
        self.assertEqual(client.delete(f"/api/orgs/{self.org.pk}/membership/").status_code, 204)
        self.assertEqual(Membership.objects.filter(user=member).count(), 0)
