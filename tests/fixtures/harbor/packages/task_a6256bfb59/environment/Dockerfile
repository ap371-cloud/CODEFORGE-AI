FROM python:3.12-slim
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates less && rm -rf /var/lib/apt/lists/*
RUN git clone --quiet https://github.com/pallets/click /workspace/repo && git -C /workspace/repo checkout --quiet --detach 61b69e967e525bd502f5bf42def4d551e761fe0e
RUN python -m pip install --no-cache-dir pytest==9.0.2
WORKDIR /workspace/repo
