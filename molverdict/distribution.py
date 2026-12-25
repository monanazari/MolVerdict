import json
from pathlib import Path


def distribution(r):
    def asset(name):
        return Path(__file__).with_name(name).read_text(encoding="utf-8")

    points = json.dumps(r["statistics"]["points"], separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>MolVerdict • Solubility atlas</title>
<style>
body{{background:#091b2b;color:#eff8ff;font:15px system-ui;margin:2% 4%}}
b{{color:#68dada;letter-spacing:3px}}h1{{margin:8px 0;font-size:32px}}
#total{{float:right;color:#75e0cc;font:18px monospace}}
button{{background:#132f43;color:white;border:1px solid #335269;border-radius:8px;padding:8px 12px;margin:3px;cursor:pointer}}
button:hover,button:focus{{border-color:white}}
#plot{{position:relative;height:59vh;overflow:hidden;touch-action:none;cursor:grab}}
#plot span{{position:absolute;pointer-events:none;color:#b8dcee;transform:translate(-50%,0);background:#091b2bdd;padding:3px}}
#detail{{padding:14px;background:#133449;border-radius:8px}}p,a{{color:#abccdb}}label{{white-space:nowrap}}
</style><b>MOLVERDICT / 0.3</b><h1>Solubility atlas</h1><div id=total></div>
<button onclick="load('All')">All</button><button onclick="load('Tails')">LogS tails</button>
<button onclick="load('High SD')">Repeat SD &gt; {r["threshold_logS"]}</button>
<span id=groups></span><button id=reset>Reset view</button><label><input id=linear type=checkbox>Linear axes</label>
<div id=plot></div><div id=detail></div>
<p>Drag to rotate · Wheel to zoom · Color = source Group column. LogS tails use 1.5 × IQR.
Default axes use asinh of median-centered, IQR-scaled values, then fit each range to the cube. Read raw values above.
Only complete numeric triples appear. <a href="index.html">Audit report</a></p>
<script>/*{asset("THREE-LICENSE.txt")}*/
{asset("three.min.js")}</script><script>const rows={points},threshold={r["threshold_logS"]};
{asset("cloud.js")}</script>"""
