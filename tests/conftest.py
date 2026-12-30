"""Shared pytest fixtures for EpicLogger tests (headless, no X11 required)."""

from __future__ import annotations

import sys
import time
import types
from pathlib import Path
from typing import Any, Callable

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
EPIC_SCRIPT = REPO_ROOT / "EpicLogger" / "Epic.py"
EPIC_DIR = EPIC_SCRIPT.parent
if str(EPIC_DIR) not in sys.path:
    sys.path.insert(0, str(EPIC_DIR))

import Epic  # noqa: E402

def _make_key(char: str | None = None, special: str | None = None):
    """Build a fake key object with .char and str() like pynput Key/KeyCode."""

    class _FakeKey:
        def __init__(self) -> None:
            self.char = char

        def __str__(self) -> str:
            return special or str(self.char)

        def __repr__(self) -> str:
            return f"<FakeKey {self}>"

    return _FakeKey()


def char_key(char: str):
    """Build a fake character key with a .char attribute like pynput KeyCode."""
    return _make_key(char=char)


# Sentinel key objects shared by fake listeners and the fake pynput.keyboard.Key
# namespace so `key == keyboard_module.Key.esc` comparisons behave like pynput.
ESC = _make_key(None, "Key.esc")
SPACE = _make_key(None, "Key.space")


class FakeListener:
    """Scripted stand-in for pynput.keyboard.Listener.

    Mirrors pynput's real callback contract: returning False from on_press or
    on_release stops the listener immediately (StopException in pynput), so
    join() returns without delivering further scripted events.
    """

    def __init__(
        self,
        on_press: Callable[[Any], bool | None],
        on_release: Callable[[Any], bool | None],
        script: list[tuple[str, Any]],
        instances: list["FakeListener"],
    ) -> None:
        self.on_press = on_press
        self.on_release = on_release
        self.script = list(script)
        self.instances = instances
        self.delivered: list[tuple[str, str]] = []
        self.stop_reason: str | None = None

    def __enter__(self) -> "FakeListener":
        self.instances.append(self)
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    def join(self) -> None:
        for action, payload in self.script:
            if action == "raise":
                self.stop_reason = "exception"
                raise payload
            if action == "sleep":
                time.sleep(payload)
                continue
            if action == "press":
                self.delivered.append(("press", str(payload)))
                if self.on_press(payload) is False:
                    self.stop_reason = "on_press_false"
                    return
            elif action == "release":
                self.delivered.append(("release", str(payload)))
                if self.on_release(payload) is False:
                    self.stop_reason = "on_release_false"
                    return
            else:
                raise ValueError(f"Unknown fake listener action: {action!r}")
        raise TimeoutError(
            "FakeListener script finished without listener stopping "
            "(add Esc press+release or --max-keys, or use ('raise', exc))"
        )


@pytest.fixture(autouse=True)
def _isolate_epic_state(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Reset shared state around each test and redirect default log to tmp_path."""
    monkeypatch.setattr(Epic, "DEFAULT_LOGFILE", tmp_path / "default-epic.log")
    with Epic.lock:
        Epic.buffer.clear()
    Epic.stop_event.clear()
    Epic.keys_logged = 0
    yield
    Epic.stop_event.set()
    with Epic.lock:
        Epic.buffer.clear()
    Epic.keys_logged = 0


@pytest.fixture
def fake_pynput(monkeypatch: pytest.MonkeyPatch):
    """Install a fake pynput module in sys.modules; returns helper to set script.

    Returns a function `install(script)` -> list of FakeListener instances that
    will be created when the listener context manager is entered.
    """

    def install(script: list[tuple[str, Any]]):
        instances: list[FakeListener] = []

        def listener_factory(on_press, on_release):
            return FakeListener(on_press, on_release, script, instances)

        fake_keyboard = types.ModuleType("pynput.keyboard")
        fake_keyboard.Key = types.SimpleNamespace(esc=ESC)
        fake_keyboard.Listener = listener_factory

        fake_pynput = types.ModuleType("pynput")
        fake_pynput.keyboard = fake_keyboard
        fake_pynput.__path__ = []  # mark as package so `from pynput import keyboard` works

        monkeypatch.setitem(sys.modules, "pynput", fake_pynput)
        monkeypatch.setitem(sys.modules, "pynput.keyboard", fake_keyboard)
        return instances

    return install
