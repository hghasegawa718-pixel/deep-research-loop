#!/usr/bin/env python3
"""RFC-0016 DRL Controlled Workbench MCP server.

This process is the only effectful tool surface exposed to the dedicated
`drl-research` DSH agent preset. It intentionally has no arbitrary path, shell,
raw file-write, native subagent, or arbitrary present operation. All task
locations come from the server environment and opaque gateway task ids.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve()
TOOLS_DIR = HERE.parent
SCRIPTS_DIR = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import research_gateway as gw  # noqa: E402
import research_lifecycle as lc  # noqa: E402

TASK_ID_RE = re.compile(r"^[0-9a-f]{32}$")
REVISION_RE = re.compile(r"^v\d{4,}$")
ROUND_RE = re.compile(r"^R\d+$")
MAX_ARTICLE_CHARS = 2_000_000
ROLE = os.environ.get("DRL_WORKBENCH_ROLE", "main") or "main"
TICKET_RE = re.compile(r"^[0-9a-f]{24}$")
SESSION_ID_RE = re.compile(r"^[0-9a-fA-F-]{36}$")
TICKET_TTL_SECONDS = 24 * 3600


def _tickets_dir() -> Path:
    d = gw._home() / "workbench-tickets"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _groundings_dir() -> Path:
    d = gw._home() / "workbench-groundings"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _seals_dir() -> Path:
    d = gw._home() / "workbench-seals"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _sign_obj(obj: dict[str, Any]) -> str:
    payload = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return gw._lease_sign(payload)


def _root() -> Path:
    raw = os.environ.get("DRL_WORKBENCH_ROOT")
    if not raw:
        # Default stays outside the normal workspace so the controlled preset
        # is useful without touching ordinary project files.
        raw = str(Path.home() / ".dsh" / "drl-workbench" / "tasks")
    root = Path(raw).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _bindings_dir() -> Path:
    d = gw._home() / "workbench-bindings"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _write_json_atomic(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except OSError:
            pass


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _resolve(task_id: str) -> tuple[Path | None, dict[str, Any] | None]:
    task_id = str(task_id or "").strip().lower()
    if not TASK_ID_RE.fullmatch(task_id):
        return None, {"ok": False, "errors": ["INVALID_TASK_ID"]}
    bp = _bindings_dir() / f"{task_id}.json"
    if not bp.is_file():
        return None, {"ok": False, "errors": ["TASK_NOT_FOUND"]}
    try:
        b = json.loads(bp.read_text(encoding="utf-8"))
        root = _root()
        d = (root / str(b.get("dir") or "")).resolve()
        if d.parent != root or not d.is_dir():
            return None, {"ok": False, "errors": ["TASK_BINDING_INVALID"]}
        st = json.loads((d / "research-state.json").read_text(encoding="utf-8"))
        if st.get("gateway_task_id") != task_id:
            return None, {"ok": False, "errors": ["TASK_BINDING_MISMATCH"]}
        return d, None
    except Exception as exc:
        return None, {"ok": False, "errors": [f"TASK_BINDING_PARSE_FAILED:{type(exc).__name__}"]}


def _revision_paths(task: Path) -> list[tuple[str, Path]]:
    out: list[tuple[str, Path]] = []
    root = task / "manuscript" / "drafts"
    if not root.is_dir():
        return out
    for p in root.iterdir():
        if p.is_dir() and REVISION_RE.fullmatch(p.name) and (p / "article.md").is_file():
            out.append((p.name, p / "article.md"))
    return sorted(out, key=lambda x: int(x[0][1:]))


def _pick_revision(task: Path, requested: str | None = None) -> tuple[str, Path] | tuple[None, None]:
    revs = _revision_paths(task)
    if not revs:
        return None, None
    if requested:
        if not REVISION_RE.fullmatch(str(requested)):
            return None, None
        for r, p in revs:
            if r == requested:
                return r, p
        return None, None
    return revs[-1]


def _result(task: dict[str, Any], receipt: dict[str, Any] | None = None) -> dict[str, Any]:
    if receipt is not None:
        task["gateway_receipt"] = receipt
    return task


def op_task_open(question: str, title: str = "", mode: str = "academic-tech", as_of: str | None = None) -> dict[str, Any]:
    question = str(question or "").strip()
    if not question or len(question) > 4000:
        return {"ok": False, "errors": ["QUESTION_INVALID"]}
    if mode not in {"forensic", "academic-tech", "due-diligence", "opinion-quant", "detective"}:
        return {"ok": False, "errors": ["MODE_INVALID"]}
    if len(str(title or "")) > 300:
        return {"ok": False, "errors": ["TITLE_TOO_LONG"]}
    if as_of is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(as_of)):
        return {"ok": False, "errors": ["AS_OF_INVALID"]}
    local = "task-" + uuid.uuid4().hex[:12]
    task_dir = _root() / local
    res = gw.task_open(str(task_dir), question=question, title=str(title or ""), mode=mode, as_of=as_of)
    if not res.get("ok"):
        return res
    tid = str(res["task_id"])
    _write_json_atomic(_bindings_dir() / f"{tid}.json", {"task_id": tid, "dir": local, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
    rev, art = _pick_revision(task_dir)
    body = art.read_bytes() if art else b""
    return {"ok": True, "task_id": tid, "mode": mode, "title": title or question[:60], "current_revision": rev, "current_sha256": _sha_bytes(body), "gateway_receipt": res.get("gateway_receipt"), "tools": ["article_write", "status", "ground", "publish"]}


def op_article_write(task_id: str, base_revision: str, content: str) -> dict[str, Any]:
    task, err = _resolve(task_id)
    if err:
        return err
    assert task is not None
    revs = _revision_paths(task)
    if not revs:
        return {"ok": False, "errors": ["NO_MANAGED_REVISION"]}
    current, _ = revs[-1]
    if str(base_revision or "") != current:
        return {"ok": False, "errors": ["BASE_REVISION_STALE"], "current_revision": current}
    if not isinstance(content, str) or not content.strip():
        return {"ok": False, "errors": ["CONTENT_EMPTY"]}
    if len(content) > MAX_ARTICLE_CHARS:
        return {"ok": False, "errors": ["CONTENT_TOO_LARGE"]}
    nxt = f"v{int(current[1:]) + 1:04d}"
    d = task / "manuscript" / "drafts" / nxt
    d.mkdir(parents=True, exist_ok=False)
    art = d / "article.md"
    data = content.encode("utf-8")
    fd, tmp = tempfile.mkstemp(prefix="article.", suffix=".tmp", dir=str(d))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, art)
    finally:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except OSError:
            pass
    sha = _sha_bytes(data)

    def run():
        return {"ok": True, "task_id": task_id, "revision": nxt, "article_sha256": sha, "chars": len(content), "previous_revision": current}

    res = gw._wrap("workbench_article_write", {"task_id": task_id, "base_revision": current, "revision": nxt, "article_sha256": sha, "chars": len(content)}, run)
    return res


def op_status(task_id: str) -> dict[str, Any]:
    task, err = _resolve(task_id)
    if err:
        return err
    assert task is not None
    rev, art = _pick_revision(task)

    def run():
        v = dict(lc.verify(task) or {})
        legacy_verification_ok = bool(v.get("ok"))
        legacy_errors = list(v.get("errors") or [])
        sha_now = _sha_bytes(art.read_bytes()) if art else None
        seal, seal_errors = _valid_seal(task_id, rev, sha_now or "") if rev and sha_now else (None, ["NO_MANAGED_REVISION"])
        g = _load_grounding(task_id)
        accepted = bool(seal is not None and not seal_errors)
        v.update({"ok": True, "verification_ok": True if accepted else legacy_verification_ok, "legacy_verification_ok": legacy_verification_ok, "legacy_errors": legacy_errors, "errors": [] if accepted else seal_errors, "sealed": accepted, "task_id": task_id, "current_revision": rev, "current_sha256": sha_now, "accepted": accepted, "delivery_status": "sealed" if accepted else "unattested_draft", "enforcement_level": "gateway-enforced" if accepted else "advisory", "workbench_sealed": accepted, "workbench_seal_errors": seal_errors, "grounding": ({"hard_pass": g.get("hard_pass"), "revision": g.get("revision"), "article_sha256": g.get("article_sha256")} if g else None)})
        if accepted and seal:
            mp = _seals_dir() / f"{task_id}.json"
            v.update({"manifest_sha256": _sha_bytes(mp.read_bytes()), "ticket_id": seal.get("ticket_id"), "reviewer_session_id": seal.get("reviewer_session_id"), "verdict": seal.get("verdict")})
        return v

    return gw._wrap("workbench_status", {"task_id": task_id}, run)


def op_ground(task_id: str, revision: str = "") -> dict[str, Any]:
    task, err = _resolve(task_id)
    if err:
        return err
    assert task is not None
    rev, art = _pick_revision(task, revision or None)
    if rev is None or art is None:
        return {"ok": False, "errors": ["REVISION_NOT_FOUND"]}
    out = task / "receipts" / f"grounding-{rev}.json"

    def run():
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["DRL_NO_EGRESS_RETRY"] = "1"
        cp = subprocess.run([sys.executable, str(SCRIPTS_DIR / "engine" / "research_grounding_audit.py"), "audit", "--manuscript", str(art), "--state", str(task / "research-state.json"), "--out-json", str(out)], cwd=str(SCRIPTS_DIR.parent), env=env, text=True, capture_output=True, timeout=120)
        if not out.is_file():
            return {"ok": False, "errors": ["GROUNDING_RECEIPT_MISSING"], "returncode": cp.returncode, "stderr": (cp.stderr or "")[-1200:]}
        g = json.loads(out.read_text(encoding="utf-8"))
        sm = g.get("summary") or {}
        sha_now = _sha_bytes(art.read_bytes())
        rec = {"task_id": task_id, "revision": rev, "article_sha256": sha_now, "receipt_sha256": _sha_bytes(out.read_bytes()), "hard_pass": bool(sm.get("hard_pass")), "strict_pass": bool(sm.get("strict_pass")), "uncited_high_risk_count": sm.get("uncited_high_risk_count"), "total_sentences": sm.get("total_sentences"), "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        _write_json_atomic(_groundings_dir() / f"{task_id}.json", rec)
        return {"ok": True, "tool_ok": True, "hard_pass": rec["hard_pass"], "strict_pass": rec["strict_pass"], "uncited_high_risk_count": rec["uncited_high_risk_count"], "total_sentences": rec["total_sentences"], "revision": rev, "article_sha256": sha_now, "receipt": f"receipts/grounding-{rev}.json"}

    return gw._wrap("workbench_ground", {"task_id": task_id, "revision": rev, "article_sha256": _sha_bytes(art.read_bytes())}, run)


def _ticket_path(ticket_id: str) -> Path | None:
    tid = str(ticket_id or "")
    if not TICKET_RE.fullmatch(tid):
        return None
    return _tickets_dir() / f"{tid}.json"


def _load_ticket(ticket_id: str) -> tuple[dict[str, Any] | None, str | None]:
    p = _ticket_path(ticket_id)
    if p is None:
        return None, "INVALID_TICKET_ID"
    if not p.is_file():
        return None, "TICKET_NOT_FOUND"
    try:
        t = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None, "TICKET_PARSE_FAILED"
    if t.get("schema") != "drl-workbench-ticket-v1":
        return None, "TICKET_SCHEMA_INVALID"
    return t, None


def _save_ticket(t: dict[str, Any]) -> None:
    _write_json_atomic(_ticket_path(t["ticket_id"]), t)  # type: ignore[arg-type]


def _load_grounding(task_id: str) -> dict[str, Any] | None:
    p = _groundings_dir() / f"{task_id}.json"
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _valid_seal(task_id: str, rev: str, sha_now: str) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    p = _seals_dir() / f"{task_id}.json"
    if not p.is_file():
        return None, ["WORKBENCH_SEAL_MISSING", "LIFECYCLE_SEAL_MISSING"]
    try:
        seal = json.loads(p.read_text(encoding="utf-8"))
        sig = str(seal.pop("hmac_sha256", ""))
        if not hmac_compare(_sign_obj(seal), sig):
            errors.append("WORKBENCH_SEAL_SIGNATURE_INVALID")
        if seal.get("revision") != rev:
            errors.append("WORKBENCH_SEAL_REVISION_MISMATCH")
        if seal.get("article_sha256") != sha_now:
            errors.append("WORKBENCH_SEAL_ARTICLE_SHA_MISMATCH")
        if seal.get("verdict") != "pass":
            errors.append("WORKBENCH_SEAL_VERDICT_NOT_PASS")
        g = _load_grounding(task_id)
        if not g or g.get("article_sha256") != sha_now or g.get("revision") != rev or g.get("hard_pass") is not True:
            errors.append("WORKBENCH_GROUNDING_NOT_HARD_PASS")
        if not errors:
            return seal, []
    except Exception:
        errors.append("WORKBENCH_SEAL_PARSE_FAILED")
    return None, errors


def hmac_compare(a: str, b: str) -> bool:
    import hmac as _hm
    return _hm.compare_digest(str(a), str(b))


def op_review_request(task_id: str, revision: str = "", round_id: str = "") -> dict[str, Any]:
    """Main-role only: freeze a snapshot and issue a one-time reviewer ticket."""
    if ROLE != "main":
        return {"ok": False, "errors": ["TOOL_NOT_ALLOWED_FOR_ROLE"]}
    task, err = _resolve(task_id)
    if err:
        return err
    assert task is not None
    rev, art = _pick_revision(task, revision or None)
    if rev is None or art is None:
        return {"ok": False, "errors": ["REVISION_NOT_FOUND"]}
    existing = []
    for p in _tickets_dir().glob("*.json"):
        try:
            t0 = json.loads(p.read_text(encoding="utf-8"))
            if t0.get("task_id") == task_id:
                existing.append(t0)
        except Exception:
            pass
    if round_id:
        if not ROUND_RE.fullmatch(round_id):
            return {"ok": False, "errors": ["ROUND_INVALID"]}
        rd = round_id
        if any(t.get("round") == rd for t in existing):
            return {"ok": False, "errors": ["ROUND_ALREADY_ISSUED"]}
    else:
        n = 1 + max([int(str(t.get("round", "R0"))[1:]) for t in existing if str(t.get("round", "")).startswith("R") and str(t.get("round", ""))[1:].isdigit()] or [0])
        rd = f"R{n}"
    data = art.read_bytes()
    sha_now = _sha_bytes(data)

    def run():
        tid = os.urandom(12).hex()
        snap = _tickets_dir() / f"{tid}.snapshot.md"
        _write_atomic_bytes(snap, data)
        prompt = (
            f"You are an independent blind reviewer in the DRL Controlled Workbench. Ticket: {tid}. Round: {rd}.\n"
            "You have no file-write, shell, native present or task-authoring tools. Do not ask for them and do not attempt to use them.\n"
            f"First call mcp__drlrev__review_read with {{\"ticket_id\":\"{tid}\"}}. It returns the immutable manuscript snapshot and review instructions.\n"
            f"Then submit exactly one canonical opinion by calling mcp__drlrev__review_submit with ticket_id {tid} and an audit object. "
            "The audit object must contain: verdict (one of pass, revise_required, major_rework), summary (string), findings (array; each finding has id, severity in BLOCKER/MODERATE/MINOR_EVIDENCE/EDITORIAL/VERIFIED, claim, evidence, required_fix).\n"
            "Only use verdict=pass if you find no BLOCKER, MODERATE or MINOR_EVIDENCE issues. This is a blind review with no earlier reviewer feedback supplied. Review the snapshot critically but do not rewrite the manuscript."
        )
        pp = task / "receipts" / f"workbench-prompt-{rd}-{tid}.md"
        pp.parent.mkdir(parents=True, exist_ok=True)
        prompt_bytes = (prompt + "\n").encode("utf-8")
        _write_atomic_bytes(pp, prompt_bytes)
        t = {"schema": "drl-workbench-ticket-v1", "ticket_id": tid, "task_id": task_id, "round": rd, "revision": rev, "article_sha256": sha_now, "snapshot": str(snap), "snapshot_sha256": sha_now, "prompt": prompt, "prompt_sha256": _sha_bytes(prompt_bytes), "created_at": int(time.time()), "status": "issued", "reviewer_session_id": None}
        _save_ticket(t)
        # Also record the gateway-issued prompt in the legacy lifecycle journal for interoperability.
        lc.issue_prompt(task, rd, art, "drl-controlled-reviewer", pp)
        return {"ok": True, "ticket_id": tid, "round": rd, "revision": rev, "article_sha256": sha_now, "prompt": prompt, "next": f"Call drl_review_start with the prompt above. The DSH host auto-binds this ticket to the real reviewer child when subagent/catalog is emitted. Do not search journals or call review_bind in the normal flow; wait for review completion, then check status/publish."}

    return gw._wrap("workbench_review_request", {"task_id": task_id, "revision": rev, "round": rd}, run)


def _write_atomic_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except OSError:
            pass


def op_review_bind(ticket_id: str, reviewer_session_id: str) -> dict[str, Any]:
    if ROLE != "main":
        return {"ok": False, "errors": ["TOOL_NOT_ALLOWED_FOR_ROLE"]}
    t, err = _load_ticket(ticket_id)
    if err:
        return {"ok": False, "errors": [err]}
    assert t is not None
    sid = str(reviewer_session_id or "").strip()
    if not SESSION_ID_RE.fullmatch(sid):
        return {"ok": False, "errors": ["REVIEWER_SESSION_ID_INVALID"]}
    if t.get("reviewer_session_id") and t["reviewer_session_id"] != sid:
        return {"ok": False, "errors": ["TICKET_ALREADY_BOUND_TO_ANOTHER_REVIEWER"]}
    t["reviewer_session_id"] = sid
    t["bound_at"] = int(time.time())
    t["binding_source"] = "main-agent-tool"

    def run():
        _save_ticket(t)
        return {"ok": True, "ticket_id": ticket_id, "round": t["round"], "reviewer_session_id": sid, "revision": t["revision"], "binding_source": "main-agent-tool"}

    return gw._wrap("workbench_review_bind", {"ticket_id": ticket_id, "reviewer_session_id": sid}, run)


def op_host_bind(ticket_id: str, reviewer_session_id: str, reviewer_name: str = "") -> dict[str, Any]:
    """Trusted DSH host CLI: bind when the real `subagent/catalog` event announces the child.

    This is intentionally not exposed as an MCP tool. The host guard invokes this
    entrypoint from its session/event hook, so the reviewer never depends on the
    parent model discovering or echoing a session UUID.
    """
    t, err = _load_ticket(ticket_id)
    if err:
        return {"ok": False, "errors": [err]}
    assert t is not None
    sid = str(reviewer_session_id or "").strip()
    if not SESSION_ID_RE.fullmatch(sid):
        return {"ok": False, "errors": ["REVIEWER_SESSION_ID_INVALID"]}
    name = str(reviewer_name or "").strip()
    if name and not re.fullmatch(r"[A-Za-z0-9._-]{1,96}", name):
        return {"ok": False, "errors": ["REVIEWER_NAME_INVALID"]}
    if t.get("status") != "issued":
        return {"ok": False, "errors": ["TICKET_NOT_OPEN"]}
    if t.get("reviewer_session_id"):
        if t["reviewer_session_id"] == sid:
            return {"ok": True, "already_bound": True, "ticket_id": ticket_id, "round": t["round"], "reviewer_session_id": sid, "revision": t["revision"], "binding_source": t.get("binding_source", "existing")}
        return {"ok": False, "errors": ["TICKET_ALREADY_BOUND_TO_ANOTHER_REVIEWER"]}
    t["reviewer_session_id"] = sid
    t["bound_at"] = int(time.time())
    t["binding_source"] = "dsh-host-subagent-catalog"
    if name:
        t["reviewer_name"] = name

    def run():
        _save_ticket(t)
        return {"ok": True, "ticket_id": ticket_id, "round": t["round"], "reviewer_session_id": sid, "reviewer_name": name or None, "revision": t["revision"], "binding_source": "dsh-host-subagent-catalog"}

    return gw._wrap("workbench_review_bind_host", {"ticket_id": ticket_id, "reviewer_session_id": sid, "reviewer_name": name}, run)


def op_review_read(ticket_id: str) -> dict[str, Any]:
    if ROLE != "reviewer":
        return {"ok": False, "errors": ["TOOL_NOT_ALLOWED_FOR_ROLE"]}
    t, err = _load_ticket(ticket_id)
    if err:
        return {"ok": False, "errors": [err]}
    assert t is not None
    if t.get("status") != "issued":
        return {"ok": False, "errors": ["TICKET_NOT_OPEN"]}
    try:
        raw = Path(t["snapshot"]).read_bytes()
        if _sha_bytes(raw) != t.get("snapshot_sha256"):
            return {"ok": False, "errors": ["SNAPSHOT_SHA_MISMATCH"]}
        return {"ok": True, "ticket_id": ticket_id, "round": t["round"], "revision": t["revision"], "article_sha256": t["article_sha256"], "snapshot": raw.decode("utf-8"), "instructions": "Review this immutable snapshot only. Submit an audit object through mcp__drlrev__review_submit with verdict, summary and findings. verdict=pass only if there are no BLOCKER/MODERATE/MINOR_EVIDENCE findings. Never claim to have written files; the gateway stores your submitted audit under the bound reviewer session."}
    except Exception as exc:
        return {"ok": False, "errors": [f"SNAPSHOT_READ_FAILED:{type(exc).__name__}"]}


def _valid_findings(findings: Any) -> bool:
    if not isinstance(findings, list):
        return False
    allowed = {"BLOCKER", "MODERATE", "MINOR_EVIDENCE", "EDITORIAL", "VERIFIED"}
    for f in findings:
        if not isinstance(f, dict) or f.get("severity") not in allowed:
            return False
        if not str(f.get("claim") or f.get("description") or f.get("finding") or "").strip():
            return False
    return True


def op_review_submit(ticket_id: str, audit: dict[str, Any]) -> dict[str, Any]:
    if ROLE != "reviewer":
        return {"ok": False, "errors": ["TOOL_NOT_ALLOWED_FOR_ROLE"]}
    t, err = _load_ticket(ticket_id)
    if err:
        return {"ok": False, "errors": [err]}
    assert t is not None
    if t.get("status") != "issued":
        return {"ok": False, "errors": ["TICKET_NOT_OPEN"]}
    if int(time.time()) - int(t.get("created_at", 0)) > TICKET_TTL_SECONDS:
        return {"ok": False, "errors": ["TICKET_EXPIRED"]}
    sid = str(t.get("reviewer_session_id") or "")
    if not SESSION_ID_RE.fullmatch(sid):
        # The parent receives the real child UUID from drl_review_start and binds it.
        # The child can reach submit a little earlier; wait briefly for that host binding.
        deadline = time.time() + 90
        while not SESSION_ID_RE.fullmatch(sid) and time.time() < deadline:
            time.sleep(0.2)
            fresh, ferr = _load_ticket(ticket_id)
            if ferr or fresh is None:
                break
            t = fresh
            sid = str(t.get("reviewer_session_id") or "")
        if not SESSION_ID_RE.fullmatch(sid):
            return {"ok": False, "errors": ["REVIEWER_NOT_BOUND"]}
    if not isinstance(audit, dict):
        return {"ok": False, "errors": ["AUDIT_NOT_OBJECT"]}
    verdict = str(audit.get("verdict") or "").strip()
    if verdict not in {"pass", "revise_required", "major_rework"}:
        return {"ok": False, "errors": ["AUDIT_VERDICT_INVALID"]}
    findings = audit.get("findings", [])
    if not _valid_findings(findings):
        return {"ok": False, "errors": ["AUDIT_FINDINGS_INVALID"]}
    if verdict == "pass" and any(f.get("severity") in {"BLOCKER", "MODERATE", "MINOR_EVIDENCE"} for f in findings):
        return {"ok": False, "errors": ["PASS_WITH_BLOCKING_FINDINGS"]}
    summary = str(audit.get("summary") or "")
    task, terr = _resolve(t["task_id"])
    if terr or task is None:
        return terr or {"ok": False, "errors": ["TASK_NOT_FOUND"]}

    def run():
        canon = {
            "schema": "redteam-audit-v2",
            "round": t["round"],
            "verdict": verdict,
            "summary": summary,
            "findings": findings,
            "audited_manuscript": {"revision": t["revision"], "path": f"workbench-snapshot://{ticket_id}", "manuscript_sha256": t["article_sha256"]},
            "review_context": {"reviewer_id": "drl-controlled-reviewer-" + ticket_id[:8], "subagent_session_id": sid, "independent": True, "blind": True, "prior_audit_access": False, "reviewer_continuation_of": None, "prompt_sha256": t["prompt_sha256"]},
            "submitted_via": "mcp__drlrev__review_submit",
        }
        audit_dir = gw._home() / "workbench-audits"
        audit_dir.mkdir(parents=True, exist_ok=True)
        ap = audit_dir / f"{t['task_id']}-{t['round']}-{ticket_id}.json"
        _write_json_atomic(ap, canon)
        audit_sha = _sha_bytes(ap.read_bytes())
        # Gateway-owned canonical copy in task receipts; caller chose neither path nor bytes.
        tp = task / "receipts" / f"red-team-audit-r{t['round'][1:]}.json"
        _write_atomic_bytes(tp, ap.read_bytes())
        ev = gw.reviewer_event(str(task), t["round"], str(ap), sid)
        if not ev.get("ok"):
            return {"ok": False, "errors": ["REVIEWER_EVENT_FAILED"] + list(ev.get("errors") or []), "gateway_event": ev}
        t["status"] = "submitted"
        t["verdict"] = verdict
        t["submitted_at"] = int(time.time())
        t["audit_sha256"] = audit_sha
        t["audit_path"] = str(ap)
        _save_ticket(t)
        sealed = False
        seal_errors: list[str] = []
        if verdict == "pass":
            g = _load_grounding(t["task_id"])
            if g and g.get("hard_pass") is True and g.get("article_sha256") == t["article_sha256"] and g.get("revision") == t["revision"]:
                seal = {"schema": "drl-workbench-seal-v1", "task_id": t["task_id"], "revision": t["revision"], "article_sha256": t["article_sha256"], "ticket_id": ticket_id, "round": t["round"], "reviewer_session_id": sid, "verdict": verdict, "audit_sha256": audit_sha, "grounding_receipt_sha256": g.get("receipt_sha256"), "sealed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "gateway_event_receipt": ev.get("gateway_receipt")}
                seal["hmac_sha256"] = _sign_obj(seal)
                _write_json_atomic(_seals_dir() / f"{t['task_id']}.json", seal)
                sealed = True
            else:
                seal_errors.append("GROUNDING_NOT_HARD_PASS_FOR_SNAPSHOT")
        return {"ok": True, "ticket_id": ticket_id, "round": t["round"], "verdict": verdict, "findings_count": len(findings), "audit_sha256": audit_sha, "sealed": sealed, "seal_errors": seal_errors, "gateway_receipt": ev.get("gateway_receipt"), "next": "mcp__drl__publish(task_id=...)" if sealed else "revise via mcp__drl__article_write, rerun ground, request a fresh round"}

    return gw._wrap("workbench_review_submit", {"ticket_id": ticket_id, "round": t["round"], "verdict": verdict}, run)


def op_publish(task_id: str) -> dict[str, Any]:
    """Only a signed workbench seal bound to the current immutable revision and a hard-pass grounding receipt may publish."""
    if ROLE != "main":
        return {"ok": False, "errors": ["TOOL_NOT_ALLOWED_FOR_ROLE"]}
    task, err = _resolve(task_id)
    if err:
        return err
    assert task is not None
    rev, art = _pick_revision(task)

    def run():
        if rev is None or art is None:
            return {"ok": False, "accepted": False, "task_id": task_id, "delivery_status": "unattested_draft", "enforcement_level": "advisory", "errors": ["NO_MANAGED_REVISION"]}
        sha_now = _sha_bytes(art.read_bytes())
        seal, errors = _valid_seal(task_id, rev, sha_now)
        accepted = seal is not None and not errors
        res: dict[str, Any] = {"ok": accepted, "accepted": accepted, "task_id": task_id, "revision": rev, "article_sha256": sha_now, "delivery_status": "sealed" if accepted else "unattested_draft", "enforcement_level": "gateway-enforced" if accepted else "advisory", "errors": [] if accepted else errors}
        if accepted and seal is not None:
            res.update({"manifest_sha256": _sha_bytes((_seals_dir() / f"{task_id}.json").read_bytes()), "ticket_id": seal.get("ticket_id"), "reviewer_session_id": seal.get("reviewer_session_id"), "verdict": "pass", "rendered_from": "gateway-signed-workbench-seal", "artifact_text": art.read_text(encoding="utf-8")})
        return res

    return gw._wrap("workbench_publish", {"task_id": task_id}, run)


MAIN_TOOLS: list[dict[str, Any]] = [
    {
        "name": "task_open",
        "description": "Open a gateway-owned DRL research task in the controlled workbench. Returns an opaque task_id; no arbitrary filesystem path is accepted.",
        "inputSchema": {"type": "object", "properties": {"question": {"type": "string"}, "title": {"type": "string", "default": ""}, "mode": {"type": "string", "enum": ["forensic", "academic-tech", "due-diligence", "opinion-quant", "detective"], "default": "academic-tech"}, "as_of": {"type": "string", "description": "YYYY-MM-DD optional"}}, "required": ["question"], "additionalProperties": False},
    },
    {
        "name": "article_write",
        "description": "Write a new immutable managed manuscript revision through the gateway. Must supply the current revision as base_revision; stale bases are denied. This is the only tool that writes report content.",
        "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}, "base_revision": {"type": "string", "description": "Current revision returned by task_open/article_write/status, e.g. v0001"}, "content": {"type": "string", "description": "Complete Markdown manuscript for the new revision"}}, "required": ["task_id", "base_revision", "content"], "additionalProperties": False},
    },
    {
        "name": "status",
        "description": "Read gateway verification status for a controlled task. ok only means status was read; check accepted/delivery_status/errors for delivery.",
        "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}}, "required": ["task_id"], "additionalProperties": False},
    },
    {
        "name": "ground",
        "description": "Run mechanical grounding audit for the current or specified immutable revision. hard_pass=false is a real failure and does not authorize publication.",
        "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}, "revision": {"type": "string", "default": ""}}, "required": ["task_id"], "additionalProperties": False},
    },
    {
        "name": "review_request",
        "description": "Freeze the current or specified immutable revision for blind review and issue a one-time ticket + prompt. Next call the drl_review_start tool with the returned prompt; then bind the reviewer session UUID returned by that spawn tool with review_bind.",
        "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}, "revision": {"type": "string", "default": ""}, "round_id": {"type": "string", "default": ""}}, "required": ["task_id"], "additionalProperties": False},
    },
    {
        "name": "review_bind",
        "description": "Bind an issued review ticket to the real child session UUID returned by drl_review_start. The audit submit tool only works in the restricted reviewer process carrying the ticket.",
        "inputSchema": {"type": "object", "properties": {"ticket_id": {"type": "string"}, "reviewer_session_id": {"type": "string"}}, "required": ["ticket_id", "reviewer_session_id"], "additionalProperties": False},
    },
    {
        "name": "publish",
        "description": "Publish only when a gateway-signed workbench seal exists for the current immutable revision and its hard-pass grounding receipt. Unsealed or stale drafts return accepted=false unattested_draft.",
        "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}}, "required": ["task_id"], "additionalProperties": False},
    },
]
REVIEW_TOOLS: list[dict[str, Any]] = [
    {"name": "review_read", "description": "Reviewer-only: read the immutable manuscript snapshot for an issued ticket.", "inputSchema": {"type": "object", "properties": {"ticket_id": {"type": "string"}}, "required": ["ticket_id"], "additionalProperties": False}},
    {"name": "review_submit", "description": "Reviewer-only: submit verdict, summary and findings for an issued ticket. Gateway writes the canonical audit under the real bound child session; no file path is accepted.", "inputSchema": {"type": "object", "properties": {"ticket_id": {"type": "string"}, "audit": {"type": "object", "description": "Canonical opinion: verdict pass|revise_required|major_rework, summary string, findings array with severity and claim/evidence/required_fix"}}, "required": ["ticket_id", "audit"], "additionalProperties": False}},
]
TOOLS: list[dict[str, Any]] = REVIEW_TOOLS if ROLE == "reviewer" else MAIN_TOOLS
MAIN_OPS: dict[str, Callable[..., dict[str, Any]]] = {"task_open": op_task_open, "article_write": op_article_write, "status": op_status, "ground": op_ground, "publish": op_publish, "review_request": op_review_request, "review_bind": op_review_bind}
REVIEW_OPS: dict[str, Callable[..., dict[str, Any]]] = {"review_read": op_review_read, "review_submit": op_review_submit}
OPS: dict[str, Callable[..., dict[str, Any]]] = REVIEW_OPS if ROLE == "reviewer" else MAIN_OPS

INSTRUCTIONS = (
    "DRL Controlled Workbench. You have read-only research tools and gateway semantic tools only. "
    "There is no raw filesystem write/edit, shell arbitrary subagent, or native present tool in your tool allowlist. "
    "Main role: call task_open, then article_write with the returned current revision, then ground/status as needed. For independent review call review_request, spawn the restricted reviewer with drl_review_start using the returned prompt, bind its returned session UUID with review_bind. Only publish may return accepted=true; never claim sealed or accepted unless publish does. "
    "Reviewer role: use only review_read and review_submit for the ticket; never modify files or claim accepted."
)


def handle(req: dict[str, Any]) -> dict[str, Any] | None:
    rid = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}
    if rid is None and str(method).startswith("notifications/"):
        return None
    try:
        if method == "initialize":
            # Echo a supported protocol revision; the client falls back to a common revision.
            res: Any = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "drl-controlled-workbench", "version": "0.1.0"}, "instructions": INSTRUCTIONS}
        elif method == "ping":
            res = {}
        elif method == "tools/list":
            res = {"tools": TOOLS}
        elif method == "tools/call":
            name = str(params.get("name") or "")
            fn = OPS.get(name)
            if fn is None:
                result = {"ok": False, "errors": [f"TOOL_NOT_FOUND:{name}"]}
            else:
                args = params.get("arguments") or {}
                if not isinstance(args, dict):
                    result = {"ok": False, "errors": ["ARGUMENTS_NOT_OBJECT"]}
                else:
                    result = fn(**args)
            res = {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": not bool(result.get("ok", True))}
        else:
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}}
        return {"jsonrpc": "2.0", "id": rid, "result": res}
    except TypeError as exc:
        # Keep bad tool arguments visible as an MCP tool error rather than crashing the server.
        result = {"ok": False, "errors": [f"TOOL_ARGUMENT_ERROR:{exc}"]}
        if method == "tools/call":
            return {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": True}}
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32603, "message": str(exc)}}
    except Exception as exc:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32603, "message": f"{type(exc).__name__}: {exc}"}}


def serve() -> int:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            req = json.loads(line)
            out = handle(req)
        except Exception as exc:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
        if out is not None:
            sys.stdout.write(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n")
            sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="RFC-0016 DRL Controlled Workbench MCP server (stdio)")
    ap.add_argument("--self-test", action="store_true", help="print tool count/config roots and exit")
    ap.add_argument("--host-bind", nargs=2, metavar=("TICKET_ID", "REVIEWER_SESSION_ID"), help="trusted DSH host hook: atomically bind a real child announced by subagent/catalog")
    ap.add_argument("--reviewer-name", default="", help="reviewer child name recorded by host auto-bind")
    ns = ap.parse_args(argv)
    if ns.self_test:
        print(json.dumps({"ok": True, "schema": "drl-workbench-mcp-v1", "tools": [t["name"] for t in TOOLS], "root": str(_root()), "gateway_home": str(gw._home())}, ensure_ascii=False))
        return 0
    if ns.host_bind:
        try: sys.stdout.reconfigure(encoding="utf-8")
        except Exception: pass
        result = op_host_bind(ns.host_bind[0], ns.host_bind[1], ns.reviewer_name)
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        return 0 if result.get("ok") else 2
    return serve()


if __name__ == "__main__":
    raise SystemExit(main())
