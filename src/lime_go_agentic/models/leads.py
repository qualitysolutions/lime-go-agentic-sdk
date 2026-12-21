"""Prospecting leads, lead lists, list memberships and takeover receipts (scope ``leads:*``).

Everything is read-only except a lead's ``sublime_context`` (see :class:`LeadUpdate`).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal, TypedDict

from pydantic import Field

from .common import Resource, ToOne, WriteModel, _Model

LeadStatus = Literal["new", "qualified", "converted", "disqualified", "unknown"]
SublimeContextStatus = Literal["known", "no_match", "unknown"]


class LeadAttributes(_Model):
    company_name: str | None = None
    org_number: str | None = None
    country: str | None = None
    status: LeadStatus | None = None
    converted_at: datetime | None = None
    #: The Sublime context document (see :class:`SublimeContext` for its shape), or None.
    sublime_context: dict[str, Any] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class LeadRelationships(_Model):
    company: ToOne = Field(default_factory=ToOne)
    deal: ToOne = Field(default_factory=ToOne)
    owner: ToOne = Field(default_factory=ToOne)


class Lead(Resource):
    """A prospect before or after takeover."""

    type: Literal["leads"] = "leads"
    attributes: LeadAttributes = Field(default_factory=LeadAttributes)
    relationships: LeadRelationships = Field(default_factory=LeadRelationships)


class SublimeHistoryItem(WriteModel):
    content: str = Field(max_length=2000)
    occurred_at: datetime


class SublimeContext(WriteModel):
    """The Sublime context of a lead (max 32 768 UTF-8 JSON bytes, checked by the API).

    ``known`` needs at least one ``company_ids`` entry; ``no_match`` and ``unknown``
    cannot carry company ids, history or open deals.
    """

    non_nullable_fields: ClassVar[frozenset[str]] = frozenset({
        "company_ids", "contact_restriction", "history", "open_deals", "responsible",
    })

    status: SublimeContextStatus
    checked_at: datetime
    company_ids: list[str] | None = Field(default=None, max_length=20)
    contact_restriction: str | None = Field(default=None, max_length=2000)
    history: list[SublimeHistoryItem] | None = Field(default=None, max_length=20)
    open_deals: list[str] | None = Field(default=None, max_length=20)
    responsible: str | None = Field(default=None, max_length=200)


class LeadUpdate(WriteModel):
    """Body for ``leads.update`` (PATCH): replaces the whole ``sublime_context``;
    ``None`` clears it. No other lead field can be written."""

    sublime_context: SublimeContext | None


class LeadFilter(TypedDict, total=False):
    status: str
    company_name: str
    org_number: str
    lead_list_id: str
    updated_since: datetime


class LeadListAttributes(_Model):
    name: str | None = None
    description: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class LeadListRelationships(_Model):
    owner: ToOne = Field(default_factory=ToOne)


class LeadList(Resource):
    """A prospecting list."""

    type: Literal["lead-lists"] = "lead-lists"
    attributes: LeadListAttributes = Field(default_factory=LeadListAttributes)
    relationships: LeadListRelationships = Field(default_factory=LeadListRelationships)


class LeadListMembershipAttributes(_Model):
    created_at: datetime | None = None
    updated_at: datetime | None = None


class LeadListMembershipRelationships(_Model):
    lead: ToOne = Field(default_factory=ToOne)
    list: ToOne = Field(default_factory=ToOne)


class LeadListMembership(Resource):
    """Connects a lead to a lead list."""

    type: Literal["lead-list-memberships"] = "lead-list-memberships"
    attributes: LeadListMembershipAttributes = Field(default_factory=LeadListMembershipAttributes)
    relationships: LeadListMembershipRelationships = Field(
        default_factory=LeadListMembershipRelationships)


class LeadListMembershipFilter(TypedDict, total=False):
    lead_id: str
    lead_list_id: str
    updated_since: datetime


class LeadTakeoverAttributes(_Model):
    taken_over_at: datetime | None = None
    reversed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class LeadTakeoverRelationships(_Model):
    company: ToOne = Field(default_factory=ToOne)
    deal: ToOne = Field(default_factory=ToOne)
    lead: ToOne = Field(default_factory=ToOne)


class LeadTakeover(Resource):
    """A durable takeover receipt; historical target ids survive undo and deletion."""

    type: Literal["lead-takeovers"] = "lead-takeovers"
    attributes: LeadTakeoverAttributes = Field(default_factory=LeadTakeoverAttributes)
    relationships: LeadTakeoverRelationships = Field(default_factory=LeadTakeoverRelationships)
