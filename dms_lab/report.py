"""Issue model + CSV/JSON/HTML report writers. HTML is fully escaped (no XSS), contains no images/tokens."""
from __future__ import annotations

import csv
import hashlib
import html
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field as dc_field
from pathlib import Path

ISSUE_COLS = ["issue_id", "rule_id", "severity", "clip_id", "source_frame_start", "source_frame_end", "face_uid", "point_id",
              "field", "observed", "expected", "evidence_ref", "job_id", "review_url", "status", "reviewer", "decision",
              "annotation_version"]
SEVERITIES = ("blocker", "error", "review")
STATUSES = ("open", "confirmed", "fixed", "false_positive", "unresolved")


@dataclass
class Issue:
    rule_id: str
    severity: str
    clip_id: str = ""
    source_frame_start: int | str = ""
    source_frame_end: int | str = ""
    face_uid: str = ""
    point_id: int | str = ""
    field: str = ""
    observed: str = ""
    expected: str = ""
    evidence_ref: str = ""
    job_id: int | str = ""
    review_url: str = ""
    status: str = "open"
    reviewer: str = ""
    decision: str = ""
    annotation_version: str = ""
    extra: dict = dc_field(default_factory=dict)

    def __post_init__(self):
        if self.severity not in SEVERITIES:
            raise ValueError(f"bad severity {self.severity}")

    @property
    def key(self) -> str:
        """Stable identity: rule + clip + face + frame interval + point + field (no image hashes)."""
        return "|".join(str(x) for x in (self.rule_id, self.clip_id, self.face_uid, self.source_frame_start,
                                          self.source_frame_end, self.point_id, self.field))

    @property
    def issue_id(self) -> str:
        return f"{self.rule_id}-{hashlib.sha1(self.key.encode()).hexdigest()[:10]}"

    def row(self) -> dict:
        d = asdict(self)
        d.pop("extra", None)
        d["issue_id"] = self.issue_id
        return d

    @classmethod
    def from_row(cls, r: dict) -> "Issue":
        kw = {k: r.get(k, "") for k in ISSUE_COLS if k != "issue_id"}
        return cls(**kw)


def dedupe(issues: list[Issue]) -> list[Issue]:
    seen, out = set(), []
    for i in issues:
        if i.issue_id in seen:
            continue
        seen.add(i.issue_id)
        out.append(i)
    return out


def write_issues_csv(path: Path, issues: list[Issue]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ISSUE_COLS)
        w.writeheader()
        for i in issues:
            w.writerow(i.row())


def read_issues_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def summarize(issues: list[Issue], *, units: dict, meta: dict) -> dict:
    by_rule = Counter(i.rule_id for i in issues)
    by_sev = Counter(i.severity for i in issues)
    by_rule_sev: dict[str, dict] = defaultdict(dict)
    for i in issues:
        by_rule_sev[i.rule_id][i.severity] = by_rule_sev[i.rule_id].get(i.severity, 0) + 1
    by_clip = Counter(i.clip_id for i in issues)
    return {
        "note": "Automatic flags are review requests, not confirmed label errors. Confirmed errors require reviewer decisions.",
        "meta": meta,
        "units_checked": units,
        "flags_total": len(issues),
        "by_severity": {s: by_sev.get(s, 0) for s in SEVERITIES},
        "by_rule": dict(sorted(by_rule.items())),
        "by_rule_severity": dict(sorted(by_rule_sev.items())),
        "by_clip": dict(sorted(by_clip.items())),
        "by_modality": meta.get("by_modality", {}),
        "by_scenario": meta.get("by_scenario", {}),
        "confirmed_errors": sum(1 for i in issues if i.status == "confirmed"),
        "blockers": by_sev.get("blocker", 0),
        "accuracy": "not_evaluated",
    }


_CSS = """body{font-family:system-ui,sans-serif;margin:24px;color:#222}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{border:1px solid #ccc;padding:4px 6px;text-align:left;vertical-align:top}th{background:#f2f2f2;position:sticky;top:0}
.blocker{background:#fdd}.error{background:#fec}.review{background:#eef}code{font-size:12px}.muted{color:#666}"""


def write_html(path: Path, issues: list[Issue], summary: dict, title: str) -> None:
    e = html.escape
    rows = []
    for i in sorted(issues, key=lambda x: (SEVERITIES.index(x.severity), x.clip_id, str(x.source_frame_start), x.rule_id)):
        link = f'<a href="{e(i.review_url, quote=True)}" rel="noopener noreferrer">open job/frame</a>' if i.review_url.startswith(("http://", "https://")) else e(i.review_url)
        rows.append(
            f'<tr class="{e(i.severity)}"><td><code>{e(i.issue_id)}</code></td><td>{e(i.rule_id)}</td><td>{e(i.severity)}</td>'
            f'<td>{e(i.clip_id)}</td><td>{e(str(i.source_frame_start))}–{e(str(i.source_frame_end))}</td><td>{e(i.face_uid)}</td>'
            f'<td>{e(str(i.point_id))}</td><td>{e(i.field)}</td><td>{e(i.observed)}</td><td>{e(i.expected)}</td>'
            f'<td>{e(str(i.job_id))} {link}</td><td>{e(i.evidence_ref)}</td></tr>')
    sev = summary.get("by_severity", {})
    rules = "".join(f"<li><code>{e(k)}</code>: {v}</li>" for k, v in summary.get("by_rule", {}).items())
    units = "".join(f"<li>{e(str(k))}: {e(str(v))}</li>" for k, v in summary.get("units_checked", {}).items())
    doc = f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>{e(title)}</title><style>{_CSS}</style></head><body>
<h1>{e(title)}</h1>
<p class="muted">{e(summary.get('note', ''))}</p>
<p>Flags: <b>{summary.get('flags_total', 0)}</b> — blocker {sev.get('blocker', 0)}, error {sev.get('error', 0)}, review {sev.get('review', 0)}.
Accuracy: <b>{e(str(summary.get('accuracy')))}</b> (no gold used by the checker).</p>
<h3>Units checked</h3><ul>{units}</ul><h3>By rule</h3><ul>{rules}</ul>
<table><thead><tr><th>issue_id</th><th>rule</th><th>severity</th><th>clip</th><th>frames</th><th>face</th><th>point</th><th>field</th>
<th>observed</th><th>expected</th><th>job</th><th>evidence</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
</body></html>"""
    path.write_text(doc, encoding="utf-8")


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
