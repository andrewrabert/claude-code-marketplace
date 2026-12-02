# jevrev

Review code with jev through the [jevrev](https://github.com/andrewrabert/jevrev) CLI, which must be on `PATH`, with the rule sets in `JEVREV_RULES` (directories separated by `:`). jevrev scans and posts with its own GitHub token (`GITHUB_TOKEN`); the hook looks up the pull request head through `gh`. The review sandbox needs `uv`.

## Agent

The agent's prompt is its input, a JSON object. `hooks/register.ts` checks it at spawn, refusing any other prompt before the agent starts, records the agent's review, and gives the agent the review's brief as its prompt instead.

- `jevrev:review`: `{"kind": "github", "repo": {"host": "H", "org": "O", "name": "N"}, "pr": N}`, `{"kind": "local", "git_dir": "/abs", "diff": "DIFF"}` or `{"kind": "local-full", "git_dir": "/abs", "head": "REV"}`. It scans once what its input names, as the agent starts, (`scan-github --pr`, `scan-git --repository git_dir --diff DIFF`, or `scan-git --repository git_dir --rev head`), with `--checkout` writing the scanned tree into its temp directory, confirms or rejects every finding, and calls `finish`, which with `github` posts the confirmed findings on the pull request. The report, `jevrev show --format md` and the posted review's URL, is kept by the hook: the agent never sees it, and the caller reads it as the result of the agent's completion notification in place of anything the agent says (or the reason the review was cancelled). A review agent always runs in the background. Its opening prompt is the exact JSON it was called with until the scan replaces it with the findings; while it runs, a second review of the same JSON is refused.
## Tools

Each tool serves only a review agent, for its own review; the main loop and other agents are refused.

- `confirm_finding`, `reject_finding`, `finish` (fails while a finding has no verdict; posts for `github`).
- `read_source`, `grep_source` and `glob_source`, after Claude Code's Read, Grep and Glob. Each call runs `scripts/jevrev-source.py` once in a bashkit sandbox with the scanned tree mounted read-only at `/repo`; a symlink leading out of it is not followed.

Each review's temp directory, holding its review file and checkout, is removed when the session ends.
