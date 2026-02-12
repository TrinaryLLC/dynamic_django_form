import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase

from workers import views


class WorkerFormTests(TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        self.original_data_file = views.DATA_FILE
        views.DATA_FILE = Path(self.temp_dir.name) / "worker.json"

    def tearDown(self) -> None:
        views.DATA_FILE = self.original_data_file
        self.temp_dir.cleanup()

    def test_get_creates_default_document(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(views.DATA_FILE.exists())

        with views.DATA_FILE.open("r", encoding="utf-8") as file_obj:
            document = json.load(file_obj)

        current_title = document["worker"]["job_titles"][-1]
        self.assertIn("value", current_title)
        self.assertNotIn("value_from", current_title)

    def test_post_omits_value_from_when_not_present(self) -> None:
        payload = {
            "worker_id": "W-2001",
            "full_name": "Alex Doe",
            "email": "alex@example.com",
            "department": "Ops",
            "job_titles_count": "2",
            "job_titles-0-value": "Analyst",
            "job_titles-0-has_value_from": "1",
            "job_titles-0-value_from": "2022-01-01",
            "job_titles-1-value": "Senior Analyst",
            "job_titles-1-has_value_from": "0",
            "job_titles-1-value_from": "",
        }

        response = self.client.post("/", payload)
        self.assertEqual(response.status_code, 200)

        with views.DATA_FILE.open("r", encoding="utf-8") as file_obj:
            document = json.load(file_obj)

        first = document["worker"]["job_titles"][0]
        second = document["worker"]["job_titles"][1]
        self.assertEqual(first["value_from"], "2022-01-01")
        self.assertNotIn("value_from", second)

    def test_invalid_payload_does_not_write_file(self) -> None:
        original = views.DEFAULT_WORKER_DOCUMENT
        views.save_worker_document(original)

        payload = {
            "worker_id": "W-2001",
            "full_name": "Alex Doe",
            "email": "not-an-email",
            "department": "Ops",
            "job_titles_count": "1",
            "job_titles-0-value": "Analyst",
            "job_titles-0-has_value_from": "0",
            "job_titles-0-value_from": "",
        }

        response = self.client.post("/", payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "error")

        with views.DATA_FILE.open("r", encoding="utf-8") as file_obj:
            document = json.load(file_obj)

        self.assertEqual(document, original)
