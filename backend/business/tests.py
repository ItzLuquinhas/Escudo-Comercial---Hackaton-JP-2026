
from business.models import Business
from core.testing import BaseTestCase as TestCase
from core.testing import BUSINESS, api_for, make_business, make_pro, make_user


class BusinessTests(TestCase):
    def test_other_user_cannot_access_data(self):
        owner, intruder = make_user("a@example.com"), make_user("b@example.com")
        business = make_business(owner)
        item = business.checklist.first()
        client = api_for(intruder)
        self.assertEqual(client.get(f"/api/businesses/{business.pk}/").status_code, 404)
        self.assertEqual(client.put(f"/api/businesses/{business.pk}/", BUSINESS, format="json").status_code, 404)
        self.assertEqual(client.delete(f"/api/businesses/{business.pk}/").status_code, 404)
        self.assertEqual(client.get(f"/api/checklist/?business={business.pk}").status_code, 404)
        self.assertEqual(client.patch(f"/api/checklist/{item.pk}/", {"done": True}, format="json").status_code, 404)
        item.refresh_from_db()
        self.assertFalse(item.done)

    def test_free_plan_allows_one_business_pro_allows_more(self):
        user = make_user()
        client = api_for(user)
        self.assertEqual(client.post("/api/businesses/", BUSINESS, format="json").status_code, 201)
        r = client.post("/api/businesses/", BUSINESS, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (402, "upgrade_required"))
        make_pro(user)
        self.assertEqual(client.post("/api/businesses/", BUSINESS, format="json").status_code, 201)
        self.assertEqual(Business.objects.filter(owner=user).count(), 2)

    def test_checklist_follows_profile_and_keeps_progress(self):
        user = make_user()
        business = make_business(user, has_machines=False)
        client = api_for(user)
        codes = set(business.checklist.values_list("code", flat=True))
        self.assertNotIn("p2-maquinas", codes)
        item = business.checklist.get(code="p1-liberar-equipe")
        client.patch(f"/api/checklist/{item.pk}/", {"done": True}, format="json")

        r = client.put(f"/api/businesses/{business.pk}/", {**BUSINESS, "has_machines": True}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("p2-maquinas", set(business.checklist.values_list("code", flat=True)))
        self.assertTrue(business.checklist.get(code="p1-liberar-equipe").done)  # progresso preservado

    def test_validation(self):
        client = api_for(make_user())
        self.assertEqual(client.post("/api/businesses/", {**BUSINESS, "state": "XX"}, format="json").status_code, 400)
        self.assertEqual(client.post("/api/businesses/", {**BUSINESS, "latitude": "80"}, format="json").status_code, 400)
        self.assertEqual(client.post("/api/businesses/", {**BUSINESS, "team_size": 0}, format="json").status_code, 400)
