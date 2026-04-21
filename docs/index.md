# pyfilings

`pyfilings` is a typed Python SDK for the filings.xbrl.org API.

!!! note
    The package is under active development. Public names are being shaped around
    the API client, query helpers, and typed JSON API models.

## Features

- Synchronous and asynchronous clients built on `httpx`
- Caller-managed HTTP sessions for timeouts, transports, retries, and limits
- Typed Pydantic models for filings, entities, validation messages, and related resources
- Query helpers for sorting, filtering, includes, sparse fieldsets, and pagination
- Single-page methods for custom request orchestration
- Multi-page helpers that fetch and merge paginated documents

## Install

```bash
pip install pyfilings
```

For local development:

```bash
pip install -e ".[dev]"
```

## License

This project is licensed under the BSD 3-Clause License.
