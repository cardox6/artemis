# Run Artemis and its tests on Windows (chDB needs Linux). Build: docker build -t artemis-app tools/app-docker
FROM python:3.13-slim
RUN pip install --no-cache-dir chdb defusedxml==0.7.1 pytest telethon==1.45.0
# Run as an unprivileged user, not root (Aikido: containers should not run as root)
RUN useradd --create-home --uid 10001 app
USER app
ENV PYTHONUTF8=1 ARTEMIS_MODEL_URL=http://host.docker.internal:8090
WORKDIR /work
