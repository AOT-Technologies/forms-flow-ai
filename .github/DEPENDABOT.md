# Dependabot runbook

**One patch PR a week, one minor/major PR a month, security fixes as they come.**
Every Monday Dependabot opens **one** pull request with every patch update in
the repository: npm, Python, Java, Dockerfiles, compose files and GitHub
Actions together. On the 1st of each month it opens **one** pull request with
every minor and major update. A security fix is raised as soon as an alert has
a fix and is merged before anything else. There are no per-service pull
requests and no single-dependency version pull requests.

The layout is the same as in forms-flow-ai-ee. The differences are listed in
"Differences from forms-flow-ai-ee" at the end.

## Review tiers

| Badge in title | Label | What it is | Routine |
|---|---|---|---|
| `[🔒 SECURITY]` | `deps: security 🔒` | Dependabot security updates (`security-fixes` group), one pull request per ecosystem where Dependabot allows it. Raised when an alert has a fix, not on a schedule. | Priority over everything else. Checks green → merge → `@dependabot recreate` on the weekly or monthly PR if it now conflicts. |
| `[✅ PATCH-ONLY]` | `deps: patch ✅ one-pass review` | The **one** weekly pull request: `Bump the "patch-only-safe" group with N updates across multiple ecosystems`. Every Monday. | Checks green → manifests/lockfiles-only diff → merge. One pass. |
| `[🟡 MINOR]` / `[🔴 MAJOR]` | `deps: minor 🟡` / `deps: major 🔴 breaking-risk` | The **one** monthly pull request: `Bump the "minor-and-major" group ...`, badged by its highest bump. | Review entry by entry. Not ready for one entry? Hold it back (see "Holding one update back"). |

Every PR also gets one comment that is kept up to date in place (badge, group,
metadata, tier checklist); the PR body is left to the PR Review Agent. Labels,
badges, comment and opt-in auto-merge: `.github/workflows/dependabot-triage.yml`.
Schedule, grouping, cooldown, ignores: `.github/dependabot.yml`.

A bump type that Dependabot reports always wins over the name of the pull
request: if the weekly pull request ever carries a minor or major update, it is
badged `[🟡 MINOR]` or `[🔴 MAJOR]`, not `[✅ PATCH-ONLY]`.

## Cadence

| When | What |
|---|---|
| Any time, as soon as an alert has a fix | Security fixes. Schedule and cooldown do not apply. |
| Monday 09:00 IST | The weekly patch pull request (whole repository) |
| 1st of every month, 09:00 IST | The monthly minor/major pull request (whole repository) |
| Monday 09:00 IST (03:30 UTC) | `Dependency Vulnerability Scan`: full OSV scan of the repository |
| Every push to `develop` | `trivy-scanning`: repository scan and image scans, results in the Security tab |

Dependabot also runs once when `dependabot.yml` changes, so expect the two pull
requests to be rebuilt right after a change to that file is merged.

To refresh on demand: **Insights → Dependency graph → Dependabot → Check for
updates**. Config errors show on the same page.

## How the config is built

`dependabot.yml` has two **multi-ecosystem groups**, `patch-only-safe` (weekly)
and `minor-and-major` (monthly). Each is one pull request. Every `updates`
entry names the group it feeds.

An entry cannot say "patch only" by itself, so every ecosystem has two entries
over the same folders: one for the weekly group that ignores minor and major
updates, and one for the monthly group that ignores patch updates. Updates that
are not plain patch, minor or major (a fourth version digit, a pre-release
becoming the release, a changed version range) land in the weekly pull request.

A third set of entries at the top of the file serves **security updates only**
(`open-pull-requests-limit: 0`, group `security-fixes`), one per ecosystem over
all its folders. Security updates are not part of a multi-ecosystem group.

## Cooldown (supply-chain guard)

A release is not proposed until it has been public for:

| Bump | Days |
|---|---|
| patch | 7 |
| minor | 14 |
| major | 30 |

That is for npm, pip and maven. Docker, compose files and GitHub Actions wait 7
days flat (their tags are not SemVer for Dependabot). Security updates ignore
cooldown.

## Before you merge

1. **Wait for the checks.** The weekly and monthly pull requests touch many
   services, so they start many checks, and those can sit in the queue for a
   while. A pull request with no finished checks has not been built.
2. **Merge the security PR first.** Afterwards the weekly or monthly pull
   request may conflict: comment `@dependabot recreate` on it.
3. **Build what CI does not.** These folders have no PR CI, so build or run
   them locally when the pull request touches them:
   - `forms-flow-web-root-config`: `npm ci && npm run build`, or build its image;
   - `forms-flow-data-analysis-api` and `jobs/sentiment-analysis`: build the
     image (`docker build .`);
   - `forms-flow-idm/keycloak` (image and the two extensions): build the image,
     which also builds the extensions with Maven;
   - `forms-flow-idm/migration`: run the migration scripts against a test realm.

   Docker base-image bumps are only built by the service CI of
   forms-flow-web, -api, -documents, -data-layer and -bpm.
4. **Read the lockfile diff for build tools.** A patch-only update can still
   bring in a major version of a build tool through the lockfile, and a docker
   tag bump that Dependabot calls "patch" can jump a toolchain.
5. **One failing service blocks the whole pull request.** Hold that update
   back (next section) rather than merging around it.
6. **Alert on a nested dependency.** GitHub's tip to "add it to dependencies"
   often does not fix it, because the parent package keeps its own old copy.
   Use Dependabot's PR, or an override (npm `overrides`, Maven
   `dependencyManagement`). Also check whether the package ships in the
   runtime image at all: a build-only package does not.

## Holding one update back

The weekly and monthly pull requests are all-or-nothing. To leave one update
out, comment on the pull request:

```text
@dependabot ignore <dependency> patch version
@dependabot ignore <dependency> minor version
@dependabot ignore <dependency> major version
```

Dependabot remembers it and rebuilds the pull request without that update.
`@dependabot unignore <dependency>` reverses it and
`@dependabot show <dependency> ignore conditions` lists what is held back. If
Dependabot does not accept the command on one of these pull requests, add the
dependency to the frozen list of the monthly entry in `dependabot.yml` instead
(see "Policy-frozen dependencies").

Other commands: `@dependabot rebase`, `@dependabot recreate` (the fix when the
pull request has drifted or conflicts after other merges).

## What is covered

| Ecosystem | Folders | PR checks |
|---|---|---|
| npm | `/forms-flow-web`, `/forms-flow-web/scripts`, `/forms-flow-web-root-config` | CI - Web (root-config: none, build locally) |
| pip | `/forms-flow-api`, `/forms-flow-api-utils`, `/forms-flow-documents`, `/forms-flow-data-layer`, `/forms-flow-data-analysis-api` (+ `/model_training`), `/jobs/sentiment-analysis`, `/forms-flow-idm/migration` | CI - API, CI - Documents API, CI - Data Layer. api-utils, data-analysis-api, sentiment-analysis and idm migration: none |
| maven | `/forms-flow-bpm` (parent + modules), `/forms-flow-idm/keycloak/{idp-selector,tenant-registration}` | CI - BPM (Keycloak extensions: none) |
| docker | the 9 `Dockerfile` folders | the service CI build job where there is one |
| docker-compose | the 13 folders with a third-party image in a compose file | the service CI of the folders touched, if any |
| github-actions | `/` (the workflows) | none beyond the scan below |

`Dependency Vulnerability Scan` (`scan-pr / osv-scan`) runs on every PR to
`develop`, `master` and `release/**` regardless of path, so no Dependabot PR is
check-less. Service CI is path-filtered: a workflow runs only for its own
service folder. The weekly and monthly pull requests touch most services, so
most service CI runs on them.

`forms-flow-api-utils` is installed by api, documents and data-analysis-api
from git, so a bump of its own pins is only picked up by those services after
it is merged. It has no CI of its own: the API, documents and data-analysis CI
on a later pull request is what tests it.

### Not covered

Dependabot cannot read these, so check them by hand:

- **Image and tool versions that are not on a `FROM` line.** `ARG
  GOCROND_VERSION` in `jobs/sentiment-analysis/Dockerfile`, and anything
  downloaded by URL in a Dockerfile.
- **Our own `formsflow/*` images in the compose files** (forms-flow-forms,
  redash). Their tags belong to the release process.
- **`latest` tags** (`postgres:latest` in some compose files). There is no
  version to compare, so Dependabot never proposes an update.
- **Runtime versions:** `node-version` / `java-version` / `python-version` in
  the workflows, the Trivy version in `trivy-scan.yml`.
- **The unpinned `requirements/*.txt` input lists.** Only the pinned
  `requirements.txt` next to them is bumped.

## Setup (once, by a repo admin)

1. Merge the config to `develop` (Dependabot reads it from the default
   branch). Then open **Insights → Dependency graph → Dependabot** and check
   for config errors. An error there means no version update runs until it is
   fixed.
2. Actions → **Dependabot Triage** → **Run workflow**. This creates the four
   tier labels and the labels named in `dependabot.yml` (`dependencies`,
   `javascript`, `python`, `java`, `docker`, `github_actions`). Dependabot
   never creates labels itself and silently skips the ones that are missing.
   `docker` and `github_actions` do not exist in this repository yet.
3. Settings → Code security: keep **Dependabot alerts** and **Dependabot
   security updates** enabled.
4. Optional: make `scan-pr / osv-scan` a required status check on `develop`.
5. Optional patch auto-merge. **Only with branch protection on `develop`.**
   Without required checks, `gh pr merge --auto` merges at once instead of
   waiting, so do not set the variable on a repo without branch protection.
   Needs: **Allow auto-merge** + required checks + repo variable
   `DEPENDABOT_AUTOMERGE_PATCH=true`. Until the variable exists, nothing merges
   on its own. It would merge the whole weekly pull request, so think twice.

## Policy-frozen dependencies

Never in the monthly pull request as a major (React: nor as a minor). These
dependency-name ignores live in the **monthly** entries only (the weekly
entries already ignore every minor and major). npm, pip and maven have one
monthly entry per list, because the lists differ per service. To plan an
upgrade, delete the `ignore` entry on a branch and run **Check for updates**.

- **web**: `react`, `react-dom`, `react-scripts`, `@craco/craco`,
  `craco-plugin-single-spa-app-aot`, `single-spa*`, `@babel/*`, `sass`,
  `@aot-technologies/*`, `@formio/*`, `bpmn-js*`, `dmn-js*`, `diagram-js`,
  `@bpmn-io/*`, `react-router-dom`, `react-query`, `keycloak-js`,
  `@reduxjs/toolkit`, `redux`, `react-bootstrap`, `i18next`, `react-i18next`
- **root-config**: `webpack*`, `*-webpack-plugin`, `single-spa*`, `@babel/*`,
  `eslint*`, `prettier`, `pretty-quick`
- **api, api-utils, documents**: `flask`, `werkzeug`, `sqlalchemy`,
  `marshmallow`
- **data-layer**: `sqlalchemy`, `fastapi`, `starlette`, `pydantic`
- **data-analysis-api, model_training, sentiment-analysis**: `flask`,
  `werkzeug`, `sqlalchemy`, `marshmallow`, `torch`, `transformers`
- **idm migration**: nothing
- **bpm**: `org.springframework*`, `org.camunda*`, `org.keycloak*`,
  `jakarta.*`, `org.hibernate*`. **idm keycloak**: `org.keycloak*`
- **docker**: nothing. Base-image majors arrive in the monthly pull request.
  forms-flow-data-analysis-api stays on python 3.11 on purpose.
- **docker-compose**: nothing by name, but only the images in the entry's
  `allow` list are updated. A database major (mongo, postgres, redis) is a
  data migration: hold it back. The `quay.io/keycloak/keycloak:14.0.0` images
  in the `tests/docker` folders are test mocks: hold back their majors too.

## Gotchas

- **Rules for an entry with `multi-ecosystem-group`.** `patterns` is required
  (`["*"]` means everything). `schedule`, `target-branch`,
  `pull-request-branch-name`, `commit-message` and `milestone` belong to the
  group, not to the entry: putting one on the entry is a config error, and
  then no version update runs. Labels on the entry are added to the group's.
- **`ignore` by `update-types`** is what splits weekly from monthly. It
  affects version updates only: a security fix that needs a minor or major
  bump still arrives.
- **Security fixes are grouped by the first block of entries.** If one arrives
  as a pull request of its own instead (branch name starting with
  `dependabot/patch_only_safe-` or `dependabot/minor_and_major-`, title naming
  a single package), Dependabot has taken it through a multi-ecosystem entry.
  It is still a security fix: merge it first. The badge then follows its bump
  type, not `[🔒 SECURITY]`.
- **Big pull requests.** `dependabot/fetch-metadata` fails on 60+ updates. The
  triage workflow then takes the group from the branch name
  (`dependabot/patch_only_safe-<hash>`, `dependabot/minor_and_major-<hash>`),
  shows a warning on the run and a note in the PR comment. The monthly pull
  request with no metadata is badged `[🔴 MAJOR]`. A pull request badged from
  its branch name is never auto-merged.
- **Monthly badge.** One major among many minors makes the whole pull request
  `[🔴 MAJOR]`; hold that update back and it comes back `[🟡 MINOR]`.
- **Secrets.** Dependabot-triggered runs cannot read Actions secrets, so the
  API and documents CI run without `JWT_OIDC_TEST_PRIVATE_KEY_PEM`, like fork
  PRs do. The triage workflow uses only `GITHUB_TOKEN`; keep it that way.
- **Labels.** Unknown labels in `dependabot.yml` are silently ignored. The
  triage workflow creates the ones it and `dependabot.yml` use.
- **A new service** needs its folder added to the weekly, the monthly and (for
  npm, pip, maven) the security entry of its ecosystem in `dependabot.yml`,
  or it is never updated. Give its CI workflow a `paths:` filter for its own
  folder, so it does not run for other services.
- **A new third-party image in a compose file** must be added to the `allow`
  list of both docker-compose entries (and its folder to `directories:`), or
  it is never updated.
- **Editing the workflow shell code.** Reviewers check SonarCloud rules: every
  script starts with `set -euo pipefail`, every `case` has a `*)` branch, and
  function arguments go into `local` variables.

## Differences from forms-flow-ai-ee

| | forms-flow-ai-ee | forms-flow-ai (this repo) |
|---|---|---|
| Python ecosystem | `uv` (`pyproject.toml` + `uv.lock`) | `pip` (pinned `requirements.txt`) |
| Re-lock workflow | `dependabot-relock.yml` for api-utils and the Camunda adapter | not needed: no lockfile spans folders |
| Image build + scan on PRs | `docker-image-scan.yml` (`scan-result`) | none; `trivy-scanning` scans images on push to `develop` |
| Services | adds ai-assistant, mcp, process-gateway, objectstore, envoy, universal-login | adds data-analysis-api, model_training, jobs/sentiment-analysis |
| Local GitHub actions | `.github/actions/*` covered | none |
