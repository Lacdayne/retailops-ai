WITH sold AS (
 SELECT i.store_id, i.sku, SUM(i.qty) AS units
 FROM v_orders o JOIN v_items i ON i.store_id=o.store_id AND i.order_id=o.id
 WHERE o.store_id=%(store)s AND o.completed_at >= %(start)s AND o.completed_at < %(end)s
 GROUP BY i.store_id,i.sku
), days AS (
 SELECT count(*) = 14 AS complete FROM v_coverage
 WHERE store_id=%(store)s AND day >= %(day)s AND day < %(day)s::date + 14 AND complete
)
SELECT c.store_id, c.sku, c.listed, days.complete,
 CASE WHEN days.complete AND c.listed <= %(day)s THEN COALESCE(s.units,0) END AS sold_units
FROM v_catalog c CROSS JOIN days LEFT JOIN sold s USING(store_id,sku)
WHERE c.store_id=%(store)s AND (%(sku)s::text IS NULL OR c.sku=%(sku)s)
ORDER BY c.sku LIMIT 101
