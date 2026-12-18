"""Deterministic customer master demo. Use synthetic data only."""
import csv
import re
from collections import defaultdict
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.formatting.rule import DataBarRule

EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
FIELDS = ("id", "name", "email", "city")
CITY = {"bangalore": "Bengaluru", "mysore": "Mysuru"}

def tidy(s):
    return " ".join((s or "").split())

def read_sources(root):
    for source in ("crm", "billing"):
        with (root / "data" / f"{source}.csv").open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if tuple(reader.fieldnames or ()) != FIELDS:
                raise ValueError(f"Unexpected columns in {source}")
            ids = set()
            for row in reader:
                ref = tidy(row["id"])
                if not ref or ref in ids:
                    raise ValueError(f"Missing or duplicate record ID in {source}")
                ids.add(ref)
                name, email, city = (tidy(row[k]) for k in FIELDS[1:])
                yield source, ref, name, email.casefold(), CITY.get(city.casefold(), city)

def reconcile(rows):
    groups, master, lineage, issues = defaultdict(list), [], [], []
    for row in rows:
        source, ref, name, email, city = row
        if not name or not EMAIL.fullmatch(email):
            issues.append((source, ref, "BLOCK", "Missing name or invalid email", ""))
        else:
            groups[email].append(row)
    for email, group in sorted(groups.items()):
        if (len({r[2].casefold() for r in group}) != 1
                or len({r[0] for r in group}) != len(group)):
            issues.extend((r[0], r[1], "BLOCK", "Conflicting name or repeated source for email", "")
                          for r in group)
            continue
        ordered = sorted(group, key=lambda r: (r[0] != "crm", r[1]))
        name = ordered[0][2]
        cityrow = next((r for r in ordered if r[4]), None)
        cid = f"M{len(master)+1:03d}"
        master.append((cid, name, email, cityrow[4] if cityrow else "", cityrow[0] if cityrow else ""))
        for r in ordered:
            lineage.append((r[0], r[1], cid, "Matched" if len(group) > 1 else "Single source"))
        if len({r[4].casefold() for r in group if r[4]}) > 1:
            issues.append((ordered[0][0], ordered[0][1], "REVIEW", "City conflict: CRM preferred", cid))
    return master, lineage, issues

def sheet(wb, title, headers, rows):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for row in rows:
        ws.append(row)
        for cell in ws[ws.max_row]:
            if cell.data_type == "f":
                cell.data_type = "s"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="154153")
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = min(58, max(14, max(
            len(str(c.value or "")) for c in col) + 3))
    return ws

def main():
    root = Path(__file__).resolve().parent
    rows = list(read_sources(root))
    master, lineage, issues = reconcile(rows)
    blocked = sum(x[2] == "BLOCK" for x in issues)
    assert len(rows) == len(lineage) + blocked
    wb = Workbook()
    kpi = wb.active
    kpi.title = "Quality summary"
    kpi.append(["Quality metric", "Count", "Meaning"])
    for row in [
        ("Input records", len(rows), "CRM and billing records received"),
        ("Accepted records", len(lineage), "Records with a master ID in this run"),
        ("Quarantined records", blocked, "Excluded pending review"),
        ("Customer master records", len(master), "One per approved email group"),
        ("Duplicate rows consolidated", "=B3-B5", "Accepted source rows minus master rows"),
        ("City conflicts flagged", sum(x[2] == "REVIEW" for x in issues), "Retained CRM city for review"),
        ("Accepted + quarantined audit", "=B2-B3-B4", "Expected result: zero"),
    ]:
        kpi.append(row)
    for c in kpi[1]:
        c.fill = PatternFill("solid", fgColor="154153")
        c.font = Font(bold=True, color="FFFFFF")
    for col, width in zip("ABC", (33, 14, 52)):
        kpi.column_dimensions[col].width = width
    kpi.freeze_panes = "A2"
    kpi.conditional_formatting.add("B2:B7", DataBarRule(start_type="num", start_value=0,
                                                      end_type="max", color="24A58C"))
    sheet(wb, "Customer master", ("Master ID", "Name", "Email", "City", "City source"), master)
    sheet(wb, "Source lineage", ("Source", "Source ID", "Master ID", "Decision"), lineage)
    sheet(wb, "Exceptions", ("Source", "Source ID", "Severity", "Reason", "Master ID"), issues)
    path = root / "Customer_Master_Quality_Report.xlsx"
    wb.save(path)
    print(f"{len(rows)} input | {len(lineage)} accepted | {blocked} quarantined | "
          f"{len(master)} masters | {len(lineage)-len(master)} consolidated")
    print(path.name)

if __name__ == "__main__":
    main()
