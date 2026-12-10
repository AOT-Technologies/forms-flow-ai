"""Test suite for Theme API endpoint."""

import json

import pytest
from formsflow_api_utils.utils import CREATE_DESIGNS, MANAGE_USERS, get_token

payload = {
    "logoName": "logo 2",
    "type": "url",
    "logoData": "61ef7aa2555663dsef",
    "applicationTitle": "Public Plandsfsdf",
    "themeJson": {"sample": "test123sdfsfsdf"},
}


def test_create_theme(app, client, session, jwt):
    """Test create theme with valid payload."""
    token = get_token(jwt, role=MANAGE_USERS, username="admin")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    response = client.post("/themes", headers=headers, data=json.dumps(payload))
    assert response.status_code == 201


def test_get_theme(app, client, session, jwt):
    """Testing Theme customization get endpoint."""
    token = get_token(jwt, role=MANAGE_USERS, username="admin")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    response = client.post(
        "/themes",
        headers=headers,
        data=json.dumps(payload),
    )
    assert response.status_code == 201

    response = client.get("/public/themes")
    assert response.status_code == 200


def test_theme_update(app, client, session, jwt):
    """Testing Theme customization update endpoint."""
    token = get_token(jwt, role=MANAGE_USERS, username="admin")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    response = client.post(
        "/themes",
        headers=headers,
        data=json.dumps(payload),
    )
    assert response.status_code == 201

    response = client.get("/public/themes", headers=headers)
    assert response.status_code == 200
    update_payload = {
        "type": "base64",
        "logoData": "61ef7aa25556eeffna",
    }
    rv = client.put("/themes", headers=headers, data=json.dumps(update_payload))
    assert rv.status_code == 200


def test_theme_write_requires_admin(app, client, session, jwt):
    """Non-admin users cannot create or update the tenant theme."""
    token = get_token(jwt, role=CREATE_DESIGNS)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    assert client.post("/themes", headers=headers, json=payload).status_code == 401
    assert client.put("/themes", headers=headers, json=payload).status_code == 401


@pytest.mark.parametrize(
    "theme_json",
    [
        {"--ff-primary": "red;} body{background:url(https://evil.example/x)"},
        {"--ff-primary": "</style><script>alert(1)</script>"},
        {"--ff-bg": "url(javascript:alert(1))"},
        {"--ff-bg": "expression(alert(1))"},
        {"bad key<": "red"},
        {"--ff-font": "@import 'https://evil.example/x.css'"},
    ],
)
def test_theme_rejects_unsafe_theme_json(app, client, session, jwt, theme_json):
    """Theme values that can break out of CSS or run script are rejected."""
    token = get_token(jwt, role=MANAGE_USERS, username="admin")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    response = client.post(
        "/themes", headers=headers, json={**payload, "themeJson": theme_json}
    )
    assert response.status_code == 400


@pytest.mark.parametrize(
    "field, value",
    [
        ("logoData", "javascript:alert(1)"),
        ("logoData", "data:text/html;base64,PHNjcmlwdD4="),
        ("applicationTitle", "<img src=x onerror=alert(1)>"),
    ],
)
def test_theme_rejects_unsafe_fields(app, client, session, jwt, field, value):
    """Logo and title fields reject script URLs and markup."""
    token = get_token(jwt, role=MANAGE_USERS, username="admin")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    response = client.post("/themes", headers=headers, json={**payload, field: value})
    assert response.status_code == 400


def test_theme_accepts_normal_values(app, client, session, jwt):
    """Typical colours, fonts, image URLs and data:image logos are accepted."""
    token = get_token(jwt, role=MANAGE_USERS, username="admin")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    theme = {
        **payload,
        "type": "base64",
        "logoData": "data:image/png;base64,iVBORw0KGgo=",
        "themeJson": {
            "--ff-primary": "#1a73e8",
            "--ff-font-family": "'Nunito Sans', Arial, sans-serif",
            "--ff-radius": "4px",
            "--ff-banner": "url('https://cdn.example.com/banner.png')",
            "nested": {"spacing": 8, "dark": False},
        },
    }
    response = client.post("/themes", headers=headers, json=theme)
    assert response.status_code == 201
