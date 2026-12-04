import hashlib

from django.core.files.uploadedfile import SimpleUploadedFile

from core.testing import MediaTestCase, api_for, make_business, make_pro, make_user, png_bytes
from evidence.models import Evidence


class EvidenceTests(MediaTestCase):
    def upload(self, client, business, data=None, name="foto.png", **fields):
        payload = {"image": SimpleUploadedFile(name, data if data is not None else png_bytes(), "image/png"),
                   "title": "Prateleira", "category": "stock", "estimated_value": "1500,50", **fields}
        return client.post(f"/api/evidence/?business={business.pk}", payload, format="multipart")

    def test_upload_stores_jpeg_with_matching_hash(self):
        user = make_user()
        business = make_business(user)
        r = self.upload(api_for(user), business, latitude="-27.8", longitude="-50.3")
        self.assertEqual(r.status_code, 201, r.content)
        ev = Evidence.objects.get()
        with ev.image.open("rb") as fh:
            stored = fh.read()
        self.assertTrue(stored.startswith(b"\xff\xd8"))  # JPEG
        self.assertEqual(ev.sha256, hashlib.sha256(stored).hexdigest())
        self.assertEqual(str(ev.estimated_value), "1500.50")

    def test_rejects_fake_image_and_bad_fields(self):
        user = make_user()
        business = make_business(user)
        client = api_for(user)
        self.assertEqual(self.upload(client, business, data=b"nao sou imagem").status_code, 400)
        self.assertEqual(self.upload(client, business, title="").status_code, 400)
        self.assertEqual(self.upload(client, business, estimated_value="abc").status_code, 400)
        self.assertEqual(self.upload(client, business, latitude="500", longitude="1").status_code, 400)
        self.assertEqual(Evidence.objects.count(), 0)

    def test_free_plan_limit_is_ten(self):
        user = make_user()
        business = make_business(user)
        client = api_for(user)
        for _ in range(10):
            self.assertEqual(self.upload(client, business).status_code, 201)
        r = self.upload(client, business)
        self.assertEqual((r.status_code, r.json()["code"]), (402, "upgrade_required"))
        make_pro(user)
        self.assertEqual(self.upload(client, business).status_code, 201)

    def test_only_owner_can_download_or_delete(self):
        owner, intruder = make_user("a@example.com"), make_user("b@example.com")
        business = make_business(owner)
        evidence_id = self.upload(api_for(owner), business).json()["id"]
        self.assertEqual(api_for(owner).get(f"/api/evidence/{evidence_id}/file/").status_code, 200)
        self.assertEqual(api_for(owner).get(f"/api/evidence/{evidence_id}/file/?thumb=1").status_code, 200)
        self.assertEqual(api_for(intruder).get(f"/api/evidence/{evidence_id}/file/").status_code, 404)
        self.assertEqual(api_for(intruder).delete(f"/api/evidence/{evidence_id}/").status_code, 404)
        self.assertEqual(Evidence.objects.count(), 1)

    def test_delete_removes_file_from_disk(self):
        user = make_user()
        business = make_business(user)
        client = api_for(user)
        evidence_id = self.upload(client, business).json()["id"]
        ev = Evidence.objects.get(pk=evidence_id)
        path = ev.image.path
        import os
        self.assertTrue(os.path.exists(path))
        self.assertEqual(client.delete(f"/api/evidence/{evidence_id}/").status_code, 204)
        self.assertFalse(os.path.exists(path))

    def test_report_pdf(self):
        user = make_user()
        business = make_business(user)
        client = api_for(user)
        self.upload(client, business)
        r = client.get(f"/api/evidence/report/?business={business.pk}")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b"%PDF"))
