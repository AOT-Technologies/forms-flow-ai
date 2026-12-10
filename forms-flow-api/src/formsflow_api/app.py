"""App initialization.

Initialize app and the dependencies.
"""

import logging
import os

from flask import Flask, request
from flask.logging import default_handler
from formsflow_api_utils.exceptions import (
    register_db_error_handlers,
    register_error_handlers,
)
from formsflow_api_utils.utils import (
    ALLOW_ALL_ORIGINS,
    CORS_ORIGINS,
    FORMSFLOW_API_CORS_ORIGINS,
    jwt,
    register_log_handlers,
    setup_logging,
)
from formsflow_api_utils.utils.startup import (
    collect_role_ids,
    collect_user_resource_ids,
    setup_jwt_manager,
)
from werkzeug.middleware.proxy_fix import ProxyFix

from formsflow_api import config, models
from formsflow_api.models import db, ma
from formsflow_api.resources import API

SECURITY_HEADERS = {
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
}
JSON_CSP = "default-src 'none'; frame-ancestors 'none'"


def create_app(
    run_mode=os.getenv("FLASK_ENV", "production")
):  # pylint: disable=too-many-statements
    """Return a configured Flask App using the Factory method."""
    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app)
    app.config.from_object(config.CONFIGURATION[run_mode])
    app.logger.removeHandler(default_handler)

    flask_logger = setup_logging(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), "logging.conf")
    )  # important to do this first
    logging.config.fileConfig(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), "logging.conf")
    )
    app.logger = flask_logger
    app.logger = logging.getLogger("app")

    register_log_handlers(
        app,
        log_file="logs/forms-flow-webapi.log",
        when=os.getenv("API_LOG_ROTATION_WHEN", "d"),
        interval=int(os.getenv("API_LOG_ROTATION_INTERVAL", "1")),
        backupCount=int(os.getenv("API_LOG_BACKUP_COUNT", "7")),
        configure_log_file=app.config["CONFIGURE_LOGS"],
    )

    app.logger.propagate = False
    logging.log.propagate = False
    with open("logo.txt") as file:  # pylint: disable=unspecified-encoding
        contents = file.read()
        print(contents)
    app.logger.info("Welcome to formsflow-API server...!")
    validate_secrets(app)
    db.init_app(app)
    ma.init_app(app)
    API.init_app(app)
    setup_jwt_manager(app, jwt)
    with app.app_context():
        register_error_handlers(API)
        register_db_error_handlers(db.engine)

    @app.after_request
    def cors_origin(response):  # pylint: disable=unused-variable
        if FORMSFLOW_API_CORS_ORIGINS == ALLOW_ALL_ORIGINS:
            response.headers["Access-Control-Allow-Origin"] = ALLOW_ALL_ORIGINS
        else:
            for url in CORS_ORIGINS:
                assert request.headers["Host"]
                if request.headers.get("Origin"):
                    response.headers["Access-Control-Allow-Origin"] = request.headers[
                        "Origin"
                    ]
                elif url.find(request.headers["Host"]) != -1:
                    response.headers["Access-Control-Allow-Origin"] = url
        return response

    @app.after_request
    def add_additional_headers(response):  # pylint: disable=unused-variable
        response.headers.update(SECURITY_HEADERS)
        if response.mimetype == "application/json":
            # JSON is never rendered as a page; Swagger UI keeps its scripts.
            response.headers["Content-Security-Policy"] = JSON_CSP
        return response

    register_shellcontext(app)
    if not app.config["MULTI_TENANCY_ENABLED"]:
        with app.app_context():
            collect_role_ids(app)
            collect_user_resource_ids(app)

    return app


# Values that shipped as defaults in earlier releases and are therefore public.
KNOWN_DEFAULT_SECRETS = {
    "FORMIO_JWT_SECRET": {"--- change me now ---"},
    "FORM_EMBED_JWT_SECRET": {"f6a69a42-7f8a-11ed-a1eb-0242ac120002"},
    # forms-flow-bpm Keycloak client secret. Its service account can manage
    # users and clients, so the public value grants realm-admin tokens.
    "BPM_CLIENT_SECRET": {"e4bdbd25-1467-4f7f-b993-bc4b1944c943"},
}


def validate_secrets(app):
    """Refuse to start with a missing or publicly known signing secret.

    FORMIO_JWT_SECRET is required. FORM_EMBED_JWT_SECRET is optional (form
    embed requests are rejected while it is unset) but must not be a known
    default value. BPM_CLIENT_SECRET must not be the public default either.
    Skipped in testing mode.
    """
    if app.config.get("TESTING"):
        return
    if not app.config.get("FORMIO_JWT_SECRET"):
        raise RuntimeError(
            "FORMIO_JWT_SECRET is not set. Use the same unique value as the "
            "forms-flow-forms server."
        )
    if not app.config.get("FORM_EMBED_JWT_SECRET"):
        app.logger.warning(
            "FORM_EMBED_JWT_SECRET is not set; form embed APIs are disabled."
        )
    for name, defaults in KNOWN_DEFAULT_SECRETS.items():
        if app.config.get(name) in defaults:
            raise RuntimeError(
                f"{name} is set to a publicly known default value. "
                "Set a unique random value (e.g. openssl rand -hex 32)."
            )


def register_shellcontext(app):
    """Register shell context objects."""

    def shell_context():
        """Shell context objects."""
        return {"app": app, "jwt": jwt, "db": db, "models": models}  # pragma: no cover

    app.shell_context_processor(shell_context)
