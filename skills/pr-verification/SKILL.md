---
name: pr-verification
description: Plan and execute verifiable acceptance tests for EpicLogger CLI flags, error handling and logging, then document evidence, AI instructions and applied skills in the PR. Use when implementing a linked issue or preparing any pull request for review and merge.
---

# PR Verification (EpicLogger / Boll)

Use this skill to turn an issue into concrete acceptance criteria, prove the change against them with real runs, and produce an honest, complete pull request.

## 1. Extract measurable acceptance criteria
Before editing code, make sure the linked issue (or the PR plan if no issue exists) lists acceptance criteria in this form:

- **AC category:** Flag behavior | Error handling | Logging format/persistence
- **Given / command:** exact CLI arguments or simulated input
- **Expected result:** exact stdout/stderr behavior, file contents, and exit code (`0`, `1` or `2`)

Every issue should include negative cases (invalid flags, invalid paths, edge values) and at least one logging assertion (file exists, contains expected lines/session markers, and is flushed).

## 2. Run layered verification
Always run these layers and save real outputs. Never claim a test you did not run.

### Layer A — Static checks
```bash
python3 -m py_compile EpicLogger/Epic.py
bash -n EpicLogger/EPIC.sh
```
Both must exit `0`.

### Layer B — CLI smoke tests (no keyboard listener required)
```bash
python3 EpicLogger/Epic.py --help >/dev/null; echo "help exit=$?"
python3 EpicLogger/Epic.py --version; echo "version exit=$?"
python3 EpicLogger/Epic.py --interval 0 2>/tmp/epic_err.txt; echo "interval0 exit=$?"; cat /tmp/epic_err.txt; rm -f /tmp/epic_err.txt
python3 EpicLogger/Epic.py --interval -2.5 2>/dev/null; echo "interval-neg exit=$?"
```
Expected: `0`, `0`, `2` (with stderr message mentioning `--interval`), `2`.

### Layer C — Headless listener and logging tests (works without X11 / desktop)
EpicLogger imports `pynput` lazily inside `import_keyboard()`. For automated verification without a real keyboard or display, inject a fake `pynput.keyboard` module and always write logs into a `tempfile.TemporaryDirectory()` (never touch the repo's `log.log`).

Use a pytest suite (`python3 -m pytest -q tests/`) when `tests/` exists, or run an inline harness like this:

```bash
python3 - <<'PY'
import sys, types, tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path("EpicLogger").resolve()))
import Epic

class FakeKey:
    def __init__(self, char=None, special=None):
        self.char = char
        self._special = special
    def __str__(self):
        return self._special or self.char

class FakeListener:
    events = []
    def __init__(self, on_press, on_release):
        self.on_press = on_press
        self.on_release = on_release
    def __enter__(self):
        return self
    def __exit__(self, *exc):
        return False
    def join(self):
        for key in self.events:
            self.on_press(key)
        # Stop on Esc like a real session
        self.on_release(FakeKey(None, "Key.esc"))

fake_keyboard = types.ModuleType("pynput.keyboard")
fake_keyboard.Key = types.SimpleNamespace(esc=object())
fake_keyboard.Listener = FakeListener
fake_pynput = types.ModuleType("pynput")
fake_pynput.keyboard = fake_keyboard

FakeListener.events = [FakeKey("a"), FakeKey("b")]
with tempfile.TemporaryDirectory() as tmp:
    logfile = Path(tmp) / "out.log"
    with mock.patch.dict(sys.modules, {"pynput": fake_pynput, "pynput.keyboard": fake_keyboard}):
        rc = Epic.main(["--outfile", str(logfile), "--interval", "1"])
    text = logfile.read_text(encoding="utf-8")
    assert rc == 0, f"expected exit 0, got {rc}"
    assert "=== Session 1 |" in text, "missing session marker"
    assert "  a\n" in text and "  b\n" in text, "missing buffered keys"
print("Headless listener + logging check: PASS")
PY
```

### Layer D — Edge cases to include for flag/logging changes
- `--interval nan`, `--interval inf`, `--interval 0` -> exit `2` (non-finite/non-positive rejected).
- `--outfile` pointing into a directory that does not exist -> exit `1` with clear stderr message.
- `--outfile` pointing to an existing directory path -> exit `1` (cannot append to a directory).
- `--quiet` -> suppresses banner/per-key output but still writes log lines; runtime errors still appear on stderr.
- Session numbering: pre-populate a log file with `=== Session 2 | ... ===` and verify the new run writes `=== Session 3 |`.

## 3. Self-review before opening the PR
- Confirm diff contains no runtime artifacts (`venv/`, `log.log`, `__pycache__/`, `.pytest_cache/`, temporary test logs).
- Confirm docs match behavior: update root `README.md` flag table and `EpicLogger/README.md` if flags or output format changed.
- Re-read `git diff origin/main...HEAD` line by line and fix anything you cannot explain.

## 4. Human-in-the-loop checkpoint
AI is the implementer; the human is the decision-maker and verifier. Before merging:
1. Summarize for the human in plain language: what changed, what could go wrong, and which exact commands prove it works.
2. Ask the human (or use their explicit instructions in chat/issue) on product/behavior choices — e.g. default values, exit code mapping, flag names, output format fields. Record those decisions in the PR.
3. If the human requests changes, implement them in a follow-up commit on the same branch, re-run Layers A–D, and post a PR comment linking each piece of feedback to its commit and new test results.
4. Only use real evidence: never fabricate manual/Windows test claims. If Windows was only simulated or CI-tested, say exactly that.

## 5. PR body structure (required)
Keep all four required headings from `AGENTS.md` and append the verification sections:

```markdown
## Purpose
Closes #<issue>. <What and why, referencing acceptance criteria.>

## Created by
Filip J

## AI usage
<Truthful description of OpenCode/model role: implementation, tests, docs, and what the human decided/reviewed.>

## Tests before PR
- <Real command> -> <real exit code and key output>
- ...

## Agent Skills applied
- Skills used: `pr-verification` (and `security-review` if applied)
- How `pr-verification` was applied: acceptance criteria mapped from issue -> Layers A/B/C/D executed -> results below.
- Verification results: <summarize Layer A–D results with counts of passed cases and exact failure-case exit codes>
- Verification evidence for other skills: <paste `security-review` report block here if used>

## AI instructions and human decisions
- Original task/instructions given to the agent: <concise quote/summary of prompt and constraints>
- Human-in-the-loop choices: <decisions made by Filip J, e.g. flag names, formats, CI tools, or review feedback>
```
