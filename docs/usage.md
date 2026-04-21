# Usage

## Quick Start

The SDK does not open or close HTTP sessions for you. Pass an active
`httpx.Client` or `httpx.AsyncClient` to the API client.

```python
import httpx

from pyfilings import Client, Filter, QueryParams

query_params = QueryParams(
    filter=Filter("country", "eq", "SE"),
    pgsize=100,
)

with httpx.Client(timeout=30.0) as session:
    client = Client(session)
    document = client.filings(query_params, max_pages=5)

for filing in document.data or []:
    print(filing.id, filing.attributes.country if filing.attributes else None)
```

## Async Usage

```python
import asyncio

import httpx

from pyfilings import AsyncClient, Filter, QueryParams


async def main() -> None:
    query_params = QueryParams(
        filter=Filter("country", "eq", "SE"),
        pgsize=100,
    )

    async with httpx.AsyncClient(timeout=30.0) as session:
        client = AsyncClient(session)
        document = await client.filings(query_params, max_pages=5)

    for filing in document.data or []:
        print(filing.id)


asyncio.run(main())
```

## Session Ownership

`Client` and `AsyncClient` intentionally require a caller-managed HTTP session.

This keeps transport-level behavior in your application, where `httpx` already
has strong support for:

- timeouts
- connection pooling
- custom transports
- proxies
- event hooks
- retry or backoff wrappers
- external rate limiting

Use `with httpx.Client(...) as session` or
`async with httpx.AsyncClient(...) as session` and pass that live session to the
SDK client.

## Endpoints

The client exposes the main filings.xbrl.org endpoints:

```python
client.filings(query_params, max_pages=5)
client.entities(query_params, max_pages=5)
client.validation_messages(query_params, max_pages=5)
```

Each endpoint also has a single-page method:

```python
client.filings_page(query_params, page_number=1)
client.entities_page(query_params, page_number=1)
client.validation_messages_page(query_params, page_number=1)
```

Async clients expose the same methods as `async def` methods.

## Query Helpers

`QueryParams` serializes API query parameters and validates supported inputs.

```python
from pyfilings import AndFilter, Filter, Include, OrFilter, QueryParams, Sort

query_params = QueryParams(
    sort=Sort("date_added", desc=True),
    include=Include(("entity", "language")),
    filter=AndFilter(
        (
            Filter("country", "eq", "SE"),
            OrFilter(
                (
                    Filter("error_count", "gt", 0),
                    Filter("warning_count", "gt", 0),
                )
            ),
        )
    ),
    pgsize=50,
    **{"fields[filing]": "country,date_added,report_url"},
)
```

`pgsize` must be a positive integer. The JSON API alias `page[size]` is also
accepted:

```python
query_params = QueryParams(**{"page[size]": 50})
```

## Pagination

Multi-page methods fetch page 1, use the response metadata to find the final
page, then merge the requested pages into one document.

```python
document = client.filings(QueryParams(pgsize=100), max_pages=10)
```

For custom retry, backoff, concurrency, or rate limiting, use the single-page
methods and the public pagination helpers:

```python
from pyfilings import QueryParams, last_page_number

query_params = QueryParams(pgsize=100)

first_page = client.filings_page(query_params, page_number=1)
last_page = last_page_number(
    first_page.meta.count if first_page.meta else 0,
    query_params.pgsize,
    max_pages=20,
)

remaining_pages = [
    client.filings_page(query_params, page_number=page_number)
    for page_number in range(2, last_page + 1)
]
```

You can merge pages explicitly when you manage fetching yourself:

```python
from pyfilings import merge_documents

document = merge_documents(first_page, *remaining_pages, deduplicate_included=True)
```

## Models

The package root exports the most common models:

```python
from pyfilings import (
    EntitiesDocument,
    EntityResource,
    FilingResource,
    FilingsDocument,
    ValidationMessageResource,
    ValidationMessagesDocument,
)
```

All lower-level JSON API members are available from `pyfilings.api`.

```python
from pyfilings.api import Links, ResourceLinks, ValidationMessageRelationships
```

Models are Pydantic models. You can use normal Pydantic APIs such as
`model_validate()`, `model_dump()`, and `model_copy()`.

## Error Handling

HTTP errors are raised by `httpx`:

```python
import httpx

try:
    document = client.filings(QueryParams(), max_pages=1)
except httpx.HTTPStatusError as exc:
    print(exc.response.status_code)
```

Response validation errors are raised by Pydantic when API responses cannot be
parsed into the expected model.
