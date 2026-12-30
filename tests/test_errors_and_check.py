"""Tests for --check dry-run, import errors, listener failures and exit codes."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

from conftest import EPIC_SCRIPT, ESC, Epic, char_key


class TestCheckMode:
    def test_check_valid_creates_empty_0600_file_without_importing_keyboard(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "checked.log"
        monkeypatch.setitem(sys.modules, "pynput", None)  # any pynput import would fail
        with mock.patch.object(
            Epic, "import_keyboard", side_effect=AssertionError("import_keyboard called!")
        ) as mocked_import:
            rc = Epic.main(
                [
                    "--check",
                    "--format",
                    "jsonl",
                    "--max-keys",
                    "5",
                    "--interval",
                    "2",
                    "--outfile",
                    str(logfile),
                ]
            )
        captured = capsys.readouterr()
        assert rc == 0 and captured.err == ""
        assert mocked_import.call_count == 0
        assert "Check OK:" in captured.out
        assert "format=jsonl" in captured.out
        assert "max_keys=5" in captured.out
        assert "interval=2s" in captured.out
        assert "Listener not started." in captured.out
        assert logfile.read_bytes() == b""
        if os.name == "posix":
            assert stat.S_IMODE(logfile.stat().st_mode) == 0o600

    def test_check_preserves_existing_file_content(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "existing.log"
        logfile.write_text("KEEP THIS CONTENT\n", encoding="utf-8")
        rc = Epic.main(["--check", "--quiet", "--outfile", str(logfile)])
        out = capsys.readouterr().out
        assert rc == 0
        assert "Check OK:" in out  # query result is printed even in quiet mode
        assert logfile.read_text(encoding="utf-8") == "KEEP THIS CONTENT\n"

    @pytest.mark.parametrize("case", ["missing_parent", "dir_as_outfile", "file_as_parent"])
    def test_check_bad_paths_return_1(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], case: str
    ) -> None:
        if case == "missing_parent":
            target = tmp_path / "no_such_dir" / "out.log"
        elif case == "dir_as_outfile":
            target = tmp_path
        else:
            f = tmp_path / "a_file"
            f.write_text("x", encoding="utf-8")
            target = f / "child.log"

        with mock.patch.object(Epic, "import_keyboard") as mocked_import:
            rc = Epic.main(["--check", "--outfile", str(target)])
        captured = capsys.readouterr()
        assert rc == Epic.EXIT_RUNTIME_ERROR == 1
        assert "Error: Cannot use log file" in captured.err
        assert mocked_import.call_count == 0
        assert not (tmp_path / "no_such_dir").exists()

    @pytest.mark.skipif(os.name != "posix", reason="POSIX chmod behavior only")
    def test_check_chmod_permission_error_returns_1(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "chmod_fail.log"

        def deny_chmod(path, mode):
            raise PermissionError(13, "Permission denied", str(path))

        monkeypatch.setattr(os, "chmod", deny_chmod)
        rc = Epic.main(["--check", "--outfile", str(logfile)])
        err = capsys.readouterr().err
        assert rc == 1
        assert "Permission denied" in err
        assert logfile.read_bytes() == b""

    def test_check_invalid_flags_win_over_check_with_exit_2(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        target = tmp_path / "never_created.log"
        assert Epic.main(["--check", "--max-keys", "0", "--outfile", str(target)]) == 2
        assert Epic.main(["--check", "--format", "xml", "--outfile", str(target)]) == 2
        assert Epic.main(["--check", "--interval", "0", "--outfile", str(target)]) == 2
        capsys.readouterr()
        assert not target.exists()

    def test_check_subprocess_with_system_python3(self, tmp_path: Path) -> None:
        py = shutil.which("python3") or sys.executable
        # Probe whether this interpreter lacks pynput (documented either way).
        probe = subprocess.run(
            [py, "-c", "import pynput"], capture_output=True, text=True, timeout=10
        )
        good_log = tmp_path / "sys_py_check.log"
        bad_log = tmp_path / "does_not_exist_98765" / "x.log"

        r_ok = subprocess.run(
            [py, str(EPIC_SCRIPT), "--check", "--outfile", str(good_log), "--format", "jsonl"],
            capture_output=True,
            text=True,
            timeout=15,
            cwd=str(tmp_path),
        )
        assert r_ok.returncode == 0, r_ok.stderr
        assert "Check OK" in r_ok.stdout and "Listener not started." in r_ok.stdout
        assert good_log.read_bytes() == b""

        r_bad = subprocess.run(
            [py, str(EPIC_SCRIPT), "--check", "--outfile", str(bad_log)],
            capture_output=True,
            text=True,
            timeout=15,
            cwd=str(tmp_path),
        )
        assert r_bad.returncode == 1
        assert "Error: Cannot use log file" in r_bad.stderr

        # If interpreter has no pynput, verify a REAL run fails with exit 1 and
        # the friendly pynput message (proving --check didn't secretly import it).
        if probe.returncode != 0:
            r_real = subprocess.run(
                [py, str(EPIC_SCRIPT), "--outfile", str(tmp_path / "real.log")],
                capture_output=True,
                text=True,
                timeout=15,
                cwd=str(tmp_path),
            )
            assert r_real.returncode == 1
            assert "Could not import 'pynput'" in r_real.stderr
            assert not (tmp_path / "real.log").exists()


class TestRuntimeErrorsAndListenerFailures:
    def test_missing_pynput_module_returns_1(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setitem(sys.modules, "pynput", None)
        logfile = tmp_path / "no_pynput.log"
        rc = Epic.main(["--outfile", str(logfile)])
        captured = capsys.readouterr()
        assert rc == 1
        assert "Could not import 'pynput'" in captured.err
        assert "Error: Details:" in captured.err
        assert not logfile.exists()

    def test_real_run_bad_outfile_returns_1_without_listener(
        self, tmp_path: Path, fake_pynput, capsys: pytest.CaptureFixture[str]
    ) -> None:
        insts = fake_pynput([("press", char_key("a"))])
        bad = tmp_path / "missing_dir" / "x.log"
        rc = Epic.main(["--outfile", str(bad)])
        err = capsys.readouterr().err
        assert rc == 1
        assert "Error: Cannot use log file" in err
        assert insts == []

    @pytest.mark.parametrize(
        "exc,fragment",
        [
            (PermissionError(13, "Permission denied"), "Keyboard access was denied:"),
            (OSError(5, "Input/output error"), "Keyboard listener failed:"),
            (RuntimeError("backend exploded"), "Unexpected error: backend exploded"),
        ],
    )
    def test_listener_exceptions_return_1_and_flush_prior_keys(
        self,
        tmp_path: Path,
        fake_pynput,
        capsys: pytest.CaptureFixture[str],
        exc: Exception,
        fragment: str,
    ) -> None:
        logfile = tmp_path / "crash.log"
        fake_pynput([("press", char_key("a")), ("raise", exc), ("press", char_key("b"))])
        rc = Epic.main(["--outfile", str(logfile)])
        captured = capsys.readouterr()
        assert rc == 1
        assert fragment in captured.err
        assert "Exiting with errors." in captured.out
        text = logfile.read_text(encoding="utf-8")
        assert "  a\n" in text
        assert "  b\n" not in text

    def test_keyboard_interrupt_during_listener_returns_0_and_flushes(
        self, tmp_path: Path, fake_pynput, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "ctrlc.log"
        fake_pynput([("press", char_key("q")), ("raise", KeyboardInterrupt())])
        rc = Epic.main(["--outfile", str(logfile)])
        out = capsys.readouterr().out
        assert rc == 0
        assert "Interrupted by user (Ctrl+C)." in out
        assert "Session complete: 1 key press(es)" in out
        assert "  q\n" in logfile.read_text(encoding="utf-8")

    def test_keyboard_interrupt_before_startup_returns_1(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        def interrupt_keyboard():
            raise KeyboardInterrupt()

        monkeypatch.setattr(Epic, "import_keyboard", interrupt_keyboard)
        rc = Epic.main(["--outfile", str(tmp_path / "k.log")])
        err = capsys.readouterr().err
        assert rc == 1
        assert "Interrupted by user (Ctrl+C) before startup completed." in err

    def test_session_marker_write_failure_returns_1(
        self, tmp_path: Path, fake_pynput, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        insts = fake_pynput([("press", char_key("a"))])

        def fail_marker(**kwargs):
            raise OSError(28, "No space left on device")

        monkeypatch.setattr(Epic, "write_session_marker", fail_marker)
        rc = Epic.main(["--outfile", str(tmp_path / "m.log")])
        err = capsys.readouterr().err
        assert rc == 1
        assert "Could not write session marker to" in err
        assert insts == []

    def test_final_flush_failure_in_finally_returns_1(
        self, tmp_path: Path, fake_pynput, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "flush_fail.log"
        fake_pynput([("press", char_key("a")), ("press", ESC), ("release", ESC)])
        real_save_buffer = Epic.save_buffer
        calls = {"n": 0}

        def flaky_save_buffer(**kwargs):
            calls["n"] += 1
            # Call 1 is write_session_marker flushing its header; final flush fails.
            if calls["n"] == 1:
                return real_save_buffer(**kwargs)
            raise OSError(28, "No space left on device")

        monkeypatch.setattr(Epic, "save_buffer", flaky_save_buffer)
        rc = Epic.main(["--outfile", str(logfile), "--quiet"])
        err = capsys.readouterr().err
        assert rc == 1
        assert calls["n"] >= 2
        assert "Could not save remaining buffered keys" in err
        assert "No space left on device" in err
