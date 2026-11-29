FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends curl ca-certificates git python3 && rm -rf /var/lib/apt/lists/*
# Run as an unprivileged user, not root (Aikido: containers should not run as root).
# The two folders exist before the volumes mount there, so new volumes are owned by this user.
RUN useradd --create-home --uid 10001 distil && mkdir -p /home/distil/.config/distillabs /home/distil/.agents /work && chown -R distil:distil /home/distil /work
USER distil
ENV PATH="/home/distil/.local/bin:${PATH}" SHELL=/bin/bash
# install.sh was fetched from https://cli-assets.distillabs.ai/install.sh and reviewed before use
COPY --chown=distil:distil install.sh /tmp/install.sh
RUN bash /tmp/install.sh && rm /tmp/install.sh && distil --version
WORKDIR /work
