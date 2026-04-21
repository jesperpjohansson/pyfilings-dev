"""Typed Python SDK for the filings.xbrl.org API.

The package exposes caller-managed synchronous and asynchronous clients,
query-building helpers, pagination utilities, and Pydantic models for the
JSON API documents returned by filings.xbrl.org.

HTTP sessions are intentionally supplied by the caller. Create an
``httpx.Client`` with ``with`` or an ``httpx.AsyncClient`` with ``async with``,
then pass that active session to ``Client`` or ``AsyncClient``.
"""

from pyfilings.api import (
    EntitiesDocument,
    EntityAttributes,
    EntityResource,
    FilingAttributes,
    FilingResource,
    FilingsDocument,
    LanguageAttributes,
    LanguageResource,
    ValidationMessageAttributes,
    ValidationMessageResource,
    ValidationMessagesDocument,
    deduplicate_resources,
    merge_documents,
)
from pyfilings.client import AsyncClient, Client
from pyfilings.query import (
    DEFAULT_PAGE_SIZE,
    AndFilter,
    Filter,
    Include,
    OrFilter,
    QueryParams,
    Sort,
    last_page_number,
    page_count,
)

__all__ = [
    "DEFAULT_PAGE_SIZE",
    "AndFilter",
    "AsyncClient",
    "Client",
    "EntitiesDocument",
    "EntityAttributes",
    "EntityResource",
    "FilingAttributes",
    "FilingResource",
    "FilingsDocument",
    "Filter",
    "Include",
    "LanguageAttributes",
    "LanguageResource",
    "OrFilter",
    "QueryParams",
    "Sort",
    "ValidationMessageAttributes",
    "ValidationMessageResource",
    "ValidationMessagesDocument",
    "deduplicate_resources",
    "last_page_number",
    "merge_documents",
    "page_count",
]
