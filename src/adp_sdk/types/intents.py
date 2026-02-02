"""
Intent types for the Agentic Data Protocol (ADP).

This module defines the Intent types used in VALIDATE and EXECUTE operations.
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import IdentityPredicate, PredicateGroup, SortOrder


class LookupIntent(BaseModel):
    """Intent for retrieving a single entity by its unique identifier."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    intent_class: Literal["LOOKUP"] = Field(alias="intentClass")
    key: IdentityPredicate = Field(description="The identity predicate specifying the unique key to lookup.")
    projections: list[str] | None = Field(default=None, description="Fields to project.")


class QueryIntent(BaseModel):
    """Intent for retrieving a set of entities based on criteria."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    intent_class: Literal["QUERY"] = Field(alias="intentClass")
    predicates: PredicateGroup = Field(description="Predicates for filtering data.")
    projections: list[str] | None = Field(default=None, description="Fields to project.")
    order_by: list[SortOrder] | None = Field(default=None, alias="orderBy", description="Fields to order results by.")
    limit: int | None = Field(default=None, description="The maximum number of results to return.")


class IngestIntent(BaseModel):
    """Intent for creating or appending new data."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    intent_class: Literal["INGEST"] = Field(alias="intentClass")
    payload: list[dict[str, Any]] = Field(
        description="The data payload to ingest. An array of records (key-value maps)."
    )


class ReviseIntent(BaseModel):
    """Intent for updating existing data."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    intent_class: Literal["REVISE"] = Field(alias="intentClass")
    predicates: PredicateGroup = Field(description="Predicates to identify the records to update.")
    payload: dict[str, Any] = Field(description="The data payload containing the fields to update.")


class SynthesizeIntent(BaseModel):
    """Intent for transforming unstructured data into structured form."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    intent_class: Literal["SYNTHESIZE"] = Field(alias="intentClass")
    instruction: str = Field(description="Description of the desired structure or question to answer.")
    context: Any | None = Field(default=None, description="Optional context data or references.")


Intent = Annotated[
    LookupIntent | QueryIntent | IngestIntent | ReviseIntent | SynthesizeIntent,
    Field(discriminator="intent_class"),
]
