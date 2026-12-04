"""Test suite for application History API endpoint."""

import time
from typing import Dict, List

from flask import current_app
from formsflow_api_utils.utils import (
    MANAGE_TASKS,
    REVIEWER_VIEW_HISTORY,
    SUBMISSION_VIEW_HISTORY,
    VIEW_SUBMISSIONS,
    get_token,
)
from formsflow_api_utils.utils.test_utils import token_header

from formsflow_api.models import Application, FormProcessMapper


def get_history_create_payload():
    """Returns the payload for creating application history entry."""
    return {
        "applicationId": 1,
        "applicationStatus": "New",
        "formUrl": "http://testsample.com/form/23/submission/3423",
        "submittedBy": "client",
    }


def create_application(created_by="client", tenant=None, is_draft=False):
    """Create a form mapper and an application; return the application id."""
    mapper = FormProcessMapper(
        form_id="23",
        form_name="History test form",
        process_key="test",
        process_name="test",
        status="active",
        created_by="test-user",
        form_type="form",
        parent_form_id="23",
        tenant=tenant,
    )
    mapper.save()
    application = Application(
        application_status="New",
        submission_id="3423",
        form_process_mapper_id=mapper.id,
        created_by=created_by,
        latest_form_id="23",
        is_draft=is_draft,
    )
    application.save()
    return application.id


def test_get_application_history_unauthorized(app, client, session):
    """Testing the response of unauthorized application /application/{application_id}/history."""
    rv = client.get("/application/1/history")
    assert rv.status_code == 401


def get_service_account_token(jwt, username="service-account-forms-flow-bpm", **claims):
    """Return a Keycloak client-credentials style token (no user roles)."""
    return jwt.create_jwt(
        {
            "exp": round(time.time() * 1000),
            "iat": 1635399332,
            "iss": current_app.config["JWT_OIDC_TEST_ISSUER"],
            "aud": ["camunda-rest-api", "forms-flow-web"],
            "sub": "5e2b3c1a-0000-4000-8000-000000000001",
            "typ": "Bearer",
            "azp": "forms-flow-bpm",
            "resource_access": {"forms-flow-web": {"roles": [VIEW_SUBMISSIONS]}},
            "roles": [VIEW_SUBMISSIONS],
            "preferred_username": username,
            **claims,
        },
        token_header,
    )


def test_post_application_history_create_method(app, client, session, jwt):
    """Tests the application history create method."""
    app_id = create_application()
    token = get_token(jwt, role=MANAGE_TASKS)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    new_application = client.post(
        f"/application/{app_id}/history",
        headers=headers,
        json=get_history_create_payload(),
    )
    assert new_application.status_code == 201
    assert new_application.json["formId"] == "23"
    assert new_application.json["submissionId"] == "3423"
    assert new_application.json["applicationStatus"] == "New"
    assert new_application.json["submittedBy"] == "client"


def test_get_application_history_private_notes_validate(app, client, session, jwt):
    """Verify private notes are listed for proper role."""
    app_id = create_application()
    # Create application history with private notes
    token = get_token(jwt, role=REVIEWER_VIEW_HISTORY, roles=[MANAGE_TASKS])
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    payload = get_history_create_payload()
    payload["privateNotes"] = "This is a private note"
    new_entry = client.post(
        f"/application/{app_id}/history",
        headers=headers,
        json=payload,
    )
    assert new_entry.status_code == 201
    # Verify that private notes are listed for user with proper role
    rv = client.get(f"/application/{app_id}/history", headers=headers)
    assert rv.status_code == 200
    assert len(rv.json["applications"]) == 1
    assert rv.json["applications"][0]["privateNotes"] == "This is a private note"

    # Verify that private notes are not listed for user without proper role
    token = get_token(jwt, role=SUBMISSION_VIEW_HISTORY)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    response = client.get(f"/application/{app_id}/history", headers=headers)
    assert response.status_code == 200
    assert len(response.json["applications"]) == 1
    assert "privateNotes" not in response.json["applications"][0]


def test_get_application_history(app, client, session, jwt):
    """Get the json request for application /application/{application_id}/history."""
    app_id = create_application()
    token = get_token(jwt, role=SUBMISSION_VIEW_HISTORY, roles=[MANAGE_TASKS])
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    new_entry = client.post(
        f"/application/{app_id}/history",
        headers=headers,
        json=get_history_create_payload(),
    )
    assert new_entry.status_code == 201
    rv = client.get(f"/application/{app_id}/history", headers=headers)
    assert rv.status_code == 200
    assert isinstance(rv.json, Dict)
    assert isinstance(rv.json["applications"], List)
    assert len(rv.json["applications"]) == 1
    assert rv.json["applications"][0]["formId"] == "23"
    assert rv.json["applications"][0]["submissionId"] == "3423"
    assert rv.json["applications"][0]["submittedBy"] == "client"
    assert rv.json["applications"][0]["applicationStatus"] == "New"


def test_application_history_get_un_authorized(app, client, session, jwt):
    """Tests if the get endpoint is accessible without authentication."""
    app_id = create_application()
    token = get_token(jwt, role=MANAGE_TASKS)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    new_entry = client.post(
        f"/application/{app_id}/history", headers=headers, json=get_history_create_payload()
    )
    assert new_entry.status_code == 201
    # sending get request withouttoken
    rv = client.get(f"/application/{app_id}/history")
    assert rv.status_code == 401


def create_application_history_service_account(app, client, session, jwt):
    """Tests if the initial application history created with a service account replaced by application creator."""
    application = Application()
    application.created_by = "client"
    application.application_status = "New"
    application.form_process_mapper_id = 1
    application.submission_id = "2345"
    application.latest_form_id = "1234"
    application.save()

    payload = {
        "applicationId": 1,
        "applicationStatus": "New",
        "formUrl": "http://testsample.com/form/23/submission/3423",
        "submittedBy": "service-account-bpmn",
    }
    token = get_token(jwt)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    new_entry = client.post("/application/1/history", headers=headers, json=payload)
    assert new_entry.status_code == 201
    assert new_entry.submitted_by == "client"


def test_post_application_history_requires_manage_tasks(app, client, session, jwt):
    """A user without manage_tasks cannot write audit history."""
    token = get_token(jwt)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    rv = client.post(
        "/application/1/history", headers=headers, json=get_history_create_payload()
    )
    assert rv.status_code == 403


def test_post_application_history_records_calling_user(app, client, session, jwt):
    """For users, the body submittedBy is ignored and the caller is recorded."""
    app_id = create_application()
    token = get_token(jwt, role=MANAGE_TASKS, username="reviewer1")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    payload = get_history_create_payload()
    payload["submittedBy"] = "someone-else"
    rv = client.post(f"/application/{app_id}/history", headers=headers, json=payload)
    assert rv.status_code == 201
    assert rv.json["submittedBy"] == "reviewer1"


def test_post_application_history_service_account(app, client, session, jwt):
    """The workflow engine's service account records the acting user."""
    token = get_service_account_token(jwt, clientId="forms-flow-bpm")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    payload = get_history_create_payload()
    payload["submittedBy"] = "reviewer1"
    rv = client.post("/application/1/history", headers=headers, json=payload)
    assert rv.status_code == 201
    assert rv.json["submittedBy"] == "reviewer1"


def test_post_application_history_fake_service_account(app, client, session, jwt):
    """A service-account-like username without the client claim is not trusted."""
    token = get_service_account_token(jwt, username="service-account-attacker")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    rv = client.post(
        "/application/1/history", headers=headers, json=get_history_create_payload()
    )
    assert rv.status_code == 403


def test_post_application_history_unknown_application(app, client, session, jwt):
    """A user cannot write history for an application that does not exist."""
    token = get_token(jwt, role=MANAGE_TASKS)
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    rv = client.post(
        "/application/987654/history",
        headers=headers,
        json=get_history_create_payload(),
    )
    assert rv.status_code == 400


def test_post_application_history_other_tenant(app, client, session, jwt):
    """A user cannot write history for an application of another tenant."""
    app_id = create_application(tenant="tenant-a")
    token = get_token(jwt, role=MANAGE_TASKS, tenant_key="tenant-b")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    rv = client.post(
        f"/application/{app_id}/history",
        headers=headers,
        json=get_history_create_payload(),
    )
    assert rv.status_code == 400

    token = get_token(jwt, role=MANAGE_TASKS, tenant_key="tenant-a")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    rv = client.post(
        f"/application/{app_id}/history",
        headers=headers,
        json=get_history_create_payload(),
    )
    assert rv.status_code == 201


def test_post_application_history_other_users_draft(app, client, session, jwt):
    """A user cannot write history for someone else's draft."""
    app_id = create_application(created_by="someone-else", is_draft=True)
    token = get_token(jwt, role=MANAGE_TASKS, username="reviewer1")
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json"}
    rv = client.post(
        f"/application/{app_id}/history",
        headers=headers,
        json=get_history_create_payload(),
    )
    assert rv.status_code == 400
