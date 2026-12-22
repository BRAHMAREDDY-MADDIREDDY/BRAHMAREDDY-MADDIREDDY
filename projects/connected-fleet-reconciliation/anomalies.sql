WITH bill AS (
    SELECT * FROM invoices WHERE billing_month = :month
), anomalies AS (
    SELECT 'UNKNOWN_ASSET_CUSTOMER' AS rule, a.device_id AS device_id,
           a.customer_id AS evidence
    FROM assets a LEFT JOIN customers c ON c.customer_id = a.customer_id
    WHERE c.customer_id IS NULL
    UNION ALL
    SELECT 'MISSING_SIM', a.device_id, a.sim_id
    FROM assets a LEFT JOIN sims s ON s.sim_id = a.sim_id
    WHERE s.sim_id IS NULL
    UNION ALL
    SELECT 'SIM_CUSTOMER_MISMATCH', a.device_id, a.customer_id || ' vs ' || s.customer_id
    FROM assets a JOIN sims s ON s.sim_id = a.sim_id
    WHERE a.customer_id <> s.customer_id
    UNION ALL
    SELECT 'MISSING_INVOICE', a.device_id, s.sim_id
    FROM assets a JOIN sims s ON s.sim_id = a.sim_id
    WHERE s.active = 1 AND NOT EXISTS (
        SELECT 1 FROM bill b WHERE b.device_id = a.device_id
    )
    UNION ALL
    SELECT 'BILLED_INACTIVE_SIM', a.device_id, b.invoice_line_id
    FROM bill b JOIN assets a ON a.device_id = b.device_id
    JOIN sims s ON s.sim_id = a.sim_id WHERE s.active = 0
    UNION ALL
    SELECT 'INVOICE_CUSTOMER_MISMATCH', a.device_id, b.invoice_line_id
    FROM bill b JOIN assets a ON a.device_id = b.device_id
    WHERE a.customer_id <> b.customer_id
    UNION ALL
    SELECT 'MULTIPLE_BILLING_LINES', b.device_id, CAST(COUNT(*) AS TEXT)
    FROM bill b GROUP BY b.device_id HAVING COUNT(*) > 1
    UNION ALL
    SELECT 'ORPHAN_INVOICE', b.device_id, b.invoice_line_id
    FROM bill b LEFT JOIN assets a ON a.device_id = b.device_id
    WHERE a.device_id IS NULL
    UNION ALL
    SELECT 'SHARED_SIM_ASSIGNMENT', MIN(a.device_id), a.sim_id
    FROM assets a GROUP BY a.sim_id HAVING COUNT(*) > 1
)
SELECT rule, device_id, evidence FROM anomalies ORDER BY device_id, rule, evidence;
