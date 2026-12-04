"""API endpoints for managing application resource."""

from http import HTTPStatus

from flask import g, request
from flask_restx import Namespace, Resource, fields
from formsflow_api_utils.exceptions import BusinessException
from formsflow_api_utils.utils import (
    ANALYZE_SUBMISSIONS_VIEW_HISTORY,
    MANAGE_TASKS,
    REVIEWER_VIEW_HISTORY,
    SUBMISSION_VIEW_HISTORY,
    auth,
    cors_preflight,
    profiletime,
)

from formsflow_api.constants import BusinessErrorCode
from formsflow_api.models import Application
from formsflow_api.schemas import ApplicationHistorySchema
from formsflow_api.services import ApplicationHistoryService

SERVICE_ACCOUNT_PREFIX = "service-account-"


def is_service_account(token_info: dict) -> bool:
    """Return True for a Keycloak client-credentials (service account) token.

    Keycloak names service-account users ``service-account-<client>`` and adds
    the client id as a session-note claim (``clientId`` in the formsflow realm,
    ``client_id`` in newer Keycloak defaults), which user logins do not carry.
    """
    username = token_info.get("preferred_username") or ""
    client_id = token_info.get("client_id") or token_info.get("clientId")
    return username.startswith(SERVICE_ACCOUNT_PREFIX) and bool(client_id)


def resolve_submitted_by(dict_data: dict, application_id: int) -> None:
    """Authorize the history write and set who performed the action.

    The workflow engine (a service account) records actions on behalf of the
    acting user, so its ``submittedBy`` is kept. Any other caller needs
    ``manage_tasks``, can only write to an application of their own tenant,
    and is always recorded as themselves.
    """
    token_info = g.token_info or {}
    if is_service_account(token_info):
        return
    if not auth.has_any_role([MANAGE_TASKS]):
        raise BusinessException(BusinessErrorCode.PERMISSION_DENIED)
    username = token_info.get("preferred_username")
    # Tenant-scoped lookup; drafts are only visible to their creator.
    if not Application.find_by_id(application_id=application_id, user_id=username):
        raise BusinessException(BusinessErrorCode.APPLICATION_ID_NOT_FOUND)
    dict_data["submitted_by"] = username


# keeping the base path same for application history and application/
API = Namespace("Application", description="Application")
application_history_model = API.model(
    "ApplicationHistory",
    {
        "applicationStatus": fields.String(),
        "created": fields.String(),
        "formId": fields.String(),
        "formUrl": fields.String(),
        "submissionId": fields.String(),
        "submittedBy": fields.String(),
        "color": fields.String(),
        "percentage": fields.Float(),
    },
)

application_history_list_model = API.model(
    "ApplicationHistoryList",
    {
        "applications": fields.List(
            fields.Nested(application_history_model, description="Application History")
        )
    },
)

application_history_create_model = API.model(
    "ApplicationHistoryCreate",
    {
        "applicationStatus": fields.String(),
        "formUrl": fields.String(),
        "submittedBy": fields.String(),
    },
)


@cors_preflight("GET,OPTIONS")
@API.route("/<int:application_id>/history", methods=["GET", "POST", "OPTIONS"])
class ApplicationHistoryResource(Resource):
    """Resource for managing state."""

    @staticmethod
    @auth.has_one_of_roles(
        [
            SUBMISSION_VIEW_HISTORY,
            REVIEWER_VIEW_HISTORY,
            ANALYZE_SUBMISSIONS_VIEW_HISTORY,
        ]
    )
    @profiletime
    @API.response(200, "OK:- Successful request.", model=application_history_list_model)
    @API.response(
        400,
        "BAD_REQUEST:- Invalid request.",
    )
    @API.response(
        401,
        "UNAUTHORIZED:- Authorization header not provided or an invalid token passed.",
    )
    def get(application_id):
        """Retrieve the history of an application based on the application ID."""
        return (
            (
                {
                    "applications": ApplicationHistoryService.get_application_history(
                        application_id=application_id
                    )
                }
            ),
            HTTPStatus.OK,
        )

    @staticmethod
    @auth.require
    @profiletime
    @API.doc(body=application_history_create_model)
    @API.response(201, "CREATED:- Successful request.", model=application_history_model)
    @API.response(
        400,
        "BAD_REQUEST:- Invalid request.",
    )
    @API.response(
        401,
        "UNAUTHORIZED:- Authorization header not provided or an invalid token passed.",
    )
    @API.response(403, "FORBIDDEN:- Permission denied")
    def post(application_id):
        """Create a new application history entry from the request body.

        Allowed for the workflow engine's service account, or for users with
        manage_tasks (recorded as the calling user).
        """
        application_history_json = request.get_json()

        application_history_schema = ApplicationHistorySchema()
        dict_data = application_history_schema.load(application_history_json)
        resolve_submitted_by(dict_data, application_id)
        dict_data["application_id"] = application_id
        application_history = ApplicationHistoryService.create_application_history(
            data=dict_data, application_id=application_id
        )

        response, status = (
            application_history_schema.dump(application_history),
            HTTPStatus.CREATED,
        )
        return response, status
