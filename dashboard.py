from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "artifacts"
TASKS = ROOT / "tasks"

FEATURES = [
    ("F001", "JSON Patch", "RFC 6902", "task_01", "f001_results.txt"),
    ("F002", "JSON Merge Patch", "RFC 7396", "task_02", "f002_results.txt"),
    ("F003", "JSON Lines", "NDJSON", "task_03", "f003_results.txt"),
    ("F004", "JSON Value Diff", "Recursive object comparison", "task_04", "f004_results.txt"),
    ("F005", "JSON Projection", "Nested object selection", "task_05", "f005_results.txt")
]

def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default

def feature_data():
    rows = []
    for fid, name, scope, folder, log_name in FEATURES:
        package = TASKS / folder
        patch = package / "solution" / "solution.patch"
        log = ARTIFACTS / log_name

        passed = failed = None
        if log.exists():
            text = log.read_text(encoding="utf-8", errors="replace")
            p = re.search(r"Passed:\s*(\d+)", text)
            f = re.search(r"Failed:\s*(\d+)", text)
            if p and f:
                passed, failed = int(p.group(1)), int(f.group(1))

        if passed is None:
            status = "Evidence pending"
            css = "pending"
            test_text = "No readable test summary"
        elif failed:
            status = "Test failures"
            css = "failed"
            test_text = f"{passed} passed · {failed} failed"
        else:
            status = "Tests recorded"
            css = "passed"
            test_text = f"{passed} passed · 0 failed"

        if fid == "F001":
            test_text += " · repeat run unresolved"

        rows.append({
            "id": fid,
            "name": name,
            "scope": scope,
            "status": status,
            "css": css,
            "tests": test_text,
            "patch": patch.stat().st_size if patch.exists() else 0,
            "package": patch.exists()
        })
    return rows

def render():
    rows = feature_data()
    evidence = load_json(ARTIFACTS / "evidence_status.json", {})
    regression = evidence.get("original_jsoncpp_regression", {})
    regression_text = (
        f"{regression.get('passed', 0)}/{regression.get('total', 3)}"
    )

    package_count = sum(row["package"] for row in rows)
    passed_checks = sum(
        int(row["tests"].split(" passed")[0])
        for row in rows if " passed" in row["tests"]
    )
    total_patch = sum(row["patch"] for row in rows)

    cards = ""
    for row in rows:
        package_label = "PATCH GENERATED" if row["package"] else "PATCH MISSING"
        cards += f"""
        <article class="task-card">
          <div class="task-top">
            <span class="task-id">{row['id']}</span>
            <span class="pill {row['css']}">{row['status']}</span>
          </div>
          <h3>{row['name']}</h3>
          <p class="scope">{row['scope']}</p>
          <div class="task-bottom">
            <span>{row['tests']}</span>
            <span>{row['patch']:,} B</span>
          </div>
          <div class="patch-line">
            <span class="dot {'green' if row['package'] else 'grey'}"></span>
            {package_label}
          </div>
        </article>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="20">
<title>Forge5 | Task Factory</title>
<style>
:root {{
  color-scheme: dark;
  --bg:#090b14; --panel:#111525; --line:#242c43;
  --muted:#98a3bb; --text:#f2f5ff; --green:#43e0ac;
  --violet:#9c8cff; --amber:#ffc66d;
}}
* {{ box-sizing:border-box; }}
body {{
  margin:0; background:
  radial-gradient(ellipse at 12% 0%,#26204e 0%,transparent 34%),
  radial-gradient(ellipse at 95% 15%,#10394a 0%,transparent 30%),
  var(--bg);
  color:var(--text); font-family:Inter,Segoe UI,Arial,sans-serif;
}}
main {{ max-width:1180px; margin:auto; padding:42px 24px 60px; }}
nav {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:58px; }}
.brand {{ display:flex; align-items:center; gap:12px; font-weight:800; letter-spacing:1px; }}
.logo {{
  width:38px;height:38px;border-radius:12px;display:grid;place-items:center;
  background:linear-gradient(140deg,#8d75ff,#36d9bb);color:#080b14;font-weight:900;
}}
.local {{ color:var(--green);font-size:12px;letter-spacing:1.6px; }}
.hero {{ max-width:770px; margin-bottom:32px; }}
.eyebrow {{ color:var(--green);font-size:12px;font-weight:800;letter-spacing:2px; }}
h1 {{ font-size:clamp(38px,7vw,66px);line-height:1.02;margin:15px 0;letter-spacing:-2.5px; }}
h1 span {{ color:var(--violet); }}
.subtitle {{ color:var(--muted);font-size:16px;line-height:1.7; }}
.metrics {{ display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:32px 0 42px; }}
.metric,.panel,.task-card {{
  background:linear-gradient(150deg,rgba(21,28,48,.96),rgba(13,17,30,.96));
  border:1px solid var(--line);border-radius:17px;
}}
.metric {{ padding:19px; }}
.metric strong {{ display:block;font-size:30px;letter-spacing:-1px; }}
.metric span {{ color:var(--muted);font-size:12px; }}
.section-head {{ display:flex;justify-content:space-between;align-items:end;margin:38px 0 17px;gap:12px; }}
h2 {{ margin:0;font-size:21px; }}
.section-head p {{ margin:0;color:var(--muted);font-size:12px; }}
.tasks {{ display:grid;grid-template-columns:repeat(3,1fr);gap:14px; }}
.task-card {{ padding:19px;min-height:190px; }}
.task-top,.task-bottom {{ display:flex;justify-content:space-between;gap:9px;align-items:center; }}
.task-id {{ color:var(--violet);font-weight:800;font-size:12px;letter-spacing:1px; }}
.pill {{ font-size:10px;padding:6px 9px;border-radius:99px; }}
.passed {{ color:var(--green);background:#15392f; }}
.pending {{ color:var(--amber);background:#40331c; }}
.failed {{ color:#ff8a8a;background:#442326; }}
.task-card h3 {{ font-size:18px;margin:20px 0 5px; }}
.scope {{ color:var(--muted);font-size:12px;margin:0 0 22px; }}
.task-bottom {{ color:#cbd4e6;font-size:11px; }}
.patch-line {{ color:var(--muted);font-size:10px;margin-top:18px;letter-spacing:.7px; }}
.dot {{ width:7px;height:7px;display:inline-block;border-radius:50%;margin-right:5px; }}
.green {{ background:var(--green); }} .grey {{ background:#737d92; }}
.lower {{ display:grid;grid-template-columns:1.2fr .8fr;gap:14px;margin-top:20px; }}
.panel {{ padding:23px; }}
.pipeline {{ display:flex;flex-wrap:wrap;gap:8px;margin-top:18px; }}
.step {{ background:#1b2339;border:1px solid #303957;border-radius:9px;padding:10px 12px;font-size:12px; }}
.arrow {{ color:var(--violet);align-self:center; }}
.validation {{ display:flex;justify-content:space-between;padding:13px 0;border-bottom:1px solid var(--line);font-size:13px; }}
.validation:last-child {{border:0;}}
.validation span {{color:var(--muted);}}
footer {{ margin-top:42px;padding-top:18px;border-top:1px solid var(--line);color:var(--muted);font-size:11px;display:flex;justify-content:space-between; }}
@media(max-width:850px) {{
  .metrics {{grid-template-columns:repeat(2,1fr)}}
  .tasks {{grid-template-columns:repeat(2,1fr)}}
  .lower {{grid-template-columns:1fr}}
}}
@media(max-width:560px) {{
  main {{padding:25px 15px}}
  nav {{margin-bottom:40px}}
  .tasks {{grid-template-columns:1fr}}
  .section-head {{align-items:start;flex-direction:column}}
  footer {{gap:12px;flex-direction:column}}
}}
</style>
</head>
<body>
<main>
<nav>
  <div class="brand"><div class="logo">F5</div> FORGE5 <span style="color:#7d88a3">/ TASK FACTORY</span></div>
  <div class="local">● LOCAL WORKSPACE</div>
</nav>

<section class="hero">
  <div class="eyebrow">INNODATA AI HACKATHON · CHALLENGE 01</div>
  <h1>Turn codebases into<br><span>coding challenges.</span></h1>
  <p class="subtitle">
    An evidence-driven task factory prototype. Analyse a real repository,
    screen feature proposals, generate isolated task packages and track test evidence.
  </p>
</section>

<section class="metrics">
  <div class="metric"><strong>{package_count}/5</strong><span>REFERENCE PATCHES GENERATED</span></div>
  <div class="metric"><strong>{passed_checks}</strong><span>FEATURE CHECKS RECORDED</span></div>
  <div class="metric"><strong>{regression_text}</strong><span>ORIGINAL TEST GROUPS PASSED</span></div>
  <div class="metric"><strong>{total_patch:,}</strong><span>TOTAL PATCH BYTES</span></div>
</section>

<div class="section-head">
  <div><h2>Generated task packages</h2><p>Five distinct feature proposals</p></div>
  <p>Auto-refreshes every 20 seconds</p>
</div>
<section class="tasks">{cards}</section>

<section class="lower">
  <div class="panel">
    <h2>Factory pipeline</h2>
    <p class="subtitle">Current prototype workflow</p>
    <div class="pipeline">
      <span class="step">01 · Repository analysis</span><span class="arrow">→</span>
      <span class="step">02 · Novelty screening</span><span class="arrow">→</span>
      <span class="step">03 · Task generation</span><span class="arrow">→</span>
      <span class="step">04 · Package creation</span>
    </div>
  </div>
  <div class="panel">
    <h2>Validation status</h2>
    <div class="validation"><b>Original regression suite</b><span>3/3 passed</span></div>
    <div class="validation"><b>F001 repeat execution</b><span>Needs rerun</span></div>
    <div class="validation"><b>Harbor NOP / Oracle</b><span>Not run</span></div>
    <div class="validation"><b>Docker environment</b><span>Not confirmed</span></div>
    <div class="validation"><b>Mutation testing</b><span>Not run</span></div>
  </div>
</section>

<footer>
  <span>FORGE5 · EVIDENCE BEFORE CLAIMS</span>
  <span>JsonCpp · C++11 · Python · CMake</span>
</footer>
</main>
</body>
</html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            data = render().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/api/evidence":
            data = json.dumps(load_json(
                ARTIFACTS / "evidence_status.json", {}
            ), indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        print("[Forge5]", format % args)

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("Forge5 dashboard running at http://127.0.0.1:8765")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
        server.server_close()
