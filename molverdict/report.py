from html import escape


def render(result):
    def table(headers, rows):
        head = "".join(f"<th>{escape(h)}</th>" for h in headers)
        body = "".join("<tr>" + "".join(
            f"<td>{escape(str(v))}</td>" for v in row
        ) + "</tr>" for row in rows)
        return f"<table><tr>{head}</tr>{body}</table>"

    r = result
    rows = [(x["code"], ", ".join(map(str, x["records"])), x["detail"])
            for x in r["findings"]]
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
</style><header><b>MOLVERDICT / {r['version']}</b><h1>Data forensics</h1>
{r['records']} records · {r['distinct_keys']} distinct keys ·
{r['records_with_key_and_finite_logs']} rows with key and finite LogS</header>
<p>Review flags only. No records changed. Range and reported SD are distinct
statistics, each flagged above {r['threshold_logS']} LogS. Record 1 follows the header.</p>
<h2>Checks</h2>{table(["Finding", "Events"], r["finding_counts"].items()) if rows else 'No flags from available checks.'}
<h2>Schema</h2>{table(["Role","Column"], [(k,v or "Unavailable") for k,v in r["columns"].items()])}
<h2>Completeness</h2>{table(["Column","Blank cells"],r["blank_cells_by_column"].items())}
<h2>Sources</h2>{table(["Source","Rows"],r["source_records"].items()) if r["source_records"] else "Unavailable"}
<h2>Review queue</h2>{table(["Finding","CSV records","Evidence"],rows)}
<p><small>Input SHA-256 · {r['sha256']}</small></p></html>"""
