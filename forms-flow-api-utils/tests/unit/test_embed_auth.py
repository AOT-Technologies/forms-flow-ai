"""Unit tests for form embed token validation (Auth.require_custom)."""

import datetime

import jwt as pyjwt
import pytest
from flask import Flask

from formsflow_api_utils.exceptions import BusinessException
from formsflow_api_utils.utils.auth import decode_embed_token

SECRET = "unit-test-embed-secret-0123456789abcdef"


def _token(secret=SECRET, expires_in=300, **claims):
    payload = {"preferred_username": "embed-user", **claims}
    if expires_in is not None:
        payload["exp"] = datetime.datetime.now(
            datetime.timezone.utc
        ) + datetime.timedelta(seconds=expires_in)
    return pyjwt.encode(payload, secret, algorithm="HS256")


@pytest.fixture
def app():
    """Flask app with an embed secret configured."""
    flask_app = Flask(__name__)
    flask_app.config["FORM_EMBED_JWT_SECRET"] = SECRET
    return flask_app


def test_valid_token(app):
    """A signed, unexpired token is accepted."""
    with app.app_context():
        assert decode_embed_token(_token())["preferred_username"] == "embed-user"


@pytest.mark.parametrize(
    "token",
    [
        _token(expires_in=None),  # no exp claim
        _token(expires_in=-60),  # expired
        _token(secret="other-secret"),  # wrong secret
        _token(secret="f6a69a42-7f8a-11ed-a1eb-0242ac120002"),  # old public default
        "not-a-jwt",
    ],
)
def test_invalid_tokens_rejected(app, token):
    """Unsigned, expired, exp-less or forged tokens are rejected."""
    with app.app_context(), pytest.raises(BusinessException):
        decode_embed_token(token)


def test_hs256_only(app):
    """An unsigned (alg=none) token is rejected."""
    token = pyjwt.encode(
        {"preferred_username": "x", "exp": 9999999999}, key=None, algorithm="none"
    )
    with app.app_context(), pytest.raises(BusinessException):
        decode_embed_token(token)


def test_rejects_everything_without_secret(app):
    """Without a configured secret no token is accepted."""
    token = _token()
    for unset in (None, ""):
        app.config["FORM_EMBED_JWT_SECRET"] = unset
        with app.app_context(), pytest.raises(BusinessException):
            decode_embed_token(token)


def test_audience_and_issuer_enforced_when_configured(app):
    """Configured aud/iss must be present and match."""
    app.config["FORM_EMBED_JWT_AUDIENCE"] = "formsflow-embed"
    app.config["FORM_EMBED_JWT_ISSUER"] = "https://portal.example"
    with app.app_context():
        good = _token(aud="formsflow-embed", iss="https://portal.example")
        assert decode_embed_token(good)["aud"] == "formsflow-embed"
        for bad in (
            _token(),
            _token(aud="formsflow-embed"),
            _token(aud="other", iss="https://portal.example"),
            _token(aud="formsflow-embed", iss="https://evil.example"),
        ):
            with pytest.raises(BusinessException):
                decode_embed_token(bad)


def test_aud_claim_ignored_when_audience_not_configured(app):
    """Tokens with an aud claim still work when no audience is configured."""
    with app.app_context():
        assert decode_embed_token(_token(aud="anything"))["aud"] == "anything"
