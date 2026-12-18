# Customer Master and Data Quality Dashboard

An AI-assisted portfolio demo that reconciles synthetic customer records from a CRM and a billing system. It shows how to merge safe matches, keep uncertain records out of the master, and trace accepted records back to their source. It contains no real customer data and is not a production MDM system.

## Open the report

1. Download the repository as a ZIP and extract it.
2. Open [Customer_Master_Data_Quality.pbix](Customer_Master_Data_Quality.pbix) in Power BI Desktop on Windows. The report includes imported sample data, so you can explore it without refreshing.
3. For a browser-only preview, open [Dashboard.html](Dashboard.html) locally. The [Excel workbook](Customer_Master_Quality_Report.xlsx) includes the underlying summary, master, lineage and exceptions.

### Two things to try in Power BI

| Page | What to try | What you should see |
| --- | --- | --- |
| **Quality overview** | Set the severity filter to **REVIEW**. | One city conflict: CRM record C02. The customer stays in the master while the conflict awaits review. |
| **Customer master** | Select **Asha Menon** in the master table. | The lineage table narrows to CRM record C01 and billing record B01. |

### Refresh on another computer

The PBIX was built against a local Excel source. To refresh after moving the files, go to **Home > Transform data > Data source settings**, select the Excel source and choose **Change Source**. Point it to the included workbook and refresh. If the workbook was regenerated with Python, open and save it in Excel first to recalculate its formulas. The prebuilt report's count chart shows the five values marked below; the duplicate and audit counts are available in the Excel workbook and HTML preview. [Power BI notes and optional CSV rebuild](POWER_BI.md).

## From source records to a customer master

```text
Synthetic CRM and billing CSVs
  -> Normalize and validate
  -> Match records and apply source priority
  -> Customer master + source lineage + exception queue
  -> Excel / Power BI / HTML
```

| Case | Decision |
| --- | --- |
| Email case or extra whitespace differs | Normalize email and whitespace; compare names without case sensitivity. Standardize selected city aliases such as Bangalore to Bengaluru. |
| Same normalized email and name across CRM and billing | Merge into one master record and keep both source IDs. |
| Missing name or malformed email | Mark **BLOCK** and keep the row out of the master. |
| Valid rows share an email but disagree on the name, or repeat within the same source | Mark every row in that email group **BLOCK** rather than guessing which record is correct. |
| Sources disagree on a nonblank city | Keep the CRM city and flag the disagreement as **REVIEW**. |
| CRM city is blank | Use the billing city if present, and record which source supplied it. |

Matching is implemented in Python, not by the Power BI visuals. The report uses the precomputed workbook outputs to display decisions and lineage.

## Sample results

| Metric | Count | In the PBIX count chart? |
| --- | ---: | --- |
| Input source rows | 14 | Yes |
| Accepted source rows | 7 | Yes |
| Quarantined source rows | 7 | Yes |
| Master customer records | 4 | Yes |
| Duplicate source rows consolidated | 3 | No |
| City conflicts flagged for review | 1 | Yes |
| Reconciliation difference | 0 | No |

The audit checks that input rows equal accepted plus quarantined rows. An accepted source row can also have a review flag, so the review count is not added to the audit.

## Reproduce and test

Run from the repository root with Python 3 installed:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe reconcile.py
.\.venv\Scripts\python.exe build_dashboard.py
.\.venv\Scripts\python.exe -m unittest -v
```

On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python` in place of the Windows commands. Power BI Desktop is needed only to open the PBIX; the Python tools and HTML preview do not depend on it.

## Repository contents

| Path | Purpose |
| --- | --- |
| `data/` | Fictional CRM and billing inputs |
| `reconcile.py` | Validation, matching, city selection, lineage and Excel export |
| `build_dashboard.py` | HTML preview and CSV exports for BI import |
| `power-bi/` | Source records, customer master, lineage and exceptions |
| `power-bi-theme.json` | Teal theme for Power BI |
| `test_reconcile.py` | Five tests covering row accounting, normalization, city rules and blocked matches |

## Governance and limitations

The demo proposes that a data steward review disputed matches and that source owners correct bad records in their source systems before rerunning the job. It documents these responsibilities but does not enforce permissions or workflow. Master IDs are deterministic within this sample snapshot, not persistent identifiers across changing datasets. Exact matches on normalized email and name are a deliberately conservative rule for a small synthetic dataset, not a general identity-resolution strategy.

