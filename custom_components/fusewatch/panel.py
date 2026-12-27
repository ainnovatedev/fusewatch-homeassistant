"""The Fusewatch item in the sidebar."""

from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import panel_custom, websocket_api
from homeassistant.components.frontend import async_panel_exists, async_remove_panel
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .const import DOMAIN
from .coordinator import FusewatchConfigEntry

PANEL_FILE = Path(__file__).parent / "frontend" / "fusewatch-panel.js"


async def _async_script_url(hass: HomeAssistant) -> str:
    # The version makes browsers fetch the script again after an update.
    version = (await async_get_integration(hass, DOMAIN)).version
    return f"/{DOMAIN}_static/{version}/{PANEL_FILE.name}"


async def async_setup_panel(hass: HomeAssistant) -> None:
    """Serve the script and answer its questions; once per Home Assistant start."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(await _async_script_url(hass), str(PANEL_FILE), True)]
    )
    websocket_api.async_register_command(hass, websocket_agents)
    websocket_api.async_register_command(hass, websocket_live)


async def async_show_panel(hass: HomeAssistant) -> None:
    """Add the sidebar item, unless another agent already did."""
    script_url = await _async_script_url(hass)
    if async_panel_exists(hass, DOMAIN):
        return
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=DOMAIN,
        webcomponent_name="fusewatch-panel",
        sidebar_title="Fusewatch",
        sidebar_icon="mdi:home-battery",
        module_url=script_url,
    )


@callback
def async_hide_panel_without_agents(hass: HomeAssistant) -> None:
    """Remove the sidebar item when no enabled agent is left."""
    if not hass.config_entries.async_entries(DOMAIN, include_disabled=False):
        async_remove_panel(hass, DOMAIN, warn_if_unknown=False)


def _may_read(hass: HomeAssistant, user: User, entry: FusewatchConfigEntry) -> bool:
    """Return whether the user may read every enabled entity of the agent."""
    if user.is_admin or user.permissions.access_all_entities(POLICY_READ):
        return True
    entities = [
        entity.entity_id
        for entity in er.async_entries_for_config_entry(
            er.async_get(hass), entry.entry_id
        )
        if entity.disabled_by is None
    ]
    # Without entities there is nothing that grants access.
    return bool(entities) and all(
        user.permissions.check_entity(entity_id, POLICY_READ) for entity_id in entities
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/agents"})
@callback
def websocket_agents(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """List the agents the user may read; the name is the title of the entry."""
    entries = hass.config_entries.async_entries(DOMAIN, include_disabled=False)
    readable = [entry for entry in entries if _may_read(hass, connection.user, entry)]
    if entries and not readable:
        connection.send_error(
            msg["id"], websocket_api.ERR_UNAUTHORIZED, "No access to the entities"
        )
        return
    connection.send_result(
        msg["id"],
        [
            {
                "entry_id": entry.entry_id,
                "name": entry.title,
                "needs_key": any(entry.async_get_active_flows(hass, {SOURCE_REAUTH})),
            }
            for entry in readable
        ],
    )


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/live", vol.Required("entry_id"): str}
)
@callback
def websocket_live(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return what the Live page shows of one agent the user may read."""
    entry: FusewatchConfigEntry | None = hass.config_entries.async_get_entry(
        msg["entry_id"]
    )
    if (
        entry is None
        or entry.domain != DOMAIN
        or entry.state is not ConfigEntryState.LOADED
    ):
        connection.send_error(
            msg["id"], websocket_api.ERR_NOT_FOUND, "Agent not found or not loaded"
        )
        return
    if not _may_read(hass, connection.user, entry):
        connection.send_error(
            msg["id"], websocket_api.ERR_UNAUTHORIZED, "No access to the entities"
        )
        return
    coordinator = entry.runtime_data
    received_ts, live = coordinator.live_today or (None, None)
    connection.send_result(
        msg["id"],
        {"received_ts": received_ts, "live": live, "fuse": coordinator.fuse},
    )
