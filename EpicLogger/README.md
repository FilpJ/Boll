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
  - `-q`, `--quiet` — reduce terminal output.
- Environment/error checks with clear error messages and exit codes.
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
```

Exit with `Esc` (normal exit) or `Ctrl+C` (interrupt and flush the buffer).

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

### Exit codes
- `0` — normal exit.
- `1` — runtime/environment error (e.g. missing `pynput`, missing permissions, cannot write log file).
- `2` — invalid usage/arguments (e.g. `--interval 0`).

## 5. Flow (flowchart)
```mermaid
flowchart LR
    A[Parse CLI args] -->|invalid| E2[Error + Exit 2]
    A -->|ok| B[Import pynput + check log path]
    B -->|error| E1[Error + Exit 1]
    B -->|ok| C[Write session marker]
    C --> D[Start session]

    D --> L[Listener<br/>buffer keys, print unless quiet]
    D --> S[Saver thread<br/>flush buffer every interval]
    L -->|Esc / Ctrl+C| F[Stop saver + final flush]
    S -->|on stop| F
    F -->|ok| OK[Exit 0]
    F -->|error| E1
```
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
