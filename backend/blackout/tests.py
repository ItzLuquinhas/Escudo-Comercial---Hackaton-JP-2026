
from core.testing import BaseTestCase as TestCase
from core.testing import api_for, make_business, make_pro, make_user


class BlackoutTests(TestCase):
    def test_free_plan_is_blocked(self):
        user = make_user()
        business = make_business(user)
        r = api_for(user).get(f"/api/blackout/status/?business={business.pk}")
        self.assertEqual((r.status_code, r.json()["code"]), (402, "upgrade_required"))

    def test_full_outage_flow(self):
        user = make_user()
        make_pro(user)
        business = make_business(user)
        client = api_for(user)
        q = f"?business={business.pk}"
        r = client.post(f"/api/blackout/equipment/{q}", {"name": "Freezer", "kind": "freezer", "fill": "full"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(client.post(f"/api/blackout/equipment/{q}", {"name": "", "kind": "x"}, format="json").status_code, 400)

        status = client.get(f"/api/blackout/status/{q}").json()
        self.assertFalse(status["active"])
        status = client.post(f"/api/blackout/start/{q}").json()
        self.assertTrue(status["active"])
        eq = status["equipment"][0]
        self.assertEqual(eq["safe_seconds"], 48 * 3600)
        self.assertGreater(eq["remaining_seconds"], 48 * 3600 - 60)
        self.assertEqual(client.post(f"/api/blackout/end/{q}").json()["active"], False)
        self.assertEqual(client.post(f"/api/blackout/end/{q}").status_code, 400)

    def test_cannot_delete_other_users_equipment(self):
        owner, intruder = make_user("a@example.com"), make_user("b@example.com")
        make_pro(owner), make_pro(intruder)
        business = make_business(owner)
        r = api_for(owner).post(f"/api/blackout/equipment/?business={business.pk}",
                                {"name": "G", "kind": "fridge", "fill": "full"}, format="json")
        self.assertEqual(api_for(intruder).delete(f"/api/blackout/equipment/{r.json()['id']}/").status_code, 404)

    def test_partners_network_is_pro_and_sorted(self):
        from directory.models import Partner
        user = make_user()
        business = make_business(user)
        Partner.objects.create(kind="generator", name="Longe", state="SC", latitude="-27.9", longitude="-50.4")
        Partner.objects.create(kind="generator", name="Perto", state="SC", latitude="-27.81", longitude="-50.31")
        Partner.objects.create(kind="generator", name="Destaque", state="SC", latitude="-27.9", longitude="-50.4", featured=True)
        Partner.objects.create(kind="generator", name="Outro estado", state="RS", latitude="-30.0", longitude="-51.2")
        client = api_for(user)
        self.assertEqual(client.get(f"/api/directory/partners/?kind=generator&business={business.pk}").status_code, 402)
        make_pro(user)
        names = [p["name"] for p in client.get(f"/api/directory/partners/?kind=generator&business={business.pk}").json()]
        self.assertEqual(names, ["Destaque", "Perto", "Longe"])
