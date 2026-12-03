"""Tests for the startup check that rejects missing or public signing secrets."""

import logging

import pytest
from flask import Flask

from formsflow_api.app import validate_secrets


def _app(**config):
    app = Flask(__name__)
    app.logger = logging.getLogger("test_validate_secrets")
    app.config.update({"TESTING": False, **config})
    return app


def test_unique_secrets_accepted():
    """Unique values pass."""
    validate_secrets(
        _app(FORMIO_JWT_SECRET="unique-formio", FORM_EMBED_JWT_SECRET="unique-embed")
    )


def test_embed_secret_optional():
    """FORM_EMBED_JWT_SECRET may be unset (form embed is then disabled)."""
    validate_secrets(_app(FORMIO_JWT_SECRET="unique-formio"))


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"FORMIO_JWT_SECRET": ""},
        {"FORMIO_JWT_SECRET": "--- change me now ---"},
        {
            "FORMIO_JWT_SECRET": "unique-formio",
            "FORM_EMBED_JWT_SECRET": "f6a69a42-7f8a-11ed-a1eb-0242ac120002",
        },
        {
            "FORMIO_JWT_SECRET": "unique-formio",
            "BPM_CLIENT_SECRET": "e4bdbd25-1467-4f7f-b993-bc4b1944c943",
        },
    ],
)
def test_missing_or_default_secrets_rejected(config):
    """Missing FORMIO_JWT_SECRET or a known default value stops startup."""
    with pytest.raises(RuntimeError):
        validate_secrets(_app(**config))


def test_skipped_in_testing_mode():
    """The check does not run under the test configuration."""
    validate_secrets(_app(TESTING=True))
