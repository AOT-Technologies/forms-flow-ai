# SPDX-FileCopyrightText: 2026 AOT Technologies
#
# SPDX-License-Identifier: Apache-2.0

# Builds formsflow.ai for Anthropic's OSS Scanner (https://github.com/anthropics/oss-scanner).
# Build context: the repository root. The scan runs offline, so every dependency is fetched here.
# This image is only for security scanning. Do not deploy it.

FROM maven:3.9.11-eclipse-temurin-17 AS java
FROM node:24.21.0-trixie-slim AS node

FROM python:3.13.16-slim-trixie

ENV DEBIAN_FRONTEND=noninteractive \
    JAVA_HOME=/opt/java/openjdk \
    VENVS=/opt/venvs \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PATH=/opt/java/openjdk/bin:/opt/maven/bin:/usr/local/bin:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin

# Chromium renders PDFs in forms-flow-documents. PostgreSQL backs the forms-flow-api tests.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
         bash ca-certificates chromium chromium-driver curl fonts-liberation git postgresql procps \
    && ln -fs /usr/bin/chromedriver /usr/local/bin/chromedriver \
    && rm -rf /var/lib/apt/lists/*

# Same JDK, Maven and Node.js versions as the service Dockerfiles and CI.
COPY --from=java /opt/java/openjdk /opt/java/openjdk
COPY --from=java /usr/share/maven /opt/maven
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && java -version && mvn -version && node --version && npm --version

# Scanner contract: the whole checkout lives inside the image, at /src.
# Dockerfile.dockerignore keeps local secrets and build output out of it.
COPY . /src
WORKDIR /src

# The test run shows that the image works. A failing test must not fail the build.
RUN bash .oss-scanner/build.sh python \
    && bash .oss-scanner/build.sh bpm \
    && bash .oss-scanner/build.sh web \
    && { bash .oss-scanner/run-tests.sh all || echo "WARNING: some tests reported failures"; }

# The scanner switches back to root itself. To run the tests by hand, use "docker run --user root":
# they write to /src and start PostgreSQL.
USER nobody
