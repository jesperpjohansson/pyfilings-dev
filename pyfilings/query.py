"""Models for building and serializing API query parameters."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
from typing import Any, ClassVar
from urllib.parse import urlencode

DEFAULT_PAGE_SIZE = 30


def _validate_integer(name: str, value: int) -> None:
    """Validate that a value is an integer."""
    if isinstance(value, bool) or not isinstance(value, int):
        exc_msg = f"{name} must be an integer."
        raise TypeError(exc_msg)


def page_count(total_results: int, page_size: int) -> int:
    """Return the number of pages needed for a result count.

    Parameters
    ----------
    total_results
        Total number of results reported by the API response metadata.
    page_size
        Number of results requested per page.

    Returns
    -------
    int
        Number of pages needed to contain ``total_results``. Empty result sets
        still have one addressable page, so ``0`` results returns ``1``.

    Raises
    ------
    TypeError
        If ``total_results`` or ``page_size`` is not an integer.
    ValueError
        If ``total_results`` is negative or ``page_size`` is less than one.
    """
    _validate_integer("total_results", total_results)
    _validate_integer("page_size", page_size)

    if total_results < 0:
        exc_msg = "total_results must be greater than or equal to zero."
        raise ValueError(exc_msg)

    if page_size < 1:
        exc_msg = "page_size must be greater than or equal to one."
        raise ValueError(exc_msg)

    if total_results == 0:
        return 1

    return (total_results - 1) // page_size + 1


def last_page_number(total_results: int, page_size: int, max_pages: int) -> int:
    """Return the final page number to fetch.

    Parameters
    ----------
    total_results
        Total number of results reported by the API response metadata.
    page_size
        Number of results requested per page.
    max_pages
        Caller-imposed maximum number of pages to fetch.

    Returns
    -------
    int
        Last page number to request after applying ``max_pages``.

    Raises
    ------
    TypeError
        If any argument is not an integer.
    ValueError
        If ``total_results`` is negative, ``page_size`` is less than one, or
        ``max_pages`` is less than one.
    """
    _validate_integer("max_pages", max_pages)

    if max_pages < 1:
        exc_msg = "max_pages must be greater than or equal to one."
        raise ValueError(exc_msg)

    return min(max_pages, page_count(total_results, page_size))


# --------------------
# Query Parameters
# --------------------


@dataclass(init=False, slots=True)
class QueryParams:
    """Query parameters for API requests.

    Parameters
    ----------
    sort
        Sorting specification to include in the query string.
    include
        Related resources to include in the response.
    filter
        Filter specification to serialize into the JSON API ``filter`` parameter.
    pgsize
        Number of records per page. Must be greater than zero.
    **extra
        Additional sparse fieldset parameters. Only keys matching
        ``fields[...]`` are accepted. The JSON API alias ``page[size]`` is also
        accepted as an alternative to ``pgsize``.

    Raises
    ------
    TypeError
        If both ``pgsize`` and ``page[size]`` are supplied.
    ValueError
        If ``pgsize`` is not greater than zero, or if an unsupported extra
        query parameter is supplied.
    """

    re_fields_parameter: ClassVar[re.Pattern[str]] = re.compile(
        r"fields\[.+\]", re.IGNORECASE
    )

    sort: Sort | None
    include: Include | None
    filter: Filter | OrFilter | AndFilter | None
    pgsize: int
    model_extra: dict[str, object] = field(default_factory=dict)

    def __init__(
        self,
        sort: Sort | None = None,
        include: Include | None = None,
        filter: Filter | OrFilter | AndFilter | None = None,  # noqa: A002
        pgsize: int = DEFAULT_PAGE_SIZE,
        **extra: object,
    ) -> None:
        """Initialize query parameters and validate supported fields."""
        if "page[size]" in extra:
            if pgsize != DEFAULT_PAGE_SIZE:
                exc_msg = "Provide either pgsize or page[size], not both."
                raise TypeError(exc_msg)
            page_size = extra.pop("page[size]")
            if not isinstance(page_size, int):
                exc_msg = "page[size] must be an integer."
                raise TypeError(exc_msg)
            pgsize = page_size

        self.sort = sort
        self.include = include
        self.filter = filter
        self.pgsize = pgsize
        self.model_extra = dict(extra)
        self._validate()

    def _validate(self) -> None:
        """Validate page size and sparse fieldset parameters."""
        if isinstance(self.pgsize, bool) or not isinstance(self.pgsize, int):
            exc_msg = "pgsize must be an integer."
            raise TypeError(exc_msg)

        if self.pgsize <= 0:
            exc_msg = "pgsize must be greater than zero."
            raise ValueError(exc_msg)

        if self.model_extra:
            for k in self.model_extra:
                if not QueryParams.re_fields_parameter.match(k):
                    exc_msg = (
                        f"Unexpected query parameter: {k}. "
                        "Only fields[...] parameters are allowed as extras."
                    )
                    raise ValueError(exc_msg)

    def string(self, pagenumber: int) -> str:
        """Serialize the query parameters into a URL-encoded string.

        Parameters
        ----------
        pagenumber
            Page number to include in the serialized query string.

        Returns
        -------
        str
            URL-encoded query string containing all configured parameters and
            ``page[number]``.
        """
        query: dict[str, object] = {}
        if self.include is not None:
            query["include"] = self.include.value()

        if self.filter is not None:
            query["filter"] = json.dumps([self.filter.value()], ensure_ascii=False)

        if self.sort is not None:
            query["sort"] = self.sort.value()

        if self.pgsize is not None:
            query["page[size]"] = self.pgsize

        if self.model_extra:
            query |= self.model_extra

        return (
            urlencode(query) + ("&" if query else "") + f"page%5Bnumber%5D={pagenumber}"
        )


# --------------------
# Sort
# --------------------


@dataclass(slots=True)
class Sort:
    """Sorting specification for query parameters.

    Parameters
    ----------
    name
        Field name to sort by.
    desc
        Whether to sort descending. Descending fields are prefixed with ``-``.
    """

    name: str
    desc: bool = False

    def value(self) -> str:
        """Return the serialized sort field.

        Returns
        -------
        str
            Sort field, prefixed with ``-`` when descending.
        """
        return f"-{self.name}" if self.desc else self.name


# --------------------
# Include
# --------------------


@dataclass(slots=True)
class Include:
    """Included related fields in a query.

    Parameters
    ----------
    names
        Related resource names to request in the ``include`` query parameter.
    """

    names: tuple[str, ...]

    def __post_init__(self) -> None:
        """Normalize include names to an immutable tuple."""
        self.names = tuple(self.names)

    def value(self) -> str:
        """Return the serialized include parameter.

        Returns
        -------
        str
            Comma-separated list of related resource names.
        """
        return ",".join(self.names)


# --------------------
# Filter
# --------------------


@dataclass(slots=True)
class Filter:
    """Single filter condition in a query.

    Parameters
    ----------
    name
        Field name to filter.
    op
        Filter operation to apply.
    val
        Filter value. The value must be JSON serializable before the query is
        sent.
    """

    name: str
    op: str
    val: Any

    def value(self) -> dict[str, Any]:
        """Return the filter as a JSON-serializable dictionary.

        Returns
        -------
        dict[str, Any]
            JSON API filter object.
        """
        return {"name": self.name, "op": self.op, "val": self.val}


@dataclass(slots=True)
class OrFilter:
    """Logical OR combination of filters.

    Parameters
    ----------
    filters
        Filter objects to combine with an ``or`` operator.
    """

    filters: tuple[Filter | OrFilter | AndFilter, ...]

    def __post_init__(self) -> None:
        """Normalize filters to an immutable tuple."""
        self.filters = tuple(self.filters)

    def value(self) -> dict[str, Any]:
        """Return the serialized OR filter.

        Returns
        -------
        dict[str, Any]
            JSON API filter object using the ``or`` operator.
        """
        return {"or": [f.value() for f in self.filters]}


@dataclass(slots=True)
class AndFilter:
    """Logical AND combination of filters.

    Parameters
    ----------
    filters
        Filter objects to combine with an ``and`` operator.
    """

    filters: tuple[Filter | OrFilter | AndFilter, ...]

    def __post_init__(self) -> None:
        """Normalize filters to an immutable tuple."""
        self.filters = tuple(self.filters)

    def value(self) -> dict[str, Any]:
        """Return the serialized AND filter.

        Returns
        -------
        dict[str, Any]
            JSON API filter object using the ``and`` operator.
        """
        return {"and": [f.value() for f in self.filters]}
