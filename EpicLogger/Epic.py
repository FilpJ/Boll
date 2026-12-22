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

import argparse
import sys
import threading
from datetime import datetime
from pathlib import Path

from pynput import keyboard

__version__ = "1.0.0"

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------

LOGFILE = Path(__file__).with_name("log.log")
SAVE_INTERVAL = 10  # Seconds between saving the buffer to disk

# --------------------------------------------------------------------------
# Shared state between the keyboard listener thread and the saver thread
# --------------------------------------------------------------------------

buffer = []                  # Key presses waiting to be written to disk
lock = threading.Lock()      # Protects `buffer`, since two threads touch it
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


def parse_args():
    """Parse command-line arguments.

    argparse automatically provides -h/--help, so we only need to add
    our own --version flag. The 'version' action handles printing the
    version string and exiting on its own.
    """
    parser = argparse.ArgumentParser(
        prog="EpicLogger",
        description="Keyboard tester: logs every key press to the terminal "
                     "and to a log file, to verify all keys on a keyboard work.",
        epilog="Press Esc while running to stop and save the log.",
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"EpicLogger {__version__}",
        help="show the version number and exit",
    )
    # -h/--help is added automatically by argparse and will list every
    # argument above, including --version, when the user runs the script
    # with -h or --help.
    return parser.parse_args()


def enable_ansi_on_windows():
    """Enable ANSI color code support on older Windows terminals.

    Does nothing on Linux/macOS. On Windows, os.system("") is an old but
    reliable trick that forces the console to process ANSI escape codes,
    which is needed for the colored banner/text to display correctly.
    """
    if sys.platform == "win32":
        import os
        os.system("")


def save_buffer():
    """Write everything currently in the buffer to the log file, then clear it.

    Opens the file in append mode so repeated calls (every SAVE_INTERVAL
    seconds) keep adding to the same file rather than overwriting it.
    """
    with lock:
        if not buffer:
            return
        lines = buffer[:]
        buffer.clear()
    with open(LOGFILE, "a", encoding="utf-8") as f:
        f.writelines(lines)


def saver_loop():
    """Background thread: flush the buffer to disk every SAVE_INTERVAL seconds.

    stop_event.wait(SAVE_INTERVAL) blocks for up to SAVE_INTERVAL seconds,
    but returns immediately (with True) as soon as stop_event is set
    elsewhere, so the thread exits promptly when the program is closing.
    """
    while not stop_event.wait(SAVE_INTERVAL):
        save_buffer()


def key_name(key):
    """Return a readable name for a key event.

    Printable keys (letters, numbers, symbols) have a .char attribute.
    Special keys (Shift, Ctrl, F-keys, arrows, etc.) don't, so we fall
    back to their default string representation, e.g. 'Key.shift'.
    """
    if hasattr(key, "char") and key.char is not None:
        return key.char
    return str(key)


def on_press(key):
    """Called by the listener for every key pressed down.

    Prints the key immediately and appends a timestamped line to the
    in-memory buffer (actual disk writes happen in saver_loop/save_buffer,
    not here, to avoid writing to disk on every single keystroke).
    """
    name = key_name(key)
    print(f"Pressed: {name}")

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    with lock:
        buffer.append(f"{timestamp}  {name}\n")


def on_release(key):
    """Called by the listener for every key released.

    Returning False from a pynput callback stops the listener, so pressing
    Esc is the designated way to quit the program.
    """
    if key == keyboard.Key.esc:
        print("Exiting...")
        return False


def main():
    args = parse_args()  # Handles --version and --help on its own (exits if used)

    enable_ansi_on_windows()

    print(f"{RED}{BANNER}{RESET}")
    print(f"{GREEN}EpicLogger {__version__} now running... (Esc to quit).")
    print(f"Saves to {LOGFILE} every {SAVE_INTERVAL} seconds.{RESET}")

    # Start the background thread that periodically flushes the buffer to disk
    saver = threading.Thread(target=saver_loop, daemon=True)
    saver.start()

    try:
        with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
            listener.join()
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()   # Tell the saver thread to stop
        saver.join()
        save_buffer()       # Flush anything left in the buffer
        print("Saved to log file. Exiting.")


if __name__ == "__main__":
    main()