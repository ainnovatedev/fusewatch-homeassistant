"""Shared fixtures: a fabricated portal response and a config entry."""

import re
from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry

AGENT_ID = "agent-a"
KEY = "fwl_not-a-real_key"
OTHER_KEY = "fwl_another-fake_key"
URL = re.compile(r"^https://app\.fusewatch\.com/api/v1/lezen\?")
NOON_TS = 1_797_764_400  # 2026-12-20 12:00 in Amsterdam


@pytest.fixture
def payload() -> dict[str, Any]:
    """Return a complete response at noon with a distinct price per quarter."""
    return {
        "agent_id": AGENT_ID,
        "name": "Dorpsstraat 1",
        "updated": "2026-12-20T11:59:30+01:00",
        "updated_ts": NOON_TS - 30,
        "online": True,
        "battery_soc": 64,
        "battery_w": -1200,
        "grid_w": 350,
        "house_w": 900,
        "solar_w": 1750,
        "mode": "charge",
        "best_moment": {
            "now_good": True,
            "color": "green",
            "flat": False,
            "start": "2026-12-20T12:00:00+01:00",
            "start_ts": NOON_TS,
            "end": "2026-12-20T14:00:00+01:00",
            "end_ts": NOON_TS + 7200,
            "starts_in_minutes": 0,
            "text": "Now is a good moment",
        },
        "car_charging": {
            "now_good": False,
            "start": "2026-12-20T13:00:00+01:00",
            "end": "2026-12-20T15:00:00+01:00",
            "starts_in_minutes": 60,
            "energy_kwh": 12.5,
            "power_kw": 7.4,
            "text": "Charge from 13:00",
        },
        "prices": [
            {
                "start_ts": NOON_TS + (i - 4) * 900,
                "buy_eur_kwh": round(0.20 + (i - 4) / 100, 2),
                "sell_eur_kwh": None,
            }
            for i in range(12)
        ],
        "quarters": [
            {
                "start_ts": NOON_TS + i * 900,
                "mode": "charge" if i < 4 else "normal",
                "target_soc": 80,
                "price_eur_kwh": 0.2,
            }
            for i in range(8)
        ],
        "live": {
            "headline": "The battery is charging.",
            "battery_kwh": 21.1,
            "battery_temp_c": 31.0,
            "solar_today_kwh": 17.2,
            "house_today_kwh": 6.4,
            "grid_import_today_kwh": 32.9,
            "grid_export_today_kwh": 28.7,
            "battery_charge_today_kwh": 30.0,
            "battery_discharge_today_kwh": 15.0,
            "battery_gain_today_eur": 0.79,
            "battery_gain_month_eur": -21.5,
            "battery_gain_year_eur": 304.25,
            "plan": [],
            "history": [{"start_ts": NOON_TS - 300, "battery_soc": 63.5}],
        },
        "fuse": {
            "measured_ts": NOON_TS - 30,
            "fuse_a": 25,
            "limit_a": 23,
            "assumed_fuse_a": None,
            "phases": [
                {"name": "L1", "amp": 12.3, "watt": 2830, "level": "room"},
                {"name": "L2", "amp": 3.1, "watt": -710, "level": "room"},
                {"name": "L3", "amp": None, "watt": None, "level": None},
            ],
            "protection": "protected",
            "protection_text": "Main fuse protected",
        },
    }


@pytest.fixture
def entry() -> MockConfigEntry:
    """Return a configured agent."""
    return MockConfigEntry(
        domain="fusewatch",
        title="Dorpsstraat 1",
        unique_id=AGENT_ID,
        data={"api_key": KEY},
    )
