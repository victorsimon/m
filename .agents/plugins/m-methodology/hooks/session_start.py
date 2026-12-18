#!/usr/bin/env python3
"""Antigravity SessionStart hook: inject stored .intent/ and AGREEMENT.md context."""
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HOOKS_DIR = Path(__file__).resolve().parent
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import _common  # noqa: E402

MAX_SECTION_CHARS = 2400
MAX_TOTAL_CHARS = 8000


def _read_trimmed(path: Path, limit: int = MAX_SECTION_CHARS) -> str:
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if len(text) > limit:
        return text[:limit].rstrip() + "\n[... truncated]"
    return text


def _split_frontmatter(text: str) -> Dict[str, str]:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    meta: Dict[str, str] = {}
    for line in text[3:end].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    return meta


def _collect_intents(root: Path) -> Tuple[Optional[Path], List[Path]]:
    intent_dir = root / ".intent"
    if not intent_dir.is_dir():
        return None, []
    project_file: Optional[Path] = None
    active_tasks: List[Path] = []
    for path in sorted(intent_dir.glob("*.md")):
        if not path.is_file():
            continue
        meta = _split_frontmatter(path.read_text(encoding="utf-8", errors="replace"))
        kind = meta.get("kind", "").lower()
        status = meta.get("status", "").lower()
        if kind == "project" or (not kind and path.name.lower() == "project.md"):
            if project_file is None:
                project_file = path
        elif status == "active":
            active_tasks.append(path)
    return project_file, active_tasks


def build_session_message(candidates: List[Path]) -> Optional[str]:
    """Locate .intent/ and AGREEMENT.md and format SessionStart systemMessage text."""
    project_root: Optional[Path] = None
    tasks_root: Optional[Path] = None
    project_file: Optional[Path] = None
    active_tasks: List[Path] = []
    agreement_file: Optional[Path] = None

    for cand in candidates:
        if project_file is None or not active_tasks:
            pf, tasks = _collect_intents(cand)
            if project_file is None and pf is not None:
                project_root = cand
                project_file = pf
            if not active_tasks and tasks:
                tasks_root = cand
                active_tasks = tasks
        if agreement_file is None:
            ag = cand / "AGREEMENT.md"
            if ag.is_file():
                agreement_file = ag
        if project_file is not None and agreement_file is not None:
            break

    if project_file is None and not active_tasks and agreement_file is None:
        return None

    sections: List[str] = [
        "m-methodology session context loaded. Check alignment with stored intent and "
        "AGREEMENT.md; report any contradiction in three lines "
        "(Drift: ... / Intent says: ... / Reject or amend the intent?)."
    ]
    if project_file is not None:
        rel = project_file.relative_to(project_root) if project_root else project_file
        sections.append(f"--- {rel} ---\n{_read_trimmed(project_file)}")
    for task_path in active_tasks:
        rel = task_path.relative_to(tasks_root) if tasks_root else task_path
        sections.append(f"--- {rel} (active task intent) ---\n{_read_trimmed(task_path)}")
    if agreement_file is not None:
        sections.append(f"--- AGREEMENT.md ---\n{_read_trimmed(agreement_file)}")

    msg = "\n\n".join(sections)
    if len(msg) > MAX_TOTAL_CHARS:
        msg = msg[:MAX_TOTAL_CHARS].rstrip() + "\n[... truncated]"
    return msg


def main() -> int:
    try:
        payload = _common.read_stdin_json()
        candidates = _common.workspace_candidates(payload)
        msg = build_session_message(candidates)
        if not msg:
            print("{}")
        else:
            print(
                json.dumps(
                    {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]},
                    ensure_ascii=False,
                )
            )
    except Exception:
        print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
