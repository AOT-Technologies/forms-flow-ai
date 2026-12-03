"""Test suite for application API endpoint."""
from unittest.mock import patch

import pytest  # noqa
from formsflow_api_utils.utils import (
    CREATE_DESIGNS,
    VIEW_SUBMISSIONS,
    get_token,
)

from tests.conftest import USER_FORMIO_TOKEN


class TestFormResourceRenderPdf:
    """Test suite for the render endpoint."""

    def test_render_template(
        self, app, client, jwt, mock_redis_client, mock_user_formio_token
    ):
        """Assert that API /render when passed with token returns 200 status code."""
        with app.app_context(), patch(
            "formsflow_api_utils.services.external.formio.FormioService.get_formio_access_token",
            return_value="service-root-formio-token",
        ):
            token = get_token(jwt, role=VIEW_SUBMISSIONS)
            assert token is not None
            headers = {
                "Authorization": f"Bearer {token}",
                "content-type": "application/json",
            }
            response = client.get(
                "/form/624d71460d7e747ab1b85d73/submission/635f97be1b21a07fc44e05e2/render",
                headers=headers,
            )
            assert response.status_code == 200
            assert response.content_type == "text/html"
            html = response.get_data(as_text=True)
            # The page carries the caller's own Form.io token, never the service token.
            assert USER_FORMIO_TOKEN in html
            assert "service-root-formio-token" not in html
            mock_user_formio_token.assert_called_with(f"Bearer {token}")

    def test_render_template_requires_submission_role(self, app, client, jwt):
        """Assert that /render needs view_submissions or analyze_submissions_view."""
        with app.app_context():
            token = get_token(jwt, role=CREATE_DESIGNS)
            headers = {"Authorization": f"Bearer {token}"}
            response = client.get(
                "/form/624d71460d7e747ab1b85d73/submission/635f97be1b21a07fc44e05e2/render",
                headers=headers,
            )
            assert response.status_code == 401

    def test_render_template_invalid_template(self, app, client, jwt):
        """Assert that API /render when passed with token and invalid template name returns 400 status code."""
        with app.app_context():
            token = get_token(jwt, role=VIEW_SUBMISSIONS)
            assert token is not None
            headers = {
                "Authorization": f"Bearer {token}",
                "content-type": "application/json",
            }
            response = client.get(
                "/form/624d71460d7e747ab1b85d73/submission/635f97be1b21a07fc44e05e2/render?template_name=invalid.html",
                headers=headers,
            )
            assert response.status_code == 400
            assert response.json.get("message") == "Template not found!"

    def test_render_template_invalid_template_variable(self, app, client, jwt):
        """Assert that API /render when passed with token and invalid template variable name returns 400 status code."""
        with app.app_context():
            token = get_token(jwt, role=VIEW_SUBMISSIONS)
            assert token is not None
            headers = {
                "Authorization": f"Bearer {token}",
                "content-type": "application/json",
            }
            response = client.get(
                "/form/624d71460d7e747ab1b85d73/submission/635f97be1b21a07fc44e05e2/render?template_variable=invalid.html",
                headers=headers,
            )
            assert response.status_code == 400
            assert response.json.get("message") == "Template variables not found!"

    def test_render_template_without_authentication(self, app, client):
        """Assert that API /render when passed without auth token should return error."""
        with app.app_context():
            response = client.get(
                "/form/624d71460d7e747ab1b85d73/submission/635f97be1b21a07fc44e05e2/render"
            )
            assert response.status_code == 401
