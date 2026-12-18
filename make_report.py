"""Generate a standalone viewer from local calibration artifacts."""

import json
from pathlib import Path
import yaml


def load(path):
    return json.loads(Path(path).read_text())


cases = yaml.safe_load(Path("cases.yaml").read_text())
for key, title in load("titles.ru.json").items():
    cases[key]["ru"] = title
for agent in ("reference", "naive"):
    for grade in load(f"evidence/{agent}/results.json")["grades"]:
        trace = load(grade["trace_path"])
        assert trace["scenario_id"] == grade["scenario_id"]
        cases[grade["scenario_id"]][agent] = dict(
            passed=grade["passed"], output=trace["final_output"], steps=trace["steps"]
        )
rows = [{"id": k, **v} for k, v in cases.items()]
html = (
    Path("viewer.html.in")
    .read_text()
    .replace("__DATA__", json.dumps(rows).replace("<", "\\u003c"))
)
Path("report.html").write_text(html)
