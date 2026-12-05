FROM python:3.12-slim
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates less && rm -rf /var/lib/apt/lists/*
RUN git clone --quiet https://github.com/pallets/click /workspace/repo && git -C /workspace/repo checkout --quiet --detach ac0e297ec2d7d78455a7d18ce306996e668c4a85
RUN python -m pip install --no-cache-dir pytest==9.0.2
WORKDIR /workspace/repo
