-- Parameter-only, temporary snapshot. No table creation, storage or writes.
WITH catalog AS (
  SELECT JSON_VALUE(s,'$.sku') sku, CAST(JSON_VALUE(s,'$.eligible') AS BOOL) eligible
  FROM UNNEST(JSON_QUERY_ARRAY(@snapshot,'$.catalog')) s
), sales AS (
  SELECT JSON_VALUE(s,'$.sku') sku, SUM(CAST(JSON_VALUE(s,'$.qty') AS INT64)) units
  FROM UNNEST(JSON_QUERY_ARRAY(@snapshot,'$.items')) s
  WHERE JSON_VALUE(s,'$.store_id')=@store
    AND TIMESTAMP(JSON_VALUE(s,'$.completed_at')) >= @start_time
    AND TIMESTAMP(JSON_VALUE(s,'$.completed_at')) < @end_time
  GROUP BY sku
)
SELECT c.sku, IF(c.eligible,COALESCE(s.units,0),NULL) sold_units
FROM catalog c LEFT JOIN sales s USING(sku)
ORDER BY c.sku
