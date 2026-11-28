FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends curl ca-certificates git python3 && rm -rf /var/lib/apt/lists/*
ENV PATH="/root/.local/bin:${PATH}" SHELL=/bin/bash
# install.sh was fetched from https://cli-assets.distillabs.ai/install.sh and reviewed before use
COPY install.sh /tmp/install.sh
RUN bash /tmp/install.sh && rm /tmp/install.sh && distil --version
WORKDIR /work