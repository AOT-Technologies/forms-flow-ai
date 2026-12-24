"""Test suite for authorization API endpoint."""

import json

from formsflow_api_utils.utils import (
    CREATE_DESIGNS,
    CREATE_FILTERS,
    CREATE_SUBMISSIONS,
    MANAGE_DASHBOARD_AUTHORIZATIONS,
    VIEW_DASHBOARDS,
    get_token,
)

from formsflow_api.models import Authorization, AuthType
from tests.utilities.base_test import factory_auth


class TestAuthorizationResource:
    """Test suite for the application endpoint."""

    def test_create_dashboard_authorization(self, app, client, session, jwt):
        """Assert that create authorization returns correct response."""
        token = get_token(jwt, role=MANAGE_DASHBOARD_AUTHORIZATIONS)
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        auth_payload = {
            "resourceId": "1",
            "resourceDetails": {"name": "My Dashboard"},
            "roles": ["clerk"],
        }
        auth_response = {**auth_payload, "userName": None}

        response = client.post(
            "/authorizations/dashboard", headers=headers, data=json.dumps(auth_payload)
        )

        assert response.status_code == 200
        assert response.json == auth_response

        # Create another auth with same resourceId and assert previous one is over written.
        auth_payload = {
            "resourceId": "1",
            "resourceDetails": {"name": "My Dashboard"},
            "roles": ["clerk", "approver", "supervisor"],
        }
        auth_response = {**auth_payload, "userName": None}
        client.post(
            "/authorizations/dashboard", headers=headers, data=json.dumps(auth_payload)
        )

        get_response = client.get("/authorizations/dashboard", headers=headers)
        assert get_response.status_code == 200
        assert get_response.json[0] == auth_response

    def test_current_user_dashboard_authorization(self, app, client, session, jwt):
        """Assert that authorization returns based on the user's role."""
        # 1. Create authorization for clerk role.
        # 2. Check current user with no clerk role for the access
        # 3. Check the current user with clerk role for the access
        factory_auth(
            resource_id="1",
            resource_details={"name": "Test Dashboard"},
            auth_type="dashboard",
            roles=["clerk", "approver"],
        )

        factory_auth(
            resource_id="2",
            resource_details={"name": "Test Dashboard 2"},
            auth_type="dashboard",
            roles=["clerk"],
        )

        token = get_token(jwt, role=VIEW_DASHBOARDS)
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }

        response = client.get("/authorizations/users/dashboard", headers=headers)
        assert response.status_code == 200
        assert len(response.json) == 0

        token = get_token(jwt, role=VIEW_DASHBOARDS, roles=["clerk"])
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        response = client.get("/authorizations/users/dashboard", headers=headers)
        assert response.status_code == 200
        assert len(response.json) == 1

        token = get_token(jwt, role=VIEW_DASHBOARDS, roles=["approver"])
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }

        response = client.get("/authorizations/users/dashboard", headers=headers)
        assert response.status_code == 200
        assert len(response.json) == 1

    def test_create_filter_and_authorization(self, app, client, session, jwt):
        """Assert that create authorization returns correct response."""
        token = get_token(jwt, role=CREATE_FILTERS)
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        auth_payload = {
            "resourceId": "1",
            "resourceDetails": {"name": "Clerk Filter", "conditions": {}},
            "roles": ["clerk"],
        }
        auth_response = {**auth_payload, "userName": None}
        response = client.post(
            "/authorizations/filter", headers=headers, data=json.dumps(auth_payload)
        )

        assert response.status_code == 200
        assert response.json == auth_response

        # Create another auth with same resourceId and assert previous one is over written.
        auth_payload = {
            "resourceId": "1",
            "resourceDetails": {"name": "Clerk Filter 2", "conditions": {}},
            "roles": ["clerk", "approver", "supervisor"],
        }
        auth_response = {**auth_payload, "userName": None}
        client.post(
            "/authorizations/filter", headers=headers, data=json.dumps(auth_payload)
        )
        get_response = client.get("/authorizations/filter", headers=headers)

        assert get_response.status_code == 200
        assert get_response.json[0] == auth_response

    def test_create_form_authorization(self, app, client, session, jwt):
        """Assert that create formid authorization returns correct response."""
        token = get_token(jwt, role=CREATE_DESIGNS)
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        # Designer access for all designers, as created with the form.
        factory_auth("1234", {}, "designer", [])
        auth_payload = {
            "resourceId": "1234",
            "resourceDetails": {},
            "roles": ["/formsflow/formsflow-reviewer"],
        }
        auth_response = {**auth_payload, "userName": None}
        response = client.post(
            "/authorizations/form", headers=headers, data=json.dumps(auth_payload)
        )

        assert response.status_code == 200
        assert response.json == auth_response

    def test_form_authorization_list(self, app, client, session, jwt):
        """Assert formid authorization list API when passed with valid token returns 200 status code."""
        token = get_token(jwt, role=CREATE_DESIGNS)
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }

        response = client.get("/authorizations/form", headers=headers)
        assert response.status_code == 200

    def test_authorization_list_requires_type_role(self, app, client, session, jwt):
        """A submitter cannot list or change authorizations of any type."""
        token = get_token(jwt, role=CREATE_SUBMISSIONS)
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        auth_payload = {"resourceId": "1", "resourceDetails": {}, "roles": ["clerk"]}
        for auth_type in ("dashboard", "form", "designer", "application", "filter"):
            assert (
                client.get(f"/authorizations/{auth_type}", headers=headers).status_code
                == 403
            )
            response = client.post(
                f"/authorizations/{auth_type}",
                headers=headers,
                data=json.dumps(auth_payload),
            )
            assert response.status_code == 403

    def test_dashboard_authorization_requires_dashboard_admin(
        self, app, client, session, jwt
    ):
        """A designer cannot manage dashboard authorizations."""
        token = get_token(jwt, role=CREATE_DESIGNS)
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        response = client.post(
            "/authorizations/dashboard",
            headers=headers,
            data=json.dumps({"resourceId": "1", "resourceDetails": {}, "roles": []}),
        )
        assert response.status_code == 403

    def test_authorization_list_invalid_type(self, app, client, session, jwt):
        """Unknown authorization types are rejected."""
        token = get_token(jwt, role=CREATE_DESIGNS)
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/authorizations/unknown", headers=headers)
        assert response.status_code == 400

    def test_form_authorization_needs_designer_access(
        self, app, client, session, jwt
    ):
        """create_designs alone cannot change another form's authorizations."""
        factory_auth("5678", {}, "designer", ["/formsflow/other-designers"])
        token = get_token(jwt, role=CREATE_DESIGNS, username="designer2")
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        for resource_id in ("5678", "no-designer-row"):
            payload = {"resourceId": resource_id, "resourceDetails": {}, "roles": []}
            for auth_type in ("form", "designer", "application"):
                response = client.post(
                    f"/authorizations/{auth_type}",
                    headers=headers,
                    data=json.dumps(payload),
                )
                assert response.status_code == 403
        # No designer row was created for the caller.
        assert (
            Authorization.query.filter(
                Authorization.auth_type == AuthType.DESIGNER,
                Authorization.resource_id.in_(["5678", "no-designer-row"]),
                Authorization.created_by == "designer2",
            ).count()
            == 0
        )

    def test_form_authorization_with_designer_role(self, app, client, session, jwt):
        """A designer with access through a role can change the form's authorizations."""
        factory_auth("5678", {}, "designer", ["/formsflow/other-designers"])
        token = get_token(
            jwt,
            role=CREATE_DESIGNS,
            username="designer2",
            roles=["/formsflow/other-designers"],
        )
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        payload = {"resourceId": "5678", "resourceDetails": {}, "roles": ["clerk"]}
        response = client.post(
            "/authorizations/form", headers=headers, data=json.dumps(payload)
        )
        assert response.status_code == 200

    def test_resource_authorization_needs_designer_access(
        self, app, client, session, jwt
    ):
        """POST /authorizations/resource/<id> checks access and the resource ids."""
        factory_auth("5678", {}, "designer", ["/formsflow/other-designers"])
        body = {
            auth_type: {"resourceId": "5678", "resourceDetails": {}, "roles": []}
            for auth_type in ("application", "designer", "form")
        }
        token = get_token(jwt, role=CREATE_DESIGNS, username="designer2")
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        response = client.post(
            "/authorizations/resource/5678", headers=headers, data=json.dumps(body)
        )
        assert response.status_code == 403

        token = get_token(
            jwt,
            role=CREATE_DESIGNS,
            username="designer2",
            roles=["/formsflow/other-designers"],
        )
        headers = {
            "Authorization": f"Bearer {token}",
            "content-type": "application/json",
        }
        # Every entry must be for the form in the URL.
        mismatched = {**body, "form": {**body["form"], "resourceId": "other-form"}}
        response = client.post(
            "/authorizations/resource/5678",
            headers=headers,
            data=json.dumps(mismatched),
        )
        assert response.status_code == 400

        body["designer"]["roles"] = ["/formsflow/other-designers"]
        response = client.post(
            "/authorizations/resource/5678", headers=headers, data=json.dumps(body)
        )
        assert response.status_code == 200
