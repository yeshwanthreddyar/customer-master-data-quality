# Power BI: bundled report and optional rebuild

Use the bundled PBIX and Excel source for the exact report. The README explains how to open it and remap its source for refresh.

To build a separate report from the CSV exports:

1. Import all four CSVs under `power-bi/` using Text/CSV. Keep source and master IDs as text. Import the supplied JSON theme.
2. Create a one-to-many relationship from Customer_Master[Master ID] to Source_Lineage[Master ID]. If you want to cross-filter accepted exceptions by customer, relate Customer_Master[Master ID] to Exceptions[Master ID] and confirm that the overview still includes BLOCK rows with no master ID.
3. For reporting totals, count Source_Records, Source_Lineage and Customer_Master. Count Exceptions separately for BLOCK and REVIEW. Duplicate rows consolidated = accepted source rows minus master records. Reconciliation difference = input minus accepted minus blocked. Consider defining these measures outside customer filters for global overview totals.
4. Add a severity slicer and exceptions table on the overview, then show the master table alongside source lineage on another page. Verify **14 input, 7 accepted, 7 blocked, 4 masters, 3 consolidated duplicates, 1 review flag and 0 reconciliation difference** without filters.

The optional CSV rebuild is not required to open the bundled report.

