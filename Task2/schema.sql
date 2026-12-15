PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS datasets (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL,
 row_count INTEGER NOT NULL, column_count INTEGER NOT NULL, report TEXT NOT NULL,
 original_filename TEXT NOT NULL, original_blob BLOB NOT NULL, active INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS dim_customer (
 id INTEGER PRIMARY KEY, dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
 customer_id TEXT, customer_name TEXT, segment TEXT
);
CREATE TABLE IF NOT EXISTS dim_product (
 id INTEGER PRIMARY KEY, dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
 product_id TEXT, product_name TEXT, category TEXT, sub_category TEXT
);
CREATE TABLE IF NOT EXISTS dim_date (
 id INTEGER PRIMARY KEY, dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
 full_date TEXT, month INTEGER, quarter INTEGER, year INTEGER
);
CREATE TABLE IF NOT EXISTS dim_region (
 id INTEGER PRIMARY KEY, dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
 region_name TEXT, state TEXT, city TEXT, country TEXT, postal_code TEXT
);
CREATE TABLE IF NOT EXISTS fact_orders (
 id INTEGER PRIMARY KEY, dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
 row_id TEXT, order_id TEXT, customer_key INTEGER REFERENCES dim_customer(id),
 product_key INTEGER REFERENCES dim_product(id), date_key INTEGER REFERENCES dim_date(id),
 region_key INTEGER REFERENCES dim_region(id), ship_date TEXT, ship_mode TEXT,
 sales REAL NOT NULL, quantity REAL NOT NULL, discount REAL NOT NULL, profit REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_fact_dataset ON fact_orders(dataset_id);
CREATE INDEX IF NOT EXISTS idx_fact_date ON fact_orders(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_customer ON fact_orders(customer_key);
CREATE INDEX IF NOT EXISTS idx_fact_product ON fact_orders(product_key);
CREATE INDEX IF NOT EXISTS idx_fact_region ON fact_orders(region_key);
CREATE INDEX IF NOT EXISTS idx_order_id ON fact_orders(dataset_id, order_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_active ON datasets(active) WHERE active = 1;
