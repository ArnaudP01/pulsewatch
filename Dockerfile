# syntax=docker/dockerfile:1

# ---- builder: create a venv holding the package + its dependencies ----
FROM python:3.12-slim AS builder
ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m venv /opt/venv \
 && /opt/venv/bin/python -m pip install --upgrade pip \
 && /opt/venv/bin/python -m pip install .

# ---- runtime: slim image carrying only the venv (no build toolchain) ----
FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH"
LABEL org.opencontainers.image.source="https://github.com/ArnaudP01/pulsewatch"

COPY --from=builder /opt/venv /opt/venv

RUN useradd --create-home --uid 1001 pulsewatch
USER pulsewatch
WORKDIR /app

# Ship a working default config; override at runtime via a volume.
COPY --chown=pulsewatch:pulsewatch config.example.yaml ./config.yaml

# Absolute path: exec-form ENTRYPOINT does not consult $PATH.
ENTRYPOINT ["/opt/venv/bin/pulsewatch"]
CMD ["run", "--config", "config.yaml"]
