# Changelog

All notable changes to `qls-lime-go-agentic` are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions are
CalVer: `YY.M.D[.N]` up to 26.10.14, `YYYY.M.D[.N]` from 2026.10.15 (sorts after the
older versions under PEP 440).

## [2026.12.21] - 2026-12-21

### Added
- Leads (scopes `leads:read`, `leads:write`): `leads` (list/get with `include`, and
  `update(LeadUpdate(sublime_context=SublimeContext(...)))`, the only writable field),
  plus read-only `lead_lists`, `lead_list_memberships` and `lead_takeovers` (list/get with
  `include`). Filters `LeadFilter` and `LeadListMembershipFilter`.
- Marketing consent (scopes `consent:read`, `consent:write`): read-only
  `subscription_types`, and `contacts.subscription_preferences.list(contact_id)` /
  `.record(contact_id, type_id, SubscriptionPreferenceWrite(...))`
  (`GET`/`PUT /api/v1/contacts/{contact_id}/subscription-preferences[/{type_id}]`).
- `ActivityFilter` gained `company`, `contact` and `deal`.
- `consent:*` and `leads:*` added to `ALL_SCOPES`. The new types are typed in `included`.
  Lime's production API has 88 operations (was 75); the spec version stayed 1.0.0.

- Release workflow (`.github/workflows/release.yml`): a pushed `v*` tag that matches the
  package version builds and publishes to PyPI with Trusted Publishing (no API token).
  See "Releasing" in the README.

### Changed
- `scripts/fetch_spec.py` (and so CI) fetches the spec from production
  (`https://agentic.lime-go.com/docs/api/openapi.json`); staging is locked and failed
  every build. The conformance test resolves `$ref` (owners now refer to `Owner`).
- `SyncIncludeReadResource` / `AsyncIncludeReadResource` carry `include=` on read-only
  resources; the CRUD resources build on them (same behaviour as before).

### Fixed
- `lime_go_agentic.__version__` said `2026.11.17` in the `2026.11.22` release; a test now
  keeps it equal to `pyproject.toml`.

### Removed
- The named environment `staging`. `environment="staging"` / `LIME_GO_ENV=staging` now
  raises `ConfigurationError`; pass `base_url` for any other instance. `.env.example`
  and the docstring examples use `prod`.

## [2026.11.22] - 2026-11-22

### Added
- `environment="prod"` resolves to `https://agentic.lime-go.com`. Lime moved organizations
  there from `agentic.staging.lime-go.com` after the beta (see `docs/OPEN_QUESTIONS.md` 1).

## [2026.11.17] - 2026-11-17 (not on PyPI; shipped in 2026.11.22)

### Added
- Tickets: `tickets.create(TicketCreate(...))` hands a chatbot conversation to the Lime
  support inbox (`POST /api/v1/tickets`, scope `tickets:create`, create only). Request
  model `TicketCreate` with a `TicketMessage` transcript (`customer` | `assistant` |
  `agent`); the 201 receipt parses as `Ticket` (`number`, `status`, `source`).
  `tickets:create` added to `ALL_SCOPES`. Lime added the operation to the live API (75
  operations); the spec version stayed 1.0.0, the conformance test caught the change.

## [2026.10.15] - 2026-10-15

### Added
- Tasks: `description_format` (`plain_text` | `markdown`) on `TaskCreate` / `TaskUpdate` and
  the read model (`unknown` is reserved in responses; omitted means `plain_text`). Lime
  added Markdown task descriptions (headings, bold, lists, clickable links) to the live
  API; the spec version stayed 1.0.0, the conformance test caught the change.

## [26.10.14] - 2026-10-14

First public release on PyPI.

### Changed
- Lime's OpenAPI spec is no longer redistributed: `scripts/fetch_spec.py` downloads it for
  the conformance test (CI fetches the live spec on every run and requires it). The sdist
  excludes `spec/`.
- Verified read-only against the live API: every list/get resource parses the real
  responses. `tests/test_live_fixtures.py` runs on recorded, sanitized payloads
  (`tests/fixtures/live/`, produced by `scripts/record_fixtures.py`).
- `Resource.etag` falls back to `"<id>:<revision>"` from `meta.revision`, the ETag format the
  API uses, so list items can be passed as `if_match=` without a `get()` first.
  `MissingETagError` now only applies to resources without a revision (`owners`).
- Documented live write behaviour: upsert of an existing record needs `if_match` (428) and
  returned 409 with it; use `update` (PATCH) for changes. The change feed is filtered by
  the token's read scopes.

### Fixed
- `Config(scopes="a b")` sent one scope per character; a space-separated string is now split.

## [26.10.10] - 2026-10-10 (unreleased, not on PyPI)

### Added
- First version, written against the Lime Go Agentic OpenAPI spec v1.0.0 (pilot).
- Sync (`LimeGoClient`) and async (`AsyncLimeGoClient`) clients covering all 74 operations:
  companies, contacts, deals, activities and tasks (list/iter/get/create/upsert/update/
  delete), to-many relationship endpoints, reference data (owners, stages, tags, activity
  types, custom-field definitions) and the change feed.
- OAuth2 client-credentials token cache with refresh before expiry and a single retry on
  401; optional scope restriction.
- Automatic `Idempotency-Key` on every write, stable across retries; ETag/`If-Match`
  support with `MissingETagError` for list items.
- Typed write models mirroring the spec constraints; pydantic mypy plugin with typed
  constructors.
- `tests/test_spec_conformance.py`: models, filters, scopes and endpoint coverage are
  checked against the vendored `spec/openapi.json`.
