# VISION — EpicLogger

## Purpose
EpicLogger is a small, clear, cross-platform tool for testing that every key on a physical keyboard registers correctly. It should be simple enough for beginners to understand, yet robust enough for practical keyboard troubleshooting.

## Goals
- **Reliable keyboard testing:** show each key press immediately in the terminal and save it to a log file.
- **Low barrier to run:** startable with a single command on Linux and Windows.
- **Clear troubleshooting:** provide understandable error messages and explicit exit codes when something goes wrong (e.g. missing dependency, missing permissions, invalid path).
- **Extensible:** easy to extend with more flags/features without making the code hard to read.

## Target audience
- Students who need a simple tool to verify hardware.
- Developers/users who want to quickly troubleshoot a keyboard.
- Contributors practicing a Git/GitHub workflow in a small Python project.

## Scope / boundaries
- EpicLogger is a **keyboard-testing tool**, not a covert keylogger.
- It only collects key presses locally during a run and saves to a local log file controlled by the user.
- No network communication, no remote transfer, and no background installation.

## Future direction
- Clearer session summary (key count, start/end, file path).
- Ability to filter/highlight special keys.
- Basic automated testing (unit tests for argument validation and log formatting).
- Improved documentation with more examples and troubleshooting cases.
