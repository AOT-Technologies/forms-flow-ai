FROM python:3.13.16-slim-trixie

LABEL project="formsflow-data-layer"

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/venv/bin:$PATH"

WORKDIR /formsflow-data-layer

# Apply OS security patches & clean up. No compiler is needed: every native
# dependency (asyncpg, httptools, orjson, ...) ships a prebuilt wheel.
RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN python3 -m venv /venv && \
    /venv/bin/pip install --upgrade pip && \
    /venv/bin/pip install -r requirements.txt

# Copy app files
COPY src/ ./src
COPY main.py .

# Security: Add non-root user. pip is removed from the venv and the base image
# because it is not needed at runtime and bundles outdated certifi/urllib3/msgpack.
RUN adduser --disabled-password --gecos '' appuser && chown -R appuser /formsflow-data-layer \
      && pip uninstall -y ecdsa pip \
      && /usr/local/bin/python3 -m pip uninstall -y pip
USER appuser

EXPOSE 8000

# Start Uvicorn server with parameterized workers
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port 8000 --no-server-header --workers ${FORMSFLOW_DATA_LAYER_WORKERS:-${FOMRSFLOW_DATA_LAYER_WORKERS:-4}}"]