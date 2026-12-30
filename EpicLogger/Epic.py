#!/usr/bin/env python3
"""
EpicLogger
----------
A simple keyboard tester that listens for key presses globally, prints each
key to the terminal in real time, and periodically saves the log to disk.

Intended for authorized educational use (e.g. keyboard testing or school
pentesting labs). Key presses are written only to a local log file chosen by
the user: no network transfer, no hidden/minimized launch mode, and no
background persistence. The banner and Esc hint are shown at startup unless
-quiet is used, which only reduces terminal output.

Press Esc to stop the listener and flush the remaining buffer to the log file.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import threading
from datetime import datetime
from pathlib import Path

__version__ = "1.2.0"

# --------------------------------------------------------------------------
# Configuration / defaults
# --------------------------------------------------------------------------

DEFAULT_LOGFILE = Path(__file__).with_name("log.log")
DEFAULT_SAVE_INTERVAL = 10.0  # Seconds between saving the buffer to disk
SESSION_MARKER_RE = re.compile(r"^=== Session (\d+) \|")  # Header written per run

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
keys_logged: int = 0  # Total key presses recorded in the current session

# --------------------------------------------------------------------------
# Terminal colors (ANSI escape codes)
# --------------------------------------------------------------------------

RED = "\033[91m"
GREEN = "\033[92m"
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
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
        default=None,
        help=f"path to log file (default: {DEFAULT_LOGFILE.name} next to script)",
    )
    parser.add_argument(
        "-i",
        "--interval",
        type=float,
        default=None,
        help="seconds between saving buffered keys to disk (default: 10)",
    )
    parser.add_argument(
        "--max-keys",
        type=int,
        default=None,
        metavar="N",
        help="stop automatically after N logged keys without pressing Esc "
        "(N must be a positive integer)",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="suppress banner and per-key output "
        "(still logs locally; errors still shown)",
    )

    args = parser.parse_args(argv)

    # Track which options were explicitly supplied so startup notices only
    # mention settings the user actually chose.
    args.outfile_flag = args.outfile is not None
    args.interval_flag = args.interval is not None
    args.max_keys_flag = args.max_keys is not None

    interval = DEFAULT_SAVE_INTERVAL if args.interval is None else args.interval
    if not (interval > 0 and interval < float("inf")):
        parser.error("--interval must be a finite number greater than 0")
    args.interval = interval

    if args.max_keys is not None and args.max_keys <= 0:
        parser.error("--max-keys must be a positive integer greater than 0")

    args.outfile = Path(
        args.outfile if args.outfile is not None else DEFAULT_LOGFILE
    ).expanduser()
    return args


def enable_ansi_on_windows() -> None:
    """Enable ANSI color code support on older Windows terminals."""
    if sys.platform == "win32":
        os.system("")


def eprint(message: str) -> None:
    """Print an error message to stderr (always shown, even in quiet mode)."""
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
    with open(logfile, "a", encoding="utf-8"):
        pass

    # Restrict log permissions to owner-only before any keys are written.
    # Guarded by os.name so Windows (which has no POSIX chmod bits) is unaffected.
    if os.name == "posix":
        os.chmod(logfile, 0o600)


def next_session_number(logfile: Path) -> int:
    """Find the next session number by scanning session markers in logfile."""
    highest = 0
    try:
        with open(logfile, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                match = SESSION_MARKER_RE.match(line)
                if match:
                    highest = max(highest, int(match.group(1)))
    except OSError:
        # The log file was already checked as writable; append mode means a
        # read failure here can't lose data, so just start at session 1.
        return 1
    return highest + 1


def write_session_marker(*, logfile: Path) -> int:
    """Append a 'Session N | timestamp' header to the shared log file."""
    session = next_session_number(logfile)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with lock:
        buffer.append(f"=== Session {session} | {timestamp} ===\n")
    save_buffer(logfile=logfile)
    return session


def save_buffer(*, logfile: Path, report_error: bool = True) -> None:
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
        # Re-queue lines so a transient failure doesn't silently lose data,
        # and always report the error (quiet mode must not hide data loss).
        with lock:
            buffer[:0] = lines
        if report_error:
            eprint(f"Failed to write log file '{logfile}': {exc}")
        raise


def saver_loop(*, logfile: Path, interval: float) -> None:
    """Background thread: flush the buffer to disk periodically."""
    reported_error = False
    while not stop_event.wait(interval):
        try:
            save_buffer(logfile=logfile, report_error=not reported_error)
        except OSError:
            # Keep running so a transient failure doesn't stop logging;
            # report only the first periodic error to avoid terminal spam.
            reported_error = True


def print_flag_notices(
    *,
    outfile: Path | None,
    interval: float | None,
    quiet: bool,
    max_keys: int | None = None,
) -> None:
    """Announce explicitly chosen CLI options (None means default/unspecified)."""
    # Quiet mode normally hides startup output, but announces itself once so
    # the user can confirm the option took effect; it is not a hidden mode.
    if quiet:
        print("Starting in quiet mode...")
    if outfile is not None:
        print(f"  Log file: {outfile}")
    if interval is not None:
        unit = "second" if interval == 1 else "seconds"
        print(f"  Save interval: {interval:g} {unit}")
    if max_keys is not None:
        unit = "key" if max_keys == 1 else "keys"
        print(f"  Max keys: stop after {max_keys} {unit} (no Esc needed)")


def key_name(key) -> str:
    """Return a readable name for a key event."""
    char = getattr(key, "char", None)
    if char is not None:
        return char
    return str(key)


def make_handlers(
    *, keyboard_module, quiet: bool, max_keys: int | None = None
):
    """Create pynput callback functions."""

    def on_press(key) -> bool | None:
        global keys_logged
        name = key_name(key)
        if not quiet:
            print(f"{CYAN}Pressed:{RESET} {name}")

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        with lock:
            buffer.append(f"{timestamp}  {name}\n")
            keys_logged += 1
            reached_limit = max_keys is not None and keys_logged >= max_keys

        # Returning False is pynput's documented way to stop the listener
        # cleanly; main() still runs its finally-block to flush to disk.
        if reached_limit:
            if not quiet:
                print(f"Max keys limit reached ({max_keys}). Exiting...")
            return False
        return None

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

    global keys_logged
    with lock:
        buffer.clear()
    stop_event.clear()
    keys_logged = 0

    logfile: Path = args.outfile
    interval: float = args.interval
    quiet: bool = args.quiet

    enable_ansi_on_windows()

    try:
        try:
            keyboard_module = import_keyboard()
        except Exception:
            # import_keyboard already printed a friendly error message.
            return EXIT_RUNTIME_ERROR

        # Validate early so a bad log path fails fast with a clear error + exit 1.
        try:
            validate_environment(logfile)
        except OSError as exc:
            eprint(f"Cannot use log file '{logfile}': {exc}")
            return EXIT_RUNTIME_ERROR
    except KeyboardInterrupt:
        eprint("Interrupted by user (Ctrl+C) before startup completed.")
        return EXIT_RUNTIME_ERROR

    # Mark the start of this session in the shared log file before listening.
    try:
        write_session_marker(logfile=logfile)
    except OSError as exc:
        eprint(f"Could not write session marker to '{logfile}': {exc}")
        return EXIT_RUNTIME_ERROR

    if not quiet:
        print(f"{RED}{BANNER}{RESET}")
        print(f"{GREEN}EpicLogger {__version__} now running... (Esc to quit).{RESET}")
        if not (args.outfile_flag or args.interval_flag):
            print(f"Saves to {logfile} every {interval:g} seconds.")
    print_flag_notices(
        outfile=logfile if args.outfile_flag else None,
        interval=interval if args.interval_flag else None,
        max_keys=args.max_keys if args.max_keys_flag else None,
        quiet=quiet,
    )

    # Start the background thread that periodically flushes the buffer to disk.
    saver = threading.Thread(
        target=saver_loop,
        kwargs={"logfile": logfile, "interval": interval},
        daemon=True,
    )
    saver.start()

    on_press, on_release = make_handlers(
        keyboard_module=keyboard_module, quiet=quiet, max_keys=args.max_keys
    )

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
        # Always stop the saver thread and flush remaining keys before exiting.
        stop_event.set()
        saver.join(timeout=max(2, interval + 1))
        try:
            save_buffer(logfile=logfile)
        except OSError as exc:
            eprint(f"Could not save remaining buffered keys to '{logfile}': {exc}")
            exit_code = EXIT_RUNTIME_ERROR

    if not quiet:
        if exit_code == EXIT_OK:
            print(
                f"Session complete: {keys_logged} key press(es) "
                f"logged to {logfile}. Exiting."
            )
        else:
            print("Exiting with errors.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
