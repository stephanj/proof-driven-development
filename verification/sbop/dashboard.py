"""Render a validated SBOP as a self-contained, offline HTML report."""
import argparse
from collections import Counter
import hashlib
from html import escape
from pathlib import Path
import re
import sys

from jsonschema import ValidationError

import generate as sbop

LABELS = {
    "freeze": "Approved inputs", "runtime": "Runtime checks", "maven": "Java quality",
    "pit": "PIT mutation testing", "model": "Lean proofs", "oracle": "Sampled oracle",
    "contracts": "OpenJML", "graph": "Proof graph", "impact": "Impact analysis",
    "replay": "Lean replay", "mutations": "Semantic mutations", "experiments": "Controlled defects",
}
STATUS = ("PASS", "FAIL", "ERROR", "NOT_RUN")


def badge(status):
    return f'<span class="badge {status}">{status}</span>'


def link(name):
    return f'<a href="#log-{name}">{LABELS[name]}</a>'


def log_text(folder, gate):
    path = gate["log"]
    raw = (folder / path).read_bytes()
    sbop.require(hashlib.sha256(raw).hexdigest() == gate["evidence"][path], "log changed")
    # Mask the rest of the line, including quoted values containing spaces.
    return re.sub(r"(?im)((?:password|passwd|secret|token|api[_-]?key|authorization)[ \t]*[:=]).*$",
                  r"\1[redacted]", raw.decode("utf-8"))


def requirement(key, text, row, gates, impact):
    mapped = {name: gates[name] for name in row["gates"]}
    paths = []
    if row["model_theorems"]:
        for line in impact.splitlines():
            fields = line.split(maxsplit=2)
            if len(fields) == 3 and fields[0] == "head" and key in fields[1].split(","):
                paths.append(fields[2])
    scope = ["Tests"]
    if row["source_contracts"]:
        scope.insert(0, "OpenJML")
    if row["model_theorems"]:
        scope.insert(0, "Lean model")
    if row["sampled_oracle"]:
        scope.insert(-1, "Sampled oracle")
    evidence = ""
    for label, items in (("Lean theorems", row["model_theorems"]),
                         ("Source contracts", row["source_contracts"]),
                         ("Runtime and architecture tests", row["runtime_tests"]),
                         ("Dependency paths from reserve", paths)):
        if items:
            values = "".join(f"<li><code>{escape(item)}</code></li>" for item in items)
            evidence += f"<div><h3>{label}</h3><ul>{values}</ul></div>"
    links = "".join(f'<li>{link(n)} {badge(g["status"])}</li>' for n, g in mapped.items())
    return f"""<details class="req" id="{key}">
<summary><strong>{key}</strong><span>{escape(text)}</span>
<span class="scope">{' · '.join(scope) if len(scope) > 1 else 'Tests only'}</span>
{badge(sbop.aggregate(mapped))}</summary>
<div class="inside"><div><h3>Mapped gates</h3><ul class="links">{links}</ul></div>
{evidence}</div></details>"""


def render(folder, data):
    gates = data["gates"]
    logs = {n: log_text(folder, g) for n, g in gates.items()}
    counts = Counter(g["status"] for g in gates.values())
    stats = "".join(f'<div><b>{counts[s]}</b>{badge(s)}</div>' for s in STATUS)
    issues = [link(n) + " " + badge(g["status"]) for n, g in gates.items() if g["status"] != "PASS"]
    attention = '<div class="attention"><strong>Review</strong> ' + " · ".join(issues) + "</div>" if issues else ""
    spec = (sbop.ROOT / "docs/SPEC.md").read_text()
    texts = {parts[1].strip(): parts[2].strip() for parts in
             (line.split("|") for line in spec.splitlines() if line.startswith("| REQ-"))}
    sbop.require(texts.keys() == data["requirements"].keys(), "requirement list mismatch")
    impact = logs["impact"] if gates["impact"]["status"] == "PASS" else ""
    rows = "".join(requirement(k, texts[k], data["requirements"][k], gates, impact) for k in sorted(texts))
    assumptions = "".join(f"<p>{escape(item)}</p>" for item in data["assumptions"])
    tools = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in data["tools"].items())
    checks = ""
    for name in sorted(gates, key=lambda n: gates[n]["status"] == "PASS"):
        gate = gates[name]
        dependency = sbop.DEPENDENCIES.get(name, "freeze")
        needs = "" if name == "freeze" else f"<p>Requires {link(dependency)}</p>"
        message = f'<p>{escape(gate["error"])}</p>' if gate["error"] else ""
        checks += f"""<details class="check"><summary>{LABELS[name]}{badge(gate["status"])}</summary>
<div id="log-{name}" tabindex="-1"><h3>{LABELS[name]} · {gate["status"]}</h3>
<code>{escape(sbop.COMMANDS[name])}</code>{needs}{message}
<pre tabindex="0">{escape(logs[name]) or "No console output recorded."}</pre>
<a href="#requirements">Back to requirements</a></div></details>"""
    css = Path(__file__).with_name("dashboard.css").read_text()
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Ticket verification · {data["status"]} · {data["commit"][:8]}</title><style>{css}</style></head>
<body><header><div class="wrap"><strong>Devoxx / Ticket lab</strong><nav>
<a href="#requirements">Requirements</a><a href="#scope">Scope</a><a href="#logs">Logs</a>
</nav></div></header>
<main class="wrap">
<p class="eyebrow">Software Bill of Proofs · v{data["version"]}</p>
<h1>Reservation verification</h1><p class="meta">Commit <code>{data["commit"]}</code></p>
<section class="stats" aria-label="Release result and counts by gate status">
<div><strong>Release</strong>{badge(data["status"])}</div>{stats}</section>{attention}
<section id="requirements"><h2>Requirements</h2>
<p>Expand a row to inspect its evidence. Each result covers the mapped gates only.
The release also depends on the approved inputs, PIT and both defect campaigns.</p>
<div class="panel">{rows}</div></section>
<section id="scope"><h2>Scope and assumptions</h2>
<div class="panel notes"><strong>{escape(data["java_lean_equivalence"])}</strong>
<p>Replay uses the {escape(data["replay_scope"])}. Secondary kernel {badge(data["secondary_kernel"])}</p>
<p>The impact analysis explores a hypothetical change to <code>reserve</code>.</p>
{assumptions}</div></section>
<section id="logs"><h2>Checker logs</h2>
<p>All {len(gates)} required gates, with unsuccessful or unavailable checks first.</p>
<div class="panel">{checks}</div></section>
<section><h2>Run details</h2><dl class="panel notes"><dt>Run ID</dt><dd>{data["run"]}</dd>{tools}</dl></section>
</main></body></html>"""


def build(folder):
    output = folder / "dashboard.html"
    output.unlink(missing_ok=True)
    data = sbop.validated_manifest(folder)
    output.write_text(render(folder, data), encoding="utf-8")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, nargs="?", default=sbop.OUT)
    try:
        print(build(parser.parse_args().bundle))
    except (OSError, ValueError, KeyError, TypeError, ValidationError) as error:
        sys.exit(f"Dashboard rejected: {str(error).splitlines()[0]}")
