"""Concrete resource namespaces exposed on the clients."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from typing import Any

from pydantic import TypeAdapter

from .._transport import AsyncTransport, Response, SyncTransport
from ..errors import LimeGoError
from ..models import (
    Activity,
    ActivityCreate,
    ActivityFilter,
    ActivityType,
    ActivityUpdate,
    Change,
    ChangePage,
    Company,
    CompanyCreate,
    CompanyFilter,
    CompanyUpdate,
    Contact,
    ContactCreate,
    ContactFilter,
    ContactUpdate,
    CustomFieldDefinition,
    Deal,
    DealCreate,
    DealFilter,
    DealUpdate,
    Lead,
    LeadFilter,
    LeadList,
    LeadListMembership,
    LeadListMembershipFilter,
    LeadTakeover,
    LeadUpdate,
    NameFilter,
    NoFilter,
    Owner,
    Resource,
    Stage,
    SubscriptionPreference,
    SubscriptionPreferencePage,
    SubscriptionPreferenceResult,
    SubscriptionPreferenceWrite,
    SubscriptionType,
    Tag,
    Task,
    TaskCreate,
    TaskFilter,
    TaskUpdate,
    Ticket,
    TicketCreate,
    UpdatedSinceFilter,
)
from ._base import (
    AsyncCreateResource,
    AsyncCrudResource,
    AsyncIncludeReadResource,
    AsyncReadResource,
    AsyncRelationship,
    SyncCreateResource,
    SyncCrudResource,
    SyncIncludeReadResource,
    SyncReadResource,
    SyncRelationship,
    _data,
    _item_path,
    _parse_single,
    _write_headers,
)

API = "/api/v1"


# -- shared helpers -------------------------------------------------------------------
def _preferences_path(contact_path: str, contact_id: str) -> str:
    return f"{_item_path(contact_path, contact_id)}/subscription-preferences"


_OPTIONAL_DATETIME: TypeAdapter[datetime | None] = TypeAdapter(datetime | None)


def _parse_preferences(response: Response) -> SubscriptionPreferencePage:
    body: Any = response.body
    meta = (body.get("meta") if isinstance(body, dict) else None) or {}
    return SubscriptionPreferencePage(
        data=[SubscriptionPreference.model_validate(item) for item in _data(response)],
        global_consent=meta.get("global_consent"),
        paused_until=_OPTIONAL_DATETIME.validate_python(meta.get("paused_until")),
        contact_etag=meta.get("contact_etag"),
        etag=response.etag,
    )


def _parse_preference_result(response: Response) -> SubscriptionPreferenceResult:
    body: Any = response.body
    meta = (body.get("meta") if isinstance(body, dict) else None) or {}
    return SubscriptionPreferenceResult(
        preference=SubscriptionPreference.model_validate(_data(response)),
        applied=bool(meta.get("applied", True)),
        reason=meta.get("reason"),
    )


# -- sync ------------------------------------------------------------------------------
class Companies(SyncCrudResource[Company, CompanyFilter, CompanyCreate, CompanyUpdate]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/companies", "companies", Company)
        self.tags = SyncRelationship(transport, self._path, "tags", "tags")


class SubscriptionPreferences:
    """A contact's marketing preference per subscription type, e.g.
    ``client.contacts.subscription_preferences`` (scopes ``consent:*`` + ``contacts:read``)."""

    def __init__(self, transport: SyncTransport, contact_path: str) -> None:
        self._t = transport
        self._contact_path = contact_path

    def list(self, contact_id: str) -> SubscriptionPreferencePage:
        """One entry per subscription type (archived included), with ``reachable``."""
        return _parse_preferences(self._t.request("GET", _preferences_path(self._contact_path, contact_id)))

    def record(
        self,
        contact_id: str,
        subscription_type_id: str,
        data: SubscriptionPreferenceWrite,
        *,
        if_match: str | Resource | None = None,
        idempotency_key: str | None = None,
    ) -> SubscriptionPreferenceResult:
        """Record the contact's choice for one type at ``data.occurred_at``.

        ``if_match`` is optional: the contact's ETag (``page.contact_etag``, or the
        contact itself). An API opt-out can only be undone by the recipient."""
        response = self._t.request(
            "PUT", _item_path(_preferences_path(self._contact_path, contact_id), subscription_type_id),
            json=data.to_document("subscription-preferences"),
            headers=_write_headers(if_match=if_match, idempotency_key=idempotency_key),
        )
        return _parse_preference_result(response)


class Contacts(SyncCrudResource[Contact, ContactFilter, ContactCreate, ContactUpdate]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/contacts", "contacts", Contact)
        self.tags = SyncRelationship(transport, self._path, "tags", "tags")
        self.subscription_preferences = SubscriptionPreferences(transport, self._path)


class Deals(SyncCrudResource[Deal, DealFilter, DealCreate, DealUpdate]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/deals", "deals", Deal)
        self.contacts = SyncRelationship(transport, self._path, "contacts", "contacts")
        self.owners = SyncRelationship(transport, self._path, "owners", "owners")
        self.tags = SyncRelationship(transport, self._path, "tags", "tags")


class Activities(SyncCrudResource[Activity, ActivityFilter, ActivityCreate, ActivityUpdate]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/activities", "activities", Activity)


class Tasks(SyncCrudResource[Task, TaskFilter, TaskCreate, TaskUpdate]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/tasks", "tasks", Task)
        self.companies = SyncRelationship(transport, self._path, "companies", "companies")
        self.contacts = SyncRelationship(transport, self._path, "contacts", "contacts")
        self.deals = SyncRelationship(transport, self._path, "deals", "deals")


class Tickets(SyncCreateResource[Ticket, TicketCreate]):
    """Hand a chatbot conversation to the support inbox (scope ``tickets:create``).
    Create only; does not send replies or grant inbox access."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/tickets", "tickets", Ticket)


class Owners(SyncReadResource[Owner, NoFilter]):
    """Active organisation members. Supports paging only (no filter/sort/fields)."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/owners", "owners", Owner)


class Stages(SyncReadResource[Stage, NameFilter]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/stages", "stages", Stage)


class Tags(SyncReadResource[Tag, NameFilter]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/tags", "tags", Tag)


class ActivityTypes(SyncReadResource[ActivityType, NameFilter]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/activity-types", "activity-types", ActivityType)


class CustomFieldDefinitions(SyncReadResource[CustomFieldDefinition, UpdatedSinceFilter]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/custom-field-definitions", "custom-field-definitions",
                         CustomFieldDefinition)


class Leads(SyncIncludeReadResource[Lead, LeadFilter]):
    """Prospecting leads (scope ``leads:read``). Only ``sublime_context`` can be written."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/leads", "leads", Lead)

    def update(
        self,
        resource_id: str,
        data: LeadUpdate,
        *,
        if_match: str | Resource,
        idempotency_key: str | None = None,
    ) -> Lead:
        """Replace the lead's ``sublime_context`` (scope ``leads:write``)."""
        response = self._t.request(
            "PATCH", _item_path(self._path, resource_id),
            json=data.to_document(self._type, resource_id=resource_id),
            headers=_write_headers(if_match=if_match, idempotency_key=idempotency_key),
        )
        return _parse_single(self._model, response)


class LeadLists(SyncIncludeReadResource[LeadList, NameFilter]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/lead-lists", "lead-lists", LeadList)


class LeadListMemberships(SyncIncludeReadResource[LeadListMembership, LeadListMembershipFilter]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/lead-list-memberships", "lead-list-memberships",
                         LeadListMembership)


class LeadTakeovers(SyncIncludeReadResource[LeadTakeover, UpdatedSinceFilter]):
    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/lead-takeovers", "lead-takeovers", LeadTakeover)


class SubscriptionTypes(SyncReadResource[SubscriptionType, NameFilter]):
    """Kinds of marketing mail (scope ``consent:read``)."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport, f"{API}/subscription-types", "subscription-types",
                         SubscriptionType)


#: Query parameter carrying the resume cursor on ``GET /changes``. Not in the spec;
#: verified live 2026-10-14 (other names give 400 ``invalid_query``, a bad cursor 410).
CHANGES_CURSOR_PARAM = "cursor"


def _parse_changes(response: Response) -> ChangePage:
    body: Any = response.body
    if not isinstance(body, dict) or "meta" not in body:
        raise LimeGoError(f"Unexpected /changes body: request_id={response.request_id}")
    meta = body["meta"]
    return ChangePage(
        data=[Change.model_validate(item) for item in body.get("data") or []],
        cursor=meta["cursor"],
        has_more=bool(meta.get("has_more", False)),
        checkpoint=bool(meta.get("checkpoint", False)),
    )


class Changes:
    """The change feed for incremental sync (scope ``changes:read``).

    Typical loop: call ``read()`` once without a cursor to get a checkpoint, persist
    ``page.cursor``, then periodically ``iter_pages(cursor)`` and persist the last cursor.
    """

    def __init__(self, transport: SyncTransport) -> None:
        self._t = transport

    def read(self, cursor: str | None = None) -> ChangePage:
        params = {CHANGES_CURSOR_PARAM: cursor} if cursor else None
        return _parse_changes(self._t.request("GET", f"{API}/changes", params=params))

    def iter_pages(self, cursor: str | None = None) -> Iterator[ChangePage]:
        """Read pages until caught up (``has_more`` false). Persist each page's cursor."""
        while True:
            page = self.read(cursor)
            yield page
            if not page.has_more:
                return
            cursor = page.cursor


# -- async -----------------------------------------------------------------------------
class AsyncCompanies(AsyncCrudResource[Company, CompanyFilter, CompanyCreate, CompanyUpdate]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/companies", "companies", Company)
        self.tags = AsyncRelationship(transport, self._path, "tags", "tags")


class AsyncSubscriptionPreferences:
    def __init__(self, transport: AsyncTransport, contact_path: str) -> None:
        self._t = transport
        self._contact_path = contact_path

    async def list(self, contact_id: str) -> SubscriptionPreferencePage:
        response = await self._t.request("GET", _preferences_path(self._contact_path, contact_id))
        return _parse_preferences(response)

    async def record(
        self,
        contact_id: str,
        subscription_type_id: str,
        data: SubscriptionPreferenceWrite,
        *,
        if_match: str | Resource | None = None,
        idempotency_key: str | None = None,
    ) -> SubscriptionPreferenceResult:
        response = await self._t.request(
            "PUT", _item_path(_preferences_path(self._contact_path, contact_id), subscription_type_id),
            json=data.to_document("subscription-preferences"),
            headers=_write_headers(if_match=if_match, idempotency_key=idempotency_key),
        )
        return _parse_preference_result(response)


class AsyncContacts(AsyncCrudResource[Contact, ContactFilter, ContactCreate, ContactUpdate]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/contacts", "contacts", Contact)
        self.tags = AsyncRelationship(transport, self._path, "tags", "tags")
        self.subscription_preferences = AsyncSubscriptionPreferences(transport, self._path)


class AsyncDeals(AsyncCrudResource[Deal, DealFilter, DealCreate, DealUpdate]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/deals", "deals", Deal)
        self.contacts = AsyncRelationship(transport, self._path, "contacts", "contacts")
        self.owners = AsyncRelationship(transport, self._path, "owners", "owners")
        self.tags = AsyncRelationship(transport, self._path, "tags", "tags")


class AsyncActivities(AsyncCrudResource[Activity, ActivityFilter, ActivityCreate, ActivityUpdate]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/activities", "activities", Activity)


class AsyncTasks(AsyncCrudResource[Task, TaskFilter, TaskCreate, TaskUpdate]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/tasks", "tasks", Task)
        self.companies = AsyncRelationship(transport, self._path, "companies", "companies")
        self.contacts = AsyncRelationship(transport, self._path, "contacts", "contacts")
        self.deals = AsyncRelationship(transport, self._path, "deals", "deals")


class AsyncTickets(AsyncCreateResource[Ticket, TicketCreate]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/tickets", "tickets", Ticket)


class AsyncOwners(AsyncReadResource[Owner, NoFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/owners", "owners", Owner)


class AsyncStages(AsyncReadResource[Stage, NameFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/stages", "stages", Stage)


class AsyncTags(AsyncReadResource[Tag, NameFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/tags", "tags", Tag)


class AsyncActivityTypes(AsyncReadResource[ActivityType, NameFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/activity-types", "activity-types", ActivityType)


class AsyncCustomFieldDefinitions(AsyncReadResource[CustomFieldDefinition, UpdatedSinceFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/custom-field-definitions", "custom-field-definitions",
                         CustomFieldDefinition)


class AsyncLeads(AsyncIncludeReadResource[Lead, LeadFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/leads", "leads", Lead)

    async def update(
        self,
        resource_id: str,
        data: LeadUpdate,
        *,
        if_match: str | Resource,
        idempotency_key: str | None = None,
    ) -> Lead:
        response = await self._t.request(
            "PATCH", _item_path(self._path, resource_id),
            json=data.to_document(self._type, resource_id=resource_id),
            headers=_write_headers(if_match=if_match, idempotency_key=idempotency_key),
        )
        return _parse_single(self._model, response)


class AsyncLeadLists(AsyncIncludeReadResource[LeadList, NameFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/lead-lists", "lead-lists", LeadList)


class AsyncLeadListMemberships(AsyncIncludeReadResource[LeadListMembership, LeadListMembershipFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/lead-list-memberships", "lead-list-memberships",
                         LeadListMembership)


class AsyncLeadTakeovers(AsyncIncludeReadResource[LeadTakeover, UpdatedSinceFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/lead-takeovers", "lead-takeovers", LeadTakeover)


class AsyncSubscriptionTypes(AsyncReadResource[SubscriptionType, NameFilter]):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport, f"{API}/subscription-types", "subscription-types",
                         SubscriptionType)


class AsyncChanges:
    def __init__(self, transport: AsyncTransport) -> None:
        self._t = transport

    async def read(self, cursor: str | None = None) -> ChangePage:
        params = {CHANGES_CURSOR_PARAM: cursor} if cursor else None
        return _parse_changes(await self._t.request("GET", f"{API}/changes", params=params))

    async def iter_pages(self, cursor: str | None = None) -> AsyncIterator[ChangePage]:
        while True:
            page = await self.read(cursor)
            yield page
            if not page.has_more:
                return
            cursor = page.cursor


__all__ = [
    "Activities", "ActivityTypes", "Changes", "Companies", "Contacts", "CustomFieldDefinitions",
    "Deals", "LeadListMemberships", "LeadLists", "LeadTakeovers", "Leads", "Owners", "Stages",
    "SubscriptionPreferences", "SubscriptionTypes", "Tags", "Tasks", "Tickets",
    "AsyncActivities", "AsyncActivityTypes", "AsyncChanges", "AsyncCompanies", "AsyncContacts",
    "AsyncCustomFieldDefinitions", "AsyncDeals", "AsyncLeadListMemberships", "AsyncLeadLists",
    "AsyncLeadTakeovers", "AsyncLeads", "AsyncOwners", "AsyncStages",
    "AsyncSubscriptionPreferences", "AsyncSubscriptionTypes", "AsyncTags",
    "AsyncTasks", "AsyncTickets", "CHANGES_CURSOR_PARAM",
]
