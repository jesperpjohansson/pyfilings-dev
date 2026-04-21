from __future__ import annotations

import pyfilings


def test_package_exports_public_sdk_surface() -> None:
    expected_exports = {
        "AsyncClient",
        "Client",
        "FilingsDocument",
        "Filter",
        "Include",
        "QueryParams",
        "Sort",
        "last_page_number",
        "merge_documents",
        "page_count",
    }

    assert expected_exports <= set(pyfilings.__all__)
    for export in expected_exports:
        assert hasattr(pyfilings, export)
