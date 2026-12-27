# EpicLogger

This repository contains **EpicLogger**, a Python keyboard-testing tool that logs key presses locally to the terminal and a log file.

## 1. Purpose
EpicLogger is used to verify that every key on a physical keyboard registers correctly. The program listens for key presses, displays them in the terminal, and saves them to a log file.

## 2. Features
- Logs key presses in real time (terminal + log file).
- Command-line flags for help/version and runtime settings:
  - `-h`, `--help` — show help.
  - `-v`, `--version` — show version.
  - `-o`, `--outfile` — choose the log file path.
  - `-i`, `--interval` — seconds between saving buffered keys to disk.
  - `-q`, `--quiet` — reduce terminal output.
- Environment/error checks with clear error messages and exit codes.
- Works via launcher scripts on Linux and Windows.

## 3. Installation / requirements
- Python 3.10+ (recommended)
- `pip` and `venv`
- Python package `pynput`

Quick start (installs dependencies into a local `venv`):

### Linux
```bash
bash EpicLogger/EPIC.sh
```

### Windows
```bat
EpicLogger\EPIC.cmd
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

Press `Esc` to exit (or `Ctrl+C` to interrupt and save).

### Exit codes
- `0` — normal exit.
- `1` — runtime/environment error (e.g. missing `pynput`, missing permissions, cannot write log file).
- `2` — invalid usage/arguments (e.g. `--interval 0`).

## 5. Flow (flowchart)
```mermaid
flowchart TD
    A[Start] --> B[Parse arguments]
    B -->|Invalid arguments| X[Exit 2]
    B -->|OK| C[Import pynput / check environment]
    C -->|Error| Y[Error message + Exit 1]
    C -->|OK| D[Start background saver thread]
    D --> E[Listen for key presses]
    E --> F[Show key in terminal]
    F --> G[Append to buffer]
    G --> H{Esc or Ctrl+C?}
    H -->|No| E
    H -->|Yes| I[Save buffer to log file]
    I --> J{Save succeeded?}
    J -->|Yes| K[Exit 0]
    J -->|No| Z[Error message + Exit 1]
```

## Screenshot
![EpicLogger running](EpicLogger/Screenshot.png)

## Project structure
```text
Boll/
├── AGENTS.md
├── VISION.md
├── README.md
└── EpicLogger/
    ├── Epic.py
    ├── EPIC.sh
    ├── EPIC.cmd
    ├── README.md
    └── Screenshot.png
```

## Further reading
- Project details: [EpicLogger/README.md](./EpicLogger/README.md)
- Vision: [VISION.md](./VISION.md)
- Contributor/agent guide: [AGENTS.md](./AGENTS.md)
