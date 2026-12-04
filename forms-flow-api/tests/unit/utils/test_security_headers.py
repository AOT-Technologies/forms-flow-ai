"""Tests for the security headers added to every API response."""


def test_security_headers_on_json_response(app, client):
    """JSON responses carry the standard security headers and a strict CSP."""
    response = client.get("/checkpoint")
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "max-age=" in response.headers["Strict-Transport-Security"]
    assert response.mimetype == "application/json"
    assert (
        response.headers["Content-Security-Policy"]
        == "default-src 'none'; frame-ancestors 'none'"
    )
