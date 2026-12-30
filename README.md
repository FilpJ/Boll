# EpicLogger

This repository (`Boll`) contains **EpicLogger**, a Python keyboard-testing tool for authorized educational use. It logs key presses locally to the terminal and a local log file so you can verify that every key on a keyboard registers correctly.

> For educational / keyboard-testing purposes only. Logs are saved **locally** on your own machine. Not to be used as malware.

## 1. Purpose and goal
- **Syfte och mål:** Help users check that a physical keyboard works correctly by printing every key press in real time and saving it to a local log file.
- Simple to start on Linux and Windows with a launcher script that sets up a local `venv` and installs `pynput` automatically.
- Clear error messages, explicit exit codes (`0`, `1`, `2`) and environment checks (log path, write permissions, dependencies) instead of unhandled crashes.
- Privacy and safety by design: local logging only, no network communication, owner-only (`0600`) log permissions on Linux/macOS, and `Esc` (or optional `--max-keys N`) stops the listener and flushes the buffer to disk.

## 2. Flowchart

Flödesschema över skriptets logik (same flowchart as in `EpicLogger/README.md`):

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

## 3. System requirements, installation and usage

**Requirements:**
- Python 3.10+ (Windows: install with "Add Python to PATH"; Linux: `python3` and `venv`).
- `pip` and `venv` (dependencies are installed into `venv` automatically by the launchers).
- `pynput` (installed automatically by the launchers, or manually with `pip install pynput`).

**Installation and start (from the repository root):**

Linux:
```bash
bash EpicLogger/EPIC.sh
```

Windows:
```bat
EpicLogger\EPIC.cmd
```

**Command examples (running `Epic.py` directly):**
```bash
# Show help text
python3 EpicLogger/Epic.py --help

# Show version
python3 EpicLogger/Epic.py --version

# Save log to a custom file and flush every 2 seconds
python3 EpicLogger/Epic.py --outfile /tmp/keys.log --interval 2

# Quiet mode (no banner or per-key output, still logs locally)
python3 EpicLogger/Epic.py --quiet

# Stop automatically after 5 logged keys (no Esc needed)
python3 EpicLogger/Epic.py --max-keys 5 --outfile /tmp/keys.log

# Log as JSON Lines (one JSON object per line) and stop after 5 keys
python3 EpicLogger/Epic.py --format jsonl --max-keys 5 --outfile /tmp/keys.jsonl

# Dry-run check of flags and log file path (no listener, works without pynput/display)
python3 EpicLogger/Epic.py --check --outfile /tmp/keys.jsonl --format jsonl
```

Press **Esc** while running to stop the listener and save remaining buffered keys, or pass `--max-keys N` to stop automatically after `N` keys. The program also prints a short session summary on exit. On Linux/macOS the log file permissions are restricted to `0600` (owner read/write only) at startup.

**Exit codes:** `0` = normal exit (or `--check` passed), `1` = runtime/environment error (or `--check` log path invalid), `2` = invalid arguments/usage.

### JSON Lines (`--format jsonl`) schema
Each line is a self-contained JSON object:
- `{"type": "session_start", "session": 1, "timestamp": "2026-12-30T20:50:01.123"}`
- `{"type": "key", "key": "a", "timestamp": "2026-12-30T20:50:02.456"}`

## 4. Flags and options

| Flag | Alternative | Explanation | Default |
| --- | --- | --- | --- |
| `-h` | `--help` | Show help text with all options and exit. | – |
| `-v` | `--version` | Show version number and exit. | – |
| `-o PATH` | `--outfile PATH` | Path to the log file. Directory must exist and be writable. | `log.log` next to `Epic.py` |
| `-i SEC` | `--interval SEC` | Seconds between saving buffered keys to disk. Must be a finite number greater than `0` (invalid values exit with code `2`). | `10` |
| — | `--max-keys N` | Stop the listener cleanly after `N` logged keys without pressing `Esc`. `N` must be a positive integer (`0`, negative and non-integer values exit with code `2`). Buffer is flushed and session exits with `0`. | Off (until `Esc`) |
| — | `--format text\|jsonl` | Log format: `text` (classic session headers + timestamped lines) or `jsonl` (JSON Lines: one JSON object per line with `type`, `timestamp`, plus `session` or `key`). Invalid choices exit `2`. | `text` |
| — | `--check` | Dry-run: validate flags and log file path (directory exists, writable, `0600` on POSIX) without importing `pynput`, writing log entries or starting the listener. Exits `0` on success, `1` on bad path, `2` on invalid flags. | Off |
| `-q` | `--quiet` | Suppress startup banner and per-key terminal output (still logs locally; errors are still shown). | Off |

### Automated tests (pytest)

EpicLogger has a headless pytest suite in `tests/` covering CLI flags and exit codes (`0`/`1`/`2`), text/JSONL logging, session numbering, `--max-keys`/`Esc`/`Ctrl+C` stops, `--quiet`, `--check` dry-run (without `pynput`), log permissions (`0600`), buffer re-queuing on write failure and listener errors.

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q tests/
```

- Tests mock `pynput` and use temporary directories (`tmp_path`), so they need **no X11/display and no physical keyboard** and never write to `EpicLogger/log.log`.
- CI runs this suite automatically via `.github/workflows/tests.yml` on pushes and pull requests to `main`.

## 5. Screenshot (EpicLogger running)

<details>
<summary>Show Linux screenshot</summary>

![Screenshot 1](EpicLogger/dumpL.png)

</details>

<details>
<summary>Show Windows screenshot</summary>

![Screenshot 2](EpicLogger/dumpW.png)

</details>

## Links
- Full documentation (setup, flags, log format, flowchart, troubleshooting): [EpicLogger/README.md](./EpicLogger/README.md)
- Vision: [VISION.md](./VISION.md)
- Contributor/agent guide: [AGENTS.md](./AGENTS.md)
- Agent Skills: [`skills/security-review`](./skills/security-review/SKILL.md) and [`skills/pr-verification`](./skills/pr-verification/SKILL.md)
