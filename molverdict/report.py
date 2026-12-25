import json
from html import escape
from pathlib import Path


def viewer(models):
    if not models:
        return "<p>No eligible 3D preview.</p>"

    def asset(name):
        return Path(__file__).with_name(name).read_text(encoding="utf-8")

    data = json.dumps(models).replace("<", r"\u003c")
    return f"""<style>
    #stage{{height:390px;touch-action:none;cursor:grab}}
    #panel{{background:#0b1c2b;color:white;padding:18px;border-radius:12px}}
    select,button{{max-width:70%;padding:9px;background:#d0f7ec;border:0;border-radius:5px}}
    #info{{color:#84dec8;float:right}}td{{word-break:break-word}}
    </style><section id="panel"><select id="choice" aria-label="Molecule"></select>
    <button id="reset">Reset</button><span id="info">WebGL required</span>
    <div id="stage"></div>Drag to rotate · Scroll to zoom · C blue-grey / O red / H white
    </section><p>RDKit ETKDGv3 · One simulated geometry per preview. Rods show connectivity only.
    No experimental coordinates or bond orders shown.</p>
    <script>/*{asset("THREE-LICENSE.txt")}*/
    {asset("three.min.js")}</script><script>const models={data};
    {asset("view.js")}</script>"""


def render(result):
    def table(headers, rows):
        head = "".join(f"<th>{escape(h)}</th>" for h in headers)
        body = "".join(
            "<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>"
            for row in rows
        )
        return f"<table><tr>{head}</tr>{body}</table>"

    r = result
    stats = r["statistics"]
    keys = [
        "n",
        "mean",
        "median",
        "sd",
        "variance",
        "q1",
        "q3",
        "iqr",
        "mad",
        "minimum",
        "maximum",
    ]
    series = {
        "LogS": stats["target"],
        **stats["groups"],
        "Repeat SD": stats["repeat_sd"],
    }

    def fmt(x):
        return "—" if x is None else round(x, 4)

    stats_table = table(
        ["Series", *keys],
        [[name, *[fmt(d.get(k)) for k in keys]] for name, d in series.items()],
    )
    link = (
        '<a href="atlas.html">3D distribution →</a> · <a href="dashboard.html">PCA workspace →</a>'
        if stats["points"]
        else ""
    )
    chem = r["chemistry"]
    structures = [
        (x["record"], x["original"], x["canonical"] or "—", x["status"])
        for x in chem["records"]
    ]
    rows = [
        (x["code"], ", ".join(map(str, x["records"])), x["detail"])
        for x in r["findings"]
    ]
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MolVerdict | Data forensics</title>
<style>
body{{margin:5% auto;padding:0 5%;max-width:920px;font:16px/1.6 system-ui;color:#172e43}}
header{{background:#11354b;color:white;padding:28px;border-radius:14px}}
b{{color:#79e0ca;letter-spacing:2px}}h1{{margin:6px 0}}
table{{width:100%;border-collapse:collapse}}td,th{{text-align:left;padding:8px;
border-bottom:1px solid #d5e0e5;overflow-wrap:anywhere}}th{{background:#edf6f6}}
small{{overflow-wrap:anywhere}}h2{{margin-top:32px;color:#10695e}}
</style><header><b>MOLVERDICT / {r["version"]}</b><h1>Data forensics</h1>
{r["records"]} records · {r["distinct_keys"]} distinct keys ·
{r["records_with_key_and_finite_logs"]} rows with key and finite LogS</header>
<h2>Statistical quality</h2>{link}
<p>All finite LogS rows, including copies and structure warnings. {stats["excluded"]} unavailable numeric targets among well-formed rows.
{stats["singles"]} single observations. Repeat SD exceeds {r["threshold_logS"]} for {stats["high_repeat_sd"]} of {stats["repeat_sd"]["n"]} eligible records.</p>
<div style="overflow:auto;white-space:nowrap">{stats_table}</div>
<p>Sample SD and variance · MAD is unscaled. Flags are review prompts only.</p>
<details><summary>Tukey 1.5 × IQR · {len(stats["tukey_records"])} records</summary>{stats["tukey_records"]}</details>
<details><summary>Absolute modified Z above 3.5 · {len(stats["mad_records"])} records</summary>{stats["mad_records"]} (skipped if MAD is zero)</details>
{table(["LogS vs", "Pairs", "Covariance", "Pearson r"], [(k, v["n"], fmt(v["covariance"]), fmt(v["pearson"])) for k, v in stats["predictors"].items()])}
<h2>Chemical identity · RDKit {chem["rdkit"]}</h2>

{viewer(chem["previews"])}
<p>{chem["unique"]} distinct canonical structures · {len(chem["previews"])} previews</p>
{table(["Record", "Input", "Canonical SMILES", "Status"], structures) if structures else "No SMILES column. Structure checks unavailable."}
<p>Review flags only. No records changed. Range and reported SD are distinct
statistics, each flagged above {r["threshold_logS"]} LogS. Record 1 follows the header.</p>
<h2>Checks</h2>{table(["Finding", "Events"], r["finding_counts"].items()) if rows else "No flags from available checks."}
<h2>Schema</h2>{table(["Role", "Column"], [(k, v or "Unavailable") for k, v in r["columns"].items()])}
<h2>Completeness</h2>{table(["Column", "Blank cells"], r["blank_cells_by_column"].items())}
<h2>Sources</h2>{table(["Source", "Rows"], r["source_records"].items()) if r["source_records"] else "Unavailable"}
<h2>Review queue</h2>{table(["Finding", "CSV records", "Evidence"], rows)}
<p><small>Input SHA-256 · {r["sha256"]}</small></p></html>"""
