CREATE TABLE customers(customer_id TEXT PRIMARY KEY NOT NULL);
CREATE TABLE assets(
    device_id TEXT PRIMARY KEY NOT NULL,
    sim_id TEXT NOT NULL,
    customer_id TEXT NOT NULL
);
CREATE TABLE sims(
    sim_id TEXT PRIMARY KEY NOT NULL,
    customer_id TEXT NOT NULL,
    active INTEGER NOT NULL CHECK(active IN (0, 1))
);
CREATE TABLE invoices(
    invoice_line_id TEXT PRIMARY KEY NOT NULL,
    billing_month TEXT NOT NULL,
    device_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK(amount_cents >= 0)
);

-- Cross-source references are deliberately not foreign keys: otherwise records
-- the audit needs to identify would fail at load time.
CREATE INDEX idx_invoice_month_device ON invoices(billing_month, device_id);
