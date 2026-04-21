# pyfilings

![PyPI](https://img.shields.io/pypi/v/pyfilings.svg)
![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.13%20%7C%203.14-blue.svg)
[![License](https://img.shields.io/badge/License-BSD%203--Clause-blue.svg)](https://github.com/jesperpjohansson/pyfilings-dev/blob/main/LICENSE)
[![CI](https://github.com/jesperpjohansson/pyfilings-dev/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jesperpjohansson/pyfilings-dev/actions/workflows/ci.yml?branch=main)
[![Coverage](https://coveralls.io/repos/github/jesperpjohansson/pyfilings-dev/badge.svg?branch=main)](https://coveralls.io/github/jesperpjohansson/pyfilings-dev?branch=main)
[![Documentation](https://readthedocs.org/projects/pyfilings/badge/?version=latest)](https://pyfilings.readthedocs.io/en/latest/)

Python SDK for the [filings.xbrl.org](https://filings.xbrl.org) API.

> [!IMPORTANT]
> `pyfilings` is an independent project and **is not affiliated with, endorsed by,
> or sponsored by XBRL International**. Use responsibly and comply with
> filings.xbrl.org's terms of service.

---

## Features

- **Synchronous and asynchronous clients**
  - Built on top of `httpx.Client` and `httpx.AsyncClient`

- **Caller-managed HTTP sessions**
  - Bring your own session lifecycle with `with` or `async with`
  - Configure timeouts, transports, retries, proxies, and connection limits in `httpx`

- **Typed query helpers**
  - Sorting, filtering, includes, sparse fieldsets, and pagination parameters
  - Validation of page size and supported query parameters

- **Typed response models**
  - Implemented using `pydantic`
  - Validation of JSON API responses

- **Pagination utilities**
  - Single-page methods for custom retry, concurrency, and rate-limit workflows
  - Multi-page methods that fetch and merge paginated documents

## Documentation

User-oriented documentation is available [here](https://pyfilings.readthedocs.io/en/latest/).

## License

This project is licensed under the [BSD 3-Clause License](https://github.com/jesperpjohansson/pyfilings-dev/blob/main/LICENSE).
