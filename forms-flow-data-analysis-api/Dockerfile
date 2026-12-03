FROM python:3.11.17-slim-trixie

# set label for image
LABEL Name="formsflow"

WORKDIR /forms-flow-data-analysis-api/app
RUN apt-get update \
  && apt-get upgrade -y \
  && apt-get install -y --no-install-recommends git \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
ENV PATH=/venv/bin:$PATH
# ARG MODEL_ID=Seethal/sentiment_analysis_generic_dataset
ARG MODEL_ID=distilbert-base-uncased-finetuned-sst-2-english

# Create virtual environment and install dependencies with CPU-only torch
RUN python3 -m venv /venv \
    && pip install --no-cache-dir --default-timeout=1000 \
       --extra-index-url https://download.pytorch.org/whl/cpu \
       -r requirements.txt \
    && rm -rf ~/.cache/pip

ADD . /forms-flow-data-analysis-api/app

RUN pip install --no-cache-dir . \
      && pip uninstall -y ecdsa pip \
      && /usr/local/bin/python3 -m pip uninstall -y pip setuptools wheel \
      && apt-get purge -y --auto-remove git \
      && apt-get clean \
      && rm -rf /var/lib/apt/lists/*

# Set HF_HOME to a writable location
ENV HF_HOME=/tmp/huggingface

# Pre-download the model into the cache under HF_HOME
RUN mkdir -p /tmp/huggingface \
 && python3 -c "from transformers import pipeline; pipeline('sentiment-analysis', model='$MODEL_ID', truncation=True)"

RUN chmod -R 777 /tmp/huggingface \
 && mkdir -p /app/model_cache \
 && mkdir -p /forms-flow-data-analysis-api/app/logs \
 && mkdir -p /app/model_cache \
 && chmod -R 777 /app/model_cache \
 && chmod -R 777 /forms-flow-data-analysis-api/app/logs

EXPOSE 5000
RUN chmod u+x ./entrypoint.sh
# Run as an unprivileged user (uid 1000, group 0 so OpenShift's arbitrary
# UIDs can also write to the app directory).
RUN useradd --uid 1000 --gid 0 --create-home --shell /usr/sbin/nologin formsflow \
    && chown -R 1000:0 /forms-flow-data-analysis-api/app \
    && chmod -R g=u /forms-flow-data-analysis-api/app
USER 1000
ENTRYPOINT ["/bin/sh", "entrypoint.sh"]