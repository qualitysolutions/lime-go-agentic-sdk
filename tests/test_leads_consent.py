"""Leads, lead lists/memberships/takeovers, subscription types and contact preferences."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from lime_go_agentic import LimeGoClient
from lime_go_agentic.models import (
    Lead,
    LeadListMembership,
    LeadTakeover,
    LeadUpdate,
    Owner,
    SublimeContext,
    SublimeHistoryItem,
    SubscriptionPreferenceWrite,
    SubscriptionType,
)

from .conftest import API, jsonapi

LEAD = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
LIST = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
CONTACT = "11111111-1111-4111-8111-111111111111"
STYPE = "22222222-2222-4222-8222-222222222222"
OWNER = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
CHECKED = datetime(2026, 11, 24, 10, tzinfo=timezone.utc)


def lead(rev: str = "42", context: dict | None = None) -> dict:
    return {
        "type": "leads", "id": LEAD, "meta": {"revision": rev},
        "attributes": {
            "company_name": "Example Prospect AB", "org_number": "5569991111", "country": "SE",
            "status": "converted", "converted_at": "2026-11-24T10:00:00Z",
            "sublime_context": context,
            "created_at": "2026-11-02T09:15:00Z", "updated_at": "2026-11-20T14:30:00Z",
        },
        "relationships": {
            "company": {"data": {"type": "companies", "id": "11111111-1111-4111-8111-111111111111"}},
            "deal": {"data": None},
            "owner": {"data": {"type": "owners", "id": OWNER}},
        },
    }


def preference(state: str = "opted_in") -> dict:
    return {
        "type": "subscription-preferences", "id": f"{CONTACT}:{STYPE}",
        "attributes": {
            "subscription_type_id": STYPE, "state": state, "reachable": True, "reason": None,
            "source": "api", "occurred_at": "2022-05-01T08:30:00Z", "source_ref": "crm-2022",
            "consent_text": "Yes", "archived": False,
        },
    }


# -- leads ----------------------------------------------------------------------------
def test_leads_list_filters_include_and_typed_included(client: LimeGoClient, respx_mock) -> None:
    owner = {"type": "owners", "id": OWNER, "attributes": {"first_name": "Robin"}}
    route = respx_mock.get(f"{API}/leads").mock(
        return_value=jsonapi(200, {"data": [lead()], "included": [owner], "links": {}}))
    page = client.leads.list({"status": "converted", "lead_list_id": LIST}, include=["owner"])
    params = dict(route.calls.last.request.url.params)
    assert params == {"filter[status]": "converted", "filter[lead_list_id]": LIST, "include": "owner"}
    item = page.data[0]
    assert isinstance(item, Lead)
    assert item.attributes.status == "converted"
    assert item.relationships.owner.id == OWNER and item.relationships.deal.id is None
    assert item.etag == f'"{LEAD}:42"'
    assert isinstance(page.included[0], Owner)


def test_lead_update_replaces_sublime_context(client: LimeGoClient, respx_mock) -> None:
    respx_mock.get(f"{API}/leads/{LEAD}").mock(return_value=jsonapi(200, {"data": lead()}, etag='"42"'))
    ctx = {"status": "known", "checked_at": "2026-11-24T10:00:00Z", "company_ids": ["c1"]}
    route = respx_mock.patch(f"{API}/leads/{LEAD}").mock(
        return_value=jsonapi(200, {"data": lead("43", ctx)}, etag='"43"'))
    current = client.leads.get(LEAD)
    updated = client.leads.update(
        LEAD,
        LeadUpdate(sublime_context=SublimeContext(status="known", checked_at=CHECKED, company_ids=["c1"])),
        if_match=current,
    )
    req = route.calls.last.request
    assert req.headers["if-match"] == '"42"'
    assert req.headers["idempotency-key"]
    assert json.loads(req.content) == {"data": {
        "type": "leads", "id": LEAD,
        "attributes": {"sublime_context": {
            "status": "known", "checked_at": "2026-11-24T10:00:00Z", "company_ids": ["c1"]}},
    }}
    assert updated.etag == '"43"'
    assert updated.attributes.sublime_context == ctx


def test_lead_update_null_clears_and_validates_locally(client: LimeGoClient, respx_mock) -> None:
    route = respx_mock.patch(f"{API}/leads/{LEAD}").mock(return_value=jsonapi(200, {"data": lead("43")}))
    client.leads.update(LEAD, LeadUpdate(sublime_context=None), if_match='"42"')
    assert json.loads(route.calls.last.request.content)["data"]["attributes"] == {"sublime_context": None}
    with pytest.raises(ValidationError):
        LeadUpdate()  # type: ignore[call-arg]  # sublime_context is required
    with pytest.raises(ValidationError):
        SublimeContext(status="maybe", checked_at=CHECKED)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        SublimeContext(status="known", checked_at=CHECKED, company_ids=[str(i) for i in range(21)])
    with pytest.raises(ValidationError):
        SublimeContext(status="known", checked_at=CHECKED, responsible=None)  # not nullable
    with pytest.raises(ValidationError):
        SublimeHistoryItem(content="x" * 2001, occurred_at=CHECKED)


def test_lead_lists_memberships_and_takeovers(client: LimeGoClient, respx_mock) -> None:
    membership = {
        "type": "lead-list-memberships", "id": "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
        "meta": {"revision": "1"}, "attributes": {"created_at": "2026-11-02T09:15:00Z"},
        "relationships": {"lead": {"data": {"type": "leads", "id": LEAD}},
                          "list": {"data": {"type": "lead-lists", "id": LIST}}},
    }
    takeover = {
        "type": "lead-takeovers", "id": "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
        "meta": {"revision": "1"},
        "attributes": {"taken_over_at": "2026-11-24T10:00:00Z", "reversed_at": None},
        "relationships": {"lead": {"data": {"type": "leads", "id": LEAD}}},
    }
    m_route = respx_mock.get(f"{API}/lead-list-memberships").mock(
        return_value=jsonapi(200, {"data": [membership], "links": {}}))
    respx_mock.get(f"{API}/lead-takeovers/{takeover['id']}").mock(return_value=jsonapi(200, {"data": takeover}))
    respx_mock.get(f"{API}/lead-lists").mock(return_value=jsonapi(200, {"data": [], "links": {}}))

    m = client.lead_list_memberships.list({"lead_id": LEAD}, include=["lead", "list"]).data[0]
    assert dict(m_route.calls.last.request.url.params) == {"filter[lead_id]": LEAD, "include": "lead,list"}
    assert isinstance(m, LeadListMembership) and m.relationships.list.id == LIST
    t = client.lead_takeovers.get(takeover["id"])
    assert isinstance(t, LeadTakeover) and t.attributes.reversed_at is None
    assert t.attributes.taken_over_at == CHECKED
    assert list(client.lead_lists.iter({"name": "Prospecting"})) == []


# -- consent --------------------------------------------------------------------------
def test_subscription_types_read(client: LimeGoClient, respx_mock) -> None:
    raw = {"type": "subscription-types", "id": STYPE, "meta": {"revision": "42"}, "relationships": {},
           "attributes": {"name": "Offers", "is_default": False, "archived_at": None}}
    respx_mock.get(f"{API}/subscription-types/{STYPE}").mock(return_value=jsonapi(200, {"data": raw}))
    st = client.subscription_types.get(STYPE)
    assert isinstance(st, SubscriptionType)
    assert (st.attributes.name, st.attributes.is_default) == ("Offers", False)


def test_subscription_preferences_list(client: LimeGoClient, respx_mock) -> None:
    body = {"data": [preference()], "meta": {
        "contact_etag": f'"{CONTACT}:7"', "global_consent": "opt_in", "paused_until": "2027-01-01T00:00:00Z"}}
    respx_mock.get(f"{API}/contacts/{CONTACT}/subscription-preferences").mock(
        return_value=jsonapi(200, body, etag='W/"p1"'))
    page = client.contacts.subscription_preferences.list(CONTACT)
    assert page.global_consent == "opt_in"
    assert page.contact_etag == f'"{CONTACT}:7"'
    assert page.paused_until == datetime(2027, 1, 1, tzinfo=timezone.utc)
    assert page.etag == 'W/"p1"'
    pref = page.data[0]
    assert pref.id == f"{CONTACT}:{STYPE}"
    assert (pref.attributes.state, pref.attributes.reachable) == ("opted_in", True)


def test_subscription_preference_record(client: LimeGoClient, respx_mock) -> None:
    route = respx_mock.put(f"{API}/contacts/{CONTACT}/subscription-preferences/{STYPE}").mock(
        return_value=jsonapi(200, {"data": preference("opted_out"),
                                   "meta": {"applied": False, "reason": "opted_out"}}))
    result = client.contacts.subscription_preferences.record(
        CONTACT, STYPE,
        SubscriptionPreferenceWrite(state="opted_out", occurred_at=datetime(2022, 5, 1, 8, 30, tzinfo=timezone.utc),
                                    source_ref="crm-2022"),
        if_match=f'"{CONTACT}:7"', idempotency_key="k-1",
    )
    req = route.calls.last.request
    assert req.headers["if-match"] == f'"{CONTACT}:7"'
    assert req.headers["idempotency-key"] == "k-1"
    assert json.loads(req.content) == {"data": {
        "type": "subscription-preferences",
        "attributes": {"state": "opted_out", "occurred_at": "2022-05-01T08:30:00Z", "source_ref": "crm-2022"},
    }}
    assert result.applied is False and result.reason == "opted_out"
    assert result.preference.attributes.state == "opted_out"


def test_subscription_preference_record_without_if_match(client: LimeGoClient, respx_mock) -> None:
    route = respx_mock.put(f"{API}/contacts/{CONTACT}/subscription-preferences/{STYPE}").mock(
        return_value=jsonapi(200, {"data": preference(), "meta": {"applied": True, "reason": None}}))
    client.contacts.subscription_preferences.record(
        CONTACT, STYPE, SubscriptionPreferenceWrite(state="opted_in", occurred_at=CHECKED))
    assert "if-match" not in route.calls.last.request.headers
    with pytest.raises(ValidationError):
        SubscriptionPreferenceWrite(state="no_consent", occurred_at=CHECKED)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        SubscriptionPreferenceWrite(state="opted_in", occurred_at=CHECKED, consent_text="x" * 2001)


async def test_async_leads_and_preferences(async_client, respx_mock) -> None:
    respx_mock.patch(f"{API}/leads/{LEAD}").mock(return_value=jsonapi(200, {"data": lead("43")}, etag='"43"'))
    respx_mock.get(f"{API}/contacts/{CONTACT}/subscription-preferences").mock(return_value=jsonapi(
        200, {"data": [preference()], "meta": {"contact_etag": "e", "global_consent": "none", "paused_until": None}}))
    updated = await async_client.leads.update(LEAD, LeadUpdate(sublime_context=None), if_match='"42"')
    assert updated.etag == '"43"'
    page = await async_client.contacts.subscription_preferences.list(CONTACT)
    assert page.global_consent == "none" and page.paused_until is None
