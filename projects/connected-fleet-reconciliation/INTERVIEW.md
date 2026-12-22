# Interview learning guide

## Prepare in 15 minutes

1. Run the January CLI and identify the row where DEV-06 triggers two checks. Then find the matching asset row and invoice rows in the CSV files.
2. Change a copy of the fixture: correct LINE-06B's customer from CUSTOMER-B to CUSTOMER-A, retaining both lines, and rerun with `--data-dir`. Expect one less anomaly, but the multiple-lines review flag should stay.
3. Run February and explain why DEV-02's January missing-bill finding disappears.
4. Read the invoice anti-join, then sketch how you would replace current device/SIM snapshots with valid_from/valid_to records.

## Questions to be ready for

- **Why not inner-join all four files?** Inner joins silently drop unmatched records. Reconciliation needs to keep the missing links and report which source is absent.
- **How do you avoid charge normalization or join fan-out errors?** Define each grain first. Preserve uniqueness at extraction, group invoice rows by device and month for billing counts, and keep row-level evidence separately. Avoid SUM after an unrestricted many-to-many join.
- **Could two lines be legitimate?** Yes. Some plans have recurring and one-time charge components. This fixture has no charge type and can only flag multiplicity for review.
- **How would you make it production-ready?** Enforce source completeness and delivery cutoffs, model effective dates, handle corrected lines and late arrivals, keep immutable source provenance and monitor exceptions by rule and source. At Spark scale, partition large invoice tables by month and check join skew; test those decisions against real distributions before claiming gains.
- **What did you actually do?** This is an AI-assisted prototype. Describe only work you personally ran, inspected, changed or can explain. Do not present these toy findings as employer data or production experience.
