from dataclasses import asdict, dataclass
from datetime import date, datetime
from fractions import Fraction
from math import ceil

from .settings import AS_OF, SKUS, SOURCE, START, STORE


@dataclass(frozen=True)
class Policy:
    lookback_days: int = 14
    risk_days: int = 7
    lead_time_days: int = 3
    review_days: int = 7
    safety_units: int = 2
    pack_size: int = 4

    def __post_init__(self):
        for key, v in asdict(self).items():
            if type(v) is not int or v < (0 if key == "safety_units" else 1):
                raise ValueError(key)


POLICY = Policy()


def calculate_replenishment(
    sold_units: int | None,
    on_hand: int | None,
    reserved: int | None,
    *,
    policy: Policy = POLICY,
    complete: bool = True,
    listed: bool = True,
    exact: bool = True,
):
    empty = dict(
        status="needs_review",
        available=None,
        days_cover=None,
        at_risk=None,
        target_units=None,
        suggested_qty=None,
        urgent=False,
    )
    if not complete:
        return {**empty, "reason": "missing_days"}
    if not listed:
        return {**empty, "reason": "new_listing"}
    if not exact:
        return {**empty, "reason": "missing_snapshot"}
    if (
        any(type(v) is not int or v < 0 for v in (sold_units, on_hand, reserved))
        or reserved > on_hand
    ):
        return {**empty, "reason": "invalid_quantities"}
    available = on_hand - reserved
    empty["available"] = available
    if not sold_units:
        if not available:
            return {**empty, "reason": "possible_stockout"}
        return {
            **empty,
            "status": "no_sales",
            "reason": "no_sales",
            "suggested_qty": 0,
            "at_risk": False,
        }
    rate = Fraction(sold_units, policy.lookback_days)
    cover = available / rate
    target = ceil(rate * (policy.lead_time_days + policy.review_days)) + policy.safety_units
    short = max(0, target - available)
    packs = ceil(Fraction(short, policy.pack_size))
    urgent = cover < policy.lead_time_days
    risk = cover <= policy.risk_days
    return dict(
        status="ok",
        available=available,
        daily_rate=round(float(rate), 4),
        days_cover=round(float(cover), 3),
        at_risk=risk,
        urgent=urgent,
        target_units=target,
        shortfall=short,
        packs=packs,
        suggested_qty=packs * policy.pack_size,
        reason="out_of_stock"
        if not available
        else "before_delivery"
        if urgent
        else "seven_day_risk"
        if risk
        else "below_target"
        if short
        else "sufficient",
    )


def report(sales, inventory, sku=None, risk_only=False):
    expected = {sku} if sku else set(SKUS)

    def index(rows):
        result = {r["sku"]: r for r in rows}
        if (
            len(rows) != len(result)
            or set(result) != expected
            or any(r["store_id"] != STORE for r in rows)
        ):
            raise ValueError("incomplete_or_mixed_evidence")
        return result

    by_sale, by_stock = index(sales), index(inventory)
    out = []
    for code in sorted(expected):
        sale, stock = by_sale[code], by_stock[code]
        data = {
            "store_id": STORE,
            "sku": code,
            "as_of": AS_OF.isoformat(),
            "sold_units": sale["sold_units"],
            "on_hand": stock["on_hand"],
            "reserved": stock["reserved"],
        }
        exact = (
            bool(stock["captured_at"])
            and datetime.fromisoformat(str(stock["captured_at"])) == AS_OF
        )
        calc = calculate_replenishment(
            data["sold_units"],
            data["on_hand"],
            data["reserved"],
            complete=sale["complete"] is True,
            listed=date.fromisoformat(str(sale["listed"])) <= START.date(),
            exact=exact,
        )
        if not risk_only or calc["at_risk"] or calc["status"] == "needs_review":
            out.append({**data, **calc, "source": SOURCE})

    def priority(r):
        if r["days_cover"] is None:
            return (1, r["sku"])
        return (0, Fraction(r["available"], r["sold_units"]), r["sku"])

    return sorted(out, key=priority)
