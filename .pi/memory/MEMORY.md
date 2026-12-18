Paid OpenRouter calls in this repo: OPENROUTER_API_KEY is not exported in the shell; pass it inline with OPENROUTER_API_KEY=$(pi auth print-api-key --provider openrouter). Z3 is not installed system-wide; it was unpacked from the z3-solver 4.13.3.0 wheel under /tmp/m-z3 (not durable).
§
GitHub API operations for victorsimon/m must explicitly use the stored victorsimon account, not assume gh's globally active account (which may be vsimon-trazadera). Retrieve its token into a command-local variable with `gh auth token --hostname github.com --user victorsimon`, abort if retrieval fails, and pass it as GH_TOKEN only to the intended gh command; never print or persist the token or change the global active account unnecessarily. The victorsimon account has verified admin/push permissions. Git SSH access is separate and this repository already uses ~/.ssh/pi/id_ed25519_m via local core.sshCommand.
§
In pi-workflows, AGENTS.md is a short index: it keeps essential rules inline and links directly to the relevant sections or files for detailed guidance.
§
In m, the post-merge acceptance workflow runs against the merge commit, removes accepted proposal markers from docs/glossary.md and docs/methodology-draft.md, and runs unit tests and mechanical measurement before committing any cleanup.
§
In pi-workflows, `/workflow campaign` supports `--from <file>` for `new`, `open`, `link`, `close`, `finish`, and `stop`: it validates the JSON and skips the editor, but still requires confirmation in the owner TUI.
§
The project intent in `m` lives at `.intent/project.md`; `work-intent` no longer reads the legacy `.hermes/intent/` directory.
§
In pi-workflows, foreground and background patch publication use a separate scrollable diff view; returning from it selects No guardar, and only explicit approval publishes the patch.
§
In the pi-workflows TUI, workflow notices are available via `a` in the `/workflow` panel; detailed results are shown in the panel or dialogs rather than dumped into chat.