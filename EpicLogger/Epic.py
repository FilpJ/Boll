#!/usr/bin/env python3
"""
EpicLogger
----------
A simple keyboard tester that listens for key presses globally, prints each
key to the terminal in real time, and periodically saves the log to disk.

Intended use: testing that every key on a physical keyboard registers
correctly. Press Esc to stop the listener and flush the remaining buffer
to the log file.
"""

from __future__ import annotations

import argparse
import sys
import threading
from datetime import datetime
from pathlib import Path

__version__ = "1.0.0"

# --------------------------------------------------------------------------
# Configuration / defaults
# --------------------------------------------------------------------------

DEFAULT_LOGFILE = Path(__file__).with_name("log.log")
DEFAULT_SAVE_INTERVAL = 10.0  # Seconds between saving the buffer to disk

# --------------------------------------------------------------------------
# Exit codes
# --------------------------------------------------------------------------

EXIT_OK = 0
EXIT_RUNTIME_ERROR = 1
EXIT_USAGE_ERROR = 2

# --------------------------------------------------------------------------
# Shared state between the keyboard listener thread and the saver thread
# --------------------------------------------------------------------------

buffer: list[str] = []  # Key presses waiting to be written to disk
lock = threading.Lock()  # Protects `buffer`, since two threads touch it
stop_event = threading.Event()  # Signals the saver thread to stop

# --------------------------------------------------------------------------
# Terminal colors (ANSI escape codes)
# --------------------------------------------------------------------------

RED = "\033[91m"
GREEN = "\033[92m"
RESET = "\033[0m"

BANNER = r"""                         
      ..      .                      .                ..   
   x88f` `..x88. .>                 @88>             888B. 
 :8888   xf`*8888%   .d``           %8P             48888E 
:8888f .888  `"`     @8Ne.   .u      .          .   '8888' 
88888' X8888. >"8x   %8888:u@88N   .@88u   .udR88N   Y88F  
88888  ?88888< 888>   `888I  888. ''888E` <888'888k  '88   
88888   "88888 "8%     888I  888I   888E  9888 'Y"    8F   
88888 '  `8888>        888I  888I   888E  9888        4    
`8888> %  X88!       uW888L  888'   888E  9888        .    
 `888X  `~""`   :   '*88888Nu88P    888&  ?8888u../  u8N.  
   "88k.      .~    ~ '88888F`      R888"  "8888P'  "*88%  
     `""*==~~`         888 ^         ""      "P'      ""   
                       *8E                                 
                       '8>                                 
                        "                                                                                 
"""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse and validate command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="EpicLogger",
        description="Keyboard tester: logs every key press to the terminal "
        "and to a log file, to verify all keys on a keyboard work.",
        epilog="Press Esc while running to stop and save the log.",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"EpicLogger {__version__}",
        help="show the version number and exit",
    )
    parser.add_argument(
        "-o",
        "--outfile",
        default=str(DEFAULT_LOGFILE),
        help=f"path to log file (default: {DEFAULT_LOGFILE.name} next to script)",
    )
    parser.add_argument(
        "-i",
        "--interval",
        type=float,
        default=DEFAULT_SAVE_INTERVAL,
        help="seconds between saving buffered keys to disk (default: 10)",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="do not print the banner or per-key output (still writes log file)",
    )

    args = parser.parse_args(argv)

    if not (args.interval > 0 and args.interval < float("inf")):
        parser.error("--interval must be a finite number greater than 0")

    args.outfile = Path(args.outfile).expanduser()
    return args


def enable_ansi_on_windows() -> None:
    """Enable ANSI color code support on older Windows terminals."""
    if sys.platform == "win32":
        import os

        os.system("")


def eprint(message: str) -> None:
    """Print an error message to stderr."""
    print(f"Error: {message}", file=sys.stderr)


def import_keyboard():
    """Import pynput.keyboard with a friendly error if unavailable."""
    try:
        from pynput import keyboard  # type: ignore
    except Exception as exc:  # ImportError or runtime backend issues
        eprint(
            "Could not import 'pynput'. Install dependencies first "
            "(run EPIC.sh/EPIC.cmd) or install with: pip install pynput"
        )
        eprint(f"Details: {exc}")
        raise
    return keyboard


def validate_environment(logfile: Path) -> None:
    """Validate runtime preconditions before starting the listener."""
    parent = logfile.parent
    if not parent.exists():
        raise FileNotFoundError(f"Log directory does not exist: {parent}")
    if not parent.is_dir():
        raise NotADirectoryError(f"Log directory path is not a directory: {parent}")

    # Verify we can create/append to the logfile early (fail fast with clear code).
    try:
        with open(logfile, "a", encoding="utf-8"):
            pass
    except OSError:
        raise


def save_buffer(*, logfile: Path, quiet: bool = False) -> None:
    """Write everything currently in the buffer to the log file, then clear it."""
    with lock:
        if not buffer:
            return
        lines = buffer[:]
        buffer.clear()
    try:
        with open(logfile, "a", encoding="utf-8") as f:
            f.writelines(lines)
    except OSError as exc:
        # Re-queue lines so a transient failure doesn't silently lose data.
        with lock:
            buffer[:0] = lines
        if not quiet:
            eprint(f"Failed to write log file '{logfile}': {exc}")
        raise


def saver_loop(*, logfile: Path, interval: float, quiet: bool) -> None:
    """Background thread: flush the buffer to disk periodically."""
    while not stop_event.wait(interval):
        try:
            save_buffer(logfile=logfile, quiet=quiet)
        except OSError:
            # Keep running; main will also attempt a final save and report.
            pass


def key_name(key) -> str:
    """Return a readable name for a key event."""
    char = getattr(key, "char", None)
    if char is not None:
        return char
    return str(key)


def make_handlers(*, keyboard_module, quiet: bool):
    """Create pynput callback functions."""

    def on_press(key) -> None:
        name = key_name(key)
        if not quiet:
            print(f"Pressed: {name}")

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        with lock:
            buffer.append(f"{timestamp}  {name}\n")

    def on_release(key):
        if key == keyboard_module.Key.esc:
            if not quiet:
                print("Exiting...")
            return False
        return None

    return on_press, on_release


def main(argv: list[str] | None = None) -> int:
    try:
        args = parse_args(argv)
    except SystemExit as exc:
        # argparse uses exit code 2 for usage errors; preserve it.
        code = exc.code
        return code if isinstance(code, int) else EXIT_USAGE_ERROR

    logfile: Path = args.outfile
    interval: float = args.interval
    quiet: bool = args.quiet

    try:
        keyboard_module = import_keyboard()
    except Exception:
        return EXIT_RUNTIME_ERROR

    try:
        validate_environment(logfile)
    except OSError as exc:
        eprint(f"Cannot use log file '{logfile}': {exc}")
        return EXIT_RUNTIME_ERROR

    if not quiet:
        enable_ansi_on_windows()
        print(f"{RED}{BANNER}{RESET}")
        print(f"{GREEN}EpicLogger {__version__} now running... (Esc to quit).")
        print(f"Saves to {logfile} every {interval:g} seconds.{RESET}")

    # Start the background thread that periodically flushes the buffer to disk.
    saver = threading.Thread(
        target=saver_loop,
        kwargs={"logfile": logfile, "interval": interval, "quiet": quiet},
        daemon=True,
    )
    saver.start()

    on_press, on_release = make_handlers(keyboard_module=keyboard_module, quiet=quiet)

    exit_code = EXIT_OK
    try:
        with keyboard_module.Listener(on_press=on_press, on_release=on_release) as listener:
            listener.join()
    except KeyboardInterrupt:
        if not quiet:
            print("\nInterrupted by user (Ctrl+C).")
    except PermissionError as exc:
        eprint(f"Keyboard access was denied: {exc}")
        exit_code = EXIT_RUNTIME_ERROR
    except OSError as exc:
        eprint(f"Keyboard listener failed: {exc}")
        exit_code = EXIT_RUNTIME_ERROR
    except Exception as exc:
        eprint(f"Unexpected error: {exc}")
        exit_code = EXIT_RUNTIME_ERROR
    finally:
        stop_event.set()
        saver.join(timeout=max(2, interval + 1))
        try:
            save_buffer(logfile=logfile, quiet=quiet)
        except OSError as exc:
            eprint(f"Could not save remaining buffered keys to '{logfile}': {exc}")
            exit_code = EXIT_RUNTIME_ERROR

    if not quiet:
        if exit_code == EXIT_OK:
            print("Saved to log file. Exiting.")
        else:
            print("Exiting with errors.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())