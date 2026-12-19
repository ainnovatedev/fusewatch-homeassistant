"""The Fusewatch item in the sidebar, and who may open the Live screen in it."""

from http import HTTPStatus
from pathlib import Path
from typing import Any

import voluptuous as vol
from aiohttp import web
from homeassistant.auth.models import User
from homeassistant.components import panel_custom, websocket_api
from homeassistant.components.frontend import async_panel_exists, async_remove_panel
from homeassistant.components.http import (
    KEY_HASS,
    KEY_HASS_USER,
    HomeAssistantView,
    StaticPathConfig,
)
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntry
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant, callback
from homeassistant.loader import async_get_integration

from .const import CONF_SHOW_TO_ALL_USERS, DOMAIN

VIEW_URL = "https://app.fusewatch.com/kijk"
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
    hass.http.register_view(LiveUrlView)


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


def _may_view_live(user: User, entry: ConfigEntry) -> bool:
    return user.is_admin or entry.options.get(CONF_SHOW_TO_ALL_USERS) is True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/agents"})
@callback
def websocket_agents(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """List the agents, for every user; the name is the title of the entry."""
    connection.send_result(
        msg["id"],
        [
            {
                "entry_id": entry.entry_id,
                "name": entry.title,
                "needs_key": any(entry.async_get_active_flows(hass, {SOURCE_REAUTH})),
            }
            for entry in hass.config_entries.async_entries(
                DOMAIN, include_disabled=False
            )
        ],
    )


class LiveUrlView(HomeAssistantView):
    """Gives the Live address, which contains the read key of the agent.

    Not a websocket command: Home Assistant logs those answers at debug level.
    """

    url = f"/api/{DOMAIN}/live_url/{{entry_id}}"
    name = f"api:{DOMAIN}:live_url"

    async def get(self, request: web.Request, entry_id: str) -> web.Response:
        """Return the address for a user who may open the Live screen."""
        language = request.query.get("language")
        if language not in ("nl", "en"):
            return self.json_message("Unknown language", HTTPStatus.BAD_REQUEST)
        entry = request.app[KEY_HASS].config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN:
            return self.json_message("Agent not found", HTTPStatus.NOT_FOUND)
        if not _may_view_live(request[KEY_HASS_USER], entry):
            # Not raising Unauthorized: that logs a failed login for an ordinary visit.
            return self.json_message("Administrators only", HTTPStatus.FORBIDDEN)
        return self.json(
            {"url": f"{VIEW_URL}?lang={language}#{entry.data[CONF_API_KEY]}"},
            headers={"Cache-Control": "no-store"},
        )
