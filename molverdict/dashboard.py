"""Generate a self-contained offline exploratory workspace."""
import base64
import hashlib
from pathlib import Path


def dashboard(raw):
    def asset(name):
        return Path(__file__).with_name(name).read_text(encoding="utf-8")
    page = asset("workspace.txt")
    for library, license_name in [("three.min.js", "THREE"), ("papaparse.min.js", "PAPA")]:
        page += f"<script>/*{asset(license_name+'-LICENSE.txt')}*/\n{asset(library)}</script>"
    digest = hashlib.sha256(raw).hexdigest()
    label = "AqSolDB" if digest == "363a42a4e4ea8e6039758146d34efdd95cde2da81c665316cacc1869e0a805ed" else "Embedded CSV"
    data = base64.b64encode(raw).decode()
    return page + f"<script>const payload='{data}', initial='{label}';\n{asset('pca.js')}\n{asset('workspace.js')}\n{asset('scatter.js')}</script>"

