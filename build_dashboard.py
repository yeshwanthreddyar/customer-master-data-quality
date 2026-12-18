"""Build a self-contained dashboard and Power BI-ready CSVs from the same reconciliation run."""
import csv
from html import escape
from pathlib import Path
from reconcile import read_sources, reconcile

root = Path(__file__).resolve().parent
rows = list(read_sources(root))
master, lineage, issues = reconcile(rows)
tables = {
    "Source_Records": (("Source","Source ID","Name","Normalized Email","City"),rows),
    "Customer_Master": (("Master ID","Name","Email","City","City Source"),master),
    "Source_Lineage": (("Source","Source ID","Master ID","Decision"),lineage),
    "Exceptions": (("Source","Source ID","Severity","Reason","Master ID"),issues)
}
out = root / "power-bi"
out.mkdir(exist_ok=True)
for name,(headers,data) in tables.items():
    with (out / f"{name}.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w=csv.writer(f); w.writerow(headers); w.writerows(data)
def trow(seq):
    return "<tr>"+"".join(f"<td>{escape(str(x)) or '—'}</td>" for x in seq)+"</tr>"
def card(label,value,sub):
    return f"<article class='card'><span>{label}</span><strong>{value}</strong><small>{sub}</small></article>"
blocked=sum(x[2]=="BLOCK" for x in issues)
accepted=len(lineage)
review=sum(x[2]=="REVIEW" for x in issues)
cards="".join([card("Source records",len(rows),"CRM + billing"),card("Master customers",len(master),"Approved customer groups"),
               card("Duplicates merged",accepted-len(master),"Accepted rows consolidated"),card("Quarantined",blocked,"Excluded from master")])
sources=""
for source in ("crm","billing"):
    total=sum(r[0]==source for r in rows); good=sum(r[0]==source for r in lineage); width=round(100*good/total)
    sources+=f"<div class='row'><b>{source.upper()}</b><span>{good} accepted · {total-good} blocked</span></div><div class='bar' aria-label='{width}% accepted'><i style='width:{width}%'></i></div>"
html=f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Customer Master · Data Quality</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#eef4f4;color:#13303b;font-family:system-ui,sans-serif}}main{{max-width:1180px;margin:auto;padding:clamp(16px,4vw,48px)}}header{{background:#12363f;color:white;border-radius:28px;padding:clamp(26px,5vw,52px);position:relative;overflow:hidden}}header:after{{content:'';position:absolute;right:-20px;bottom:-110px;width:210px;height:210px;border:28px solid #25776d;border-radius:50%;pointer-events:none}}h1{{font-size:clamp(34px,5vw,62px);letter-spacing:-.055em;line-height:1.02;margin:13px 0}}p{{line-height:1.55}}.eyebrow{{color:#8ce1c6;font-weight:800;letter-spacing:.15em;font-size:.77rem}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px;margin:20px 0}}.card,section{{background:white;border:1px solid #d7e5e4;border-radius:20px;padding:22px;box-shadow:0 7px 22px #1b514b0a}}.card span,small,.muted{{color:#496168}}.card strong{{display:block;font-size:2.75rem;letter-spacing:-.06em;margin:3px 0}}.card small{{display:block}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}}section{{margin-bottom:16px}}.grid section{{margin:0}}h2{{margin:0 0 12px;font-size:1.2rem}}.bar{{height:11px;background:#f0c876;border-radius:10px;overflow:hidden;margin:7px 0 16px}}.bar i{{display:block;background:#188473;height:100%}}.row{{display:flex;gap:12px;justify-content:space-between}}.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-size:.92rem}}th,td{{padding:12px;text-align:left;border-bottom:1px solid #e6efed}}th{{white-space:nowrap;background:#edf6f3}}td:nth-child(3){{font-weight:600}}details summary{{cursor:pointer;font-weight:700}}footer{{font-size:.83rem;color:#486168}}@media(max-width:620px){{.grid{{grid-template-columns:1fr}}header:after{{display:none}}}}
</style><main><header><div class="eyebrow">CUSTOMER DATA QUALITY / SYNTHETIC DEMO</div><h1>One customer.<br>One trusted record.</h1><p>Reconcile CRM and billing records, track the exceptions, and show where each value came from.</p></header>
<div class="cards">{cards}</div><div class="grid"><section><h2>Source coverage</h2><p class="muted">Teal: accepted · Amber: quarantined</p>{sources}</section><section><h2>Quality checks</h2><p><strong>{review}</strong> city conflict flagged. CRM takes priority when both sources provide a city.</p><p><strong>{len(rows)-accepted-blocked}</strong> unexplained rows. Every input record is linked or quarantined.</p><p class="muted">Matched records retain their source IDs for review.</p></section></div>
<section><h2>Exception queue</h2><div class="scroll"><table><thead><tr><th>Source</th><th>Record</th><th>Severity</th><th>Why flagged</th><th>Master</th></tr></thead><tbody>{''.join(trow(i) for i in issues)}</tbody></table></div></section>
<section><details><summary>Inspect customer master and source lineage</summary><h2 style="margin-top:18px">Customer Master</h2><div class="scroll"><table><tr><th>ID</th><th>Name</th><th>Email</th><th>City</th><th>City source</th></tr>{''.join(trow(i) for i in master)}</table></div><h2 style="margin-top:18px">Source lineage</h2><div class="scroll"><table><tr><th>Source</th><th>Record</th><th>Master</th><th>Decision</th></tr>{''.join(trow(i) for i in lineage)}</table></div></details></section>
<footer>This demonstration uses fictional records. Manual review is required for ambiguous matches.</footer></main></html>"""
(root/"Dashboard.html").write_text(html,encoding="utf-8")
