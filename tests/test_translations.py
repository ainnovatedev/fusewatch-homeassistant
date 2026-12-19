"""Tests that every question is explained, in Dutch and in English."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from homeassistant.data_entry_flow import section

from custom_components.fusewatch import config_flow

FOLDER = Path(config_flow.__file__).parent / "translations"
LANGUAGES = ("nl", "en")
KEY, METER, COSTS, METER_KEY = (
    config_flow.KEY_SCHEMA,
    config_flow.METER_SCHEMA,
    config_flow.costs_schema({}),
    config_flow.METER_KEY_SCHEMA,
)
FORMS = {
    "config": {
        "user": KEY,
        "reauth_confirm": KEY,
        "reconfigure": KEY,
        "meter": METER,
        "costs": COSTS,
    },
    "options": {
        "meter": METER,
        "costs": COSTS,
        "meter_key": METER_KEY,
        "meter_key_missing_meters": METER_KEY,
    },
}


def _texts(language: str) -> dict[str, Any]:
    return json.loads((FOLDER / f"{language}.json").read_text())


def _paths(texts: dict[str, Any], start: str = "") -> Iterator[str]:
    for key, value in texts.items():
        path = f"{start}{key}"
        if isinstance(value, dict):
            yield from _paths(value, f"{path}.")
        else:
            assert value.strip(), path
            yield path


def _fields() -> Iterator[tuple[str, str]]:
    """Yield where the texts of each field on each screen belong."""
    for flow, steps in FORMS.items():
        for step, schema in steps.items():
            for key, value in schema.schema.items():
                start = f"{flow}.step.{step}"
                if isinstance(value, section):
                    for field in value.schema.schema:
                        yield f"{start}.sections.{key}", str(field)
                else:
                    yield start, str(key)


def test_both_languages_have_the_same_texts() -> None:
    dutch, english = (set(_paths(_texts(language))) for language in LANGUAGES)
    assert dutch ^ english == set()


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_field_is_explained(language: str) -> None:
    present = set(_paths(_texts(language)))
    expected = {
        f"{start}.{kind}.{field}"
        for start, field in _fields()
        for kind in ("data", "data_description")
    }
    assert expected - present == set()


def test_sending_meter_readings_has_its_other_texts() -> None:
    expected = {
        "options.step.init.menu_options.meter_key",
        "options.error.read_key",
        "options.error.invalid_meter_key",
        "issues.meter_key_refused.title",
        "issues.meter_key_refused.description",
    }
    assert expected - set(_paths(_texts("nl"))) == set()
