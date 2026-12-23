<!--
SPDX-FileCopyrightText: 2026 AOT Technologies

SPDX-License-Identifier: Apache-2.0
-->

# formsflow.ai threat model

## What this project does

formsflow.ai is a self-hosted platform for building forms, routing submissions through workflows, and
reviewing tasks. Government and enterprise teams use it, and submissions can hold personal or confidential
data. It combines our own services with Form.io, Camunda, Keycloak and Redash.

| Component | What it is |
|---|---|
| `forms-flow-api` | Flask REST API for forms, applications, drafts, tasks, filters, roles, users and form embedding. Uses PostgreSQL. |
| `forms-flow-bpm` | Spring Boot service embedding Camunda 7, with our REST extensions, listeners and Keycloak integration. |
| `forms-flow-documents` | Flask service that renders submissions to HTML and prints them to PDF with headless Chromium. |
| `forms-flow-data-layer` | FastAPI GraphQL service that reads submissions across the Form.io, web API and Camunda databases. |
| `forms-flow-api-utils` | Shared Python library: authentication, roles, caching, Form.io client and PDF helpers. |
| `forms-flow-web`, `forms-flow-web-root-config` | React single-spa front end. |

Keycloak issues the JWTs. Each service validates them and enforces roles itself.

## Who the attacker is

In priority order:

1. **An unauthenticated network client.** They may reach only health and checkpoint endpoints, API documentation,
   the `/public` endpoints of `forms-flow-api`, and forms explicitly published as anonymous.
2. **An authenticated low-privilege user**, such as someone with only `create_submissions`, trying to read or change
   other people's submissions, drafts, tasks, history or filters, or to gain more roles.
3. **A user of one tenant** trying to reach another tenant's data when `MULTI_TENANCY_ENABLED` is true.
4. **A malicious submitter** whose form data is later viewed by a reviewer, rendered to PDF or passed to a workflow.
5. **A malicious web page** attacking a logged-in user, or a site embedding a form.

## Where untrusted input enters

- HTTP requests to `forms-flow-api/src/formsflow_api/resources/`. `public_endpoints.py` needs no login, and
  `form_embed.py` also accepts a separate HS256 embed token.
- Form definitions and form files imported through `import_support.py`.
- Submission data, including every field name and value, wherever it is stored, displayed or processed.
- `template` and `templateVars` sent to the PDF export endpoint in `forms-flow-documents`. The caller supplies a Jinja
  template, which must stay inside the sandbox in `utils/sandbox.py`.
- GraphQL arguments to `forms-flow-data-layer`, especially `filters`, `sort_by` and `selected_form_fields`.
- REST calls to `/engine-rest-ext/**` and `/engine-rest/**`, and the `/forms-flow-bpm-socket` WebSocket, in `forms-flow-bpm`.
- JWT claims such as `tenantKey`, `roles` and `groups` are trustworthy only after the signature, issuer and audience
  have been verified.

## Security boundaries that must hold

- **Authentication:** no protected endpoint works without a valid token. Forged, expired or wrong-audience tokens fail.
- **Roles:** each endpoint enforces the roles it declares (`forms-flow-api-utils/src/formsflow_api_utils/utils/permissions.py`).
  Hiding something in the web app is not access control, so check the service.
- **Per-resource access:** a role alone does not grant every form, submission or task. The `Authorization` records decide.
  The designer of a form decides who can view it, and may exclude administrators.
- **Tenant isolation:** no read or write crosses tenants in any service.
- **PDF rendering:** templates and submissions must not run code on the server, read server files, reach internal hosts,
  or cause the user's token to be sent to an untrusted host.
- **Secrets:** service credentials and tokens must not appear in responses, logs or rendered documents.

## Components that matter most

- **Highest:** `forms-flow-api`, `forms-flow-api-utils`, `forms-flow-bpm/forms-flow-bpm-camunda`,
  `forms-flow-documents`, `forms-flow-data-layer`.
- **Medium:** `forms-flow-web`, `forms-flow-web-root-config`, the realm configuration in `forms-flow-idm`, and the default
  deployment configuration in `deployment/`.
- **Lower:** `forms-flow-data-analysis-api` and `jobs/`. Their dependencies are not installed in this image.

## Out of scope

- Vulnerabilities inside Form.io, Camunda, Keycloak, Redash or other third-party code, unless formsflow.ai uses it in a
  way that creates the problem. Please do not report outdated dependencies on their own.
- Actions by trusted operators who control the server, its environment variables or its databases.
- Workflow authors with `manage_advance_workflows` running scripts or connectors in a process they deploy. That is a
  Camunda feature. Someone *without* that role deploying a process is in scope.
- Test code and fixtures, including the RSA test key in `TestConfig`, and placeholder values such as `changeme` in
  `sample.env` files. A secret that production code silently falls back to *is* in scope.
- The micro front-end modules, which live in another repository.
- Anything under `.oss-scanner/`, which exists only for this scan.

## How to exercise it

The checkout is at `/src`. Python environments are in `/opt/venvs/{api,documents,data-layer}` and use the
`forms-flow-api-utils` code from this checkout. There is no network.

```
.oss-scanner/run-tests.sh api          # also: utils, documents, data-layer, bpm, web, all
.oss-scanner/run-tests.sh api tests/unit/api/test_theme.py
```

- The API tests start a local PostgreSQL, and **drop and recreate the `public` schema** of its `postgres` database.
- Keycloak, Form.io, Camunda and Redash are not running. In the API and documents suites, tests that call them fail with
  connection errors or 4xx/5xx responses. Mock those calls when writing a reproducer.
- Some `forms-flow-web` unit tests already fail on this branch. A failing test is not a finding.
- To call an API endpoint without Keycloak, follow the pytest fixtures in `forms-flow-api/tests/conftest.py`: they give you
  a Flask test client, and `get_token` from `formsflow_api_utils.utils` creates a token with the roles you choose.
- Chromium and ChromeDriver are installed for PDF rendering.

## How we rate severity

- **Critical:** without logging in, running code on a server, bypassing authentication, or reading or changing submissions
  in bulk; any user running code on a server.
- **High:** one tenant reaching another's data; a low-privilege user gaining administrative roles; reading or changing
  other users' submissions or tasks; SQL or NoSQL injection by a logged-in user; stored XSS that runs in a reviewer's or
  administrator's session; SSRF that returns internal data; leaking another user's token.
- **Medium:** reflected XSS; stored XSS that affects only its author's own role level; CSRF that changes data; SSRF without
  a readable response; limited disclosure of form or user metadata; one cheap request that takes a service down.
- **Low:** missing hardening headers, verbose errors without secrets, and denial of service that needs heavy traffic.

Lower the rating by one level if the issue needs a non-default setting. Do not lower it for multi-tenancy, which is a
supported deployment. Report one finding per root cause and list every affected endpoint in it.
