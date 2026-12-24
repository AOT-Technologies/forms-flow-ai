#Author: Kurian Benoy
FROM python:3.13.16-slim-trixie

# set label for image
LABEL Name="formsflow"

WORKDIR /forms-flow-api/app

# install curl, gnupg2 and unzip
RUN  apt-get update \
  && apt-get upgrade -y \
  && apt-get install -y git

COPY requirements.txt .
ENV PATH=/venv/bin:$PATH

RUN : \
    && python3 -m venv /venv \
    && pip install --upgrade pip \
    && pip install -r requirements.txt 

ADD . /forms-flow-api/app
RUN pip install -e . \
    && pip uninstall ecdsa pip -y \
    && /usr/local/bin/python3 -m pip uninstall -y pip \
    && apt-get purge -y --auto-remove git \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*


EXPOSE 5000
COPY wait-for-service.sh /wait-for-service.sh
RUN chmod a+rx /wait-for-service.sh
RUN chmod u+x ./entrypoint.sh
# Run as an unprivileged user (uid 1000, group 0 so OpenShift's arbitrary
# UIDs can also write to the app directory).
RUN useradd --uid 1000 --gid 0 --create-home --shell /usr/sbin/nologin formsflow \
    && chown -R 1000:0 /forms-flow-api/app \
    && chmod -R g=u /forms-flow-api/app
USER 1000
ENTRYPOINT ["/bin/sh", "entrypoint.sh"]
