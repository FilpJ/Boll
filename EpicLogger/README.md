# EpicLogger

> For educational / keyboard-testing purposes only. EpicLogger saves key presses **locally** to a log file to verify that a keyboard works. 
!NOT TO BE USED AS MALWARE!

## 1. Purpose
EpicLogger is a small Python tool that listens for key presses globally, prints them to the terminal, and periodically saves them to a log file. It is useful for checking that every key on a physical keyboard registers correctly.

## 2. Features
- Logs key presses in real time (terminal + log file).
- Command-line flags for help/version and runtime settings:
  - `-h`, `--help` — show help.
  - `-v`, `--version` — show version.
  - `-o`, `--outfile` — choose the log file path.
  - `-i`, `--interval` — seconds between saving buffered keys to disk.
  - `--max-keys N` — stop automatically after `N` logged keys (no `Esc` needed).
  - `--format text|jsonl` — choose plain-text lines (default) or JSON Lines logging.
  - `--check` — validate flags and log file readiness without starting the listener, then exit.
  - `-q`, `--quiet` — reduce terminal output.
- Environment/error checks with clear error messages and exit codes.
- Owner-only log permissions on Linux/macOS (`0600`, set at startup before any keys are written).
- Two log formats: classic `text` or machine-readable `jsonl` (one JSON object per line).
- Headless `--check` dry-run that needs neither `pynput` nor a display server.
- Launcher scripts for Linux and Windows.
- Startup notices for explicitly chosen flags and a key-count summary on exit.
- Session markers in the log file so consecutive runs in the same file stay distinguishable.

## 3. Installation / requirements
- Python 3.10+ (recommended)
- `pip` and `venv`
- `pynput` (installed automatically by the launcher scripts)

Quick start (installs dependencies into a local `venv`):

### Linux
```bash
bash EpicLogger/EPIC.sh
```

### Windows
```bat
EpicLogger/EPIC.cmd
```

## 4. Usage (examples)
these examples are for Linux, in Windows replace "bash EPIC.sh" with "EPIC.cmd" - run in powershell or cmd.
```bash
# Show help
bash EPIC.sh --help

# Show version
bash EPIC.sh --version

# Save to a custom file every 2 seconds
bash EPIC.sh --outfile ./my-log.txt --interval 2

# Run without the banner or per-key output
bash EPIC.sh --quiet

# Test exactly 5 keys and stop automatically without pressing Esc
bash EPIC.sh --max-keys 5 --outfile ./check.log

# Write JSON Lines output (machine-readable log)
bash EPIC.sh --format jsonl --outfile ./keys.jsonl --max-keys 5

# Validate flags and log file path without starting the listener
bash EPIC.sh --check --outfile ./keys.jsonl --format jsonl
```

Exit with `Esc` (normal exit), `Ctrl+C` (interrupt and flush the buffer), or automatically once `--max-keys N` keys have been logged.

### `--max-keys N` and log privacy (`0600`)
- `--max-keys N` stops the listener cleanly as soon as the Nth key press has been logged, flushes the remaining buffer to disk, prints the session summary and exits with code `0` (no `Esc` needed). `N` must be a positive integer; `0`, negative numbers and non-integers are rejected by `argparse` with exit code `2` before the listener starts. `Esc` and `Ctrl+C` still work at any time.
- On POSIX systems (Linux/macOS), EpicLogger sets `chmod 0600` (`-rw-------`) on the log file during startup validation — both for newly created files and pre-existing log files — so only the owning user can read or write captured keystrokes. If permissions cannot be restricted (for example on a filesystem that does not support POSIX permissions), startup fails closed with exit code `1`. On Windows, `chmod` bits do not apply and the step is skipped.

Startup prints a short notice for each flag you pass (for example,
`Starting in quiet mode...`). Quiet mode only suppresses the banner and
per-key output; errors are still printed to stderr so write failures are
never silent.

All sessions append to the same log file (`log.log` by default, or the
path given with `--outfile`). Each run begins with a session marker row,
for example:

```text
=== Session 1 | 2026-12-27 14:30:00 ===
2026-12-27 14:30:04.123  a
=== Session 2 | 2026-12-27 14:35:12 ===
2026-12-27 14:35:15.001  Key.space
```

### `--format text|jsonl` (log formats)
- **`text` (default):** The classic human-readable format shown above (`=== Session N | ... ===` headers and `YYYY-MM-DD HH:MM:SS.mmm  <key>` lines). Omitting `--format` or passing `--format text` behaves identically to previous versions.
- **`jsonl` (JSON Lines):** Each line is a standalone UTF-8 JSON object (`json.loads`-parseable), making logs easy to process with `jq` or Python. Session numbers increment across runs (`session: 1`, `session: 2`, ...); non-JSON or unrelated lines already present in the file are ignored when counting sessions.

Example `jsonl` session (`--format jsonl --max-keys 2 --outfile keys.jsonl`):

```json
{"type": "session_start", "session": 1, "timestamp": "2026-12-30T20:50:01.123"}
{"type": "key", "key": "a", "timestamp": "2026-12-30T20:50:02.456"}
{"type": "key", "key": "Key.space", "timestamp": "2026-12-30T20:50:02.901"}
```

Schema:
- Session start: `{"type": "session_start", "session": <int>, "timestamp": "<ISO-8601 local datetime with milliseconds>"}`
- Key press: `{"type": "key", "key": "<key name, e.g. a or Key.space>", "timestamp": "<ISO-8601 local datetime with milliseconds>"}`

Passing any other value (for example `--format xml` or `--format JSONL`) exits with code `2` and an `invalid choice` message on stderr. Use a `.jsonl` extension for `jsonl` logs so file contents and extension stay clear (EpicLogger appends to whatever `--outfile` path you give).

### `--check` (dry-run validation)
`--check` validates all CLI flags and checks that the log file location is usable **without starting the keyboard listener**:
- Checks flag syntax/values first via `argparse` (invalid `--interval`, `--max-keys` or `--format` exits `2` immediately).
- Checks that the log file's parent directory exists and is a directory, that the log file can be opened for append, and on Linux/macOS sets `chmod 0600` on it.
- Does **not** import `pynput`, does **not** require X11/a display, and writes **no** session markers or keys to the file (if the log file does not exist yet, an empty `0600` file is created; if it exists, its contents are untouched).
- Prints `Check OK: log file '...' is writable (...). Listener not started.` and exits `0` on success (even with `--quiet`).
- Prints `Error: Cannot use log file ...` to stderr and exits `1` on a bad/unwritable path.

Example: `python3 EpicLogger/Epic.py --check --format jsonl --outfile ./logs/keys.jsonl`

### Exit codes
- `0` — normal exit (`Esc`, `--max-keys` reached, end of session, or successful `--check`).
- `1` — runtime/environment error (e.g. missing `pynput` during a real run, missing permissions, cannot write/`chmod` log file, or failed `--check` path validation).
- `2` — invalid usage/arguments (e.g. `--interval 0`, `--max-keys 0`, `--max-keys abc` or `--format xml`).

## 5. Flow (flowchart)
```mermaid
flowchart LR
    A[Parse CLI args] -->|invalid| E2[Error + Exit 2]
    A -->|--check| K[Validate log path + chmod 0600<br/>no pynput import, no listener]
    K -->|ok| KOK[Print Check OK + Exit 0]
    K -->|error| E1
    A -->|run session| B[Import pynput + check log path + chmod 0600]
    B -->|error| E1[Error + Exit 1]
    B -->|ok| C[Write session marker<br/>text or jsonl]
    C --> D[Start session]

    D --> L[Listener<br/>buffer keys, print unless quiet]
    D --> S[Saver thread<br/>flush buffer every interval]
    L -->|Esc / Ctrl+C / max-keys N| F[Stop saver + final flush]
    S -->|on stop| F
    F -->|ok| OK[Exit 0]
    F -->|error| E1
```
### Automated tests (pytest)

Run the automated test suite from the repository root (one level above `EpicLogger/`):

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q tests/
```

The tests cover flag validation (`0`/`1`/`2` exit codes), text and JSONL output schemas, session numbering, `--max-keys` and `Esc`/`Ctrl+C` handling, `--quiet`, `--check` dry-run (including without `pynput` installed), POSIX `0600` permissions, periodic/final buffer flushing and error paths. They mock `pynput` and write only into pytest temporary directories, so no display, keyboard or admin rights are needed and `EpicLogger/log.log` is never touched. The `.github/workflows/tests.yml` GitHub Actions workflow runs the same command on every push and pull request targeting `main`.

## Example / screenshots
<details>
<summary>Show Linux screenshot</summary>

![Screenshot 1](dumpL.png)

</details>

<details>
<summary>Show Windows screenshot</summary>

![Screenshot 2](dumpW.png)

</details>


## Troubleshooting
- **`Could not import 'pynput'`**: run `EPIC.sh`/`EPIC.cmd` so dependencies are installed, or install manually with `pip install pynput`.
- **Cannot write log file**: make sure the directory exists and you have write permissions.
- **Linux permissions / Wayland**: global key listening may require extra permissions depending on the environment. Run in a standard X11 session or grant the required access.
