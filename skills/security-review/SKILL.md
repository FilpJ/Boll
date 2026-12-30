---
name: security-review
description: Review EpicLogger code and pull request diffs for security vulnerabilities and project safety guardrails (no stealth, persistence or exfiltration; safe local logging; cross-platform launchers). Use before opening or merging a PR or when changing Epic.py, EPIC.sh, EPIC.cmd, dependencies or CI workflows.
---

# Security Review (EpicLogger / Boll)

Use this skill to check that a change is safe, does not introduce vulnerabilities, and respects the repository's educational-only boundaries in `AGENTS.md` and `VISION.md`.

## 1. Establish review scope
Run from the repository root on the feature branch:

```bash
git fetch origin main --quiet
git diff --stat origin/main...HEAD
git diff origin/main...HEAD
```

List every changed file and state in one line why each file belongs in this PR. Flag any unrelated changes for removal.

## 2. Run automated checks
Run all four checks and record their real output and exit codes:

1. **Syntax checks**
   ```bash
   python3 -m py_compile EpicLogger/Epic.py
   bash -n EpicLogger/EPIC.sh
   ```
   Both must exit `0`.

2. **Bandit (Python static security analysis)**
   - Gate on medium/high severity findings (must be 0):
     ```bash
     python3 -m bandit -r EpicLogger -ll
     ```
   - Also run without `-ll` to review low-severity findings and document whether any are introduced by the diff:
     ```bash
     python3 -m bandit -r EpicLogger
     ```
   - Any medium/high finding must be fixed before merge, or explicitly justified with a `# nosec` comment plus written rationale in the PR (avoid `# nosec` unless strictly necessary).

3. **pip-audit (dependency vulnerabilities)**
   Audit declared dependencies (uses `EpicLogger/requirements.txt` once present, otherwise audits `pynput` directly):
   ```bash
   if [ -f EpicLogger/requirements.txt ]; then
       python3 -m pip_audit -r EpicLogger/requirements.txt
   else
       tmp_req=$(mktemp)
       printf 'pynput\n' > "$tmp_req"
       python3 -m pip_audit -r "$tmp_req"
       rm -f "$tmp_req"
   fi
   ```
   Known unpatched CVEs in runtime dependencies must be explained and either fixed (version bump/pin) or explicitly assessed.

4. **Secret and credential scan**
   - Prefer Gitleaks over full git history (`fetch-depth: 0` in CI):
     ```bash
     gitleaks git --redact --verbose .
     ```
     (If `gitleaks` is not installed locally, rely on the repository's `Security / gitleaks` CI check and do the manual diff scan below.)
   - Manual diff scan for hardcoded credentials (do not print full values if any are found — redact):
     ```bash
     git diff origin/main...HEAD | grep -E '^\+' | grep -inE '(api[_-]?key|secret|token|password|passwd)\s*=\s*["'"'"'][^"'"'"']+["'"'"']' || true
     ```
   - Verify no `.env`, key files, API keys or `VT_API_KEY` values were added.

## 3. Project guardrail checklist (mandatory for EpicLogger)
Verify each item against the actual diff and answer Pass/Fail with file:line evidence:

- [ ] **Local-only logging / no exfiltration:** No network sending of key presses or logs (`socket`, `requests`, `urllib`, `http.client`, `smtplib`, webhooks, Discord/mail/DM scripts). Networking is never needed by EpicLogger.
- [ ] **No stealth or hidden execution:** No minimized/hidden window spawning, no `pythonw.exe` hidden launches, no suppression of the fact that logging is active. `--quiet` may reduce terminal verbosity, but must still log locally and never pretend logging is off.
- [ ] **No persistence:** No startup folder shortcuts, registry `Run` keys, `schtasks`, `systemd` units, `crontab` or autostart entries.
- [ ] **No privilege escalation:** The tool must not require or request root/admin rights or disable antivirus/OS protections.
- [ ] **Exit-code contract preserved:** `0` = normal exit, `1` = runtime/environment error, `2` = usage/argument error. `EPIC.sh` and `EPIC.cmd` must propagate `Epic.py`'s exit code and must not silently continue after a failed dependency install.
- [ ] **Data-loss safety:** File write errors go to `stderr`, buffered lines are re-queued on transient failure where applicable, and the buffer is flushed on normal exit (Esc / SIGINT).
- [ ] **Cross-platform safety:** Changes work or degrade cleanly on both Linux/macOS and Windows; platform-specific code (`ctypes.windll`, `os.chmod`, signals, paths) is guarded by `sys.platform`/`os.name` checks.

## 4. Report template for the PR
Paste the following filled-in block into the PR body (under `Agent Skills applied`):

```markdown
### `security-review` skill
- Diff scope: `<branch>` vs `origin/main` — <N files changed: ...>
- Syntax (`py_compile`, `bash -n`): <exit codes>
- Bandit `-ll`: <0 medium/high findings | findings + resolution> (exit <code>)
- pip-audit: <result summary> (exit <code>)
- Secrets scan (Gitleaks / manual diff scan): <result> (exit <code>)
- Guardrails:
  - Exfiltration / network sending: <none found | details>
  - Stealth / persistence: <none found | details>
  - Privilege escalation / AV tampering: <none found>
  - Exit codes & launcher propagation: <verified | notes>
  - Error handling & data-loss safety: <verified | notes>
  - Cross-platform behavior: <verified on Linux + tests for Windows paths | notes>
- Findings and disposition: <None | list each finding, file:line, and how it was fixed or accepted>
```
