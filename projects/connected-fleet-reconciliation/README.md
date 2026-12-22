> **Current project repository:** [connected-fleet-reconciliation](https://github.com/BRAHMAREDDY-MADDIREDDY/connected-fleet-reconciliation). This folder is preserved for existing links; follow the standalone repository for the project.

# Connected Fleet Reconciliation

An AI-assisted learning prototype that reconciles device, SIM, customer and invoice records across four invented sources. Given a billing month, it produces a JSON exception report with a source identifier for every finding. It does not repair or change records.

**Provenance:** This project and all input data were created with OpenAI assistant assistance. It uses no CLS/MDA records, real device or SIM identifiers, subscriber information, or invoices. It is not affiliated with any employer. Results below are observed fixture behavior, not business impact or production benchmarks.

## Run locally

Requires Python 3.9+ (standard library only). From the repository directory:

```bash
python3 reconcile.py --month 2027-01
python3 reconcile.py --month 2027-02
python3 -m unittest -v
```

Use `--data-dir path/to/fixtures` for another folder with the same four CSV headers. January's built-in fixtures contain 6 asset rows and 7 invoice lines for the month. They emit 7 exception rows. February has one invoice line, included specifically to test period isolation. Reports use stable sorting so runs with the same inputs can be compared.

## Pipeline

1. **Validate shape.** Python checks exact CSV headers, nonblank fields, unique primary identifiers, integer cents, valid month syntax and the SIM state domain. Invalid input stops the run instead of generating a partial report.
2. **Stage sources.** In-memory SQLite stages four tables at explicit grains: one row per customer, asset, SIM, or invoice line. Parameter placeholders bind inserts and the report month. Cross-source keys are deliberately not enforced as foreign keys at this stage, so broken links remain available as evidence.
3. **Reconcile.** SQL scopes invoice evidence to one billing month. Join direction matters: an asset without a SIM and an invoice without an asset are different exceptions. An anti-join finds active SIMs assigned to a device with no month invoice; GROUP BY detects multiple billing lines and shared assignments. Checks use UNION ALL because one entity can fail several independent rules.
4. **Report.** The CLI returns counts, reason codes and minimal evidence. Operators can review exceptions without assuming each exception is an incorrect bill.

## Test fixture walkthrough

| Fixture | What it demonstrates |
|---|---|
| DEV-01 | A valid device for January: no exception. |
| DEV-02 | Active SIM and no January invoice. Its February line does not count in January. |
| DEV-03 | Asset owner differs from the SIM registry. |
| DEV-04 | Billing line exists but SIM registry has no matching record. |
| DEV-05 | Billing line exists for an inactive SIM. |
| DEV-06 | Two valid line IDs in the same month; the second line also bills a different customer. |
| DEV-99 | Billing references a device not loaded in the asset registry. |

Unknown asset customers and shared SIM assignments are also implemented and independently covered by tests. Multiple lines are only a *review flag*: real tariffs, corrections and credits can legitimately create multiple lines.

## Limits

Asset/SIM files are point-in-time snapshots with no effective dates. The same snapshot is used for both demo months to exercise filtering; this is not historical reconstruction. Invoice amounts are parsed and checked for encoding and nonnegativity, not matched to a tariff or reconciled financially. Currency, credits, taxes, partial periods, late-arriving sources and multi-line bills are out of scope. An upstream load outage could otherwise create widespread false missing alerts, so a real pipeline should check source freshness/completeness before reconciling and snapshot by effective dates. SQLite is chosen for reproducibility; no Spark jobs, production feeds or large-scale throughput were tested.

For a short guided walkthrough, see [Interview learning guide](INTERVIEW.md).
