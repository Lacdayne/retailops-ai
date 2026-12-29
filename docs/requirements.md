# Weekly inventory review

A store manager asks which variants could run out within seven days. Supply staff check a
read-only recommendation, then decide what to do in their own ordering system. An approved
report may eventually go to a test group. Approving delivery never places an order.
All sales, policies and locations are invented. This portfolio has no connection to HAPAS data.

## Decision record

Freeze the clock at midnight on June 15, 2026 in Asia/Ho_Chi_Minh. Use completed sales
from June 1 inclusive to June 15 exclusive and one snapshot exactly at the cutoff.
Check daily synchronization, listing age, stock quality and policy evidence. Keep all
listed variants, including zero sellers. Restrict the demo manager to HN01. Show the
source, time, sold units, available stock, cover, risk, quantity and explanation.
Sort at-risk rows by exact cover and show any unresolved rows separately. Refuse
unauthorized stores. Ask about missing stores or ambiguous variants before using data.

## Worked example

For HN01 / BAG-BLK, 28 units over 14 days gives 2/day. Stock of 14 less 3 reserved gives
11 available, or 5.5 days. Cover of exactly 7 days also triggers a warning. SOP-INV-01 v1
§3 sets a 3-day lead time, 7-day review interval, 2 units of safety stock and packs of 4.
Target = ceil(28 × 10 / 14) + 2 = 22. Shortfall = 22 − 11 = 11.
Order suggestion = 3 packs × 4 = **12**. The target covers ten days, so a variant above
the seven-day alert threshold may still need replenishment.

No inbound shipments or backorders are assumed. Returns already affect snapshots.
The estimate ignores promotions, seasonality and demand lost during stockouts.
Use the [three scripted questions](../data/benchmark/demo.json) for acceptance.
