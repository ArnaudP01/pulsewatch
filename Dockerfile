# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install the package itself.
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

# Run the long-running monitor as a non-root user.
RUN useradd --create-home --uid 1001 pulsewatch
USER pulsewatch

# Ship a working default config; override at runtime via a volume.
COPY --chown=pulsewatch:pulsewatch config.example.yaml ./config.yaml

ENTRYPOINT ["pulsewatch"]
CMD ["run", "--config", "config.yaml"]
