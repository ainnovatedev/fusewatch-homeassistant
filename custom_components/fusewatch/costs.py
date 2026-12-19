"""Energy costs per day from meter readings and the price of each quarter.

Knows nothing about Home Assistant. Times are UTC timestamps, energy is in kWh,
gas in m³ and money in euro. Days follow the Dutch clock.
"""

import math
from collections.abc import Collection, Iterator, Mapping
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Self
from zoneinfo import ZoneInfo

AMSTERDAM = ZoneInfo("Europe/Amsterdam")
QUARTER_SECONDS = 900
# Without a reading for longer than this the use per quarter is a guess. The extra
# seconds allow for a reading that arrives just after the quarter.
MAX_GAP_SECONDS = QUARTER_SECONDS + 30
# More than a house can use: the meter was replaced or reported a wrong value.
# The fixed part leaves room for a meter that reports in large steps.
MAX_JUMP = 5.0
MAX_JUMP_PER_HOUR = 100.0
# Covers today and yesterday, also after a very long gap.
KEPT_SECONDS = 3 * 86400


@dataclass(frozen=True)
class Silence:
    """When a jump after silence is use that piled up instead of use of the moment.

    Many integrations only report changes, so silence alone proves nothing: the jump
    must also be more than a house normally uses between two reports.
    """

    seconds: float
    jump: float


# 18 kW during the minute between two readings, about a full 3x25 A connection.
ELECTRICITY = Silence(seconds=MAX_GAP_SECONDS, jump=0.3)
# Gas meters often report once an hour; 3 m³ is an hour of a large boiler.
GAS = Silence(seconds=2 * 3600, jump=3.0)


def _midnight(day: date) -> int:
    return int(datetime(day.year, day.month, day.day, tzinfo=AMSTERDAM).timestamp())


def day_bounds(day: date) -> tuple[int, int]:
    """Return the start and end of a Dutch day."""
    return _midnight(day), _midnight(day + timedelta(days=1))


def day_of(ts: float) -> date:
    """Return the Dutch day of a moment."""
    return datetime.fromtimestamp(ts, AMSTERDAM).date()


def _quarter(ts: float) -> int:
    return int(ts // QUARTER_SECONDS) * QUARTER_SECONDS


def _quarters(start: float, end: float) -> Iterator[int]:
    """Return every quarter that overlaps with a period."""
    first = max(_quarter(start), _quarter(end - KEPT_SECONDS))
    yield from range(first, math.ceil(end), QUARTER_SECONDS)


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


@dataclass
class Meter:
    """The use per quarter of one meter that only counts up."""

    since: float
    last_ts: float
    last_value: float
    # When the sensor itself last reported; last_ts is when we last looked.
    last_reported: float
    quarters: dict[int, float] = field(default_factory=dict)
    uncertain: set[int] = field(default_factory=set)
    # When the value from before a gap came back. Home Assistant restores old values,
    # so that is no report of the meter itself yet.
    returned: float | None = None

    def read(self, ts: float, value: float, reported: float, silence: Silence) -> None:
        """Add the use since the previous reading, or since a silence began."""
        start, used = self.last_ts, value - self.last_value
        if used:
            self.returned = None
        elif ts - self.last_ts > MAX_GAP_SECONDS:
            self.returned = ts
        if self.returned is not None and reported - self.returned <= silence.seconds:
            self.last_ts = ts
            return
        self.returned = None
        if ts - self.last_reported > silence.seconds and used > silence.jump:
            start = min(start, self.last_reported)
        elapsed = ts - start
        self.last_ts, self.last_value, self.last_reported = ts, value, reported
        jump = MAX_JUMP + MAX_JUMP_PER_HOUR * max(elapsed, 0) / 3600
        if used < 0 or used > jump:
            self.uncertain.update(_quarters(start, ts), [_quarter(ts)])
            return
        if not used:
            return
        if elapsed <= 0:
            self._add(_quarter(ts), used)
            return
        for quarter in _quarters(start, ts):
            overlap = min(quarter + QUARTER_SECONDS, ts) - max(quarter, start)
            self._add(quarter, used * overlap / elapsed)
            if elapsed > MAX_GAP_SECONDS:
                self.uncertain.add(quarter)

    def _add(self, quarter: int, used: float) -> None:
        self.quarters[quarter] = self.quarters.get(quarter, 0.0) + used

    def was_read(self, start: float, end: float, now: float) -> bool:
        """Return whether a day was read; just after midnight it may still come."""
        return self.since < end and self.last_ts >= min(start, now - MAX_GAP_SECONDS)

    def is_exact(self, start: float, end: float) -> bool:
        """Return whether a period was read from start to end."""
        return (
            self.since <= start
            and self.last_ts >= end - MAX_GAP_SECONDS
            and not any(start <= quarter < end for quarter in self.uncertain)
        )


@dataclass(frozen=True)
class DayCost:
    """The posts of one day; feed_in is what it yielded."""

    posts: dict[str, float]
    approximate: bool

    @property
    def total(self) -> float | None:
        """Return the cost, or None when the use could not be priced."""
        if "usage" not in self.posts:
            return None
        return sum(
            -amount if post == "feed_in" else amount
            for post, amount in self.posts.items()
        )


@dataclass
class Ledger:
    """All readings and prices of today and yesterday."""

    meters: dict[str, Meter] = field(default_factory=dict)
    buy: dict[int, float] = field(default_factory=dict)
    sell: dict[int, float] = field(default_factory=dict)
    gas: dict[int, float] = field(default_factory=dict)
    gas_price_ts: float | None = None

    def read(
        self,
        sensor: str,
        ts: float,
        value: float,
        reported: float | None = None,
        silence: Silence = ELECTRICITY,
    ) -> None:
        """Process a meter reading; reported is when the sensor sent it."""
        reported = ts if reported is None else min(reported, ts)
        if meter := self.meters.get(sensor):
            meter.read(ts, value, reported, silence)
        else:
            self.meters[sensor] = Meter(
                since=ts, last_ts=ts, last_value=value, last_reported=reported
            )

    def add_prices(self, prices: Any) -> None:
        """Remember the electricity prices in a portal response."""
        for price in prices if isinstance(prices, list) else []:
            if not isinstance(price, dict) or not _is_number(price.get("start_ts")):
                continue
            quarter = _quarter(price["start_ts"])
            for known, key in ((self.buy, "buy_eur_kwh"), (self.sell, "sell_eur_kwh")):
                if _is_number(price.get(key)):
                    known[quarter] = price[key]

    def note_gas_price(
        self, ts: float, price: float, *, whole_day: bool = False
    ) -> None:
        """Remember the gas price now, also for quarters nobody looked at it.

        With whole_day it replaces the earlier prices of that day.
        """
        if whole_day:
            start, _ = day_bounds(day_of(ts))
            self.gas.update(dict.fromkeys(_quarters(start, ts), price))
        for quarter in (
            *_quarters(min(self.gas_price_ts or ts, ts), ts),
            _quarter(ts),
        ):
            self.gas.setdefault(quarter, price)
        self.gas_price_ts = ts

    def prune(self, now: float, sensors: Collection[str]) -> None:
        """Forget the days before yesterday and meters that are not used."""
        start, _ = day_bounds(day_of(now) - timedelta(days=1))
        self.meters = {k: v for k, v in self.meters.items() if k in sensors}
        for values in (
            self.buy,
            self.sell,
            self.gas,
            *(meter.quarters for meter in self.meters.values()),
        ):
            for quarter in [q for q in values if q < start]:
                del values[quarter]
        for meter in self.meters.values():
            meter.uncertain = {q for q in meter.uncertain if q >= start}

    def as_dict(self) -> dict[str, Any]:
        """Return the content in a form that fits in JSON."""
        data = asdict(self)
        for meter in data["meters"].values():
            meter["uncertain"] = sorted(meter["uncertain"])
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Restore what as_dict returned; JSON turned the quarters into text."""

        def quarters(values: dict[str, float]) -> dict[int, float]:
            return {int(quarter): value for quarter, value in values.items()}

        return cls(
            meters={
                sensor: Meter(
                    since=meter["since"],
                    last_ts=meter["last_ts"],
                    last_value=meter["last_value"],
                    # Missing in readings stored before silence was tracked.
                    last_reported=meter.get("last_reported", meter["last_ts"]),
                    quarters=quarters(meter["quarters"]),
                    uncertain=set(meter["uncertain"]),
                    returned=meter.get("returned"),
                )
                for sensor, meter in data["meters"].items()
            },
            buy=quarters(data["buy"]),
            sell=quarters(data["sell"]),
            gas=quarters(data["gas"]),
            gas_price_ts=data["gas_price_ts"],
        )


def _amount(
    meters: list[Meter | None], prices: Mapping[int, float], start: int, end: int
) -> tuple[float | None, bool]:
    """Return the price of all use in a period and whether every price was known."""
    known = [price for quarter, price in prices.items() if start <= quarter < end]
    amount, complete = 0.0, True
    for meter in meters:
        if meter is None:
            continue
        for quarter, used in meter.quarters.items():
            if not start <= quarter < end:
                continue
            price = prices.get(quarter)
            if price is None:
                complete = False
                if not known:
                    return None, False
                price = sum(known) / len(known)
            amount += used * price
    return amount, complete


def day_cost(
    ledger: Ledger,
    day: date,
    now: float,
    usage: Collection[str],
    feed_in: Collection[str],
    fixed: Mapping[str, float],
    *,
    gas: bool = False,
) -> DayCost | None:
    """Return the cost of a day, or None when no use was measured that day.

    When only some of the meters were read, the total is unknown.
    """
    start, end = day_bounds(day)
    usage_meters = [ledger.meters.get(sensor) for sensor in usage]
    feed_in_meters = [ledger.meters.get(sensor) for sensor in feed_in]

    def was_read(meter: Meter | None) -> bool:
        return meter is not None and meter.was_read(start, end, now)

    if not any(map(was_read, usage_meters)):
        return None
    if not all(map(was_read, usage_meters + feed_in_meters)):
        return DayCost(posts=dict(fixed), approximate=True)
    posts: dict[str, float] = {}
    exact = all(
        meter is not None and meter.is_exact(start, min(end, now))
        for meter in usage_meters + feed_in_meters
    )
    for post, meters, prices in (
        ("usage", usage_meters, ledger.gas if gas else ledger.buy),
        ("feed_in", feed_in_meters, ledger.sell),
    ):
        if any(meters):
            amount, complete = _amount(meters, prices, start, end)
            exact = exact and complete
            if amount is not None:
                posts[post] = amount
    return DayCost(posts=posts | dict(fixed), approximate=not exact)


def total_cost(costs: Collection[DayCost | None]) -> DayCost | None:
    """Add up electricity and gas; None when one of them is unknown."""
    posts: dict[str, float] = {}
    for cost in costs:
        if cost is None or cost.total is None:
            return None
        for post, amount in cost.posts.items():
            posts[post] = posts.get(post, 0.0) + amount
    return DayCost(posts=posts, approximate=any(c.approximate for c in costs if c))
