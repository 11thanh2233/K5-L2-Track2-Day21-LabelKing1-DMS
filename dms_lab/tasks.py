"""create-tasks (dry-run by default) and export (read-only) against CVAT.

Scope: only projects/tasks whose names start with the configured prefix (``day21-demo`` or
``day21-gXX``). Re-running reuses existing objects by name — never duplicates, never deletes.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .config import LabConfig
from .cvat_api import CvatClient, CvatError
from .cvat_labels import skeleton_labels, state_labels
from .manifests import ASSIGN_COLS, FRAME_MAP_COLS, load_manifest, write_csv
from .normalize import file_sha
from .prepare import anchor_name

PREFIX_RE = re.compile(r"^day21-(demo(-real)?|g\d{2})$")


def plan_tasks(cfg: LabConfig, manifest_dir: Path, prepared: Path) -> dict:
    prefix = cfg.get("cvat.prefix")
    if not PREFIX_RE.match(prefix or ""):
        raise ValueError(f"cvat.prefix '{prefix}' must be day21-demo or day21-gXX")
    man = load_manifest(manifest_dir)
    if man.errors:
        raise ValueError("manifest invalid: " + "; ".join(man.errors))
    overlap_clip = cfg.get("assignment.overlap_clip")
    if overlap_clip == "auto":
        overlap_clip = next((c for c in man.clips if not man.clips[c]["source_uri"].startswith("stills:")), None)
    overlap_n = int(cfg.get("assignment.overlap_anchors", 6) or 0)
    anchors = sorted((r for r in man.frame_map if r.get("image_name")), key=lambda r: (r["clip_id"], int(r["source_frame"])))
    tasks = []
    for cid in man.clips:
        if man.clips[cid]["source_uri"].startswith("stills:"):
            continue  # calibration stills: landmark task only
        tasks.append({"name": f"{prefix}-state-{cid}", "project": f"{prefix}-state", "type": "state", "clip_id": cid,
                      "files": [str(prepared / f"{cid}.mp4")], "replica": 1})
        if overlap_clip == cid:
            tasks.append({"name": f"{prefix}-state-{cid}-r2", "project": f"{prefix}-state", "type": "state", "clip_id": cid,
                          "files": [str(prepared / f"{cid}.mp4")], "replica": 2})
    if anchors:
        job_size = int(cfg.get("assignment.landmark_job_size", 0) or 0)   # >0: one CVAT job per N images (split work across annotators)
        tasks.append({"name": f"{prefix}-landmark-images", "project": f"{prefix}-landmark", "type": "landmark", "clip_id": "*",
                      "files": [str(prepared / "anchors" / r["image_name"]) for r in anchors], "replica": 1,
                      **({"segment_size": job_size} if job_size else {})})
        if overlap_n:
            ov = [a for a in anchors if a["clip_id"] == (overlap_clip or anchors[0]["clip_id"])][:overlap_n]
            tasks.append({"name": f"{prefix}-landmark-images-r2", "project": f"{prefix}-landmark", "type": "landmark", "clip_id": "*",
                          "files": [str(prepared / "anchors" / r["image_name"]) for r in ov], "replica": 2})
    missing = [f for t in tasks for f in t["files"] if not Path(f).exists()]
    return {"prefix": prefix, "projects": [f"{prefix}-state", f"{prefix}-landmark"], "tasks": tasks, "missing_files": missing,
            "scope_marker": cfg.get("cvat.scope_marker")}


def apply_tasks(cfg: LabConfig, plan: dict, manifest_dir: Path, client: CvatClient | None = None, log=print) -> dict:
    if plan["missing_files"]:
        raise FileNotFoundError(f"missing prepared files (run prepare): {plan['missing_files'][:3]}")
    c = client or CvatClient()
    projects = {}
    for pname, labels in ((plan["projects"][0], state_labels(cfg)), (plan["projects"][1], skeleton_labels(cfg))):
        found = c.find_projects(pname)
        if len(found) > 1:
            raise CvatError(f"{len(found)} projects named {pname} — resolve manually, refusing to guess")
        if found:
            projects[pname] = found[0]["id"]
            have = {l["name"] for l in c.project_labels(found[0]["id"])}
            need = {l["name"] for l in labels}
            if not need <= have:
                raise CvatError(f"project {pname} exists with different labels (missing {sorted(need - have)}); not modifying it")
            log(f"reuse project {pname} id={found[0]['id']}")
        else:
            projects[pname] = c.create_project(pname, labels)["id"]
            log(f"created project {pname} id={projects[pname]}")
    out_tasks = []
    for t in plan["tasks"]:
        pid = projects[t["project"]]
        found = c.find_tasks(t["name"], pid)
        if len(found) > 1:
            raise CvatError(f"{len(found)} tasks named {t['name']} — refusing to guess")
        if found and found[0].get("size"):
            task = found[0]
            verify_task_media(c, task, t)
            log(f"reuse task {t['name']} id={task['id']} size={task['size']} (media verified)")
        else:
            task = found[0] if found else c.create_task(t["name"], pid, segment_size=t.get("segment_size"))
            if not found:
                log(f"created task {t['name']} id={task['id']}")
            task = c.upload_data(task["id"], [Path(f) for f in t["files"]], image_quality=95)
        meta = c.task_meta(task["id"])
        jobs = sorted(c.jobs(task["id"]), key=lambda j: j["start_frame"])
        names = [f["name"] for f in meta.get("frames", [])]
        out_tasks.append({**t, "task_id": task["id"], "project_id": pid, "size": meta["size"],
                          "jobs": [{"id": j["id"], "start": j["start_frame"], "stop": j["stop_frame"], "type": j.get("type")} for j in jobs],
                          "frame_names": names if t["type"] == "landmark" else []})
    return {"prefix": plan["prefix"], "projects": projects, "tasks": out_tasks, "host": c.host,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "scope_marker": plan["scope_marker"]}


def _local_frame(t: dict, number: int):
    import cv2
    import numpy as np
    if t["type"] == "landmark":
        return cv2.imread(t["files"][number])
    cap = cv2.VideoCapture(t["files"][0])
    cap.set(cv2.CAP_PROP_POS_FRAMES, number)
    ok, img = cap.read()
    cap.release()
    return img if ok else None


def verify_task_media(c: CvatClient, task: dict, t: dict, max_diff: float = 40.0) -> None:
    """Refuse to reuse a task whose media differs from the prepared files (e.g. package regenerated with a new seed).

    Landmark tasks: exact image-name list. Video tasks: 9 evenly spaced frames, max |blur(local) - blur(remote)| <= max_diff
    (codec noise stays far below; a different eye/mouth/head state exceeds it).
    """
    import cv2
    import numpy as np
    if t["type"] == "landmark":
        names = [f["name"] for f in c.task_meta(task["id"]).get("frames", [])]
        want = [Path(f).name for f in t["files"]]
        if names != want:
            raise CvatError(f"task {task['name']} holds images {names[:2]}..., prepared data has {want[:2]}... — refusing to reuse "
                            "(regenerated package?). Rename/delete it in CVAT or use a new prefix.")
        return
    n = task["size"]
    for k in sorted({round(i * (n - 1) / 8) for i in range(9)}):
        local = _local_frame(t, k)
        remote = cv2.imdecode(np.frombuffer(c.frame_bytes(task["id"], k), np.uint8), cv2.IMREAD_COLOR)
        if local is None or remote is None or local.shape != remote.shape:
            raise CvatError(f"task {task['name']}: cannot compare frame {k} with prepared media — refusing to reuse")
        d = np.abs(cv2.GaussianBlur(local, (7, 7), 0).astype(np.int16) - cv2.GaussianBlur(remote, (7, 7), 0).astype(np.int16)).max()
        if d > max_diff:
            raise CvatError(f"task {task['name']} frame {k} differs from prepared media (max blurred diff {d}) — the task holds other "
                            "media (regenerated package?). Rename/delete it in CVAT or use a new prefix.")


def record_ids(result: dict, manifest_dir: Path, cfg: LabConfig, group_id: str, update_frame_map: bool = True) -> None:
    """Write tasks.json, fill task_id/task_frame into frame_map.csv and write assignments.csv."""
    man = load_manifest(manifest_dir)
    (manifest_dir / "tasks.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    rows = man.frame_map
    by_clip_task = {t["clip_id"]: t for t in result["tasks"] if t["type"] == "state" and t["replica"] == 1}
    lm = next((t for t in result["tasks"] if t["type"] == "landmark" and t["replica"] == 1), None)
    order = {n: i for i, n in enumerate(lm["frame_names"])} if lm else {}
    for r in rows:
        if r.get("image_name"):
            if r["image_name"] in order:
                r["task_id"], r["task_frame"] = lm["task_id"], order[r["image_name"]]
        elif r["clip_id"] in by_clip_task:
            r["task_id"] = by_clip_task[r["clip_id"]]["task_id"]
    if update_frame_map:
        write_csv(manifest_dir / "frame_map.csv", FRAME_MAP_COLS, rows)
    mv = file_sha(manifest_dir / "clips.csv")[:12]
    assign = []
    for t in result["tasks"]:
        for j in t["jobs"]:
            assign.append({"group_id": group_id, "clip_id": t["clip_id"], "task_type": t["type"], "task_id": t["task_id"], "job_id": j["id"],
                           "annotator_id": "", "replica": t["replica"], "manifest_version": mv})
    write_csv(manifest_dir / "assignments.csv", ASSIGN_COLS, assign)


def export_all(manifest_dir: Path, out_dir: Path, cfg: LabConfig, client: CvatClient | None = None, replica: int = 1, log=print) -> list[Path]:
    """Annotations-only export of every task in tasks.json (read-only for the server)."""
    tj = json.loads((manifest_dir / "tasks.json").read_text(encoding="utf-8"))
    c = client or CvatClient()
    out = []
    for t in tj["tasks"]:
        if int(t["replica"]) != replica:
            continue
        fmt = cfg.get("cvat.video_export_format") if t["type"] == "state" else cfg.get("cvat.image_export_format")
        p = out_dir / f"{t['name']}.zip"
        if p.exists():
            raise FileExistsError(f"{p} exists — exports are never overwritten; use a new folder")
        c.export_annotations("tasks", t["task_id"], fmt, p)
        log(f"exported task {t['task_id']} ({fmt}) -> {p}")
        out.append(p)
    return out
