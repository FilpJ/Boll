# EpicLogger

> For educational / keyboard-testing purposes only. EpicLogger saves key presses **locally** to a log file to verify that a keyboard works.

## Purpose
EpicLogger is a small Python tool that listens for key presses globally, prints them to the terminal, and periodically saves them to a log file. It is useful for checking that every key on a physical keyboard registers correctly.

## Features
- Real-time display of key presses in the terminal.
- Periodic saving to a log file (buffered writes).
- CLI flags:
  - `-h, --help` — show help
  - `-v, --version` — show version
  - `-o, --outfile` — set the log file path
  - `-i, --interval` — save interval in seconds
  - `-q, --quiet` — run without the banner or per-key output
- Environment/error checks with clear error messages and exit codes.
- Launcher scripts for Linux and Windows.

## Installation / requirements
- Python 3.10+ recommended
- `pynput` (installed automatically by the launcher scripts)

### Linux
```bash
bash EPIC.sh
```

### Windows
```bat
EPIC.cmd
```

`STEALTH.bat` starts `EPIC.cmd` minimized (Windows).

## Usage
Run via the launcher scripts (recommended), or directly with Python:

```bash
# Help and version
python3 Epic.py --help
python3 Epic.py --version

# Custom log file and save interval
python3 Epic.py --outfile ./my-log.txt --interval 2

# Quiet mode (still logs to file)
python3 Epic.py --quiet --outfile ./my-log.txt
```

Exit with `Esc` (normal exit) or `Ctrl+C` (interrupt and flush the buffer).

### Exit codes
- `0` — normal exit
- `1` — runtime/environment error (e.g. missing dependency, permissions issue, file write error)
- `2` — invalid usage/arguments (e.g. invalid `--interval`)

## Flowchart
```mermaid
flowchart TD
    A[Start EpicLogger] --> B[Parse CLI arguments]
    B -->|Invalid arguments| B1[Show argparse error\nExit 2]
    B -->|OK| C[Import pynput]
    C -->|Missing/failed| C1[Show error message\nExit 1]
    C -->|OK| D[Check log file / environment]
    D -->|Cannot write| D1[Show error message\nExit 1]
    D -->|OK| E[Start saver thread]
    E --> F[Listen for key presses]
    F --> G[Key registered]
    G --> H[Print to terminal unless quiet]
    H --> I[Append to buffer]
    I --> J{Esc / Ctrl+C?}
    J -->|No| F
    J -->|Yes| K[Stop thread + save buffer]
    K --> L{Save succeeded?}
    L -->|Yes| M[Exit 0]
    L -->|No| N[Show error message\nExit 1]
```

## Example / screenshot
![EpicLogger screenshot](Screenshot.png)

## Troubleshooting
- **`Could not import 'pynput'`**: run `EPIC.sh`/`EPIC.cmd` so dependencies are installed, or install manually with `pip install pynput`.
- **Cannot write log file**: make sure the directory exists and you have write permissions.
- **Linux permissions / Wayland**: global key listening may require extra permissions depending on the environment. Run in a standard X11 session or grant the required access.
