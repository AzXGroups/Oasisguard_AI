"""Resilient HTTP client helpers for the Streamlit dashboard -> FastAPI backend boundary."""

from __future__ import annotations

import time
from typing import Any
from urllib.parse import urlparse

import requests

TRANSIENT_HTTP_STATUS = {502, 503, 504}


def create_api_session(
    base_url: str,
    internal_token: str | None = None,
    session_id: str | None = None,
) -> requests.Session:
    """Create a requests.Session that bypasses system proxies for local loopback hosts
    and attaches optional server-to-server auth and tester session headers."""
    session = requests.Session()
    host = (urlparse(base_url).hostname or "").lower()
    if host in {"127.0.0.1", "localhost", "::1"}:
        session.trust_env = False
    if internal_token and internal_token.strip():
        session.headers["X-OasisGuard-Internal-Token"] = internal_token.strip()
    if session_id and session_id.strip():
        session.headers["X-OasisGuard-Session-Id"] = session_id.strip()
    return session


def api_get(
    session: requests.Session,
    api_v1_url: str,
    path: str,
    params: dict[str, Any] | None = None,
    timeout: float = 10.0,
    max_retries: int = 2,
    backoff_s: float = 0.35,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Perform a read-only GET with controlled timeout and limited retries on transient failures."""
    url = f"{api_v1_url.rstrip('/')}{path}"
    last_exc: Exception | None = None
    attempts = max(1, max_retries + 1)

    for attempt in range(attempts):
        try:
            resp = session.get(url, params=params, timeout=timeout, headers=headers)
            if resp.status_code in TRANSIENT_HTTP_STATUS and attempt < attempts - 1:
                time.sleep(backoff_s * (attempt + 1))
                continue
            resp.raise_for_status()
            return resp.json()
        except (requests.Timeout, requests.ConnectionError) as exc:
            last_exc = exc
            if attempt < attempts - 1:
                time.sleep(backoff_s * (attempt + 1))
                continue
            raise
        except requests.HTTPError:
            raise
        except ValueError:
            raise

    assert last_exc is not None
    raise last_exc


def safe_api_get(
    session: requests.Session,
    api_v1_url: str,
    path: str,
    params: dict[str, Any] | None = None,
    timeout: float = 10.0,
    max_retries: int = 2,
    backoff_s: float = 0.35,
    headers: dict[str, str] | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Non-throwing GET wrapper for resilient UI panels; returns (data, error_message)."""
    try:
        data = api_get(
            session,
            api_v1_url,
            path,
            params=params,
            timeout=timeout,
            max_retries=max_retries,
            backoff_s=backoff_s,
            headers=headers,
        )
        return data, None
    except (requests.RequestException, ValueError) as exc:
        return None, str(exc)


def api_post(
    session: requests.Session,
    api_v1_url: str,
    path: str,
    payload: dict[str, Any],
    timeout: float = 12.0,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    resp = session.post(
        f"{api_v1_url.rstrip('/')}{path}", json=payload, timeout=timeout, headers=headers
    )
    resp.raise_for_status()
    return resp.json()


def api_patch(
    session: requests.Session,
    api_v1_url: str,
    path: str,
    payload: dict[str, Any],
    timeout: float = 10.0,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    resp = session.patch(
        f"{api_v1_url.rstrip('/')}{path}", json=payload, timeout=timeout, headers=headers
    )
    resp.raise_for_status()
    return resp.json()


def api_delete(
    session: requests.Session,
    api_v1_url: str,
    path: str,
    timeout: float = 10.0,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    resp = session.delete(f"{api_v1_url.rstrip('/')}{path}", timeout=timeout, headers=headers)
    resp.raise_for_status()
    return resp.json()
