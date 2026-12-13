import time
from unittest.mock import MagicMock

import pytest
import requests

from app.domain.forecasting import forecast_status
from oasisguard.api_client import api_get, api_post, create_api_session, safe_api_get


def test_forecast_status_is_fast_and_non_blocking():
    t0 = time.perf_counter()
    status = forecast_status()
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.5, f"forecast_status() took too long: {elapsed:.3f}s"
    assert status["model_trained"] is False
    assert status["predictions_served"] is False
    assert status["sklearn_installed"] is True


def test_create_api_session_bypasses_proxy_for_loopback():
    s_loop = create_api_session("http://127.0.0.1:8000")
    s_local = create_api_session("http://localhost:8001")
    s_ext = create_api_session("https://api.example.com")
    assert s_loop.trust_env is False
    assert s_local.trust_env is False
    assert s_ext.trust_env is True


def test_api_get_retries_transient_read_timeout_and_recovers():
    session = MagicMock()
    ok_resp = MagicMock()
    ok_resp.status_code = 200
    ok_resp.json.return_value = {"status": "ok"}
    session.get.side_effect = [requests.ReadTimeout("read timed out"), ok_resp]

    result = api_get(session, "http://127.0.0.1:8000/api/v1", "/forecast/status", timeout=5.0, max_retries=2, backoff_s=0.01)
    assert result == {"status": "ok"}
    assert session.get.call_count == 2


def test_api_get_retries_connection_error_and_raises_after_exhaustion():
    session = MagicMock()
    session.get.side_effect = requests.ConnectionError("connection refused")

    with pytest.raises(requests.ConnectionError):
        api_get(session, "http://127.0.0.1:8000/api/v1", "/health", timeout=2.0, max_retries=2, backoff_s=0.01)
    assert session.get.call_count == 3


def test_api_get_does_not_retry_http_4xx():
    session = MagicMock()
    err_resp = MagicMock()
    err_resp.status_code = 404
    err_resp.raise_for_status.side_effect = requests.HTTPError("404 Not Found")
    session.get.return_value = err_resp

    with pytest.raises(requests.HTTPError):
        api_get(session, "http://127.0.0.1:8000/api/v1", "/missing", timeout=2.0, max_retries=2, backoff_s=0.01)
    assert session.get.call_count == 1


def test_safe_api_get_handles_timeout_gracefully_without_crash():
    session = MagicMock()
    session.get.side_effect = requests.ReadTimeout("HTTPConnectionPool read timed out")

    data, err = safe_api_get(session, "http://127.0.0.1:8000/api/v1", "/forecast/status", timeout=2.0, max_retries=1, backoff_s=0.01)
    assert data is None
    assert err is not None and "timed out" in err.lower()
    assert session.get.call_count == 2


def test_api_post_does_not_blindly_retry_on_timeout():
    session = MagicMock()
    session.post.side_effect = requests.ReadTimeout("post timed out")

    with pytest.raises(requests.ReadTimeout):
        api_post(session, "http://127.0.0.1:8000/api/v1", "/analyze", {"a": 1}, timeout=5.0)
    assert session.post.call_count == 1
