"""Tests for the calculation rules, without Home Assistant."""

import json
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.fusewatch.costs import (
    GAS,
    Ledger,
    day_bounds,
    day_cost,
    total_cost,
)

AMSTERDAM = ZoneInfo("Europe/Amsterdam")
TODAY = date(2026, 12, 20)
YESTERDAY = date(2026, 12, 19)
QUARTER = 900


def at(hour: int, minute: int = 0, day: date = TODAY, second: int = 0) -> float:
    """Return a moment on the Dutch clock."""
    return datetime(
        day.year, day.month, day.day, hour, minute, second, tzinfo=AMSTERDAM
    ).timestamp()


def prices(day: date, buy=lambda i: 0.2, sell=lambda i: 0.1) -> list[dict]:
    """Return a price for every quarter of a day."""
    start, end = day_bounds(day)
    return [
        {"start_ts": ts, "buy_eur_kwh": buy(i), "sell_eur_kwh": sell(i)}
        for i, ts in enumerate(range(start, end, QUARTER))
    ]


def feed(ledger: Ledger, sensor: str, *readings: tuple[float, float]) -> None:
    for ts, value in readings:
        ledger.read(sensor, ts, value)


def electricity(
    ledger: Ledger, now: float, day: date = TODAY, usage=("in",), feed_in=(), fixed=None
):
    return day_cost(ledger, day, now, usage, feed_in, fixed or {})


def steady(
    ledger: Ledger, sensor: str, start: float, end: float, kwh: float = 0.0
) -> None:
    """Read a meter every quarter; each quarter uses the same energy."""
    for i in range(int(end - start) // QUARTER + 1):
        ledger.read(sensor, start + i * QUARTER, 100 + i * kwh)


def test_each_quarter_has_its_own_price() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.10 + i / 100))
    feed(ledger, "in", (at(0), 10.0), (at(0, 15), 11.0), (at(0, 30), 13.0))
    cost = electricity(ledger, at(0, 30))
    assert cost.total == pytest.approx(1 * 0.10 + 2 * 0.11)
    assert not cost.approximate


def test_use_across_a_quarter_change_is_split_by_time() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.10 + i / 10))
    feed(ledger, "in", (at(0), 10), (at(0, 10), 10), (at(0, 20), 11))
    cost = electricity(ledger, at(0, 20))
    assert cost.total == pytest.approx(0.5 * 0.10 + 0.5 * 0.20)
    assert not cost.approximate


def test_full_day_equals_the_sum_per_quarter() -> None:
    weights = [1 + (i * 7) % 13 for i in range(96)]
    used = [18.78 * weight / sum(weights) for weight in weights]
    tariff = [round(0.05 + (i * 37 % 29) / 100, 5) for i in range(96)]
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: tariff[i]))
    stand = 4321.0
    ledger.read("in", at(0), stand)
    for i, kwh in enumerate(used):
        stand += kwh
        ledger.read("in", at(0) + (i + 1) * QUARTER, stand)
    meter = ledger.meters["in"]
    assert sum(meter.quarters.values()) == pytest.approx(18.78, abs=1e-9)
    cost = electricity(ledger, at(0) + 96 * QUARTER)
    expected = sum(kwh * price for kwh, price in zip(used, tariff, strict=True))
    assert cost.total == pytest.approx(expected, abs=1e-9)
    assert not cost.approximate


def test_gap_is_spread_evenly_and_approximate() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.10 if i < 4 else 0.30))
    feed(ledger, "in", (at(0), 10), (at(2), 14))
    cost = electricity(ledger, at(2))
    assert cost.total == pytest.approx(2 * 0.10 + 2 * 0.30)
    assert cost.approximate


def test_gap_across_midnight_counts_for_both_days() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(YESTERDAY, buy=lambda i: 0.10))
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.30))
    steady(ledger, "in", at(0, day=YESTERDAY), at(22, day=YESTERDAY))
    feed(ledger, "in", (at(1), 103))
    yesterday = electricity(ledger, at(1), YESTERDAY)
    today = electricity(ledger, at(1))
    assert (yesterday.total, today.total) == pytest.approx((0.20, 0.30))
    assert yesterday.approximate
    assert today.approximate


def poll(
    ledger: Ledger, start: float, end: float, value: float, reported: float
) -> None:
    """Read a meter every minute while it keeps showing its last report."""
    for ts in range(int(start), int(end), 60):
        ledger.read("in", ts, value, reported)


def test_jump_after_silence_is_spread_like_a_gap() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.10 if i < 4 else 0.30))
    poll(ledger, at(0), at(2), 10, reported=at(0))
    ledger.read("in", at(2), 14, at(2))
    cost = electricity(ledger, at(2))
    assert cost.total == pytest.approx(2 * 0.10 + 2 * 0.30)
    assert cost.approximate


def test_jump_after_a_long_silence_is_not_a_replaced_meter() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    poll(ledger, at(0), at(10), 10, reported=at(0))
    ledger.read("in", at(10), 30, at(10))
    assert electricity(ledger, at(10)).total == pytest.approx(20 * 0.2)


def test_jump_after_silence_across_midnight_counts_for_both_days() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(YESTERDAY, buy=lambda i: 0.10))
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.30))
    steady(ledger, "in", at(0, day=YESTERDAY), at(22, day=YESTERDAY))
    silent_since = at(22, day=YESTERDAY)
    poll(ledger, silent_since, at(1), 100, reported=silent_since)
    ledger.read("in", at(1), 103, at(1))
    yesterday = electricity(ledger, at(1), YESTERDAY)
    today = electricity(ledger, at(1))
    assert (yesterday.total, today.total) == pytest.approx((0.20, 0.30))
    assert yesterday.approximate
    assert today.approximate


@pytest.mark.parametrize("repeats", [True, False])
def test_quiet_house_is_exact(repeats: bool) -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.10 if i < 12 else 0.30))
    for minute in range(181):
        ts = at(0) + minute * 60
        ledger.read("in", ts, 10, ts if repeats else at(0))
    # 11 kW from the first minute, such as a car that starts to charge.
    for minute in range(1, 16):
        ts = at(3) + minute * 60
        ledger.read("in", ts, 10 + minute * 11 / 60, ts)
    cost = electricity(ledger, at(3, 15))
    assert cost.total == pytest.approx(11 / 4 * 0.30)
    assert not cost.approximate


def test_gas_meter_that_reports_every_hour_is_exact() -> None:
    ledger = Ledger()
    for minute in range(6 * 60 + 1):
        ts, hour = at(0) + minute * 60, minute // 60
        ledger.read("gas", ts, 100 + hour * 4, at(hour), GAS)
        ledger.note_gas_price(ts, 1.5)
    cost = day_cost(ledger, TODAY, at(6), ("gas",), (), {}, gas=True)
    assert cost.total == pytest.approx(24 * 1.5)
    assert not cost.approximate


def test_gas_after_a_silent_night_counts_for_both_days() -> None:
    ledger = Ledger()
    silent_since = at(20, day=YESTERDAY)
    for ts in range(int(silent_since), int(at(4)), 60):
        ledger.read("gas", ts, 100, silent_since, GAS)
    ledger.read("gas", at(4), 108, at(4), GAS)
    ledger.note_gas_price(silent_since, 1.0)
    ledger.note_gas_price(at(4), 1.0)
    for day in (YESTERDAY, TODAY):
        cost = day_cost(ledger, day, at(4), ("gas",), (), {}, gas=True)
        assert cost.total == pytest.approx(4)
        assert cost.approximate


def test_silence_is_remembered_and_the_old_form_stays_readable() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.10 if i < 4 else 0.30))
    poll(ledger, at(0), at(1, 50), 10, reported=at(0))
    stored = json.loads(json.dumps(ledger.as_dict()))
    ledger = Ledger.from_dict(stored)
    ledger.read("in", at(2), 14, at(2))
    assert electricity(ledger, at(2)).total == pytest.approx(0.80)

    del stored["meters"]["in"]["last_reported"]
    ledger = Ledger.from_dict(stored)
    ledger.read("in", at(2), 14, at(2))
    assert electricity(ledger, at(2)).total == pytest.approx(4 * 0.30)


def test_gap_without_use_is_exact() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "in", (at(0), 10), (at(3), 10))
    cost = electricity(ledger, at(3))
    assert (cost.total, cost.approximate) == (0, False)


def test_silent_meter_makes_the_day_approximate() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "in", (at(0), 10), (at(0, 15), 11))
    assert not electricity(ledger, at(0, 20)).approximate
    assert electricity(ledger, at(1)).approximate


@pytest.mark.parametrize("after", [0.0, 9.0, 5000.0])
def test_replaced_meter_starts_again(after: float) -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "in", (at(0), 10), (at(0, 15), 11))
    feed(ledger, "in", (at(0, 16), after), (at(0, 17), after + 1))
    cost = electricity(ledger, at(0, 17))
    assert cost.total == pytest.approx(2 * 0.2)
    assert cost.approximate


def test_short_drop_to_zero_does_not_count_the_whole_meter() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "in", (at(0), 5000), (at(0, 1), 0), (at(0, 2), 5000.1))
    assert electricity(ledger, at(0, 2)).total == 0


def test_late_price_still_counts() -> None:
    ledger = Ledger()
    all_prices = prices(TODAY, buy=lambda i: 0.10 + i / 10)
    ledger.add_prices(all_prices[:1])
    feed(ledger, "in", (at(0), 10), (at(0, 15), 11), (at(0, 30), 12))
    before = electricity(ledger, at(0, 30))
    assert before.total == pytest.approx(0.20)  # second quarter at the known average
    assert before.approximate
    ledger.add_prices(all_prices)
    after = electricity(ledger, at(0, 30))
    assert after.total == pytest.approx(0.30)
    assert not after.approximate


def test_without_any_price_the_amount_is_unknown() -> None:
    ledger = Ledger()
    feed(ledger, "in", (at(0), 10), (at(0, 15), 11))
    cost = electricity(ledger, at(0, 15), fixed={"grid_operator": 1.0})
    assert cost.total is None
    assert cost.approximate
    assert cost.posts == {"grid_operator": 1.0}


def test_missing_price_never_replaces_a_known_one() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    ledger.add_prices(prices(TODAY, buy=lambda i: None, sell=lambda i: None))
    ledger.add_prices([None, {}, {"start_ts": "x", "buy_eur_kwh": 1}])
    ledger.add_prices(None)
    feed(ledger, "in", (at(0), 10), (at(0, 15), 11))
    assert electricity(ledger, at(0, 15)).total == pytest.approx(0.2)


def test_feed_in_without_price_is_approximate() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, sell=lambda i: None))
    feed(ledger, "in", (at(0), 10), (at(0, 15), 11))
    feed(ledger, "out", (at(0), 10), (at(0, 15), 10))
    unused = electricity(ledger, at(0, 15), feed_in=("out",))
    assert (unused.posts["feed_in"], unused.approximate) == (0, False)
    ledger.read("out", at(0, 30), 12)
    ledger.read("in", at(0, 30), 11)
    used = electricity(ledger, at(0, 30), feed_in=("out",))
    assert used.approximate
    assert "feed_in" not in used.posts
    assert used.total == pytest.approx(0.2)


def test_feed_in_and_fixed_amounts() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "in", (at(0), 10), (at(0, 15), 11))
    feed(ledger, "out", (at(0), 10), (at(0, 15), 13))
    fixed = {"grid_operator": 1.25, "fixed_costs": 0.2, "tax_reduction": -1.7}
    cost = electricity(ledger, at(0, 15), feed_in=("out",), fixed=fixed)
    assert cost.posts == pytest.approx({"usage": 0.2, "feed_in": 0.3} | fixed)
    assert cost.total == pytest.approx(0.2 - 0.3 + 1.25 + 0.2 - 1.7)


def test_negative_price_lowers_the_cost() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: -0.05, sell=lambda i: -0.10))
    feed(ledger, "in", (at(0), 10), (at(0, 15), 12))
    feed(ledger, "out", (at(0), 10), (at(0, 15), 11))
    cost = electricity(ledger, at(0, 15), feed_in=("out",))
    assert cost.total == pytest.approx(2 * -0.05 + 0.10)
    assert not cost.approximate


def test_two_tariffs_are_added() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "low", (at(0), 500), (at(0, 15), 501))
    feed(ledger, "high", (at(0), 900), (at(0, 15), 900.5))
    cost = electricity(ledger, at(0, 15), usage=("low", "high"))
    assert cost.total == pytest.approx(1.5 * 0.2)
    assert not cost.approximate
    assert electricity(ledger, at(0, 15), usage=("low", "absent")).approximate


def test_restart_loses_and_doubles_nothing() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "in", (at(0), 10), (at(0, 15), 11), (at(0, 20), 11.5))
    ledger = Ledger.from_dict(json.loads(json.dumps(ledger.as_dict())))
    feed(ledger, "in", (at(0, 25), 12), (at(0, 25), 12))
    cost = electricity(ledger, at(0, 25))
    assert cost.total == pytest.approx(2 * 0.2)
    assert not cost.approximate


def test_first_day_is_approximate_and_day_before_unknown() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "in", (at(12), 10), (at(12, 15), 11))
    assert electricity(ledger, at(12, 15)).approximate
    assert electricity(ledger, at(12, 15), YESTERDAY) is None
    assert electricity(Ledger(), at(12, 15)) is None


@pytest.mark.parametrize(
    ("day", "quarters"), [(date(2027, 3, 28), 92), (date(2026, 10, 25), 100)]
)
def test_days_on_which_the_clock_changes(day: date, quarters: int) -> None:
    start, end = day_bounds(day)
    assert (end - start) // QUARTER == quarters
    ledger = Ledger()
    ledger.add_prices(prices(day))
    steady(ledger, "in", start - QUARTER, end + QUARTER, kwh=1)
    cost = electricity(ledger, end + QUARTER, day)
    assert cost.total == pytest.approx(quarters * 0.2)
    assert not cost.approximate


def test_summer_day_starts_at_22_utc() -> None:
    start, _ = day_bounds(date(2026, 7, 1))
    assert start == datetime(2026, 6, 30, 22, tzinfo=UTC).timestamp()


def test_clock_set_back_counts_once() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "in", (at(0), 10), (at(1), 11), (at(0, 50), 12), (at(1), 13))
    assert sum(ledger.meters["in"].quarters.values()) == pytest.approx(3)


def test_only_today_and_yesterday_are_kept() -> None:
    ledger = Ledger()
    for day in (date(2026, 12, 18), YESTERDAY, TODAY):
        ledger.add_prices(prices(day))
    steady(ledger, "in", at(0, day=date(2026, 12, 18)), at(1), kwh=1)
    ledger.prune(at(1), {"in"})
    first = day_bounds(YESTERDAY)[0]
    assert min(ledger.meters["in"].quarters) == min(ledger.buy) == first
    assert not electricity(ledger, at(1), YESTERDAY).approximate
    ledger.prune(at(1), {"other"})
    assert ledger.meters == {}


def test_gas_uses_the_price_of_the_moment() -> None:
    ledger = Ledger()
    ledger.read("gas", at(0), 100)
    ledger.note_gas_price(at(0), 1.0)
    ledger.read("gas", at(0, 15), 101)
    ledger.note_gas_price(at(0, 15), 2.0)
    ledger.read("gas", at(0, 30), 102)
    cost = day_cost(
        ledger, TODAY, at(0, 30), ("gas",), (), {"grid_operator": 0.5}, gas=True
    )
    assert cost.total == pytest.approx(1 * 1.0 + 1 * 2.0 + 0.5)
    assert not cost.approximate


def test_gas_price_after_a_gap_fills_the_gap() -> None:
    ledger = Ledger()
    ledger.read("gas", at(0), 100)
    ledger.note_gas_price(at(0), 1.0)
    ledger.note_gas_price(at(1), 2.0)
    ledger.read("gas", at(1), 104)
    cost = day_cost(ledger, TODAY, at(1), ("gas",), (), {}, gas=True)
    assert cost.total == pytest.approx(1 * 1.0 + 3 * 2.0)
    assert cost.approximate


def test_total_adds_every_post() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    feed(ledger, "in", (at(0), 10), (at(0, 15), 11))
    power = electricity(ledger, at(0, 15), fixed={"grid_operator": 1.0})
    ledger.note_gas_price(at(0), 1.5)
    feed(ledger, "gas", (at(0), 10), (at(0, 15), 11))
    gas = day_cost(
        ledger, TODAY, at(0, 15), ("gas",), (), {"grid_operator": 0.5}, gas=True
    )
    total = total_cost([power, gas])
    assert total.posts == pytest.approx({"usage": 1.7, "grid_operator": 1.5})
    assert total.total == pytest.approx(3.2)
    assert total_cost([power, None]) is None


@pytest.mark.parametrize("lost", ["low", "out"])
def test_day_without_a_reading_of_a_chosen_meter_is_unknown(lost: str) -> None:
    ledger = Ledger()
    ledger.add_prices(prices(YESTERDAY) + prices(TODAY))
    for sensor in ("low", "high", "out"):
        end = at(12, day=YESTERDAY) if sensor == lost else at(18)
        steady(ledger, sensor, at(0, day=YESTERDAY), end)
    chosen = {"usage": ("low", "high"), "feed_in": ("out",)}
    fixed = {"grid_operator": 1.25}
    today = electricity(ledger, at(18), fixed=fixed, **chosen)
    assert (today.total, today.posts, today.approximate) == (None, fixed, True)
    yesterday = electricity(ledger, at(18), YESTERDAY, fixed=fixed, **chosen)
    assert (yesterday.total, yesterday.approximate) == (1.25, True)


def test_only_meter_not_read_today_is_unknown() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    steady(ledger, "in", at(0, day=YESTERDAY), at(12, day=YESTERDAY))
    assert electricity(ledger, at(18), fixed={"grid_operator": 1.25}) is None


def test_short_interruption_at_midnight_is_not_unknown() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    steady(ledger, "in", at(0, day=YESTERDAY), at(23, 45, day=YESTERDAY))
    ledger.read("in", at(23, 55, day=YESTERDAY), 100)
    assert electricity(ledger, at(0, 5)).total == 0
    assert electricity(ledger, at(0, 30)) is None
    ledger.read("in", at(0, 31), 100)
    assert electricity(ledger, at(0, 31)).total == 0


def stored(ledger: Ledger) -> Ledger:
    """Return what is left of a ledger after a restart."""
    return Ledger.from_dict(json.loads(json.dumps(ledger.as_dict())))


@pytest.mark.parametrize("used", [3, 8])
@pytest.mark.parametrize("old_for", [1, 5])
def test_restored_old_value_does_not_end_the_gap(used: int, old_for: int) -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.10 if i < 36 else 0.45))
    for minute in range(6 * 60 + 1):
        ledger.read("in", at(0, 0) + minute * 60, 100)
    back = at(9)
    for minute in range(old_for):
        ledger = stored(ledger)
        ledger.read("in", back + minute * 60, 100, back)
    now = back + old_for * 60
    ledger.read("in", now, 100 + used)
    cost = electricity(ledger, now)
    share = old_for / (180 + old_for)
    assert cost.total == pytest.approx(used * (0.10 * (1 - share) + 0.45 * share))
    assert cost.approximate


def test_house_that_stays_quiet_after_a_restart_is_exact() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY, buy=lambda i: 0.10 if i < 40 else 0.45))
    for minute in range(6 * 60 + 1):
        ledger.read("in", at(0) + minute * 60, 100)
    for minute in range(61):
        ledger.read("in", at(9) + minute * 60, 100)
    quiet = electricity(ledger, at(10))
    assert (quiet.total, quiet.approximate) == (0, False)
    # The meter kept reporting, so this is use of the moment: 11 kW per 5 minutes.
    ledger.read("in", at(10, 5), 100 + 11 / 12)
    cost = electricity(ledger, at(10, 5))
    assert cost.total == pytest.approx(11 / 12 * 0.45)
    assert not cost.approximate


def test_use_after_a_short_restart_is_exact() -> None:
    ledger = Ledger()
    ledger.add_prices(prices(TODAY))
    for minute in (*range(361), 365, 366):
        ledger.read("in", at(0) + minute * 60, 100)
    ledger.read("in", at(6, 7), 100.5)
    cost = electricity(ledger, at(6, 7))
    assert cost.total == pytest.approx(0.1)
    assert not cost.approximate


def test_corrected_fixed_gas_price_counts_for_today_only() -> None:
    ledger = Ledger()
    for ts in range(int(at(12, day=YESTERDAY)), int(at(12)), QUARTER):
        ledger.read("gas", ts, 100 + (ts - at(12, day=YESTERDAY)) / 7200)
        ledger.note_gas_price(ts, 14, whole_day=True)
    ledger = stored(ledger)
    ledger.read("gas", at(12), 112)
    ledger.note_gas_price(at(12), 1.4, whole_day=True)
    for day, total in ((YESTERDAY, 6 * 14), (TODAY, 6 * 1.4)):
        cost = day_cost(ledger, day, at(12), ("gas",), (), {}, gas=True)
        assert cost.total == pytest.approx(total)
