"""Tests for the list_clients action."""

from __future__ import annotations

from types import SimpleNamespace

from homeassistant.config_entries import ConfigEntryState
import pytest

from custom_components.tplink_deco.const import COORDINATOR_CLIENTS_KEY
from custom_components.tplink_deco.const import DOMAIN
from custom_components.tplink_deco.const import SERVICE_LIST_CLIENTS
from custom_components.tplink_deco.coordinator import TpLinkDecoClient
from custom_components.tplink_deco.services import async_setup_services


def _client(mac, client_type, online=True):
    client = TpLinkDecoClient(mac)
    client.name = f"name-{mac}"
    client.client_type = client_type
    client.online = online
    return client


@pytest.fixture
def hass():
    handlers = {}
    clients = {
        "a": _client("a", "phone"),
        "b": _client("b", "Phone", online=False),
        "c": _client("c", "tv"),
        "d": _client("d", None),
    }
    entry = SimpleNamespace(
        entry_id="e1", domain=DOMAIN, state=ConfigEntryState.LOADED, title="E1"
    )
    hass = SimpleNamespace(
        data={DOMAIN: {"e1": {COORDINATOR_CLIENTS_KEY: SimpleNamespace(data=clients)}}},
        config_entries=SimpleNamespace(
            async_entries=lambda domain: [entry],
            async_get_entry=lambda entry_id: entry,
        ),
        services=SimpleNamespace(
            async_register=lambda domain, service, handler, schema, supports_response: handlers.update(
                {service: (handler, schema)}
            )
        ),
    )
    async_setup_services(hass)
    hass.handlers = handlers
    return hass


async def _list(hass, **data):
    handler, schema = hass.handlers[SERVICE_LIST_CLIENTS]
    return await handler(SimpleNamespace(data=schema(data)))


@pytest.mark.asyncio
async def test_list_clients_without_filter_returns_all(hass):
    result = await _list(hass)
    assert result["count"] == 4
    assert {c["mac"] for c in result["clients"]} == {"a", "b", "c", "d"}


@pytest.mark.asyncio
async def test_list_clients_filters_by_type_case_insensitive(hass):
    result = await _list(hass, client_type="PHONE")
    assert result["count"] == 2
    assert {c["mac"] for c in result["clients"]} == {"a", "b"}


@pytest.mark.asyncio
async def test_list_clients_filters_by_several_types(hass):
    result = await _list(hass, client_type=["phone", "tv"])
    assert result["count"] == 3


@pytest.mark.asyncio
async def test_list_clients_missing_type_never_matches(hass):
    result = await _list(hass, client_type="other")
    assert result == {"count": 0, "clients": []}


@pytest.mark.asyncio
async def test_list_clients_filters_online(hass):
    result = await _list(hass, online=True)
    assert {c["mac"] for c in result["clients"]} == {"a", "c", "d"}

    result = await _list(hass, online=False)
    assert {c["mac"] for c in result["clients"]} == {"b"}


@pytest.mark.asyncio
async def test_list_clients_combines_type_and_online(hass):
    result = await _list(hass, client_type="phone", online=True)
    assert {c["mac"] for c in result["clients"]} == {"a"}
