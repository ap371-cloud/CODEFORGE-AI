FROM python:3.12-slim
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates less && rm -rf /var/lib/apt/lists/*
RUN git clone --quiet https://github.com/pallets/click /workspace/repo && git -C /workspace/repo checkout --quiet --detach 7944461a80b780d060899c8835acab3c273a04a6
RUN python -m pip install --no-cache-dir pytest==9.0.2
WORKDIR /workspace/repo
