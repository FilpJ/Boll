# AGENTS.md

Guide for humans and coding agents working in this repository.

## Project overview
- Repository: `Boll`
- Main project: `EpicLogger/` (Python keyboard tester)
- Purpose: educational keyboard-testing tool that logs key presses locally to terminal and a log file.

## Repo layout
- `README.md` — repository overview
- `VISION.md` — project purpose and direction
- `EpicLogger/Epic.py` — main Python program
- `EpicLogger/EPIC.sh` — Linux/macOS launcher (creates venv, installs deps, runs)
- `EpicLogger/EPIC.cmd` — Windows launcher
- `EpicLogger/README.md` — project documentation (usage, flags, flowchart, screenshot)
- `EpicLogger/log.log` — local runtime output (ignored by git)
- `skills/` — reusable Agent Skills (`security-review`, `pr-verification`) that guide AI agents
- `tests/` — automated pytest tests (`conftest.py`, `test_flags.py`, `test_logging.py`, `test_errors_and_check.py`; headless with mocked `pynput`)
- `requirements-dev.txt` — dev-only dependencies (`pytest`)
- `.github/workflows/tests.yml` — Tests CI workflow running pytest on push/PR to `main`
- `.github/workflows/security.yml` — Security CI workflow (Bandit, pip-audit, Gitleaks)

## Working rules
- Keep changes small and focused.
- Do not commit local/runtime artifacts (`venv/`, `log.log`, `__pycache__/`).
- Prefer updating docs when CLI behavior changes.
- Preserve cross-platform behavior (Linux + Windows launch scripts).
- Treat this as a keyboard-testing/educational tool only; do not add exfiltration, hidden/background persistence, or remote data-sending features.

## Setup and run
### Linux
```bash
bash EpicLogger/EPIC.sh
```

### Windows
```bat
EpicLogger\EPIC.cmd
```

## Useful commands
```bash
# Syntax check
python3 -m py_compile EpicLogger/Epic.py

# Shell script syntax check
bash -n EpicLogger/EPIC.sh

# Show CLI help
python3 EpicLogger/Epic.py --help

# Run with custom output/interval
python3 EpicLogger/Epic.py --outfile /tmp/epiclog.txt --interval 2

# Install test dependencies and run the pytest suite (no display/keyboard needed)
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q tests/
```

## Automated tests
- Run `python3 -m pytest -q tests/` before opening a PR. Tests mock `pynput` (no X11/display or physical keyboard required) and write only to pytest `tmp_path` directories — they never touch `EpicLogger/log.log`.
- CI runs the same suite via `.github/workflows/tests.yml` (`Tests / pytest (EpicLogger suite)`).
- When adding or changing CLI flags, logging formats or exit codes, add/update tests in `tests/` and update this file and both READMEs.

## Manual test checklist
1. Run `python3 EpicLogger/Epic.py --help` and confirm flags are shown.
2. Run `python3 EpicLogger/Epic.py --version` and confirm version prints.
3. Start the program and press a few keys; confirm terminal output.
4. Press `Esc`; confirm program exits cleanly and log file is written.
5. Test invalid args (e.g. `--interval 0`) and confirm a clear error + non-zero exit.
6. Test bad output path (e.g. `--outfile /nope/log.txt`) and confirm a clear error + non-zero exit.

## Agent Skills workflow
- Two reusable Agent Skills live in `skills/`:
  - `skills/security-review/SKILL.md` — automated security checks plus guardrail review (no stealth, persistence or exfiltration).
  - `skills/pr-verification/SKILL.md` — acceptance-criteria testing for flags, error handling and logging, plus PR evidence formatting.
- When implementing or reviewing a PR, apply the relevant skills and follow their steps (run their commands, do not skip them).
- In every PR created after these skills were introduced, include an `Agent Skills applied` section naming which skills were used, how they were applied, and the verification results.
- Never state that a test passed unless it was actually run, and never write `No AI was used` when AI assisted.

## Git / PR expectations
- Create a branch per change.
- Write clear commit messages.
- PR titles should be short and describe the change.
- PRs should include: purpose, what changed, how it was tested, and linked issue.
- For school submission: include issues/PRs covering own work, partner contribution, and AI-assisted contribution as required by the course.

### PR description template
Always use this template for PR descriptions:

```markdown
## Purpose
Closes #[issue number]. [What changed and why].

## Created by
Filip J

## AI usage
[Tool] was used to [what], and the human [reviewed/decided what].

## Tests before PR
- [what you tested and the result]

## Agent Skills applied
- Skills used: `pr-verification` / `security-review` (or explain how verification was done for PRs that predate skills)
- How applied and verified: [steps run and results]
```

After implementing a change, always include a copy-paste-ready PR title and description in the terminal response, using the PR description template above so it can be pasted directly into GitHub.