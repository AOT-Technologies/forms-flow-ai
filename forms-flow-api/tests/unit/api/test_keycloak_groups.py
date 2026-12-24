"""Unit test for APIs of Keycloak Group."""

import pytest
from formsflow_api_utils.utils import (
    CREATE_SUBMISSIONS,
    MANAGE_DASHBOARD_AUTHORIZATIONS,
    get_token,
)

from tests.utilities.base_test import update_dashboard_payload


def test_group_list(app, client, session, jwt):
    """Passing case of Group List API."""
    token = get_token(jwt, role=MANAGE_DASHBOARD_AUTHORIZATIONS)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}

    response = client.get("/groups", headers=headers)
    assert response.status_code == 200


def test_group_list_requires_admin_role(app, client, session, jwt):
    """Users without an admin permission cannot list Keycloak groups."""
    token = get_token(jwt, role=CREATE_SUBMISSIONS)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}

    response = client.get("/groups", headers=headers)
    assert response.status_code == 401


def test_group_list_wrongmethod(app, client, session, jwt):
    """Instead of Get Request, what if POST request comes."""
    token = get_token(jwt)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}

    response = client.post("/groups", headers=headers)
    assert response.status_code == 405
    assert response.json == {
        "message": "The method is not allowed for the requested URL."
    }


def test_group_list_wrong_auth_header(app, client, session):
    """Wrong Authorization header."""
    response = client.get("/groups")
    assert response.status_code == 401
    assert response.json == {
        "message": "Invalid Token Error",
        "code": "INVALID_AUTH_TOKEN",
        "details": [],
    }


@pytest.mark.skip(reason="No more keycloak get groups/id operation")
def test_group_details(app, client, session, jwt):
    """Testing group details API."""
    token = get_token(jwt)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}

    response = client.get("/groups", headers=headers)
    assert len(response.json) > 0

    id = response.json[0]["id"]
    response = client.get(f"/groups/{id}", headers=headers)
    assert response.status_code == 200
    assert len(response.json) > 0


@pytest.mark.skip(reason="No more keycloak put groups operation")
def test_groups_put_details(app, client, session, jwt):
    """Good cases."""
    token = get_token(jwt)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}

    response = client.get("/groups", headers=headers)
    assert len(response.json) > 0
    id = response.json[0]["id"]

    response = client.put(
        f"/groups/{id}", headers=headers, json=update_dashboard_payload()
    )
    assert response.status_code == 200


@pytest.mark.skip(reason="No more keycloak put groups operation")
def test_groups_put_wrong_details(app, client, session, jwt):
    """Wrong request object."""
    token = get_token(jwt)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}

    response = client.get("/groups", headers=headers)
    assert len(response.json) > 0
    id = response.json[0]["id"]
    # missing dashboards attribute
    response = client.put(
        f"/groups/{id}", headers=headers, data={"test": [{100: "Test Dashboard"}]}
    )
    assert response.status_code == 400
