"""Generate a self-contained offline exploratory workspace."""

import base64
import hashlib
import json
from pathlib import Path


def dashboard(raw, benchmark=None, uncertainty=None):
    def asset(name):
        return Path(__file__).with_name(name).read_text(encoding="utf-8")

    page = asset("workspace.txt")
    for library, license_name in [
        ("three.min.js", "THREE"),
        ("papaparse.min.js", "PAPA"),
    ]:
        page += f"<script>/*{asset(license_name + '-LICENSE.txt')}*/\n{asset(library)}</script>"
    digest = hashlib.sha256(raw).hexdigest()
    extra = ""
    if benchmark:
        if benchmark["sha256"] != digest:
            raise ValueError("Benchmark input mismatch")
        page = page.replace("</header>", "</header>" + asset("bench.txt"))
        content = json.dumps(benchmark, allow_nan=False).replace("<", r"\u003c")
        extra = f"<script>const benchmarkData={content};\n{asset('bench.js')}</script>"
        if "validation" in benchmark:
            page = page.replace("</header>", "</header>" + asset("validation.txt"))
            extra += f"<script>{asset('validation.js')}</script>"
    if uncertainty:
        if uncertainty["sha256"] != digest:
            raise ValueError("Uncertainty input mismatch")
        page = page.replace("</header>", "</header>" + asset("uncertainty.txt"))
        content = json.dumps(uncertainty, allow_nan=False).replace("<", r"\u003c")
        extra += f"<script>const uqData={content};\n{asset('uncertainty.js')}</script>"
        if "subgroup" in uncertainty:
            page = page.replace("</header>", "</header>" + asset("subgroup.txt"))
            extra += f"<script>{asset('subgroup.js')}</script>"
    label = (
        "AqSolDB"
        if digest == "363a42a4e4ea8e6039758146d34efdd95cde2da81c665316cacc1869e0a805ed"
        else "Embedded CSV"
    )
    data = base64.b64encode(raw).decode()
    return (
        page
        + f"<script>const payload='{data}', initial='{label}';\n{asset('pca.js')}\n{asset('workspace.js')}\n</script>{extra}<script>{asset('scatter.js')}</script>"
    )
