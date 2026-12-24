"""Test suite for pdf service module."""
from unittest.mock import MagicMock, patch

import pytest  # noqa
import requests
from formsflow_api_utils.exceptions import BusinessException

from formsflow_documents.services import PDFService
from tests.conftest import USER_FORMIO_TOKEN
from tests.utilities import get_test_template


class TestPDFService:
    """Tests suite for PDFService class."""

    template = get_test_template()

    def test_get_render_data_without_template_and_template_variable(
        self, app, mock_redis_client, mock_user_formio_token
    ):
        """Test get_render_data method for the request without template and template variable."""
        with app.app_context():
            service = PDFService(form_id="1234", submission_id="1234567")
            render_data = service.get_render_data(
                use_template=False,
                template_variable_name=False,
                token="__dummy_token__",
            )
            assert "form" in render_data
            assert "base_url" in render_data["form"]
            assert "project_url" in render_data["form"]
            assert "form_url" in render_data["form"]
            assert render_data["form"]["token"] == USER_FORMIO_TOKEN
            assert "submission_data" in render_data["form"]
            assert "form_adapter" in render_data["form"]

    def test_get_render_data_with_template_and_template_variable(self, app):
        """Test get_render_data method for the request with template and template variables."""
        with app.app_context():
            service = PDFService(form_id="1234", submission_id="1234567")
            template_vars = {"templateVars": {"invoiceNumber": 123456}}
            (template_name, template_var_name) = service.create_template(
                template=self.template, template_var=template_vars
            )
            render_data = service.get_render_data(
                use_template=True,
                template_variable_name=template_var_name,
                token="__dummy_token__",
            )
            assert render_data == template_vars
            service.delete_template(template_name)
            service.delete_template(template_var_name)

    def test_get_render_data_with_template_and_without_template_variable(self, app, mock_redis_client):
        """Test get_render_data method for the request with template and without template variable."""
        with app.app_context():
            service = PDFService(form_id="1234", submission_id="1234567")
            (template_name, template_var_name) = service.create_template(
                template=self.template, template_var=None
            )
            assert template_var_name is None
            render_data = service.get_render_data(
                use_template=True,
                template_variable_name=template_var_name,
                token="__dummy_token__",
            )
            assert "form" in render_data
            render_data = render_data["form"]
            assert "form" in render_data
            assert "data" in render_data
            service.delete_template(template_name)

    def test_delete_template_invalid_case(self, app):
        """Tests the delete_template method raise no exception."""
        with app.app_context():
            service = PDFService(form_id="1234", submission_id="1234567")
            try:
                service.delete_template("__invalid")
            except BaseException as err:
                assert False, f"raised Exception {err}"

    def test_get_user_formio_token(self, app):
        """The user's token is taken from forms-flow-api /formio/roles."""
        with app.app_context():
            response = MagicMock(status_code=200, headers={"x-jwt-token": "abc"})
            with patch(
                "formsflow_documents.services.pdf.requests.get", return_value=response
            ) as mock_get:
                assert PDFService.get_user_formio_token("Bearer user") == "abc"
                url = mock_get.call_args.args[0]
                assert url.endswith("/formio/roles")
                assert mock_get.call_args.kwargs["headers"] == {
                    "Authorization": "Bearer user"
                }

    @pytest.mark.parametrize(
        "response",
        [
            MagicMock(status_code=401, headers={}),
            MagicMock(status_code=200, headers={}),
        ],
    )
    def test_get_user_formio_token_failure(self, app, response):
        """No token (or an error response) never falls back to the service token."""
        with app.app_context(), patch(
            "formsflow_documents.services.pdf.requests.get", return_value=response
        ), pytest.raises(BusinessException):
            PDFService.get_user_formio_token("Bearer user")

    def test_get_user_formio_token_connection_error(self, app):
        """Connection errors raise a business error."""
        with app.app_context(), patch(
            "formsflow_documents.services.pdf.requests.get",
            side_effect=requests.ConnectionError("down"),
        ), pytest.raises(BusinessException):
            PDFService.get_user_formio_token("Bearer user")
