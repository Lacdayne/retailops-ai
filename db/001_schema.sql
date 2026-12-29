CREATE TABLE IF NOT EXISTS stores (store_id text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS product_variants (
  sku text PRIMARY KEY, product text NOT NULL, color text NOT NULL, price_vnd integer NOT NULL CHECK (price_vnd>0)
);
CREATE TABLE IF NOT EXISTS store_skus (
  store_id text REFERENCES stores, sku text REFERENCES product_variants,
  listed date NOT NULL, active boolean NOT NULL DEFAULT true, PRIMARY KEY(store_id,sku)
);
CREATE TABLE IF NOT EXISTS orders (
  id bigint PRIMARY KEY, store_id text NOT NULL REFERENCES stores, status text NOT NULL CHECK(status IN ('completed','cancelled')),
  completed_at timestamptz NOT NULL, UNIQUE(store_id,id)
);
CREATE INDEX IF NOT EXISTS completed_orders ON orders (store_id,completed_at) WHERE status='completed';
CREATE TABLE IF NOT EXISTS order_items (
  order_id bigint, store_id text NOT NULL, sku text, qty integer NOT NULL CHECK(qty>0),
  unit_vnd integer NOT NULL CHECK(unit_vnd>0), discount_vnd integer NOT NULL DEFAULT 0,
  CHECK (discount_vnd BETWEEN 0 AND unit_vnd::bigint*qty),
  PRIMARY KEY(order_id,sku), FOREIGN KEY(store_id,order_id) REFERENCES orders(store_id,id),
  FOREIGN KEY(store_id,sku) REFERENCES store_skus
);
CREATE TABLE IF NOT EXISTS returns (
  id bigint PRIMARY KEY, order_id bigint, sku text, returned_at timestamptz NOT NULL,
  refund_vnd integer NOT NULL CHECK(refund_vnd>0), qty integer NOT NULL CHECK(qty>0),
  FOREIGN KEY(order_id,sku) REFERENCES order_items
);
CREATE TABLE IF NOT EXISTS sales_coverage (
  store_id text REFERENCES stores, day date, complete boolean NOT NULL, PRIMARY KEY(store_id,day)
);
CREATE TABLE IF NOT EXISTS inventory_snapshots (
  store_id text, sku text, captured_at timestamptz, on_hand integer NOT NULL, reserved integer NOT NULL,
  PRIMARY KEY(store_id,sku,captured_at), FOREIGN KEY(store_id,sku) REFERENCES store_skus
);
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE TEMPORARY ON DATABASE retail FROM PUBLIC;
CREATE OR REPLACE VIEW v_catalog WITH (security_barrier=true) AS
  SELECT * FROM store_skus WHERE store_id='HN01' AND active;
CREATE OR REPLACE VIEW v_orders WITH (security_barrier=true) AS
  SELECT * FROM orders WHERE store_id='HN01' AND status='completed';
CREATE OR REPLACE VIEW v_items WITH (security_barrier=true) AS
  SELECT * FROM order_items WHERE store_id='HN01';
CREATE OR REPLACE VIEW v_returns WITH (security_barrier=true) AS
  SELECT r.*,o.store_id FROM returns r JOIN v_orders o ON r.order_id=o.id;
CREATE OR REPLACE VIEW v_inventory WITH (security_barrier=true) AS
  SELECT * FROM inventory_snapshots WHERE store_id='HN01';
CREATE OR REPLACE VIEW v_coverage WITH (security_barrier=true) AS
  SELECT * FROM sales_coverage WHERE store_id='HN01';
GRANT SELECT ON v_catalog,v_orders,v_items,v_returns,v_inventory,v_coverage TO retail_reader;
ALTER ROLE retail_reader SET default_transaction_read_only=on;
ALTER ROLE retail_reader SET statement_timeout='3s';
