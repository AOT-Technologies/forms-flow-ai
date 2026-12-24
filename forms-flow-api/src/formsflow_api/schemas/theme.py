"""This manages Theme Schema."""

import json
import re

from marshmallow import EXCLUDE, Schema, ValidationError, fields, validates

# Theme values end up in CSS (custom properties / inline styles) and in the page
# chrome, so reject anything that can break out of a CSS value or run script.
THEME_KEY_PATTERN = re.compile(r"^(--)?[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
UNSAFE_CSS_PATTERN = re.compile(
    r"[<>{};\\]|/\*|\*/|expression\s*\(|@import|behavior\s*:|-moz-binding"
    r"|javascript\s*:|vbscript\s*:",
    re.IGNORECASE,
)
CSS_URL_PATTERN = re.compile(r"url\s*\(\s*['\"]?\s*([^'\")\s]*)", re.IGNORECASE)
SAFE_URL_PATTERN = re.compile(
    r"^(https?://|/|data:image/(png|jpe?g|gif|webp|svg\+xml|bmp|x-icon)[;,])",
    re.IGNORECASE,
)
URL_SCHEME_PATTERN = re.compile(r"^\s*([a-z][a-z0-9+.-]*):", re.IGNORECASE)
MAX_THEME_DEPTH = 5
MAX_THEME_SIZE = 50_000  # characters of serialized JSON
MAX_TEXT_LENGTH = 200


def _validate_css_value(path: str, value: str) -> None:
    """Reject CSS values that can inject markup, rules or script."""
    if UNSAFE_CSS_PATTERN.search(value):
        raise ValidationError(f"Unsafe value for theme key '{path}'.")
    for url in CSS_URL_PATTERN.findall(value):
        if not SAFE_URL_PATTERN.match(url):
            raise ValidationError(f"Unsafe url() in theme key '{path}'.")


def _validate_theme_node(node, path: str = "", depth: int = 0) -> None:
    """Recursively validate theme JSON keys and values."""
    if depth > MAX_THEME_DEPTH:
        raise ValidationError("Theme JSON is nested too deeply.")
    if isinstance(node, dict):
        for key, value in node.items():
            if not isinstance(key, str) or not THEME_KEY_PATTERN.match(key):
                raise ValidationError(f"Invalid theme key '{key}'.")
            _validate_theme_node(value, f"{path}.{key}" if path else key, depth + 1)
    elif isinstance(node, list):
        for index, item in enumerate(node):
            _validate_theme_node(item, f"{path}[{index}]", depth + 1)
    elif isinstance(node, str):
        _validate_css_value(path, node)
    elif node is not None and not isinstance(node, (bool, int, float)):
        raise ValidationError(f"Unsupported value type for theme key '{path}'.")


def validate_logo_data(value: str) -> None:
    """Allow base64 data, http(s)/relative URLs or data:image URIs only."""
    if value is None:
        return
    if re.search(r"[<>\"'`\s]", value.strip()):
        raise ValidationError("Invalid logo data.")
    scheme = URL_SCHEME_PATTERN.match(value)
    if scheme and not SAFE_URL_PATTERN.match(value.strip()):
        raise ValidationError(f"Logo URL scheme '{scheme.group(1)}' is not allowed.")


def validate_plain_text(value: str) -> None:
    """Reject markup in short display strings."""
    if value is None:
        return
    if len(value) > MAX_TEXT_LENGTH or re.search(r"[<>]", value):
        raise ValidationError("Invalid text value.")


class ThemeCustomizationSchema(Schema):
    """This class provides the schema for theme."""

    class Meta:  # pylint: disable=too-few-public-methods
        """Exclude unknown fields."""

        unknown = EXCLUDE

    id = fields.Int()
    tenant = fields.Str(allow_none=True)
    logo_name = fields.Str(data_key="logoName", validate=validate_plain_text)
    logo_type = fields.Str(data_key="type", validate=validate_plain_text)
    logo_data = fields.Str(data_key="logoData", validate=validate_logo_data)
    application_title = fields.Str(
        data_key="applicationTitle", validate=validate_plain_text
    )
    theme = fields.Dict(data_key="themeJson")
    created_by = fields.Str()

    @validates("theme")
    def validate_theme(self, value, **kwargs):  # pylint: disable=unused-argument
        """Validate theme JSON before it is stored and served to every user."""
        if value is None:
            return
        if len(json.dumps(value)) > MAX_THEME_SIZE:
            raise ValidationError("Theme JSON is too large.")
        _validate_theme_node(value)
