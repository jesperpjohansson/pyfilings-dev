from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest

from pyfilings import AsyncClient, Client, QueryParams

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

    from pyfilings import (
        EntitiesDocument,
        FilingsDocument,
        ValidationMessagesDocument,
    )

    type EndpointDocument = (
        EntitiesDocument | FilingsDocument | ValidationMessagesDocument
    )


def page_body(page_number: int, total_results: int = 3) -> dict[str, object]:
    return {
        "data": [
            {
                "type": "filing",
                "id": f"filing-{page_number}",
                "attributes": {"country": "SE"},
            }
        ],
        "included": [
            {
                "type": "entity",
                "id": "entity-1",
                "attributes": {"name": "Entity 1"},
            }
        ],
        "meta": {"count": total_results},
    }


def entity_page_body(page_number: int, total_results: int = 3) -> dict[str, object]:
    return {
        "data": [
            {
                "type": "entity",
                "id": f"entity-{page_number}",
                "attributes": {"name": f"Entity {page_number}"},
            }
        ],
        "included": [
            {
                "type": "filing",
                "id": "filing-1",
                "attributes": {"country": "SE"},
            }
        ],
        "meta": {"count": total_results},
    }


def validation_message_page_body(
    page_number: int,
    total_results: int = 3,
) -> dict[str, object]:
    return {
        "data": [
            {
                "type": "validation_message",
                "id": f"validation-message-{page_number}",
                "attributes": {
                    "code": "msg",
                    "message": "Validation message",
                    "severity": "warning",
                },
            }
        ],
        "included": [
            {
                "type": "filing",
                "id": "filing-1",
                "attributes": {"country": "SE"},
            }
        ],
        "meta": {"count": total_results},
    }


def page_number_from_request(request: httpx.Request) -> int:
    return int(request.url.params["page[number]"])


def sync_transport(
    requests: list[httpx.Request],
    *,
    total_results: int = 3,
    body_factory: Callable[[int, int], dict[str, object]] = page_body,
) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json=body_factory(page_number_from_request(request), total_results),
        )

    return httpx.MockTransport(handler)


def async_transport(
    requests: list[httpx.Request],
    *,
    total_results: int = 3,
    body_factory: Callable[[int, int], dict[str, object]] = page_body,
) -> httpx.MockTransport:
    async def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json=body_factory(page_number_from_request(request), total_results),
        )

    return httpx.MockTransport(handler)


def assert_requested_pages(
    requests: list[httpx.Request],
    expected_pages: list[str],
) -> None:
    requested_pages = [request.url.params["page[number]"] for request in requests]

    assert requested_pages == expected_pages


def assert_endpoint_url(request: httpx.Request, expected_path: str) -> None:
    assert request.url.scheme == "https"
    assert request.url.host == "example.test"
    assert request.url.path == expected_path


def assert_filings_url(request: httpx.Request) -> None:
    assert_endpoint_url(request, "/api/filings")


def test_client_fetches_and_merges_filings_pages() -> None:
    requests: list[httpx.Request] = []
    query_params = QueryParams(pgsize=1)

    with httpx.Client(transport=sync_transport(requests)) as session:
        client = Client(session, base_url="https://example.test/")
        document = client.filings(
            query_params,
            max_pages=10,
            deduplicate_included=True,
        )

    assert [resource.id for resource in document.data or []] == [
        "filing-1",
        "filing-2",
        "filing-3",
    ]
    assert [resource.id for resource in document.included or []] == ["entity-1"]
    assert_requested_pages(requests, ["1", "2", "3"])
    assert_filings_url(requests[0])


def test_client_respects_max_pages() -> None:
    requests: list[httpx.Request] = []

    with httpx.Client(transport=sync_transport(requests)) as session:
        client = Client(session, base_url="https://example.test")
        document = client.filings(QueryParams(pgsize=1), max_pages=2)

    assert [resource.id for resource in document.data or []] == [
        "filing-1",
        "filing-2",
    ]
    assert_requested_pages(requests, ["1", "2"])


def test_client_single_page_method_fetches_requested_page() -> None:
    requests: list[httpx.Request] = []

    with httpx.Client(transport=sync_transport(requests)) as session:
        client = Client(session, base_url="https://example.test")
        document = client.filings_page(QueryParams(pgsize=1), page_number=2)

    assert [resource.id for resource in document.data or []] == ["filing-2"]
    assert_requested_pages(requests, ["2"])


@pytest.mark.parametrize(
    ("call_client", "body_factory", "expected_path", "expected_ids"),
    [
        (
            lambda client, query_params: client.entities(query_params, max_pages=2),
            entity_page_body,
            "/api/entities",
            ["entity-1", "entity-2"],
        ),
        (
            lambda client, query_params: client.validation_messages(
                query_params,
                max_pages=2,
            ),
            validation_message_page_body,
            "/api/validation_messages",
            ["validation-message-1", "validation-message-2"],
        ),
    ],
)
def test_client_fetches_public_endpoint_pages(
    call_client: Callable[[Client, QueryParams], EndpointDocument],
    body_factory: Callable[[int, int], dict[str, object]],
    expected_path: str,
    expected_ids: list[str],
) -> None:
    requests: list[httpx.Request] = []

    with httpx.Client(
        transport=sync_transport(requests, body_factory=body_factory),
    ) as session:
        client = Client(session, base_url="https://example.test")
        document = call_client(client, QueryParams(pgsize=1))

    assert [resource.id for resource in document.data or []] == expected_ids
    assert [resource.id for resource in document.included or []] == [
        "filing-1",
        "filing-1",
    ]
    assert_requested_pages(requests, ["1", "2"])
    assert_endpoint_url(requests[0], expected_path)


@pytest.mark.parametrize(
    ("call_client", "body_factory", "expected_path", "expected_ids"),
    [
        (
            lambda client, query_params: client.entities_page(
                query_params,
                page_number=2,
            ),
            entity_page_body,
            "/api/entities",
            ["entity-2"],
        ),
        (
            lambda client, query_params: client.validation_messages_page(
                query_params,
                page_number=2,
            ),
            validation_message_page_body,
            "/api/validation_messages",
            ["validation-message-2"],
        ),
    ],
)
def test_client_fetches_public_endpoint_page(
    call_client: Callable[[Client, QueryParams], EndpointDocument],
    body_factory: Callable[[int, int], dict[str, object]],
    expected_path: str,
    expected_ids: list[str],
) -> None:
    requests: list[httpx.Request] = []

    with httpx.Client(
        transport=sync_transport(requests, body_factory=body_factory),
    ) as session:
        client = Client(session, base_url="https://example.test")
        document = call_client(client, QueryParams(pgsize=1))

    assert [resource.id for resource in document.data or []] == expected_ids
    assert_requested_pages(requests, ["2"])
    assert_endpoint_url(requests[0], expected_path)


@pytest.mark.parametrize(
    ("call_client", "error_type", "message"),
    [
        (
            lambda client: client.filings(QueryParams(), max_pages=0),
            ValueError,
            "max_pages",
        ),
        (
            lambda client: client.filings_page(QueryParams(), page_number=0),
            ValueError,
            "page_number",
        ),
    ],
)
def test_client_validates_pagination_inputs(
    call_client: Callable[[Client], object],
    error_type: type[Exception],
    message: str,
) -> None:
    with httpx.Client(transport=sync_transport([])) as session:
        client = Client(session, base_url="https://example.test")
        with pytest.raises(error_type, match=message):
            call_client(client)


def test_client_raises_http_status_errors() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, request=request)

    with httpx.Client(transport=httpx.MockTransport(handler)) as session:
        client = Client(session, base_url="https://example.test")
        with pytest.raises(httpx.HTTPStatusError):
            client.filings_page(QueryParams(), page_number=1)


@pytest.mark.asyncio
async def test_async_client_fetches_and_merges_filings_pages() -> None:
    requests: list[httpx.Request] = []
    query_params = QueryParams(pgsize=1)

    async with httpx.AsyncClient(transport=async_transport(requests)) as session:
        client = AsyncClient(session, base_url="https://example.test/")
        document = await client.filings(
            query_params,
            max_pages=10,
            deduplicate_included=True,
        )

    assert [resource.id for resource in document.data or []] == [
        "filing-1",
        "filing-2",
        "filing-3",
    ]
    assert [resource.id for resource in document.included or []] == ["entity-1"]
    assert_requested_pages(requests, ["1", "2", "3"])
    assert_filings_url(requests[0])


@pytest.mark.asyncio
async def test_async_client_single_page_method_fetches_requested_page() -> None:
    requests: list[httpx.Request] = []

    async with httpx.AsyncClient(transport=async_transport(requests)) as session:
        client = AsyncClient(session, base_url="https://example.test")
        document = await client.filings_page(QueryParams(pgsize=1), page_number=2)

    assert [resource.id for resource in document.data or []] == ["filing-2"]
    assert_requested_pages(requests, ["2"])


@pytest.mark.parametrize(
    ("call_client", "body_factory", "expected_path", "expected_ids"),
    [
        (
            lambda client, query_params: client.entities(query_params, max_pages=2),
            entity_page_body,
            "/api/entities",
            ["entity-1", "entity-2"],
        ),
        (
            lambda client, query_params: client.validation_messages(
                query_params,
                max_pages=2,
            ),
            validation_message_page_body,
            "/api/validation_messages",
            ["validation-message-1", "validation-message-2"],
        ),
    ],
)
@pytest.mark.asyncio
async def test_async_client_fetches_public_endpoint_pages(
    call_client: Callable[
        [AsyncClient, QueryParams],
        Coroutine[object, object, EndpointDocument],
    ],
    body_factory: Callable[[int, int], dict[str, object]],
    expected_path: str,
    expected_ids: list[str],
) -> None:
    requests: list[httpx.Request] = []

    async with httpx.AsyncClient(
        transport=async_transport(requests, body_factory=body_factory),
    ) as session:
        client = AsyncClient(session, base_url="https://example.test")
        document = await call_client(client, QueryParams(pgsize=1))

    assert [resource.id for resource in document.data or []] == expected_ids
    assert [resource.id for resource in document.included or []] == [
        "filing-1",
        "filing-1",
    ]
    assert_requested_pages(requests, ["1", "2"])
    assert_endpoint_url(requests[0], expected_path)


@pytest.mark.parametrize(
    ("call_client", "body_factory", "expected_path", "expected_ids"),
    [
        (
            lambda client, query_params: client.entities_page(
                query_params,
                page_number=2,
            ),
            entity_page_body,
            "/api/entities",
            ["entity-2"],
        ),
        (
            lambda client, query_params: client.validation_messages_page(
                query_params,
                page_number=2,
            ),
            validation_message_page_body,
            "/api/validation_messages",
            ["validation-message-2"],
        ),
    ],
)
@pytest.mark.asyncio
async def test_async_client_fetches_public_endpoint_page(
    call_client: Callable[
        [AsyncClient, QueryParams],
        Coroutine[object, object, EndpointDocument],
    ],
    body_factory: Callable[[int, int], dict[str, object]],
    expected_path: str,
    expected_ids: list[str],
) -> None:
    requests: list[httpx.Request] = []

    async with httpx.AsyncClient(
        transport=async_transport(requests, body_factory=body_factory),
    ) as session:
        client = AsyncClient(session, base_url="https://example.test")
        document = await call_client(client, QueryParams(pgsize=1))

    assert [resource.id for resource in document.data or []] == expected_ids
    assert_requested_pages(requests, ["2"])
    assert_endpoint_url(requests[0], expected_path)
