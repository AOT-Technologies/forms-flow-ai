"""Bring in the common JWT Manager and helper functions."""

from functools import wraps
from http import HTTPStatus

from flask import g, request, current_app
from flask_jwt_oidc import JwtManager

import jwt as pyjwt
from jwt.exceptions import PyJWTError

from ..exceptions import BusinessException, ExternalError
from .format import CustomFormatter

jwt = JwtManager()  # pylint: disable=invalid-name


def _token_claims():
    """Return the verified token claims of the current request.

    flask-jwt-oidc >= 0.8.0 no longer reads the claims from ``g`` inside
    ``contains_role``/``validate_roles``; they are passed explicitly. Keyword
    arguments are used so the call works with both the 0.8.x
    ``(claims, roles)`` and the 0.9.x ``(roles, claims=None)`` signatures.
    """
    return g.get("jwt_oidc_token_info", {})


class Auth:
    """Extending JwtManager to include additional functionalities."""

    @classmethod
    def require(cls, f):
        """Validate the Bearer Token."""

        @jwt.requires_auth
        @wraps(f)
        def decorated(*args, **kwargs):
            g.authorization_header = request.headers.get("Authorization", None)
            g.token_info = g.jwt_oidc_token_info
            CustomFormatter.tenant=g.jwt_oidc_token_info.get("tenantKey","default")

            return f(*args, **kwargs)

        return decorated

    @classmethod
    def has_one_of_roles(cls, roles):
        """Check that at least one of the realm roles are in the token.

        Args:
            roles [str,]: Comma separated list of valid roles
        """

        def decorated(f):
            @Auth.require
            @wraps(f)
            def wrapper(*args, **kwargs):
                if jwt.contains_role(roles=roles, claims=_token_claims()):
                    return f(*args, **kwargs)

                raise BusinessException(ExternalError.UNAUTHORIZED)

            return wrapper

        return decorated

    @classmethod
    def has_role(cls, role):
        """Method to validate the role."""
        return jwt.validate_roles(required_roles=role, claims=_token_claims())

    @classmethod
    def has_any_role(cls, role):
        """Method to validate the role."""
        return jwt.contains_role(roles=role, claims=_token_claims())

    @classmethod
    def require_custom(cls, f):
        """Validate custom form embed token.

        The token must be signed (HS256) with ``FORM_EMBED_JWT_SECRET`` and carry
        an ``exp`` claim. When ``FORM_EMBED_JWT_AUDIENCE`` or
        ``FORM_EMBED_JWT_ISSUER`` is configured, the ``aud``/``iss`` claims are
        required and must match. Without a configured secret every embed request
        is rejected.
        """
        @wraps(f)
        def decorated(*args, **kwargs):
            token = jwt.get_token_auth_header()
            data = decode_embed_token(token)
            g.authorization_header = token
            g.token_info = g.jwt_oidc_token_info = data
            return f(*args, **kwargs)
        return decorated


def decode_embed_token(token):
    """Verify a form embed token and return its claims.

    Raises ``BusinessException(UNAUTHORIZED)`` when the embed secret is not
    configured or the token is invalid, expired, or has the wrong audience/issuer.
    """
    secret = current_app.config.get("FORM_EMBED_JWT_SECRET")
    if not secret:
        current_app.logger.warning(
            "FORM_EMBED_JWT_SECRET is not set; rejecting form embed request."
        )
        raise BusinessException(ExternalError.UNAUTHORIZED)

    audience = current_app.config.get("FORM_EMBED_JWT_AUDIENCE") or None
    issuer = current_app.config.get("FORM_EMBED_JWT_ISSUER") or None
    required_claims = ["exp"]
    if audience:
        required_claims.append("aud")
    if issuer:
        required_claims.append("iss")
    try:
        return pyjwt.decode(
            token,
            key=secret,
            algorithms=["HS256"],
            audience=audience,
            issuer=issuer,
            options={"require": required_claims, "verify_aud": bool(audience)},
        )
    except PyJWTError as err:
        current_app.logger.debug("Form embed token rejected: %s", err)
        raise BusinessException(ExternalError.UNAUTHORIZED) from err

auth = (
    Auth()
)  # pylint: disable=invalid-name; lower case name as used by convention in most Flask apps