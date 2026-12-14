"""
Integration and Unit Tests for SmartCivic AI FastAPI endpoints,
Single-Admin + Citizen authentication, SQLite persistence, real photo storage,
and Open -> Crew Sent -> Fixed workflow.
"""

import io
import os
import tempfile
import unittest
from PIL import Image
from fastapi.testclient import TestClient

import smartcivic.api.main as api_main
from smartcivic.auth import get_admin_config, hash_password
from smartcivic.data.storage import ComplaintStore


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


class TestSmartCivicAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(api_main.app)
        admin_cfg = get_admin_config()
        login_res = cls.client.post(
            "/api/auth/login",
            json={
                "identifier": admin_cfg["username"],
                "password": admin_cfg["password"],
                "portal": "admin",
            },
        )
        assert login_res.status_code == 200, login_res.text
        cls.admin_token = login_res.json()["token"]

    def test_health_check(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "online")

    def test_get_config(self):
        res = self.client.get("/api/config")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("wards", data)
        self.assertIn("critical_pois", data)
        self.assertEqual(data["statuses"], ["OPEN", "FIXED"])

    def test_get_kpis(self):
        res = self.client.get("/api/kpis")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("total_grievances", data)
        self.assertIn("open_count", data)
        self.assertIn("fixed_count", data)
        self.assertNotIn("crew_sent_count", data)
        self.assertGreater(data["total_grievances"], 0)

    def test_get_complaints_requires_admin(self):
        unauth_res = self.client.get("/api/complaints?limit=10")
        self.assertEqual(unauth_res.status_code, 401)

        res = self.client.get("/api/complaints?limit=10", headers=_auth_header(self.admin_token))
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("complaints", data)
        self.assertGreater(len(data["complaints"]), 0)

        sample_id = data["complaints"][0]["complaint_id"]
        detail_res = self.client.get(f"/api/complaints/{sample_id}")
        self.assertEqual(detail_res.status_code, 200)
        detail_data = detail_res.json()
        self.assertIn("xai_explanation", detail_data)
        self.assertIn("annotated_image", detail_data)
        self.assertIn("narrative", detail_data)
        self.assertIn("status_history", detail_data["complaint"])

    def test_get_benchmarks_requires_admin(self):
        unauth_res = self.client.get("/api/benchmarks")
        self.assertEqual(unauth_res.status_code, 401)

        res = self.client.get("/api/benchmarks", headers=_auth_header(self.admin_token))
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("best_model", data)


class TestAuthPersistenceAndWorkflow(unittest.TestCase):
    """Tests citizen signup/login, single-admin isolation, real photo persistence, and workflow."""

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.orig_store = api_main.store
        db_path = os.path.join(self.tmp_dir.name, "test_smartcivic.db")
        uploads_dir = os.path.join(self.tmp_dir.name, "uploads")
        store = ComplaintStore(self.tmp_dir.name, db_path=db_path, uploads_dir=uploads_dir)
        store.ensure_demo_citizen(hash_password)
        api_main.store = store
        self.client = TestClient(api_main.app)

    def tearDown(self):
        api_main.store = self.orig_store
        self.tmp_dir.cleanup()

    def test_citizen_registration_and_single_admin_enforcement(self):
        # 1. Reserved 'admin' signup must fail
        bad_reg = self.client.post(
            "/api/auth/register",
            json={"name": "Fake Admin", "email": "admin", "password": "password123"},
        )
        self.assertEqual(bad_reg.status_code, 400)

        # 2. Register a valid citizen account
        reg = self.client.post(
            "/api/auth/register",
            json={
                "name": "Sneha Kulkarni",
                "email": "sneha@pune.in",
                "password": "mypassword123",
                "ward": "Kothrud - Bavdhan",
            },
        )
        self.assertEqual(reg.status_code, 200)
        reg_data = reg.json()
        self.assertEqual(reg_data["user"]["role"], "citizen")
        citizen_token = reg_data["token"]

        # 3. Citizen cannot sign in to admin portal
        admin_portal_try = self.client.post(
            "/api/auth/login",
            json={"identifier": "sneha@pune.in", "password": "mypassword123", "portal": "admin"},
        )
        self.assertEqual(admin_portal_try.status_code, 403)

        # 4. Citizen cannot access admin-only complaint queue or status updates
        self.assertEqual(
            self.client.get("/api/complaints", headers=_auth_header(citizen_token)).status_code,
            403,
        )

    def test_citizen_submits_photo_persists_and_admin_updates_status(self):
        # Citizen signs in with seeded demo account
        cit_login = self.client.post(
            "/api/auth/login",
            json={"identifier": "citizen@pune.gov.in", "password": "citizen123", "portal": "citizen"},
        )
        self.assertEqual(cit_login.status_code, 200)
        citizen_token = cit_login.json()["token"]

        # Create a real non-square test photo (320x240)
        img = Image.new("RGB", (320, 240), color=(40, 120, 200))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        buf.seek(0)

        res = self.client.post(
            "/api/complaints/analyze",
            headers=_auth_header(citizen_token),
            data={
                "title": "Pothole near Fergusson Gate",
                "ward": "Shivajinagar - Ghole Road",
                "defect_class": "pothole",
                "road_type": "arterial",
                "weather_condition": "heavy_rain_monsoon",
                "is_peak_hour": "true",
                "traffic_density": "0.9",
                "upvotes": "12",
                "description": "Deep crater on left lane",
            },
            files={"image": ("street_pothole.jpg", buf, "image/jpeg")},
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        cid = body["complaint"]["complaint_id"]
        self.assertEqual(cid, "PMC-LIVE-0001")
        self.assertEqual(body["complaint"]["status"], "OPEN")
        self.assertTrue(body["has_real_photo"])
        self.assertIsNotNone(body["original_image"])

        # Citizen cannot mark their own complaint FIXED
        forbidden_patch = self.client.patch(
            f"/api/complaints/{cid}/status",
            headers=_auth_header(citizen_token),
            json={"status": "FIXED"},
        )
        self.assertEqual(forbidden_patch.status_code, 403)

        # Simulate server restart by creating a brand new ComplaintStore pointing to same SQLite/uploads
        db_path = os.path.join(self.tmp_dir.name, "test_smartcivic.db")
        uploads_dir = os.path.join(self.tmp_dir.name, "uploads")
        api_main.store = ComplaintStore(self.tmp_dir.name, db_path=db_path, uploads_dir=uploads_dir)

        # Citizen sees their complaint in /api/my/complaints after restart
        my_res = self.client.get("/api/my/complaints", headers=_auth_header(citizen_token))
        self.assertEqual(my_res.status_code, 200)
        self.assertEqual(len(my_res.json()["complaints"]), 1)
        self.assertEqual(my_res.json()["complaints"][0]["complaint_id"], cid)

        # Citizen tracks by ID (case-insensitive) and gets persisted real photo
        track_res = self.client.get(f"/api/complaints/{cid.lower()}")
        self.assertEqual(track_res.status_code, 200)
        track_data = track_res.json()
        self.assertTrue(track_data["has_real_photo"])
        self.assertIsNotNone(track_data["original_image"])

        # Single Admin logs in and verifies OPEN -> FIXED -> OPEN (still stands)
        admin_cfg = get_admin_config()
        adm_login = self.client.post(
            "/api/auth/login",
            json={"identifier": admin_cfg["username"], "password": admin_cfg["password"], "portal": "admin"},
        )
        self.assertEqual(adm_login.status_code, 200)
        admin_token = adm_login.json()["token"]

        # Legacy CREW_SENT status is rejected cleanly
        bad_status = self.client.patch(
            f"/api/complaints/{cid}/status",
            headers=_auth_header(admin_token),
            json={"status": "CREW_SENT"},
        )
        self.assertEqual(bad_status.status_code, 400)

        patch_fixed = self.client.patch(
            f"/api/complaints/{cid}/status",
            headers=_auth_header(admin_token),
            json={"status": "FIXED", "notes": "Confirmed resolved on site"},
        )
        self.assertEqual(patch_fixed.status_code, 200)
        p_fix = patch_fixed.json()
        self.assertEqual(p_fix["complaint"]["status"], "FIXED")
        self.assertEqual(p_fix["kpis"]["fixed_count"], 1)
        self.assertEqual(p_fix["kpis"]["open_count"], 0)
        self.assertEqual(p_fix["kpis"]["resolution_rate"], 100.0)
        self.assertEqual(len(p_fix["complaint"]["status_history"]), 2)

        patch_reopen = self.client.patch(
            f"/api/complaints/{cid}/status",
            headers=_auth_header(admin_token),
            json={"status": "OPEN", "notes": "Defect still stands"},
        )
        self.assertEqual(patch_reopen.status_code, 200)
        p_open = patch_reopen.json()
        self.assertEqual(p_open["complaint"]["status"], "OPEN")
        self.assertEqual(p_open["kpis"]["open_count"], 1)
        self.assertEqual(p_open["kpis"]["fixed_count"], 0)
        self.assertEqual(len(p_open["complaint"]["status_history"]), 3)

    def test_duplicate_complaints_merge_and_boost_urgency_until_fixed(self):
        # Register two separate citizens
        c1 = self.client.post(
            "/api/auth/register",
            json={"name": "Citizen One", "email": "one@pune.in", "password": "password123"},
        ).json()["token"]
        c2 = self.client.post(
            "/api/auth/register",
            json={"name": "Citizen Two", "email": "two@pune.in", "password": "password123"},
        ).json()["token"]

        # Citizen 1 reports a pothole at exact GPS (18.5314, 73.8446)
        r1 = self.client.post(
            "/api/complaints/analyze",
            headers=_auth_header(c1),
            data={
                "title": "Deep pothole outside main gate",
                "ward": "Shivajinagar - Ghole Road",
                "defect_class": "pothole",
                "latitude": "18.5314",
                "longitude": "73.8446",
                "upvotes": "1",
            },
        )
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        self.assertFalse(d1["merged"])
        cid = d1["complaint"]["complaint_id"]
        initial_cipi = d1["complaint"]["cipi_score"]
        self.assertEqual(d1["complaint"]["report_count"], 1)
        self.assertEqual(d1["kpis"]["total_grievances"], 1)

        # Citizen 2 reports a pothole ~25m away with a different title -> must auto-merge!
        r2 = self.client.post(
            "/api/complaints/analyze",
            headers=_auth_header(c2),
            data={
                "title": "Large crater causing traffic jam",
                "ward": "Shivajinagar - Ghole Road",
                "defect_class": "pothole",
                "latitude": "18.5316",
                "longitude": "73.8447",
                "upvotes": "2",
            },
        )
        self.assertEqual(r2.status_code, 200)
        d2 = r2.json()
        self.assertTrue(d2["merged"])
        self.assertEqual(d2["merged_into_id"], cid)
        self.assertEqual(d2["complaint"]["complaint_id"], cid)
        self.assertEqual(d2["complaint"]["report_count"], 2)
        self.assertGreater(d2["complaint"]["cipi_score"], initial_cipi)
        # Still only 1 complaint pin in the database!
        self.assertEqual(d2["kpis"]["total_grievances"], 1)
        self.assertEqual(d2["kpis"]["merged_reports_count"], 1)

        # Citizen 1 reports same landmark without explicit GPS -> also merges!
        r3 = self.client.post(
            "/api/complaints/analyze",
            headers=_auth_header(c1),
            data={
                "title": "Deep pothole outside main gate",
                "ward": "Shivajinagar - Ghole Road",
                "defect_class": "pothole",
                "upvotes": "1",
            },
        )
        self.assertEqual(r3.status_code, 200)
        d3 = r3.json()
        self.assertTrue(d3["merged"])
        self.assertEqual(d3["complaint"]["report_count"], 3)
        self.assertGreater(d3["complaint"]["cipi_score"], d2["complaint"]["cipi_score"])
        self.assertEqual(d3["kpis"]["total_grievances"], 1)

        # Admin marks the merged complaint FIXED
        admin_cfg = get_admin_config()
        adm_token = self.client.post(
            "/api/auth/login",
            json={"identifier": admin_cfg["username"], "password": admin_cfg["password"], "portal": "admin"},
        ).json()["token"]
        self.client.patch(
            f"/api/complaints/{cid}/status",
            headers=_auth_header(adm_token),
            json={"status": "FIXED"},
        )

        # Reporting a pothole at the same spot AFTER it was FIXED creates a brand-new ticket
        r4 = self.client.post(
            "/api/complaints/analyze",
            headers=_auth_header(c1),
            data={
                "title": "Pothole reopened after rain",
                "ward": "Shivajinagar - Ghole Road",
                "defect_class": "pothole",
                "latitude": "18.5314",
                "longitude": "73.8446",
                "upvotes": "1",
            },
        )
        self.assertEqual(r4.status_code, 200)
        d4 = r4.json()
        self.assertFalse(d4["merged"])
        self.assertNotEqual(d4["complaint"]["complaint_id"], cid)
        self.assertEqual(d4["kpis"]["total_grievances"], 2)

    def test_random_photo_detection_and_admin_delete_authority(self):
        # Register a citizen and upload a blank solid-color random image (320x240)
        c_token = self.client.post(
            "/api/auth/register",
            json={"name": "Photo Tester", "email": "photo@pune.in", "password": "password123"},
        ).json()["token"]

        blank_img = Image.new("RGB", (320, 240), color=(250, 250, 250))
        buf = io.BytesIO()
        blank_img.save(buf, format="JPEG")
        buf.seek(0)

        upload_res = self.client.post(
            "/api/complaints/analyze",
            headers=_auth_header(c_token),
            data={
                "title": "Suspicious blank upload test",
                "ward": "Kothrud - Bavdhan",
                "defect_class": "pothole",
            },
            files={"image": ("blank.jpg", buf, "image/jpeg")},
        )
        self.assertEqual(upload_res.status_code, 200)
        body = upload_res.json()
        cid = body["complaint"]["complaint_id"]
        self.assertTrue(body["photo_check"]["is_likely_random"])
        self.assertEqual(body["photo_check"]["photo_check_status"], "SUSPICIOUS_RANDOM")
        self.assertEqual(body["complaint"]["photo_flag"], "SUSPICIOUS")
        self.assertEqual(body["kpis"]["suspicious_photos_count"], 1)

        # Citizen must be forbidden from deleting photos or complaints
        self.assertEqual(
            self.client.delete(f"/api/complaints/{cid}/photo", headers=_auth_header(c_token)).status_code,
            403,
        )
        self.assertEqual(
            self.client.delete(f"/api/complaints/{cid}", headers=_auth_header(c_token)).status_code,
            403,
        )

        # Single Admin logs in and removes ONLY the random photo first
        admin_cfg = get_admin_config()
        adm_token = self.client.post(
            "/api/auth/login",
            json={"identifier": admin_cfg["username"], "password": admin_cfg["password"], "portal": "admin"},
        ).json()["token"]

        del_photo = self.client.delete(
            f"/api/complaints/{cid}/photo",
            headers=_auth_header(adm_token),
        )
        self.assertEqual(del_photo.status_code, 200)
        self.assertFalse(del_photo.json()["complaint"]["has_real_photo"])
        self.assertEqual(del_photo.json()["complaint"]["photo_flag"], "NONE")
        self.assertEqual(del_photo.json()["kpis"]["suspicious_photos_count"], 0)
        self.assertEqual(del_photo.json()["kpis"]["total_grievances"], 1)

        # Admin permanently deletes the complaint itself
        del_comp = self.client.delete(
            f"/api/complaints/{cid}",
            headers=_auth_header(adm_token),
        )
        self.assertEqual(del_comp.status_code, 200)
        self.assertEqual(del_comp.json()["deleted_id"], cid)
        self.assertEqual(del_comp.json()["kpis"]["total_grievances"], 0)
        self.assertEqual(self.client.get(f"/api/complaints/{cid}").status_code, 404)


if __name__ == "__main__":
    unittest.main()
