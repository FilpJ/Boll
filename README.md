# Boll / EpicLogger

A collection of small coding projects. The main project in this repository is **EpicLogger** — a simple Python keyboard-testing tool.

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

For minimized mode on Windows: `EpicLogger\STEALTH.bat`.

## 4. Usage (examples)
```bash
# Show help
python3 EpicLogger/Epic.py --help

# Show version
python3 EpicLogger/Epic.py --version

# Save to a custom file every 2 seconds
python3 EpicLogger/Epic.py --outfile ./my-log.txt --interval 2

# Run without the banner or per-key output
python3 EpicLogger/Epic.py --quiet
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
    ├── STEALTH.bat
    ├── README.md
    └── Screenshot.png
```

## Further reading
- Project details: [EpicLogger/README.md](./EpicLogger/README.md)
- Vision: [VISION.md](./VISION.md)
- Contributor/agent guide: [AGENTS.md](./AGENTS.md)
