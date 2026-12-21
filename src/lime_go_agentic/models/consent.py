"""Marketing consent: subscription types and a contact's preferences per type
(scopes ``consent:read`` / ``consent:write``)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pydantic import Field

from .common import Resource, WriteModel, _Model

SubscriptionState = Literal["opted_in", "opted_out", "no_consent"]
SubscriptionWriteState = Literal["opted_in", "opted_out"]
GlobalConsent = Literal["opt_in", "withdrawn", "none"]


class SubscriptionTypeAttributes(_Model):
    name: str | None = None
    description: str | None = None
    is_default: bool | None = None
    archived_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SubscriptionType(Resource):
    """A kind of marketing mail (e.g. News, Offers). People consent per type."""

    type: Literal["subscription-types"] = "subscription-types"
    attributes: SubscriptionTypeAttributes = Field(default_factory=SubscriptionTypeAttributes)


class SubscriptionPreferenceAttributes(_Model):
    subscription_type_id: str | None = None
    state: SubscriptionState | None = None
    #: Whether mail of this type can be sent to the contact right now.
    reachable: bool | None = None
    #: Why mail of this type is not sent, or None when it is.
    reason: str | None = None
    source: str | None = None
    occurred_at: datetime | None = None
    source_ref: str | None = None
    consent_text: str | None = None
    archived: bool | None = None


class SubscriptionPreference(Resource):
    """A contact's computed state for one subscription type. ``id`` is
    ``"<contact_id>:<subscription_type_id>"``."""

    type: Literal["subscription-preferences"] = "subscription-preferences"
    attributes: SubscriptionPreferenceAttributes = Field(
        default_factory=SubscriptionPreferenceAttributes)


@dataclass
class SubscriptionPreferencePage:
    """``GET /contacts/{contact_id}/subscription-preferences``: one entry per type."""

    data: list[SubscriptionPreference]
    global_consent: GlobalConsent | None
    paused_until: datetime | None
    #: The contact's ETag; pass it as ``if_match`` to :meth:`record`.
    contact_etag: str | None
    #: The response ETag; only valid for ``If-None-Match``.
    etag: str | None = None


@dataclass
class SubscriptionPreferenceResult:
    """Result of recording a preference."""

    preference: SubscriptionPreference
    #: False when a choice with a later ``occurred_at`` exists; this write was kept as history.
    applied: bool
    #: Why mail of this type is not sent to the contact, or None when it is.
    reason: str | None


class SubscriptionPreferenceWrite(WriteModel):
    """Body for ``contacts.subscription_preferences.record`` (PUT).

    An ``opted_out`` written through the API can only be reversed by the recipient, so
    test with a few contacts before a bulk import. ``occurred_at`` needs a time zone.
    """

    state: SubscriptionWriteState
    occurred_at: datetime
    source_ref: str | None = Field(default=None, max_length=500)
    consent_text: str | None = Field(default=None, max_length=2000)
