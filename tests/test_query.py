from __future__ import annotations

from urllib.parse import parse_qs

import pytest

from pyfilings import (
    AndFilter,
    Filter,
    Include,
    OrFilter,
    QueryParams,
    Sort,
    last_page_number,
    page_count,
)


def test_query_params_serializes_supported_parameters() -> None:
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
        **{"fields[filing]": "country,date_added"},
    )

    query = parse_qs(query_params.string(3))

    assert query["sort"] == ["-date_added"]
    assert query["include"] == ["entity,language"]
    assert query["page[size]"] == ["50"]
    assert query["page[number]"] == ["3"]
    assert query["fields[filing]"] == ["country,date_added"]
    assert query["filter"] == [
        '[{"and": [{"name": "country", "op": "eq", "val": "SE"}, '
        '{"or": [{"name": "error_count", "op": "gt", "val": 0}, '
        '{"name": "warning_count", "op": "gt", "val": 0}]}]}]'
    ]


def test_query_params_accepts_page_size_alias() -> None:
    query_params = QueryParams(**{"page[size]": 25})

    assert query_params.pgsize == 25
    assert parse_qs(query_params.string(1))["page[size]"] == ["25"]


@pytest.mark.parametrize("page_size", [0, -1])
def test_query_params_rejects_non_positive_page_size(page_size: int) -> None:
    with pytest.raises(ValueError, match="pgsize must be greater than zero"):
        QueryParams(pgsize=page_size)


@pytest.mark.parametrize("page_size", [True, 1.5, "30"])
def test_query_params_rejects_non_integer_page_size(page_size: object) -> None:
    with pytest.raises(TypeError, match="pgsize must be an integer"):
        QueryParams(pgsize=page_size)


def test_query_params_rejects_unknown_extra_parameters() -> None:
    with pytest.raises(ValueError, match="Unexpected query parameter"):
        QueryParams(foo="bar")


def test_query_params_rejects_duplicate_page_size_inputs() -> None:
    with pytest.raises(TypeError, match="Provide either pgsize or page\\[size\\]"):
        QueryParams(pgsize=10, **{"page[size]": 20})


@pytest.mark.parametrize(
    ("total_results", "page_size", "expected"),
    [
        (0, 30, 1),
        (1, 30, 1),
        (30, 30, 1),
        (31, 30, 2),
        (95, 30, 4),
    ],
)
def test_page_count(
    total_results: int,
    page_size: int,
    expected: int,
) -> None:
    assert page_count(total_results, page_size) == expected


def test_last_page_number_applies_max_pages() -> None:
    assert last_page_number(95, page_size=30, max_pages=10) == 4
    assert last_page_number(95, page_size=30, max_pages=2) == 2


@pytest.mark.parametrize(
    ("total_results", "page_size", "max_pages", "error_type", "message"),
    [
        (-1, 30, 1, ValueError, "total_results"),
        (1, 0, 1, ValueError, "page_size"),
        (1, 30, 0, ValueError, "max_pages"),
        (True, 30, 1, TypeError, "total_results"),
        (1, False, 1, TypeError, "page_size"),
        (1, 30, True, TypeError, "max_pages"),
    ],
)
def test_last_page_number_validates_inputs(
    total_results: int,
    page_size: int,
    max_pages: int,
    error_type: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error_type, match=message):
        last_page_number(total_results, page_size, max_pages)
