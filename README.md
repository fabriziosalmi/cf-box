# cf-box: Cloudflare Management Toolkit

`cf-box` is a comprehensive, production-ready suite of Python tools designed to streamline and automate interactions with the Cloudflare API, enabling efficient management of multiple Cloudflare accounts and their associated resources.

## Features

*   **Account report (`cf-ip-manager`):** List the Cloudflare accounts your token can see, in a Markdown report. Despite its name it does not synchronize IP lists. [Link](https://github.com/fabriziosalmi/cf-box/blob/main/ip_list_manager.md)
*   **Data Export:** Export detailed data from all your Cloudflare accounts, including zones and DNS records, to various formats (JSON, CSV, Excel, PDF). [Link](https://github.com/fabriziosalmi/cf-box/blob/main/data_export.md)
*   **Analytics Export:** Fetch and export aggregated analytics data from Cloudflare using GraphQL
*   **Async/Await Support:** Modern async architecture using aiohttp for improved performance
*   **Structured Logging:** Professional logging with structlog for better observability
*   **Type Safety:** Pydantic models for API response validation
*   **SQLAlchemy Integration:** Secure database operations with parameterized queries

## Installation

### From Source

```bash
git clone https://github.com/fabriziosalmi/cf-box.git
cd cf-box
pip install -e ".[dev]"
```

### Using Docker

```bash
docker build -t cf-box .
docker run -e CLOUDFLARE_API_TOKEN=your_token cf-box
```

Or using Docker Compose:

```bash
docker-compose up cf-data-export
```

## Quick Start

1. Set your Cloudflare API token:

```bash
export CLOUDFLARE_API_TOKEN=your_api_token_here
```

2. Configure `config.yaml` with your settings

3. Run the tools:

```bash
# Export Cloudflare data
cf-data-export

# List the accounts the token can see (no IP list is synchronized)
cf-ip-manager

# Export analytics
cf-analytics
```

Each tool also accepts `--help` and `--version`, which need no token. Exit codes:
`0` success, `1` missing token, no visible account, a request that failed or an unhandled
error, `2` unknown option. When some requests fail, what was read is still saved and the
failed ones are listed on stderr: the export is partial.

## Two ways to run the same tools

The repository carries two generations of the same three tools, and both are
live. Knowing which one you are looking at saves confusion:

| | Package | Root scripts |
|---|---|---|
| Code | `cf_box/` | `cloudflare_data_export.py`, `cloudflare_ip_list_manager.py`, `cloudflare_aggregated_analytics.py` |
| How it runs | `cf-data-export` and the other entry points, `python -m cf_box.data_export`, Docker and Compose | `python3 cloudflare_data_export.py` |
| Dependencies | `pyproject.toml`: aiohttp, SQLAlchemy, Pydantic, structlog, Jinja2, WeasyPrint | `requirements.txt`: requests, pandas, openpyxl, reportlab |
| Used by | Everything documented above | The manual workflow in `.github/workflows/` (`cloudflare_ip_list_manager.py`) |
| Documented in | This README | `data_export.md`, `ip_list_manager.md` |

The package is the supported path: it is what the entry points, the Dockerfile
and the Compose file use, and it is what `tests/` covers. The root scripts are
the earlier generation, kept because the manual workflow still runs one of them,
so `requirements.txt` is not stale: it is what that workflow installs.

If you are installing cf-box, use the package. The per-tool documents describe
the root scripts, which take the same configuration but not the same options.

## Development

### Setup Pre-commit Hooks

```bash
pip install pre-commit
pre-commit install
```

### Run Tests

```bash
pytest
```

### Code Quality

```bash
# Format code
black cf_box/

# Lint code
ruff check cf_box/

# Type checking
mypy cf_box/
```

## Architecture

The project follows a modern Python package structure:

- `cf_box/` - Main package directory
  - `client.py` - Async HTTP client for Cloudflare API
  - `models.py` - Pydantic models for type safety
  - `database.py` - SQLAlchemy database operations
  - `pdf_generator.py` - Template-based PDF generation
  - `logging_config.py` - Structured logging configuration
  - `data_export.py` - Data export module
  - `ip_list_manager.py` - Account report
  - `aggregated_analytics.py` - Analytics export

## Related Projects

*   **Backup via GitHub Actions:** [cloudflare-backup-actions](https://github.com/fabriziosalmi/cloudflare-backup-actions)
*   **WAF Control:** [wafcontrol](https://github.com/fabriziosalmi/wafcontrol)
*   **Zone Control:** [zonecontrol](https://github.com/fabriziosalmi/zonecontrol)
*   **mTLS with AWS:** [mtls-cloudflare-aws](https://github.com/fabriziosalmi/mtls-cloudflare-aws)
*   **DNS Redundancy:** [dnscontrol-actions](https://github.com/fabriziosalmi/dnscontrol-actions)

## License

cf-box is licensed under the GNU Affero General Public License v3.0. See
[LICENSE](LICENSE) for the full text.

The Affero clause is the reason for this choice rather than plain GPL: this
toolkit is meant to be run as a scheduled service, in Docker or in CI, and the
AGPL is the version of the GPL that reaches software offered over a network.
