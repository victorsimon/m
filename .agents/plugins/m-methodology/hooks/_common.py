"""Shared helpers for m-methodology Antigravity lifecycle hooks."""
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


def read_stdin_json() -> Dict[str, Any]:
    """Read camelCase hook JSON payload from stdin, failing open to {}."""
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def workspace_candidates(payload: Dict[str, Any]) -> List[Path]:
    """Return ordered directory candidates from cwd and workspacePaths."""
    ws_paths: List[Path] = []
    raw_ws = payload.get("workspacePaths")
    if isinstance(raw_ws, list):
        for item in raw_ws:
            if isinstance(item, str) and item.strip():
                try:
                    ws_paths.append(Path(item).resolve())
                except OSError:
                    pass

    cwd: Optional[Path] = None
    raw_cwd = payload.get("cwd")
    if isinstance(raw_cwd, str) and raw_cwd.strip():
        try:
            cwd = Path(raw_cwd).resolve()
        except OSError:
            cwd = None

    candidates: List[Path] = []
    seen = set()

    def add(p: Path) -> None:
        if p not in seen:
            seen.add(p)
            candidates.append(p)

    if ws_paths:
        if cwd is not None:
            matched_ws = next((ws for ws in ws_paths if cwd == ws or ws in cwd.parents), None)
            if matched_ws is not None:
                cur = cwd
                while True:
                    add(cur)
                    if cur == matched_ws or cur == cur.parent:
                        break
                    cur = cur.parent
            else:
                add(cwd)
        for ws in ws_paths:
            add(ws)
    else:
        start = cwd if cwd is not None else Path.cwd().resolve()
        cur = start
        while True:
            add(cur)
            if (cur / ".git").exists() or cur == cur.parent:
                break
            cur = cur.parent

    return candidates


def run_fast_verify(verify_script: Path, workspace: Path, timeout: int = 12) -> Optional[Dict[str, Any]]:
    """Invoke verify_rc.py --fast --json --root <workspace> and parse JSON output."""
    try:
        proc = subprocess.run(
            [sys.executable, str(verify_script), "--fast", "--json", "--root", str(workspace)],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except Exception:
        return None
    out = proc.stdout.strip()
    if not out:
        return None
    try:
        data = json.loads(out)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def summarize_violations(data: Dict[str, Any], limit: int = 6) -> List[str]:
    """Return concise human-readable summaries of top violations and redundancies."""
    items: List[str] = []
    for v in data.get("violations") or []:
        if isinstance(v, dict):
            elems = ",".join(str(x) for x in (v.get("elements") or []))
            items.append(f"[{v.get('figure', '?')}] {elems}: {v.get('detail', '')}")
    for eid in data.get("redundant") or []:
        items.append(f"[economy] {eid}: redundant")
    if len(items) > limit:
        shown = items[:limit]
        shown.append(f"... (+{len(items) - limit} more)")
        return shown
    return items


def nonzero_totals_text(data: Dict[str, Any]) -> str:
    """Format non-zero figure counts from verify_rc totals."""
    totals = data.get("totals") or {}
    parts = [f"{k}={v}" for k, v in sorted(totals.items()) if k != "slop" and v]
    return ", ".join(parts) if parts else "none"
