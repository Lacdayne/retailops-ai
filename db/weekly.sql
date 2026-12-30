-- Local calendar weeks. Aggregate the two event streams before joining.
WITH weeks AS (
 SELECT %(start)s::timestamptz + n * interval '7 days' AS start_at
 FROM generate_series(0,1) n
), sales AS (
 SELECT w.start_at, count(DISTINCT o.id) orders, sum(i.qty) units,
        sum(i.qty::bigint*i.unit_vnd-i.discount_vnd)::bigint gross_after_discount
 FROM weeks w JOIN v_orders o ON o.completed_at>=w.start_at
       AND o.completed_at<w.start_at+interval '7 days'
 JOIN v_items i ON i.store_id=o.store_id AND i.order_id=o.id
 WHERE o.store_id=%(store)s
 GROUP BY w.start_at
), refunds AS (
 SELECT w.start_at,sum(r.qty) refunded_units,sum(r.refund_vnd) refunded_vnd
 FROM weeks w JOIN v_returns r ON r.returned_at>=w.start_at
       AND r.returned_at<w.start_at+interval '7 days'
 WHERE r.store_id=%(store)s GROUP BY w.start_at
)
SELECT w.start_at::date AS week_of,coalesce(s.orders,0) orders,coalesce(s.units,0) units,
 coalesce(s.gross_after_discount,0) sales_vnd,coalesce(r.refunded_units,0) refunded_units,
 coalesce(r.refunded_vnd,0) refund_vnd,
 coalesce(s.gross_after_discount,0)-coalesce(r.refunded_vnd,0) net_vnd,
 round(s.gross_after_discount::numeric/nullif(s.orders,0))::bigint aov_vnd,
 round(coalesce(r.refunded_units,0)*100.0/nullif(s.units,0),3) refund_flow_percent
FROM weeks w LEFT JOIN sales s USING(start_at) LEFT JOIN refunds r USING(start_at)
ORDER BY w.start_at;
