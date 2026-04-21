from __future__ import annotations

import pytest

from pyfilings import (
    EntityResource,
    FilingResource,
    FilingsDocument,
    deduplicate_resources,
    merge_documents,
)


def filing_document(
    filing_ids: list[str],
    included_entity_ids: list[str] | None = None,
) -> FilingsDocument:
    return FilingsDocument.model_validate(
        {
            "data": [
                {
                    "type": "filing",
                    "id": filing_id,
                    "attributes": {"country": "SE"},
                }
                for filing_id in filing_ids
            ],
            "included": [
                {
                    "type": "entity",
                    "id": entity_id,
                    "attributes": {"name": f"Entity {entity_id}"},
                }
                for entity_id in included_entity_ids or []
            ],
            "meta": {"count": len(filing_ids)},
        }
    )


def test_deduplicate_resources_preserves_first_occurrence() -> None:
    first = EntityResource.model_validate({"type": "entity", "id": "entity-1"})
    duplicate = EntityResource.model_validate({"type": "entity", "id": "entity-1"})
    second = EntityResource.model_validate({"type": "entity", "id": "entity-2"})

    assert deduplicate_resources([first, duplicate, second]) == [first, second]


def test_merge_documents_appends_data_and_included() -> None:
    first = filing_document(["filing-1"], ["entity-1"])
    second = filing_document(["filing-2"], ["entity-2"])

    merged = merge_documents(first, second)

    assert [resource.id for resource in merged.data or []] == ["filing-1", "filing-2"]
    assert [resource.id for resource in merged.included or []] == [
        "entity-1",
        "entity-2",
    ]


def test_merge_documents_does_not_mutate_inputs() -> None:
    first = filing_document(["filing-1"], ["entity-1"])
    second = filing_document(["filing-2"], ["entity-2"])

    merged = merge_documents(first, second)
    merged.data.append(FilingResource.model_validate({"type": "filing", "id": "new"}))

    assert [resource.id for resource in first.data or []] == ["filing-1"]
    assert [resource.id for resource in second.data or []] == ["filing-2"]


def test_merge_documents_can_deduplicate_included_resources() -> None:
    first = filing_document(["filing-1"], ["entity-1"])
    second = filing_document(["filing-2"], ["entity-1"])

    merged = merge_documents(first, second, deduplicate_included=True)

    assert [resource.id for resource in merged.included or []] == ["entity-1"]


def test_document_rejects_data_and_errors_together() -> None:
    with pytest.raises(ValueError, match="data and errors MUST NOT coexist"):
        FilingsDocument.model_validate(
            {
                "data": [],
                "errors": [{"title": "Invalid request"}],
            }
        )
