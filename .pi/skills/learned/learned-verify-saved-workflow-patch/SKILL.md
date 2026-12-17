---
name: learned-verify-saved-workflow-patch
description: "Use when resuming a saved Pi workflow run and validating its patch before campaign linkage."
---

# Verify a saved workflow patch

1. Load the saved run with the exact recorded workflow runtime. If the run appears stale or unverified, compare runtime identity before treating that result as a patch failure. Do not waive freshness checks or replay the writer to get a fresh result.
2. Before using the saved diff, check that the recorded repository base matches, the run completed, the patch is ready for manual integration, the review passed, and the recovered records are current, verified, and input-complete. Check that the diff artifact path and SHA-256 match the patch report, and verify the artifact before applying it.
3. Apply the saved diff to an isolated candidate at the recorded base, not to `main`. Run the project verification suite twice against that candidate. For `m`, use the mechanical measurement, contradiction and redundancy judges over recorded judgments, and unit tests. Compare both results and evidence hashes; do not make new model calls just to replay recorded judgments.
4. If both passes agree, leave the staged diff available for inspection and prepare the campaign link form with both verification results. Leave linkage to explicit confirmation in the campaign owner TUI; candidate verification does not itself authorize integration.
