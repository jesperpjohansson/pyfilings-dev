"""Models for filings.xbrl.org JSON API documents."""

from __future__ import annotations

from typing import Any, Literal, Protocol, Self

from pydantic import BaseModel, ConfigDict, HttpUrl, model_validator


class ResourceIdentity(Protocol):
    """Resource shape required for included-resource deduplication."""

    type: str
    id: str


def deduplicate_resources[ResourceT: ResourceIdentity](
    resources: list[ResourceT],
) -> list[ResourceT]:
    """Remove duplicate JSON API resources while preserving order.

    Parameters
    ----------
    resources
        Resources to deduplicate by ``type`` and ``id``.

    Returns
    -------
    list[ResourceT]
        Deduplicated resources.
    """
    deduplicated: list[ResourceT] = []
    seen: set[tuple[str, str]] = set()
    for resource in resources:
        if (identity := (resource.type, resource.id)) not in seen:
            seen.add(identity)
            deduplicated.append(resource)
    return deduplicated


# --------------------
# Shared JSON API members
# --------------------


class Meta(BaseModel):
    """Top-level metadata returned by the filings API."""

    count: int

    model_config = ConfigDict(extra="allow")


class ResourceMeta(BaseModel):
    """Metadata object for nested JSON API members."""

    model_config = ConfigDict(extra="allow")


class JsonApi(BaseModel):
    """JSON API version object."""

    version: str
    meta: ResourceMeta | None = None

    model_config = ConfigDict(extra="allow")


class Link(BaseModel):
    """JSON API link object."""

    href: str | None = None
    meta: ResourceMeta | None = None


class Links(BaseModel):
    """Top-level pagination links."""

    self: str | Link | None = None
    first: str | Link | None = None
    last: str | Link | None = None
    prev: str | Link | None = None
    next: str | Link | None = None


class RelationshipLinks(BaseModel):
    """Relationship links."""

    self: str | Link | None = None
    related: str | Link | None = None


class ResourceLinks(BaseModel):
    """Resource links."""

    self: str | Link | None = None


class ErrorLinks(BaseModel):
    """Links attached to an error response."""

    about: HttpUrl | None = None


class ErrorSource(BaseModel):
    """Source pointer for an error response."""

    pointer: str | None = None
    parameter: str | None = None


class Error(BaseModel):
    """JSON API error object."""

    id: str | None = None
    links: ErrorLinks | None = None
    status: str | None = None
    code: str | None = None
    title: str | None = None
    detail: str | None = None
    source: ErrorSource | None = None
    meta: ResourceMeta | None = None


# --------------------
# Document
# --------------------


class DocumentBase(BaseModel):
    """Base class for top-level API documents."""

    data: Any = None
    errors: list[Error] | None = None
    included: Any = None
    links: Links | None = None
    meta: Meta | None = None
    jsonapi: JsonApi | None = None

    @model_validator(mode="after")
    def _at_least_one(self) -> Self:
        """Validate that the document contains a required top-level member."""
        if self.data is None and self.errors is None and self.meta is None:
            exc_msg = (
                "A document MUST contain at least one of the following "
                "top-level members: data, errors, meta."
            )
            raise ValueError(exc_msg)
        return self

    @model_validator(mode="after")
    def _not_data_and_errors(self) -> Self:
        """Validate that data and errors do not coexist."""
        if self.data is not None and self.errors is not None:
            exc_msg = (
                "The members data and errors MUST NOT coexist in the same document."
            )
            raise ValueError(exc_msg)
        return self


class FilingsDocument(DocumentBase):
    """Top-level document for filing resources."""

    data: list[FilingResource] | None = None
    included: (
        list[EntityResource | LanguageResource | ValidationMessageResource] | None
    ) = None


class ValidationMessagesDocument(DocumentBase):
    """Top-level document for validation message resources."""

    data: list[ValidationMessageResource] | None = None
    included: list[FilingResource] | None = None


class EntitiesDocument(DocumentBase):
    """Top-level document for entity resources."""

    data: list[EntityResource] | None = None
    included: list[FilingResource] | None = None


def merge_documents[DocumentT: DocumentBase](
    first_document: DocumentT,
    *additional_documents: DocumentT,
    deduplicate_included: bool = False,
) -> DocumentT:
    """Merge paginated JSON API documents.

    The returned document is a deep copy of ``first_document``. Input documents
    are not modified.

    Parameters
    ----------
    first_document
        First document page to merge.
    *additional_documents
        Additional document pages to append to the first page.
    deduplicate_included
        Whether to remove duplicate included resources after merging.

    Returns
    -------
    DocumentT
        Merged document.
    """
    merged_document = first_document.model_copy(deep=True)

    for page_document in additional_documents:
        if isinstance(merged_document.data, list):
            merged_document.data.extend(
                [] if page_document.data is None else page_document.data
            )

        if isinstance(merged_document.included, list):
            merged_document.included.extend(
                [] if page_document.included is None else page_document.included
            )

    if isinstance(merged_document.included, list) and deduplicate_included:
        merged_document.included = deduplicate_resources(merged_document.included)

    return merged_document


# --------------------
# Attributes
# --------------------


class ValidationMessageAttributes(BaseModel):
    """Attributes for validation message resources."""

    code: str
    message: str
    severity: str


class FilingAttributes(BaseModel):
    """Attributes for filing resources."""

    country: str | None = None
    period_end: str | None = None
    error_count: int | None = None
    date_added: str | None = None
    sha256: str | None = None
    warning_count: int | None = None
    inconsistency_count: int | None = None
    processed: str | None = None
    report_url: str | None = None
    package_url: str | None = None
    json_url: str | None = None
    fxo_id: str | None = None
    viewer_url: str | None = None


class EntityAttributes(BaseModel):
    """Attributes for entity resources."""

    identifier: str | None = None
    name: str | None = None


class LanguageAttributes(BaseModel):
    """Attributes for language resources."""

    code: str | None = None
    name: str | None = None


# --------------------
# Resource Identifiers
# --------------------


class ResourceIdentifierBase(BaseModel):
    """Base JSON API resource identifier."""

    id: str
    meta: ResourceMeta | None = None


class FilingResourceIdentifier(ResourceIdentifierBase):
    """Identifier for a filing resource."""

    type: Literal["filing"]


class EntityResourceIdentifier(ResourceIdentifierBase):
    """Identifier for an entity resource."""

    type: Literal["entity"]


class ValidationMessageResourceIdentifier(ResourceIdentifierBase):
    """Identifier for a validation message resource."""

    type: Literal["validation_message"]


class LanguageResourceIdentifier(ResourceIdentifierBase):
    """Identifier for a language resource."""

    type: Literal["language"]


# --------------------
# Related
# --------------------


class RelationshipBase(BaseModel):
    """Base JSON API relationship object."""

    links: RelationshipLinks | None = None
    meta: ResourceMeta | None = None

    @model_validator(mode="after")
    def _at_least_one(self) -> Self:
        """Validate that the relationship contains data, links, or metadata."""
        if (
            self.links is None
            and getattr(self, "data", None) is None
            and self.meta is None
        ):
            exc_msg = "At least one field must be set."
            raise ValueError(exc_msg)
        return self


class RelatedValidationMessages(RelationshipBase):
    """Relationship to validation message resources."""

    data: list[ValidationMessageResourceIdentifier] | None = None


class RelatedEntity(RelationshipBase):
    """Relationship to an entity resource."""

    data: EntityResourceIdentifier | None = None


class RelatedLanguage(RelationshipBase):
    """Relationship to a language resource."""

    data: LanguageResourceIdentifier | None = None


class RelatedFiling(RelationshipBase):
    """Relationship to a filing resource."""

    data: FilingResourceIdentifier | None = None


class RelatedFilings(RelationshipBase):
    """Relationship to filing resources."""

    data: list[FilingResourceIdentifier] | None = None


# --------------------
# Relationships
# --------------------


class ValidationMessageRelationships(BaseModel):
    """Relationships for validation message resources."""

    filing: RelatedFiling | None = None


class EntityRelationships(BaseModel):
    """Relationships for entity resources."""

    filings: RelatedFilings | None = None


class FilingRelationships(BaseModel):
    """Relationships for filing resources."""

    validation_messages: RelatedValidationMessages | None = None
    entity: RelatedEntity | None = None
    language: RelatedLanguage | None = None


# --------------------
# Resources
# --------------------


class ResourceBase(ResourceIdentifierBase):
    """Base JSON API resource."""

    links: ResourceLinks | None = None


class FilingResource(ResourceBase):
    """Filing resource."""

    type: Literal["filing"]
    attributes: FilingAttributes | None = None
    relationships: FilingRelationships | None = None


class ValidationMessageResource(ResourceBase):
    """Validation message resource."""

    type: Literal["validation_message"]
    attributes: ValidationMessageAttributes | None = None
    relationships: ValidationMessageRelationships | None = None


class EntityResource(ResourceBase):
    """Entity resource."""

    type: Literal["entity"]
    attributes: EntityAttributes | None = None
    relationships: EntityRelationships | None = None


class LanguageResource(ResourceBase):
    """Language resource."""

    type: Literal["language"]
    attributes: LanguageAttributes | None = None
