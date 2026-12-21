from __future__ import annotations

import pytest

from lime_go_agentic import Config, ConfigurationError, LimeGoClient


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    for key in list(os.environ):
        if key.startswith("LIME_GO_"):
            monkeypatch.delenv(key)


def test_no_default_environment() -> None:
    with pytest.raises(ConfigurationError, match="base_url"):
        Config(client_id="a", client_secret="b")


def test_staging_is_no_longer_a_named_environment() -> None:
    """Lime locked staging after moving organizations to prod (QLS on 2026-11-20)."""
    with pytest.raises(ConfigurationError, match="Unknown environment"):
        Config(client_id="a", client_secret="b", environment="staging")


def test_prod_environment_resolves_base_url() -> None:
    cfg = Config(client_id="a", client_secret="b", environment="PROD")
    assert cfg.base_url == "https://agentic.lime-go.com"
    assert cfg.token_url == "https://agentic.lime-go.com/oauth/token"


def test_unknown_environment_requires_base_url() -> None:
    with pytest.raises(ConfigurationError):
        Config(client_id="a", client_secret="b", environment="sandbox")
    cfg = Config(client_id="a", client_secret="b", environment="sandbox", base_url="https://x.example/")
    assert cfg.base_url == "https://x.example"


def test_missing_credentials() -> None:
    with pytest.raises(ConfigurationError):
        Config(client_id="", client_secret="b", environment="prod")


def test_from_env_is_environment_first(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIME_GO_ENV", "prod")
    monkeypatch.setenv("LIME_GO_CLIENT_ID", "generic")
    monkeypatch.setenv("LIME_GO_PROD_CLIENT_ID", "prod-id")
    monkeypatch.setenv("LIME_GO_PROD_CLIENT_SECRET", "prod-secret")
    monkeypatch.setenv("LIME_GO_PROD_BASE_URL", "https://prod.example")
    monkeypatch.setenv("LIME_GO_SCOPES", "deals:read  changes:read")
    cfg = Config.from_env()
    assert (cfg.client_id, cfg.client_secret, cfg.base_url) == ("prod-id", "prod-secret", "https://prod.example")
    assert cfg.scopes == ("deals:read", "changes:read")


@pytest.mark.parametrize("scopes", ["deals:read changes:read", ["deals:read", "changes:read"]])
def test_scopes_accept_string_or_sequence(scopes: object) -> None:
    cfg = Config(client_id="c", client_secret="s", environment="prod", scopes=scopes)  # type: ignore[arg-type]
    assert cfg.scopes == ("deals:read", "changes:read")


def test_client_rejects_config_plus_kwargs() -> None:
    cfg = Config(client_id="a", client_secret="b", environment="prod")
    with pytest.raises(TypeError):
        LimeGoClient(cfg, client_id="x")


def test_module_version_matches_pyproject() -> None:
    """The release workflow refuses a tag unless both versions match."""
    import re
    from pathlib import Path

    import lime_go_agentic

    pyproject = (Path(__file__).parent.parent / "pyproject.toml").read_text()
    match = re.search(r'^version = "([^"]+)"', pyproject, re.M)
    assert match and lime_go_agentic.__version__ == match[1]
