#!/usr/bin/env python3
"""Antigravity Stop hook: prevent stopping on normal turn completion when methodology slop > 0."""
import json
import sys
from pathlib import Path
from typing import Optional

HOOKS_DIR = Path(__file__).resolve().parent
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import _common  # noqa: E402


def _find_methodology_root(payload: dict) -> Optional[Path]:
    for cand in _common.workspace_candidates(payload):
        if (
            (cand / "docs" / "glossary.md").is_file()
            and (cand / "docs" / "methodology-draft.md").is_file()
            and (cand / "tools" / "verify_rc.py").is_file()
        ):
            return cand
    return None


def main() -> int:
    try:
        payload = _common.read_stdin_json()
        if bool(payload.get("continuationActive")):
            print(json.dumps({"decision": "allow"}))
            return 0
        if payload.get("terminationReason") != "NO_TOOL_CALL":
            print(json.dumps({"decision": "allow"}))
            return 0

        ws = _find_methodology_root(payload)
        if ws is None:
            print(json.dumps({"decision": "allow"}))
            return 0

        data = _common.run_fast_verify(ws / "tools" / "verify_rc.py", ws, timeout=12)
        if not data:
            print(json.dumps({"decision": "allow"}))
            return 0

        slop = data.get("slop", 0)
        diag = data.get("diagnosis") or {}
        tolerability = diag.get("tolerability", "tolerable")
        if slop > 0 or tolerability == "intolerable":
            totals_text = _common.nonzero_totals_text(data)
            top = "; ".join(_common.summarize_violations(data, limit=5))
            reason = (
                f"Cannot stop: methodology verification is intolerable "
                f"(slop={slop}; {totals_text}; severity={diag.get('severity')}, "
                f"urgency={diag.get('urgency')}, location={diag.get('location')}, "
                f"recommended_response={diag.get('recommended_response')}). "
                f"Top defects: {top}. "
                "Fix all defects and re-run `python3 tools/verify_rc.py --full --double-pass --with-tests`."
            )
            print(json.dumps({"decision": "continue", "reason": reason}, ensure_ascii=False))
        else:
            print(json.dumps({"decision": "allow"}))
    except Exception:
        print(json.dumps({"decision": "allow"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
