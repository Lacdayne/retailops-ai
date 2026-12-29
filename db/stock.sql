SELECT c.store_id,c.sku,x.captured_at,x.on_hand,x.reserved
FROM v_catalog c LEFT JOIN v_inventory x
 ON x.store_id=c.store_id AND x.sku=c.sku AND x.captured_at=%(end)s
WHERE c.store_id=%(store)s AND (%(sku)s::text IS NULL OR c.sku=%(sku)s)
ORDER BY c.sku LIMIT 101
