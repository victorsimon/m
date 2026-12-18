#!/usr/bin/env python3
"""Antigravity PostToolUse hook: fast slop & formalization freshness check after editing methodology artefacts."""
import json
import sys
from pathlib import Path
from typing import Optional, Tuple

HOOKS_DIR = Path(__file__).resolve().parent
PLUGIN_REPO_VERIFY = Path(__file__).resolve().parents[4] / "tools" / "verify_rc.py"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import _common  # noqa: E402

TARGET_RELPATHS = (
    Path("docs/glossary.md"),
    Path("docs/methodology-draft.md"),
    Path("docs/formalization.json"),
)


def _extract_edited_path(payload: dict) -> str:
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return ""
    args = tool_call.get("args")
    if not isinstance(args, dict):
        return ""
    for key in ("Path", "path", "file_path", "TargetFile"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _resolve_target(raw_path: str, payload: dict) -> Optional[Tuple[Path, Path]]:
    """Return (workspace_root, relative_target) if raw_path is one of the 3 methodology artefacts."""
    candidates = _common.workspace_candidates(payload)
    p = Path(raw_path)
    if not p.is_absolute():
        base = candidates[0] if candidates else Path.cwd()
        p = base / p
    try:
        resolved = p.resolve()
    except OSError:
        return None

    for cand in candidates:
        for rel in TARGET_RELPATHS:
            try:
                if resolved == (cand / rel).resolve():
                    return cand, rel
            except OSError:
                continue

    inside_candidate = any(cand == resolved or cand in resolved.parents for cand in candidates)
    if not inside_candidate and resolved.parent.name == "docs" and resolved.name in {r.name for r in TARGET_RELPATHS}:
        return resolved.parent.parent, Path("docs") / resolved.name
    return None


def main() -> int:
    try:
        payload = _common.read_stdin_json()
        if payload.get("error"):
            print("{}")
            return 0
        raw_path = _extract_edited_path(payload)
        if not raw_path:
            print("{}")
            return 0

        target = _resolve_target(raw_path, payload)
        if target is None:
            print("{}")
            return 0

        ws, rel = target
        if not ((ws / "docs" / "glossary.md").is_file() and (ws / "docs" / "methodology-draft.md").is_file()):
            print("{}")
            return 0

        ws_verify = ws / "tools" / "verify_rc.py"
        verify_script = ws_verify if ws_verify.is_file() else PLUGIN_REPO_VERIFY
        if not verify_script.is_file():
            print("{}")
            return 0

        data = _common.run_fast_verify(verify_script, ws, timeout=12)
        if not data:
            print("{}")
            return 0

        slop = data.get("slop", 0)
        diag = data.get("diagnosis") or {}
        tolerability = diag.get("tolerability", "tolerable")
        if slop == 0 and tolerability == "tolerable":
            print("{}")
            return 0

        totals_text = _common.nonzero_totals_text(data)
        details = "\n".join(f"  - {line}" for line in _common.summarize_violations(data, limit=8))
        notice = (
            f"Edited {rel.as_posix()} (file saved), but m-methodology fast verification failed:\n"
            f"slop={slop} ({totals_text}); severity={diag.get('severity')}, "
            f"tolerability={tolerability}, response={diag.get('recommended_response')}.\n"
            f"{details}\n"
            "Remediation: fix the defects above (run `python3 tools/verify_rc.py --print-hashes` "
            "for updated SLP.11 hashes if needed) and verify with "
            "`python3 tools/verify_rc.py --full --double-pass --with-tests`."
        )
        print(json.dumps({"overwriteResult": notice}, ensure_ascii=False))
    except Exception:
        print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
