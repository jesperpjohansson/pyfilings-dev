"""Client implementations for interacting with the filings.xbrl.org API.

This module provides synchronous and asynchronous API clients with
convenience methods for retrieving filings, entities, and validation messages.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

import httpx

from pyfilings.api import (
    DocumentBase,
    EntitiesDocument,
    FilingsDocument,
    ValidationMessagesDocument,
    merge_documents,
)
from pyfilings.query import last_page_number

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator

    from pyfilings.query import QueryParams

type _EndpointPath = Literal[
    "/api/filings",
    "/api/entities",
    "/api/validation_messages",
]

"""Base URL for the filings.xbrl.org API."""
BASE_URL = "https://filings.xbrl.org"

"""Path for filing resources."""
PATH_FILINGS: _EndpointPath = "/api/filings"

"""Path for entity resources."""
PATH_ENTITIES: _EndpointPath = "/api/entities"

"""Path for validation message resources."""
PATH_VALIDATION_MESSAGES: _EndpointPath = "/api/validation_messages"


class ClientBase[ClientT]:
    """Base class for filings API clients.

    Parameters
    ----------
    session
        Caller-managed HTTP session used to perform API requests. The client
        does not open or close this session.
    base_url
        Base URL prepended to endpoint paths.
    """

    def __init__(self, session: ClientT, base_url: str = BASE_URL) -> None:
        self._session = session
        self._api_base_url = base_url.rstrip("/")

    @property
    def session(self) -> ClientT:
        """Return the caller-managed HTTP session used by this client.

        Returns
        -------
        ClientT
            Configured synchronous or asynchronous HTTP client.
        """
        return self._session

    @property
    def base_url(self) -> str:
        """Return the base URL used by this client.

        Returns
        -------
        str
            Base URL prepended to endpoint paths.
        """
        return self._api_base_url

    def _page_url(
        self,
        endpoint_path: _EndpointPath,
        query_params: QueryParams,
        page_number: int,
    ) -> str:
        """Build a full API page URL.

        Parameters
        ----------
        endpoint_path
            API endpoint path.
        query_params
            Query parameters to serialize.
        page_number
            Page number to request.

        Returns
        -------
        str
            Fully qualified URL with encoded query parameters.
        """
        return f"{self._api_base_url}{endpoint_path}?{query_params.string(page_number)}"

    @staticmethod
    def _validate_max_pages(max_pages: int) -> None:
        """Validate the requested page count.

        Parameters
        ----------
        max_pages
            Maximum number of pages to fetch.

        Raises
        ------
        TypeError
            If ``max_pages`` is not an integer.
        ValueError
            If ``max_pages`` is less than one.
        """
        if isinstance(max_pages, bool) or not isinstance(max_pages, int):
            exc_msg = "max_pages must be an integer."
            raise TypeError(exc_msg)

        if max_pages < 1:
            exc_msg = "max_pages must be greater than or equal to one."
            raise ValueError(exc_msg)

    @staticmethod
    def _validate_page_number(page_number: int) -> None:
        """Validate a requested page number.

        Parameters
        ----------
        page_number
            Page number to fetch.

        Raises
        ------
        TypeError
            If ``page_number`` is not an integer.
        ValueError
            If ``page_number`` is less than one.
        """
        if isinstance(page_number, bool) or not isinstance(page_number, int):
            exc_msg = "page_number must be an integer."
            raise TypeError(exc_msg)

        if page_number < 1:
            exc_msg = "page_number must be greater than or equal to one."
            raise ValueError(exc_msg)

    @staticmethod
    def _last_page_number(
        first_page: object,
        query_params: QueryParams,
        max_pages: int,
    ) -> int:
        """Calculate the final page number to request.

        Parameters
        ----------
        first_page
            Decoded JSON response from page one.
        query_params
            Query parameters used for the request.
        max_pages
            Maximum number of pages requested by the caller.

        Returns
        -------
        int
            Last page number to fetch.
        """
        if not isinstance(first_page, dict):
            exc_msg = "Expected a JSON object response from the API."
            raise TypeError(exc_msg)

        meta = first_page.get("meta")
        if not isinstance(meta, dict):
            exc_msg = "Expected API response meta to be a JSON object."
            raise TypeError(exc_msg)

        count = meta.get("count")
        if not isinstance(count, int):
            exc_msg = "Expected API response meta.count to be an integer."
            raise TypeError(exc_msg)

        return last_page_number(count, query_params.pgsize, max_pages)


class Client(ClientBase[httpx.Client]):
    """Synchronous client for the filings.xbrl.org API.

    Parameters
    ----------
    session
        Caller-managed synchronous HTTP session used to perform API requests.
        The client does not open or close this session; pass an active
        ``httpx.Client`` created with a ``with`` block.
    base_url
        Base URL prepended to endpoint paths.
    """

    def _get_page(
        self,
        endpoint_path: _EndpointPath,
        query_params: QueryParams,
        page_number: int,
    ) -> object:
        """Execute a GET request for a single page.

        Parameters
        ----------
        endpoint_path
            API endpoint path.
        query_params
            Query parameters to serialize.
        page_number
            Page number to request.

        Returns
        -------
        object
            Decoded JSON response body.

        Raises
        ------
        httpx.HTTPStatusError
            If the API returns an unsuccessful HTTP status code.
        """
        response = self._session.get(
            self._page_url(endpoint_path, query_params, page_number)
        )
        response.raise_for_status()
        return response.json()

    def _get_page_document[DocumentT: DocumentBase](
        self,
        endpoint_path: _EndpointPath,
        document_model: type[DocumentT],
        query_params: QueryParams,
        page_number: int,
    ) -> DocumentT:
        """Fetch and parse a single document page.

        Parameters
        ----------
        endpoint_path
            API endpoint path.
        document_model
            Pydantic document model used to parse the response body.
        query_params
            Query parameters to serialize.
        page_number
            Page number to fetch.

        Returns
        -------
        DocumentT
            Parsed document page.
        """
        self._validate_page_number(page_number)
        return document_model.model_validate(
            self._get_page(endpoint_path, query_params, page_number)
        )

    def _get_pages(
        self,
        endpoint_path: _EndpointPath,
        query_params: QueryParams,
        max_pages: int,
    ) -> Iterator[object]:
        """Fetch pages of API responses.

        Parameters
        ----------
        endpoint_path
            API endpoint path.
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.

        Yields
        ------
        object
            Decoded JSON response body for each fetched page.
        """
        self._validate_max_pages(max_pages)

        first_page = self._get_page(endpoint_path, query_params, 1)
        yield first_page

        last_page_number = self._last_page_number(
            first_page,
            query_params,
            max_pages,
        )
        for page_number in range(2, last_page_number + 1):
            yield self._get_page(endpoint_path, query_params, page_number)

    @staticmethod
    def _merge_document_pages[DocumentT: DocumentBase](
        document_model: type[DocumentT],
        page_bodies: Iterator[object],
        *,
        deduplicate_included: bool,
    ) -> DocumentT:
        """Validate and merge paginated document responses.

        Parameters
        ----------
        document_model
            Pydantic document model used to parse each response body.
        page_bodies
            Decoded JSON response bodies.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        DocumentT
            Merged document model.
        """
        first_document = document_model.model_validate(next(page_bodies))
        additional_documents = [
            document_model.model_validate(body) for body in page_bodies
        ]
        return merge_documents(
            first_document,
            *additional_documents,
            deduplicate_included=deduplicate_included,
        )

    def _get_document[DocumentT: DocumentBase](
        self,
        endpoint_path: _EndpointPath,
        document_model: type[DocumentT],
        query_params: QueryParams,
        max_pages: int,
        *,
        deduplicate_included: bool,
    ) -> DocumentT:
        """Fetch and merge a paginated document endpoint.

        Parameters
        ----------
        endpoint_path
            API endpoint path.
        document_model
            Pydantic document model used to parse response bodies.
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        DocumentT
            Merged document model.
        """
        return self._merge_document_pages(
            document_model,
            self._get_pages(endpoint_path, query_params, max_pages),
            deduplicate_included=deduplicate_included,
        )

    def filings(
        self,
        query_params: QueryParams,
        max_pages: int,
        *,
        deduplicate_included: bool = False,
    ) -> FilingsDocument:
        """Fetch and merge filing documents.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        FilingsDocument
            Merged filings document.
        """
        return self._get_document(
            PATH_FILINGS,
            FilingsDocument,
            query_params,
            max_pages,
            deduplicate_included=deduplicate_included,
        )

    def filings_page(
        self,
        query_params: QueryParams,
        page_number: int,
    ) -> FilingsDocument:
        """Fetch a single filing document page.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        page_number
            Page number to fetch.

        Returns
        -------
        FilingsDocument
            Parsed filings document page.
        """
        return self._get_page_document(
            PATH_FILINGS,
            FilingsDocument,
            query_params,
            page_number,
        )

    def entities(
        self,
        query_params: QueryParams,
        max_pages: int,
        *,
        deduplicate_included: bool = False,
    ) -> EntitiesDocument:
        """Fetch and merge entity documents.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        EntitiesDocument
            Merged entities document.
        """
        return self._get_document(
            PATH_ENTITIES,
            EntitiesDocument,
            query_params,
            max_pages,
            deduplicate_included=deduplicate_included,
        )

    def entities_page(
        self,
        query_params: QueryParams,
        page_number: int,
    ) -> EntitiesDocument:
        """Fetch a single entity document page.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        page_number
            Page number to fetch.

        Returns
        -------
        EntitiesDocument
            Parsed entities document page.
        """
        return self._get_page_document(
            PATH_ENTITIES,
            EntitiesDocument,
            query_params,
            page_number,
        )

    def validation_messages(
        self,
        query_params: QueryParams,
        max_pages: int,
        *,
        deduplicate_included: bool = False,
    ) -> ValidationMessagesDocument:
        """Fetch and merge validation message documents.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        ValidationMessagesDocument
            Merged validation messages document.
        """
        return self._get_document(
            PATH_VALIDATION_MESSAGES,
            ValidationMessagesDocument,
            query_params,
            max_pages,
            deduplicate_included=deduplicate_included,
        )

    def validation_messages_page(
        self,
        query_params: QueryParams,
        page_number: int,
    ) -> ValidationMessagesDocument:
        """Fetch a single validation message document page.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        page_number
            Page number to fetch.

        Returns
        -------
        ValidationMessagesDocument
            Parsed validation messages document page.
        """
        return self._get_page_document(
            PATH_VALIDATION_MESSAGES,
            ValidationMessagesDocument,
            query_params,
            page_number,
        )


class AsyncClient(ClientBase[httpx.AsyncClient]):
    """Asynchronous client for the filings.xbrl.org API.

    Parameters
    ----------
    session
        Caller-managed asynchronous HTTP session used to perform API requests.
        The client does not open or close this session; pass an active
        ``httpx.AsyncClient`` created with an ``async with`` block.
    base_url
        Base URL prepended to endpoint paths.
    """

    async def _get_page(
        self,
        endpoint_path: _EndpointPath,
        query_params: QueryParams,
        page_number: int,
    ) -> object:
        """Execute an asynchronous GET request for a single page.

        Parameters
        ----------
        endpoint_path
            API endpoint path.
        query_params
            Query parameters to serialize.
        page_number
            Page number to request.

        Returns
        -------
        object
            Decoded JSON response body.

        Raises
        ------
        httpx.HTTPStatusError
            If the API returns an unsuccessful HTTP status code.
        """
        response = await self._session.get(
            self._page_url(endpoint_path, query_params, page_number)
        )
        response.raise_for_status()
        return response.json()

    async def _get_page_document[DocumentT: DocumentBase](
        self,
        endpoint_path: _EndpointPath,
        document_model: type[DocumentT],
        query_params: QueryParams,
        page_number: int,
    ) -> DocumentT:
        """Fetch and parse a single document page asynchronously.

        Parameters
        ----------
        endpoint_path
            API endpoint path.
        document_model
            Pydantic document model used to parse the response body.
        query_params
            Query parameters to serialize.
        page_number
            Page number to fetch.

        Returns
        -------
        DocumentT
            Parsed document page.
        """
        self._validate_page_number(page_number)
        return document_model.model_validate(
            await self._get_page(endpoint_path, query_params, page_number)
        )

    async def _get_pages(
        self,
        endpoint_path: _EndpointPath,
        query_params: QueryParams,
        max_pages: int,
    ) -> AsyncIterator[object]:
        """Fetch pages of API responses asynchronously.

        Parameters
        ----------
        endpoint_path
            API endpoint path.
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.

        Yields
        ------
        object
            Decoded JSON response body for each fetched page.
        """
        self._validate_max_pages(max_pages)

        first_page = await self._get_page(endpoint_path, query_params, 1)
        yield first_page

        last_page_number = self._last_page_number(
            first_page,
            query_params,
            max_pages,
        )
        for page_number in range(2, last_page_number + 1):
            yield await self._get_page(endpoint_path, query_params, page_number)

    @staticmethod
    async def _merge_document_pages[DocumentT: DocumentBase](
        document_model: type[DocumentT],
        page_bodies: AsyncIterator[object],
        *,
        deduplicate_included: bool,
    ) -> DocumentT:
        """Validate and merge asynchronous paginated document responses.

        Parameters
        ----------
        document_model
            Pydantic document model used to parse each response body.
        page_bodies
            Decoded JSON response bodies.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        DocumentT
            Merged document model.
        """
        first_document = document_model.model_validate(await anext(page_bodies))
        additional_documents = [
            document_model.model_validate(body) async for body in page_bodies
        ]

        return merge_documents(
            first_document,
            *additional_documents,
            deduplicate_included=deduplicate_included,
        )

    async def _get_document[DocumentT: DocumentBase](
        self,
        endpoint_path: _EndpointPath,
        document_model: type[DocumentT],
        query_params: QueryParams,
        max_pages: int,
        *,
        deduplicate_included: bool,
    ) -> DocumentT:
        """Fetch and merge an asynchronous paginated document endpoint.

        Parameters
        ----------
        endpoint_path
            API endpoint path.
        document_model
            Pydantic document model used to parse response bodies.
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        DocumentT
            Merged document model.
        """
        return await self._merge_document_pages(
            document_model,
            self._get_pages(endpoint_path, query_params, max_pages),
            deduplicate_included=deduplicate_included,
        )

    async def filings(
        self,
        query_params: QueryParams,
        max_pages: int,
        *,
        deduplicate_included: bool = False,
    ) -> FilingsDocument:
        """Fetch and merge filing documents asynchronously.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        FilingsDocument
            Merged filings document.
        """
        return await self._get_document(
            PATH_FILINGS,
            FilingsDocument,
            query_params,
            max_pages,
            deduplicate_included=deduplicate_included,
        )

    async def filings_page(
        self,
        query_params: QueryParams,
        page_number: int,
    ) -> FilingsDocument:
        """Fetch a single filing document page asynchronously.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        page_number
            Page number to fetch.

        Returns
        -------
        FilingsDocument
            Parsed filings document page.
        """
        return await self._get_page_document(
            PATH_FILINGS,
            FilingsDocument,
            query_params,
            page_number,
        )

    async def entities(
        self,
        query_params: QueryParams,
        max_pages: int,
        *,
        deduplicate_included: bool = False,
    ) -> EntitiesDocument:
        """Fetch and merge entity documents asynchronously.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        EntitiesDocument
            Merged entities document.
        """
        return await self._get_document(
            PATH_ENTITIES,
            EntitiesDocument,
            query_params,
            max_pages,
            deduplicate_included=deduplicate_included,
        )

    async def entities_page(
        self,
        query_params: QueryParams,
        page_number: int,
    ) -> EntitiesDocument:
        """Fetch a single entity document page asynchronously.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        page_number
            Page number to fetch.

        Returns
        -------
        EntitiesDocument
            Parsed entities document page.
        """
        return await self._get_page_document(
            PATH_ENTITIES,
            EntitiesDocument,
            query_params,
            page_number,
        )

    async def validation_messages(
        self,
        query_params: QueryParams,
        max_pages: int,
        *,
        deduplicate_included: bool = False,
    ) -> ValidationMessagesDocument:
        """Fetch and merge validation message documents asynchronously.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        max_pages
            Maximum number of pages to fetch.
        deduplicate_included
            Whether to remove duplicate included resources after merging.

        Returns
        -------
        ValidationMessagesDocument
            Merged validation messages document.
        """
        return await self._get_document(
            PATH_VALIDATION_MESSAGES,
            ValidationMessagesDocument,
            query_params,
            max_pages,
            deduplicate_included=deduplicate_included,
        )

    async def validation_messages_page(
        self,
        query_params: QueryParams,
        page_number: int,
    ) -> ValidationMessagesDocument:
        """Fetch a single validation message document page asynchronously.

        Parameters
        ----------
        query_params
            Query parameters to serialize.
        page_number
            Page number to fetch.

        Returns
        -------
        ValidationMessagesDocument
            Parsed validation messages document page.
        """
        return await self._get_page_document(
            PATH_VALIDATION_MESSAGES,
            ValidationMessagesDocument,
            query_params,
            page_number,
        )
