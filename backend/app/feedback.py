"""Anonymous Milestone 3 usability feedback storage, durable webhook forwarding, and anonymized exports."""

from __future__ import annotations

from collections import Counter
import csv
from datetime import datetime, timezone
import io
import json
import logging
from pathlib import Path
import sqlite3
from typing import Any, Literal
import uuid

import httpx

from app.schemas import AnonymousFeedbackCreate

logger = logging.getLogger("oasisguard.feedback")


def _is_legacy_jwt_key(key: str) -> bool:
    """Return True only for legacy 3-segment JWT keys (eyJ...); False for opaque sb_secret_ keys."""
    stripped = key.strip()
    if stripped.startswith("sb_"):
        return False
    return stripped.count(".") == 2


def _build_supabase_headers(
    supabase_key: str,
    *,
    include_json: bool = False,
    prefer_minimal: bool = False,
) -> dict[str, str]:
    """Build PostgREST headers compatible with both new sb_secret_ keys and legacy JWT keys."""
    key = supabase_key.strip()
    headers: dict[str, str] = {"apikey": key}
    if _is_legacy_jwt_key(key):
        headers["Authorization"] = f"Bearer {key}"
    if include_json:
        headers["Content-Type"] = "application/json"
    else:
        headers["Accept"] = "application/json"
    if prefer_minimal:
        headers["Prefer"] = "return=minimal"
    return headers


def _sanitize_error_text(raw: str, secret: str | None = None) -> str:
    cleaned = raw.strip()
    if secret and secret in cleaned:
        cleaned = cleaned.replace(secret, "[REDACTED]")
    return cleaned[:240]


class SqliteFeedbackRepository:
    """Stores strictly anonymous usability feedback (no names, emails, or IP addresses)."""

    def __init__(self, path: Path, connection: sqlite3.Connection | None = None) -> None:
        self.path = path
        self._owns_connection = connection is None
        if connection is not None:
            self._connection = connection
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._connection = sqlite3.connect(path, check_same_thread=False)
            self._connection.row_factory = sqlite3.Row

    def migrate(self) -> None:
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback_submissions (
                id TEXT PRIMARY KEY,
                submitted_at TEXT NOT NULL,
                app_version TEXT NOT NULL,
                participant_role TEXT NOT NULL,
                device_type TEXT NOT NULL,
                ease_of_use INTEGER NOT NULL,
                task_completion TEXT NOT NULL,
                clarity_of_results INTEGER NOT NULL,
                assistant_quality INTEGER,
                what_was_useful TEXT NOT NULL DEFAULT '',
                no_issues_encountered INTEGER NOT NULL DEFAULT 0,
                encountered_issues TEXT NOT NULL DEFAULT '',
                improvement_suggestions TEXT NOT NULL DEFAULT '',
                workspace TEXT NOT NULL,
                lang TEXT NOT NULL,
                forwarded_to_external INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        existing = {
            row["name"]
            for row in self._connection.execute("PRAGMA table_info(feedback_submissions)").fetchall()
        }
        for col, col_def in (
            ("what_was_useful", "TEXT NOT NULL DEFAULT ''"),
            ("no_issues_encountered", "INTEGER NOT NULL DEFAULT 0"),
        ):
            if col not in existing:
                self._connection.execute(f"ALTER TABLE feedback_submissions ADD COLUMN {col} {col_def}")
        self._connection.commit()

    def create_submission(
        self,
        payload: AnonymousFeedbackCreate,
        app_version: str = "0.7.1",
        forwarded_to_external: bool = False,
    ) -> dict[str, Any]:
        sub_id = str(uuid.uuid4())
        submitted_at = datetime.now(timezone.utc).isoformat()
        self._connection.execute(
            """
            INSERT INTO feedback_submissions (
                id, submitted_at, app_version, participant_role, device_type,
                ease_of_use, task_completion, clarity_of_results, assistant_quality,
                what_was_useful, no_issues_encountered,
                encountered_issues, improvement_suggestions, workspace, lang,
                forwarded_to_external
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sub_id,
                submitted_at,
                app_version,
                payload.participant_role,
                payload.device_type,
                payload.ease_of_use,
                payload.task_completion,
                payload.clarity_of_results,
                payload.assistant_quality,
                payload.what_was_useful.strip(),
                int(payload.no_issues_encountered),
                payload.encountered_issues.strip(),
                payload.improvement_suggestions.strip(),
                payload.workspace,
                payload.lang,
                int(forwarded_to_external),
            ),
        )
        self._connection.commit()
        return {
            "id": sub_id,
            "submitted_at": submitted_at,
            "forwarded_to_external": forwarded_to_external,
        }

    def list_submissions(self) -> list[dict[str, Any]]:
        rows = self._connection.execute(
            "SELECT * FROM feedback_submissions ORDER BY submitted_at ASC"
        ).fetchall()
        return [
            {
                "submitted_at": row["submitted_at"],
                "app_version": row["app_version"],
                "participant_role": row["participant_role"],
                "device_type": row["device_type"],
                "ease_of_use": int(row["ease_of_use"]),
                "task_completion": row["task_completion"],
                "clarity_of_results": int(row["clarity_of_results"]),
                "assistant_quality": (
                    int(row["assistant_quality"])
                    if row["assistant_quality"] is not None
                    else None
                ),
                "what_was_useful": row["what_was_useful"] if "what_was_useful" in row.keys() else "",
                "no_issues_encountered": bool(row["no_issues_encountered"]) if "no_issues_encountered" in row.keys() else False,
                "encountered_issues": row["encountered_issues"],
                "improvement_suggestions": row["improvement_suggestions"],
                "workspace": row["workspace"],
                "lang": row["lang"],
                "forwarded_to_external": bool(row["forwarded_to_external"]),
            }
            for row in rows
        ]

    def close(self) -> None:
        if self._owns_connection:
            self._connection.close()


def insert_feedback_to_supabase_detailed(
    supabase_url: str | None,
    supabase_key: str | None,
    payload: AnonymousFeedbackCreate,
    table: str = "feedback_submissions",
    app_version: str = "0.7.1",
    client: httpx.Client | None = None,
) -> tuple[bool, str | None]:
    """Persist anonymous feedback durably to a private Supabase PostgreSQL table via REST API.

    Supports both newer opaque `sb_secret_...` keys (apikey header only) and legacy JWT `service_role` keys.
    Returns (success, sanitized_error_detail). Never logs or exposes API keys.
    """
    if not supabase_url or not supabase_key:
        return False, "supabase_not_configured"
    url = f"{supabase_url.rstrip('/')}/rest/v1/{table}"
    body = {
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "app_version": app_version,
        "participant_role": payload.participant_role,
        "device_type": payload.device_type,
        "ease_of_use": payload.ease_of_use,
        "task_completion": payload.task_completion,
        "clarity_of_results": payload.clarity_of_results,
        "assistant_quality": payload.assistant_quality,
        "what_was_useful": payload.what_was_useful.strip(),
        "no_issues_encountered": payload.no_issues_encountered,
        "encountered_issues": payload.encountered_issues.strip(),
        "improvement_suggestions": payload.improvement_suggestions.strip(),
        "workspace": payload.workspace,
        "lang": payload.lang,
    }
    headers = _build_supabase_headers(supabase_key, include_json=True, prefer_minimal=True)
    key_kind = "legacy_jwt" if _is_legacy_jwt_key(supabase_key) else "sb_secret_opaque"
    owns_client = client is None
    http = client or httpx.Client(timeout=8.0)
    try:
        resp = http.post(url, json=body, headers=headers, timeout=8.0)
        if 200 <= resp.status_code < 300:
            logger.info(
                "Feedback persisted to Supabase table=%s status=%s key_kind=%s",
                table,
                resp.status_code,
                key_kind,
            )
            return True, None
        detail = _sanitize_error_text(resp.text or f"HTTP {resp.status_code}", supabase_key)
        logger.error(
            "Supabase feedback insert failed table=%s status=%s key_kind=%s detail=%s",
            table,
            resp.status_code,
            key_kind,
            detail,
        )
        return False, f"HTTP {resp.status_code}: {detail}"
    except httpx.HTTPError as exc:
        detail = _sanitize_error_text(type(exc).__name__, supabase_key)
        logger.error(
            "Supabase feedback insert network error table=%s key_kind=%s error=%s",
            table,
            key_kind,
            detail,
        )
        return False, f"Network error: {detail}"
    finally:
        if owns_client:
            http.close()


def insert_feedback_to_supabase(
    supabase_url: str | None,
    supabase_key: str | None,
    payload: AnonymousFeedbackCreate,
    table: str = "feedback_submissions",
    app_version: str = "0.7.1",
    client: httpx.Client | None = None,
) -> bool:
    """Backward-compatible boolean wrapper around insert_feedback_to_supabase_detailed."""
    ok, _ = insert_feedback_to_supabase_detailed(
        supabase_url,
        supabase_key,
        payload,
        table=table,
        app_version=app_version,
        client=client,
    )
    return ok


def fetch_feedback_from_supabase(
    supabase_url: str | None,
    supabase_key: str | None,
    table: str = "feedback_submissions",
    client: httpx.Client | None = None,
) -> list[dict[str, Any]] | None:
    """Retrieve all persisted anonymous feedback rows from Supabase PostgreSQL for protected team export."""
    if not supabase_url or not supabase_key:
        return None
    url = f"{supabase_url.rstrip('/')}/rest/v1/{table}"
    headers = _build_supabase_headers(supabase_key, include_json=False, prefer_minimal=False)
    params = {"select": "*", "order": "submitted_at.asc"}
    owns_client = client is None
    http = client or httpx.Client(timeout=10.0)
    try:
        resp = http.get(url, params=params, headers=headers, timeout=10.0)
        if not (200 <= resp.status_code < 300):
            detail = _sanitize_error_text(resp.text or f"HTTP {resp.status_code}", supabase_key)
            logger.error(
                "Supabase feedback fetch failed table=%s status=%s detail=%s",
                table,
                resp.status_code,
                detail,
            )
            return None
        raw = resp.json()
        if not isinstance(raw, list):
            return None
        return [
            {
                "submitted_at": str(r.get("submitted_at", "")),
                "app_version": str(r.get("app_version", "0.7.1")),
                "participant_role": str(r.get("participant_role", "other")),
                "device_type": str(r.get("device_type", "desktop")),
                "ease_of_use": int(r.get("ease_of_use", 0)),
                "task_completion": str(r.get("task_completion", "exploring")),
                "clarity_of_results": int(r.get("clarity_of_results", 0)),
                "assistant_quality": (
                    int(r["assistant_quality"])
                    if r.get("assistant_quality") is not None
                    else None
                ),
                "what_was_useful": str(r.get("what_was_useful") or ""),
                "no_issues_encountered": bool(r.get("no_issues_encountered", False)),
                "encountered_issues": str(r.get("encountered_issues") or ""),
                "improvement_suggestions": str(r.get("improvement_suggestions") or ""),
                "workspace": str(r.get("workspace", "Farm Dashboard")),
                "lang": str(r.get("lang", "en")),
                "forwarded_to_external": True,
            }
            for r in raw
        ]
    except (httpx.HTTPError, ValueError):
        return None
    finally:
        if owns_client:
            http.close()


def forward_feedback_to_webhook(
    webhook_url: str | None,
    payload: AnonymousFeedbackCreate,
    app_version: str = "0.7.1",
    client: httpx.Client | None = None,
) -> bool:
    """Forward strictly anonymous feedback JSON to a durable external webhook (e.g., Formspree / Apps Script).

    Never logs or returns the webhook URL. Returns True on HTTP 2xx, False otherwise.
    """
    if not webhook_url or not webhook_url.strip():
        return False
    body = {
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "app_version": app_version,
        "participant_role": payload.participant_role,
        "device_type": payload.device_type,
        "ease_of_use": payload.ease_of_use,
        "task_completion": payload.task_completion,
        "clarity_of_results": payload.clarity_of_results,
        "assistant_quality": payload.assistant_quality,
        "what_was_useful": payload.what_was_useful.strip(),
        "no_issues_encountered": payload.no_issues_encountered,
        "encountered_issues": payload.encountered_issues.strip(),
        "improvement_suggestions": payload.improvement_suggestions.strip(),
        "workspace": payload.workspace,
        "lang": payload.lang,
    }
    owns_client = client is None
    http = client or httpx.Client(timeout=8.0)
    try:
        resp = http.post(
            webhook_url.strip(),
            json=body,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            timeout=8.0,
        )
        return 200 <= resp.status_code < 300
    except httpx.HTTPError:
        return False
    finally:
        if owns_client:
            http.close()


def build_anonymized_feedback_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate strictly real submitted responses into an anonymized team summary (never fabricated)."""
    total = len(rows)
    ease_vals = [r["ease_of_use"] for r in rows]
    clarity_vals = [r["clarity_of_results"] for r in rows]
    assist_vals = [r["assistant_quality"] for r in rows if r.get("assistant_quality") is not None]

    anonymized_responses = [
        {
            "participant_id": f"P{idx:02d}",
            "submitted_at": r["submitted_at"],
            "app_version": r["app_version"],
            "participant_role": r["participant_role"],
            "device_type": r["device_type"],
            "workspace": r["workspace"],
            "lang": r["lang"],
            "ease_of_use": r["ease_of_use"],
            "task_completion": r["task_completion"],
            "clarity_of_results": r["clarity_of_results"],
            "assistant_quality": r["assistant_quality"],
            "what_was_useful": r.get("what_was_useful", ""),
            "no_issues_encountered": bool(r.get("no_issues_encountered", False)),
            "encountered_issues": r["encountered_issues"],
            "improvement_suggestions": r["improvement_suggestions"],
        }
        for idx, r in enumerate(rows, start=1)
    ]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_responses": total,
        "averages": {
            "ease_of_use": round(sum(ease_vals) / len(ease_vals), 2) if ease_vals else None,
            "clarity_of_results": round(sum(clarity_vals) / len(clarity_vals), 2) if clarity_vals else None,
            "assistant_quality": round(sum(assist_vals) / len(assist_vals), 2) if assist_vals else None,
        },
        "breakdowns": {
            "participant_role": dict(Counter(r["participant_role"] for r in rows)),
            "device_type": dict(Counter(r["device_type"] for r in rows)),
            "task_completion": dict(Counter(r["task_completion"] for r in rows)),
            "workspace": dict(Counter(r["workspace"] for r in rows)),
            "lang": dict(Counter(r["lang"] for r in rows)),
        },
        "responses": anonymized_responses,
    }


def render_feedback_export(
    summary: dict[str, Any],
    fmt: Literal["md", "csv", "json"],
) -> tuple[bytes, str]:
    """Render anonymized feedback summary in Markdown, CSV, or JSON."""
    if fmt == "json":
        return json.dumps(summary, ensure_ascii=False, indent=2).encode("utf-8"), "application/json"

    if fmt == "csv":
        buf = io.StringIO()
        fieldnames = [
            "participant_id",
            "submitted_at",
            "app_version",
            "participant_role",
            "device_type",
            "workspace",
            "lang",
            "ease_of_use",
            "task_completion",
            "clarity_of_results",
            "assistant_quality",
            "what_was_useful",
            "no_issues_encountered",
            "encountered_issues",
            "improvement_suggestions",
        ]
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for row in summary.get("responses", []):
            writer.writerow(row)
        return buf.getvalue().encode("utf-8"), "text/csv; charset=utf-8"

    # Markdown report
    avg = summary.get("averages", {})
    lines = [
        "# OasisGuard AI — Anonymized Usability Feedback Summary (Milestone 3)",
        "",
        f"- **Generated (UTC)**: `{summary.get('generated_at', '')}`",
        f"- **Total Real Submissions**: **{summary.get('total_responses', 0)}** *(no fabricated entries; automated tests excluded)*",
        f"- **Average Ease of Use (1–5)**: `{avg.get('ease_of_use') if avg.get('ease_of_use') is not None else '—'}`",
        f"- **Average Clarity of Results (1–5)**: `{avg.get('clarity_of_results') if avg.get('clarity_of_results') is not None else '—'}`",
        f"- **Average AI Assistant Quality (1–5)**: `{avg.get('assistant_quality') if avg.get('assistant_quality') is not None else '—'}`",
        "",
        "## Anonymized Participant Responses",
        "",
        "| ID | Role | Device | Workspace | Lang | Ease (1-5) | Tasks | Clarity (1-5) | Assistant (1-5) | What Was Useful | Issues | Suggestions |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: | :---: | :--- | :--- | :--- |",
    ]
    for r in summary.get("responses", []):
        aq = r["assistant_quality"] if r["assistant_quality"] is not None else "—"
        useful = (r.get("what_was_useful") or "—").replace("|", "/").replace("\n", " ")
        issues = (r["encountered_issues"] or ("No issues encountered" if r.get("no_issues_encountered") else "—")).replace("|", "/").replace("\n", " ")
        sugg = (r["improvement_suggestions"] or "—").replace("|", "/").replace("\n", " ")
        lines.append(
            f"| {r['participant_id']} | {r['participant_role']} | {r['device_type']} | {r['workspace']} | "
            f"{r['lang']} | {r['ease_of_use']} | {r['task_completion']} | {r['clarity_of_results']} | "
            f"{aq} | {useful} | {issues} | {sugg} |"
        )
    if not summary.get("responses"):
        lines.append("| — | No submissions recorded yet | — | — | — | — | — | — | — | — | — | — |")
    return "\n".join(lines).encode("utf-8"), "text/markdown; charset=utf-8"
