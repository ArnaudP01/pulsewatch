# 🫀 PulseWatch

> A lightweight, **self-hosted service health monitor** written in Python — HTTP / TCP / system
> checks, webhook alerting and a queryable history, all driven by a simple YAML config.

[![CI](https://github.com/ArnaudP01/pulsewatch/actions/workflows/ci.yml/badge.svg)](https://github.com/ArnaudP01/pulsewatch/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/docker%20image-ghcr.io-blue)](https://github.com/ArnaudP01/pulsewatch/pkgs/container/pulsewatch)

---

## Why

Commercial uptime monitors (Pingdom, UptimeRobot, Better Stack) are great, but when you already
run infrastructure you often want a **tiny, transparent** watcher that lives next to your services,
keeps its own history, and pings **your** alerting channels. PulseWatch is that tool: one binary,
one YAML file, one SQLite file — no database server, no agent, no SaaS account.

It is also a small, deliberately complete example of how to build and ship a Python CLI tool the
"engineering" way: typed dataclasses, layered modules, real tests, linting, Docker and CI.

## Features

- 🌐 **HTTP checks** — status code + latency, with expected-status assertions
- 🔌 **TCP checks** — port reachability with a configurable timeout
- 💾 **System checks** — disk / CPU / memory thresholds via `psutil`
- 🔔 **Webhook alerting** — Slack/Mattermost/Discord-compatible, **de-duplicated** to fire only on
  state transitions (no alert spam)
- 🗄️ **SQLite history** — every check is stored, queryable from the CLI
- ⏱️ **Per-monitor intervals** — each monitor runs on its own schedule
- 🐳 **Docker-ready** — runs as a non-root user, config mounted as a volume
- ✅ **CI on GitHub Actions** — linted with Ruff and tested on Python 3.9 → 3.12

## Architecture

```
 config.yaml ──▶ config.py ──▶ Config (monitors, alerts, settings)
                                   │
            ┌──────────────────────┼──────────────────────┐
            ▼                      ▼                      ▼
        checks.py              storage.py             alerting.py
   (http/tcp/system)        (SQLite history)    (transition engine)
            │                      ▲                      │
            └────────▶ engine.py ◀─┴──────────────────────┘
                     (run_once / run_loop)
                            │
                            ▼
                         cli.py  ──▶  run · once · report · validate
```

Each layer depends only on the one below it, which keeps the modules easy to test in isolation
(`tests/` mocks the network and `psutil` entirely).

## Installation

```bash
git clone https://github.com/ArnaudP01/pulsewatch.git
cd pulsewatch
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

This installs the `pulsewatch` command and the development tooling (`pytest`, `ruff`, `mypy`).

## Quick start

Copy the example config and run a single pass:

```bash
cp config.example.yaml config.yaml
pulsewatch once --config config.yaml
```

You'll get a colourised table of the latest results:

```
 PulseWatch — results
┏━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┓
┃ Monitor    ┃ Type  ┃ Status ┃ Latency ┃ Message          ┃ Timestamp    ┃
┡━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━┩
│ api-health │ http  │  ok    │  142 ms │ status 200       │ 2026-07-06…  │
│ root-disk  │ disk  │  ok    │  -      │ disk 34% used    │ 2026-07-06…  │
└────────────┴───────┴────────┴─────────┴──────────────────┴──────────────┘
Totals: 5 checks (5 ok, 0 failures)
```

> 💡 For a quick local run, **remove the `alerts` block** from `config.yaml` (otherwise it tries
> to POST to the placeholder webhook — harmless, the failures are just logged).

### Commands

| Command | Description |
| --- | --- |
| `pulsewatch run [--config f] [--once]` | Run the monitoring loop (or a single pass with `--once`) |
| `pulsewatch once [--config f]` | Run all checks once and print a report |
| `pulsewatch report [--monitor id] [--limit N]` | Print a status report from stored history |
| `pulsewatch validate [--config f]` | Validate the config without running any checks |
| `pulsewatch --version` | Print the version |

## Configuration

The config is a single YAML file with three sections:

```yaml
settings:
  default_interval: 30      # seconds; overridable per monitor
  default_timeout: 10
  storage: ./pulsewatch.db  # use ":memory:" for an ephemeral DB

alerts:
  webhook:
    url: https://hooks.slack.com/services/...   # your incoming webhook
    on_failure: true
    on_recovery: true

monitors:
  - id: api-health          # unique id (used in alerts & history)
    name: Public API        # human-friendly label
    type: http              # http | tcp | disk | cpu | memory
    target: https://example.com/health
    interval: 30
    timeout: 5
    options:                # type-specific
      expect_status: 200
```

### Monitor types & options

| Type | `target` | `options` |
| --- | --- | --- |
| `http` | URL | `expect_status` (optional expected status code) |
| `tcp` | `host:port` | — |
| `disk` | filesystem path (`/`, `C:\`) | `max_percent` (default `90`) |
| `cpu` | — (system) | `max_percent` (default `90`) |
| `memory` | — (system) | `max_percent` (default `90`) |

## Run as a service (Docker)

```bash
# Put your real config next to the compose file:
cp config.example.yaml config.yaml   # then edit it

docker compose up -d --build
docker compose logs -f
```

The container runs as a non-root user. Mount `config.yaml` to override the built-in config, and the
`pulsewatch-data` volume keeps your SQLite history across restarts.

## 🐳 Published image (GHCR)

Each release publishes an image to the GitHub Container Registry — no build needed:

```bash
# Pull the latest release
docker pull ghcr.io/arnaudp01/pulsewatch:latest

# Run it with your own config (mounted read-only)
docker run --rm \
  -v "$(pwd)/config.yaml:/app/config.yaml:ro" \
  -v pulsewatch-data:/app/data \
  ghcr.io/arnaudp01/pulsewatch:latest
```

Or run a **one-shot** check pass and print the report:

```bash
docker run --rm ghcr.io/arnaudp01/pulsewatch:latest once --config config.yaml
```

## 🚀 Releases

Releases are **fully automated**. Push a version tag and the pipeline does the rest:

```bash
git tag v0.1.0
git push origin v0.1.0
```

The [Release workflow](.github/workflows/release.yml) then:
1. Builds a slim, multi-stage Docker image
2. Scans it with **Trivy** and uploads findings to the **Security tab** (advisory; set `exit-code: '1'` in the workflow to block releases on fixable High/Critical CVEs)
3. Publishes `ghcr.io/arnaudp01/pulsewatch:<version>` (+ `latest`)
4. Opens a GitHub Release with auto-generated notes

A tag `v1.2.3` produces the image tags `1.2.3`, `1.2` and `latest`.

## Testing & quality

```bash
ruff check .                         # lint
pytest --cov=pulsewatch              # tests + coverage
mypy src                             # optional strict type check (best-effort)
```

The full suite (`ruff` + `pytest`) runs on every push and pull request via
[GitHub Actions](.github/workflows/ci.yml) across Python 3.9–3.12.

## Project structure

```
pulsewatch/
├── src/pulsewatch/
│   ├── cli.py          # click commands: run / once / report / validate
│   ├── config.py       # YAML → typed Config
│   ├── models.py       # Monitor, CheckResult dataclasses
│   ├── checks.py       # http / tcp / disk / cpu / memory handlers
│   ├── engine.py       # run_once + the scheduling loop
│   ├── alerting.py     # transition-based webhook notifier
│   ├── storage.py      # SQLite history
│   └── reporter.py     # rich table rendering
├── tests/              # pytest, fully mocking network & psutil
├── Dockerfile · docker-compose.yml
├── .github/workflows/ci.yml
└── pyproject.toml
```

## Roadmap

Ideas deliberately left as next steps (good first issues for contributors):

- [ ] Additional notifiers: e-mail (SMTP), Telegram, generic JSON POST
- [ ] Promote the SQLite results to a JSON/CSV export command
- [ ] Optional HTTP status page (read-only dashboard from stored history)
- [ ] TLS certificate expiry monitor
- [ ] Richer retry/back-off policy for transient failures

## License

[MIT](LICENSE)
