-- Aggregate independent event streams first. Later refunds never duplicate sales lines.
WITH sold AS (
  SELECT i.sku, SUM(i.qty)::bigint units,
         SUM(i.qty::bigint * i.unit_vnd - i.discount_vnd)::bigint sales_vnd
  FROM v_orders o JOIN v_items i ON (o.id,o.store_id)=(i.order_id,i.store_id)
  WHERE o.store_id=%(store)s AND completed_at>=%(start)s AND completed_at<%(end)s
  GROUP BY i.sku HAVING SUM(i.qty)>0
), refunds AS (
  SELECT sku, SUM(qty)::bigint refunded_units, SUM(refund_vnd)::bigint refund_vnd
  FROM v_returns
  WHERE store_id=%(store)s AND returned_at>=%(start)s AND returned_at<%(end)s
  GROUP BY sku
)
SELECT sku, COALESCE(units,0) units, COALESCE(sales_vnd,0) sales_vnd,
       COALESCE(refunded_units,0) refunded_units, COALESCE(refund_vnd,0) refund_vnd,
       COALESCE(sales_vnd,0)-COALESCE(refund_vnd,0) net_vnd
FROM sold FULL JOIN refunds USING(sku)
ORDER BY net_vnd DESC, sku
