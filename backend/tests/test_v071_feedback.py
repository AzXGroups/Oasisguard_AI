"""Regression tests for anonymous Milestone 3 usability feedback, webhook forwarding, and admin protection."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from fastapi.testclient import TestClient
import httpx

from app.config import get_settings
from app.feedback import (
    fetch_feedback_from_supabase,
    forward_feedback_to_webhook,
    insert_feedback_to_supabase,
)
from app.main import create_app
from app.schemas import AnonymousFeedbackCreate
from oasisguard.ui_helpers import validate_feedback_submission


SAMPLE_FEEDBACK = {
    "participant_role": "grower",
    "device_type": "mobile",
    "ease_of_use": 4,
    "task_completion": "all",
    "clarity_of_results": 5,
    "assistant_used": "yes",
    "assistant_quality": 4,
    "what_was_useful": "Clear per-palm water estimate and salinity warning",
    "no_issues_encountered": False,
    "encountered_issues": "Slightly small font on charts",
    "improvement_suggestions": "Add larger quick buttons",
    "workspace": "Farm Dashboard",
    "lang": "ar",
}


class AnonymousFeedbackTests(unittest.TestCase):
    def _build_client(self, env_overrides: dict[str, str]) -> tuple[TestClient, tempfile.TemporaryDirectory]:
        tmp = tempfile.TemporaryDirectory()
        db_path = Path(tmp.name) / "fb_test.db"
        env = {
            "OASISGUARD_DATABASE_PATH": str(db_path),
            "OASISGUARD_GEMINI_API_KEY": "",
            "OASISGUARD_FEEDBACK_WEBHOOK_URL": "",
            "OASISGUARD_FEEDBACK_FORM_URL": "",
            "OASISGUARD_FEEDBACK_ADMIN_TOKEN": "",
            "OASISGUARD_INTERNAL_API_TOKEN": "",
            **env_overrides,
        }
        get_settings.cache_clear()
        with mock.patch.dict(os.environ, env, clear=False):
            app = create_app()
        return TestClient(app), tmp

    def test_public_demo_blocks_unauthenticated_export_and_protects_secrets(self) -> None:
        s2s = "s2s-token-xyz"
        admin = "admin-export-secret-999"
        webhook = "https://example.invalid/secret-webhook-123"
        client, tmp = self._build_client(
            {
                "OASISGUARD_PUBLIC_DEMO_MODE": "true",
                "OASISGUARD_INTERNAL_API_TOKEN": s2s,
                "OASISGUARD_FEEDBACK_ADMIN_TOKEN": admin,
                "OASISGUARD_FEEDBACK_WEBHOOK_URL": webhook,
            }
        )
        try:
            # /meta never leaks webhook URL or admin token
            meta = client.get("/api/v1/meta")
            self.assertEqual(meta.status_code, 200)
            self.assertTrue(meta.json()["feedback_external_webhook_configured"])
            self.assertTrue(meta.json()["feedback_admin_protected"])
            self.assertNotIn(webhook, meta.text)
            self.assertNotIn(admin, meta.text)

            # Summary & export blocked without admin token (401)
            hdr_s2s = {"X-OasisGuard-Internal-Token": s2s}
            self.assertEqual(client.get("/api/v1/feedback/summary", headers=hdr_s2s).status_code, 401)
            self.assertEqual(client.get("/api/v1/feedback/export?fmt=csv", headers=hdr_s2s).status_code, 401)

            # With valid admin token -> empty summary has 0 fabricated responses
            hdr_admin = {**hdr_s2s, "X-OasisGuard-Admin-Token": admin}
            empty = client.get("/api/v1/feedback/summary", headers=hdr_admin)
            self.assertEqual(empty.status_code, 200)
            self.assertEqual(empty.json()["total_responses"], 0)
            self.assertEqual(empty.json()["responses"], [])
        finally:
            client.app.state.repository.close()
            get_settings.cache_clear()
            tmp.cleanup()

    def test_public_demo_without_admin_token_forbids_export(self) -> None:
        client, tmp = self._build_client({"OASISGUARD_PUBLIC_DEMO_MODE": "true"})
        try:
            self.assertEqual(client.get("/api/v1/feedback/summary").status_code, 403)
            self.assertEqual(client.get("/api/v1/feedback/export?fmt=md").status_code, 403)
        finally:
            client.app.state.repository.close()
            get_settings.cache_clear()
            tmp.cleanup()

    def test_anonymous_submission_and_anonymized_exports_csv_md_json(self) -> None:
        admin = "team-secret-77"
        client, tmp = self._build_client({"OASISGUARD_FEEDBACK_ADMIN_TOKEN": admin})
        try:
            # Out-of-range rating, missing/blank written takeaway, or AI=yes without rating rejected (422)
            bad = dict(SAMPLE_FEEDBACK, ease_of_use=6)
            self.assertEqual(client.post("/api/v1/feedback", json=bad).status_code, 422)
            self.assertEqual(
                client.post("/api/v1/feedback", json=dict(SAMPLE_FEEDBACK, what_was_useful="   ")).status_code,
                422,
            )
            self.assertEqual(
                client.post("/api/v1/feedback", json=dict(SAMPLE_FEEDBACK, what_was_useful="ok")).status_code,
                422,
            )
            self.assertEqual(
                client.post("/api/v1/feedback", json=dict(SAMPLE_FEEDBACK, assistant_used="yes", assistant_quality=None)).status_code,
                422,
            )

            # Valid anonymous submission
            r1 = client.post("/api/v1/feedback", json=SAMPLE_FEEDBACK)
            self.assertEqual(r1.status_code, 201)
            self.assertTrue(r1.json()["accepted"])

            # Second submission with AI=no and no_issues_encountered=True
            sub2 = dict(
                SAMPLE_FEEDBACK,
                participant_role="agronomist",
                device_type="desktop",
                ease_of_use=5,
                assistant_used="no",
                assistant_quality=None,
                what_was_useful="Helpful FAO-29 salinity trade-off breakdown",
                no_issues_encountered=True,
                encountered_issues="",
                lang="en",
            )
            self.assertEqual(client.post("/api/v1/feedback", json=sub2).status_code, 201)

            hdr = {"X-OasisGuard-Admin-Token": admin}
            summary = client.get("/api/v1/feedback/summary", headers=hdr).json()
            self.assertEqual(summary["total_responses"], 2)
            self.assertEqual(summary["averages"]["ease_of_use"], 4.5)
            self.assertEqual(summary["averages"]["assistant_quality"], 4.0)
            self.assertEqual([r["participant_id"] for r in summary["responses"]], ["P01", "P02"])
            self.assertEqual(summary["responses"][1]["encountered_issues"], "No issues encountered")
            self.assertTrue(summary["responses"][1]["no_issues_encountered"])
            self.assertIn("FAO-29", summary["responses"][1]["what_was_useful"])
            # Ensure no PII keys exist
            for row in summary["responses"]:
                for pii in ("name", "email", "phone", "ip"):
                    self.assertNotIn(pii, row)

            csv_res = client.get("/api/v1/feedback/export?fmt=csv", headers=hdr)
            self.assertEqual(csv_res.status_code, 200)
            self.assertIn("participant_id,submitted_at", csv_res.text)
            self.assertIn("P01", csv_res.text)

            md_res = client.get("/api/v1/feedback/export?fmt=md", headers=hdr)
            self.assertEqual(md_res.status_code, 200)
            self.assertIn("Total Real Submissions", md_res.text)
            self.assertIn("| P01 |", md_res.text)
        finally:
            client.app.state.repository.close()
            get_settings.cache_clear()
            tmp.cleanup()

    def test_durable_webhook_forwarding_sends_anonymous_payload(self) -> None:
        captured: list[dict] = []

        def ok_handler(request: httpx.Request) -> httpx.Response:
            captured.append(request.read().decode("utf-8"))
            return httpx.Response(200, json={"ok": True})

        payload = AnonymousFeedbackCreate(**SAMPLE_FEEDBACK)
        with httpx.Client(transport=httpx.MockTransport(ok_handler)) as http_client:
            ok = forward_feedback_to_webhook("https://durable.example/hook", payload, client=http_client)
        self.assertTrue(ok)
        self.assertEqual(len(captured), 1)
        self.assertIn("grower", captured[0])
        self.assertNotIn("email", captured[0])

        def err_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(503)

        with httpx.Client(transport=httpx.MockTransport(err_handler)) as http_client:
            fail = forward_feedback_to_webhook("https://durable.example/hook", payload, client=http_client)
        self.assertFalse(fail)

    def test_durable_supabase_feedback_insert_and_fetch_never_leaks_key(self) -> None:
        supa_url = "https://proj.supabase.co"
        # 1. Newer opaque sb_secret_ key MUST send ONLY `apikey` header (NO Authorization: Bearer!)
        sb_secret_key = "sb_secret_opaque_test_token_9876"
        stored_rows: list[dict] = []

        def sb_secret_handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.headers.get("apikey"), sb_secret_key)
            self.assertIsNone(
                request.headers.get("authorization"),
                "sb_secret_ key must NOT be sent in Authorization: Bearer header",
            )
            if request.method == "POST":
                import json

                stored_rows.append(json.loads(request.read().decode("utf-8")))
                return httpx.Response(201)
            return httpx.Response(200, json=stored_rows)

        payload = AnonymousFeedbackCreate(**SAMPLE_FEEDBACK)
        with httpx.Client(transport=httpx.MockTransport(sb_secret_handler)) as http_client:
            ok = insert_feedback_to_supabase(supa_url, sb_secret_key, payload, client=http_client)
            self.assertTrue(ok)
            rows = fetch_feedback_from_supabase(supa_url, sb_secret_key, client=http_client)
        self.assertIsNotNone(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["participant_role"], "grower")
        self.assertEqual(rows[0]["ease_of_use"], 4)

        # 2. Legacy 3-segment JWT key sends BOTH `apikey` and `Authorization: Bearer`
        legacy_jwt = "eyJhbGciOiJIUzI1NiJ9.eyJyb2xlIjoic2VydmljZV9yb2xlIn0.sig123"

        def jwt_handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.headers.get("apikey"), legacy_jwt)
            self.assertEqual(request.headers.get("authorization"), f"Bearer {legacy_jwt}")
            return httpx.Response(201)

        with httpx.Client(transport=httpx.MockTransport(jwt_handler)) as http_client:
            self.assertTrue(insert_feedback_to_supabase(supa_url, legacy_jwt, payload, client=http_client))

        # 3. Verify /api/v1/meta reports feedback_supabase_configured=True without leaking key
        client, tmp = self._build_client(
            {
                "OASISGUARD_FEEDBACK_SUPABASE_URL": supa_url,
                "OASISGUARD_FEEDBACK_SUPABASE_KEY": sb_secret_key,
            }
        )
        try:
            meta = client.get("/api/v1/meta")
            self.assertEqual(meta.status_code, 200)
            self.assertTrue(meta.json()["feedback_supabase_configured"])
            self.assertTrue(meta.json()["feedback_durable_storage_configured"])
            self.assertNotIn(sb_secret_key, meta.text)

            # 4. When Supabase is configured and insert fails, POST /api/v1/feedback MUST return 502 (never false 201)
            with mock.patch(
                "app.main.insert_feedback_to_supabase_detailed",
                return_value=(False, "HTTP 401: Invalid API key"),
            ):
                fail_resp = client.post("/api/v1/feedback", json=SAMPLE_FEEDBACK)
            self.assertEqual(fail_resp.status_code, 502)
            self.assertNotIn(sb_secret_key, fail_resp.text)
            self.assertIn("Supabase feedback persistence failed", fail_resp.json()["detail"])
        finally:
            client.app.state.repository.close()
            get_settings.cache_clear()
            tmp.cleanup()

    def test_validate_feedback_submission_requires_explicit_selections_no_defaults(self) -> None:
        # All unselected -> rejected with all required fields listed (including what_was_useful)
        payload, missing = validate_feedback_submission(
            participant_role=None,
            device_type=None,
            ease_of_use=None,
            task_completion=None,
            clarity_of_results=None,
            assistant_used=None,
            assistant_quality=None,
            what_was_useful="   ",
            no_issues_encountered=False,
            encountered_issues="",
            improvement_suggestions="",
            workspace="Farm Dashboard",
            lang="ar",
        )
        self.assertIsNone(payload)
        self.assertEqual(
            set(missing),
            {
                "participant_role",
                "device_type",
                "ease_of_use",
                "task_completion",
                "clarity_of_results",
                "assistant_used",
                "what_was_useful",
            },
        )

        # assistant_used="yes" without rating & short takeaway -> requires assistant_quality and what_was_useful
        payload2, missing2 = validate_feedback_submission(
            participant_role="grower",
            device_type="mobile",
            ease_of_use=2,
            task_completion="most",
            clarity_of_results=5,
            assistant_used="yes",
            assistant_quality=None,
            what_was_useful="ok",
            no_issues_encountered=False,
            encountered_issues="",
            improvement_suggestions="",
            workspace="Farm Dashboard",
            lang="ar",
        )
        self.assertIsNone(payload2)
        self.assertEqual(set(missing2), {"assistant_quality", "what_was_useful"})

        # assistant_used="no", no_issues_encountered=True, valid takeaway -> succeeds cleanly
        payload3, missing3 = validate_feedback_submission(
            participant_role="grower",
            device_type="mobile",
            ease_of_use=2,
            task_completion="most",
            clarity_of_results=5,
            assistant_used="no",
            assistant_quality=None,
            what_was_useful="Understood how water salt affects leaching needs.",
            no_issues_encountered=True,
            encountered_issues="",
            improvement_suggestions="Great",
            workspace="Farm Dashboard",
            lang="ar",
        )
        self.assertEqual(missing3, [])
        assert payload3 is not None
        self.assertEqual(payload3["ease_of_use"], 2)
        self.assertEqual(payload3["clarity_of_results"], 5)
        self.assertIsNone(payload3["assistant_quality"])
        self.assertTrue(payload3["no_issues_encountered"])
        self.assertEqual(payload3["encountered_issues"], "No issues encountered")


if __name__ == "__main__":
    unittest.main()
