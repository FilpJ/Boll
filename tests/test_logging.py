"""Logging formats, session numbering, flushing and permission tests."""

from __future__ import annotations

import builtins
import json
import os
import re
import stat
import threading
import time
from datetime import datetime
from pathlib import Path

import pytest

from conftest import ESC, SPACE, Epic, char_key

ISO_MS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}$")
TEXT_KEY_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}  (.+)$")


def esc_session(char: str) -> list[tuple[str, object]]:
    return [("press", char_key(char)), ("press", ESC), ("release", ESC)]


class TestTextFormat:
    def test_default_text_session_and_lines(
        self, tmp_path: Path, fake_pynput, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "text.log"
        inst1 = fake_pynput([("press", char_key("a")), ("press", SPACE), ("press", ESC), ("release", ESC)])
        rc1 = Epic.main(["--outfile", str(logfile)])
        inst2 = fake_pynput(esc_session("b"))
        rc2 = Epic.main(["--outfile", str(logfile)])

        assert rc1 == 0 and rc2 == 0
        assert inst1[0].stop_reason == "on_release_false"
        assert inst2[0].stop_reason == "on_release_false"
        lines = logfile.read_text(encoding="utf-8").splitlines()
        assert lines[0].startswith("=== Session 1 | ") and lines[0].endswith(" ===")
        assert lines[4].startswith("=== Session 2 | ") and lines[4].endswith(" ===")

        keys = []
        for line in lines:
            m = TEXT_KEY_RE.match(line)
            if m:
                keys.append(m.group(1))
        assert keys == ["a", "Key.space", "Key.esc", "b", "Key.esc"]

    def test_prepopulated_session_numbering_ignores_near_matches(
        self, tmp_path: Path, fake_pynput
    ) -> None:
        logfile = tmp_path / "existing.log"
        logfile.write_text(
            "random text\n"
            "=== Session 2 | 2026-01-01 00:00:00 ===\n"
            "=== Session abc | nope ===\n"
            "prefix === Session 99 | not at start ===\n",
            encoding="utf-8",
        )
        fake_pynput(esc_session("x"))
        assert Epic.main(["--outfile", str(logfile), "--quiet"]) == 0
        assert Epic.next_session_number(logfile) == 4
        assert "=== Session 3 | " in logfile.read_text(encoding="utf-8")


class TestJsonlFormat:
    def test_jsonl_schema_unicode_and_sessions(
        self, tmp_path: Path, fake_pynput, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "keys.jsonl"
        fake_pynput([("press", char_key("å")), ("press", SPACE), ("press", ESC), ("release", ESC)])
        rc = Epic.main(["--format", "jsonl", "--outfile", str(logfile)])
        assert rc == 0
        assert "  Log format: jsonl\n" in capsys.readouterr().out

        raw = logfile.read_text(encoding="utf-8")
        assert "å" in raw  # ensure_ascii=False keeps unicode readable
        lines = raw.splitlines()
        assert len(lines) == 4
        objs = [json.loads(line) for line in lines]
        assert objs[0]["type"] == "session_start" and objs[0]["session"] == 1
        assert set(objs[0]) == {"type", "session", "timestamp"}
        for obj in objs:
            assert ISO_MS_RE.match(obj["timestamp"]), obj["timestamp"]
            datetime.fromisoformat(obj["timestamp"])
        assert [o["key"] for o in objs[1:]] == ["å", "Key.space", "Key.esc"]
        for obj in objs[1:]:
            assert obj["type"] == "key" and set(obj) == {"type", "key", "timestamp"}

        # Second run increments session to 2
        fake_pynput(esc_session("z"))
        assert Epic.main(["--format", "jsonl", "--outfile", str(logfile), "--quiet"]) == 0
        all_objs = [json.loads(l) for l in logfile.read_text(encoding="utf-8").splitlines()]
        starts = [o["session"] for o in all_objs if o["type"] == "session_start"]
        assert starts == [1, 2]

    def test_jsonl_numbering_ignores_malformed_and_decoy_records(
        self, tmp_path: Path
    ) -> None:
        logfile = tmp_path / "mixed.jsonl"
        logfile.write_text(
            "not json at all\n"
            "[1, 2, 3]\n"
            "null\n"
            '{"type": "session_start", "session": true}\n'
            '{"type": "session_start", "session": "50"}\n'
            '{"type": "key", "session": 999}\n'
            "\n"
            '{"type": "session_start", "session": 7, "timestamp": "2026-01-01T00:00:00.000"}\n',
            encoding="utf-8",
        )
        assert Epic.next_session_number(logfile, "jsonl") == 8

    def test_jsonl_missing_file_returns_session_1(self, tmp_path: Path) -> None:
        assert Epic.next_session_number(tmp_path / "missing.jsonl", "jsonl") == 1


class TestStoppingAndQuiet:
    def test_max_keys_stops_cleanly_and_flushes_last_key(
        self, tmp_path: Path, fake_pynput, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "maxkeys.log"
        insts = fake_pynput(
            [("press", char_key("a")), ("press", char_key("b")), ("press", char_key("z"))]
        )
        rc = Epic.main(["--max-keys", "2", "--outfile", str(logfile)])
        out = capsys.readouterr().out
        assert rc == 0
        assert insts[0].stop_reason == "on_press_false"
        assert insts[0].delivered == [("press", "a"), ("press", "b")]
        text = logfile.read_text(encoding="utf-8")
        assert "  a\n" in text and "  b\n" in text
        assert "  z\n" not in text
        assert "Max keys limit reached (2). Exiting..." in out
        assert "Session complete: 2 key press(es)" in out

    def test_quiet_suppresses_banner_keys_summary_but_still_logs(
        self, tmp_path: Path, fake_pynput, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "quiet.log"
        fake_pynput([("press", char_key("s")), ("press", ESC), ("release", ESC)])
        rc = Epic.main(["--quiet", "--outfile", str(logfile)])
        out = capsys.readouterr().out
        assert rc == 0
        assert "Starting in quiet mode..." in out
        assert "now running" not in out
        assert "Pressed:" not in out
        assert "Session complete" not in out
        text = logfile.read_text(encoding="utf-8")
        assert "  s\n" in text and "=== Session 1 |" in text

    def test_quiet_explicit_flag_notices_still_shown(
        self, tmp_path: Path, fake_pynput, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "quiet2.jsonl"
        fake_pynput([("press", char_key("q")), ("press", ESC), ("release", ESC)])
        rc = Epic.main(
            [
                "--quiet",
                "--outfile",
                str(logfile),
                "--format",
                "jsonl",
                "--interval",
                "2",
            ]
        )
        out = capsys.readouterr().out
        assert rc == 0
        assert "Starting in quiet mode..." in out
        assert f"  Log file: {logfile}" in out
        assert "  Save interval: 2 seconds" in out
        assert "  Log format: jsonl" in out


class TestBufferAndPermissions:
    def test_save_buffer_requeues_lines_in_order_on_oserror(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "full.log"
        logfile.write_text("existing\n", encoding="utf-8")
        lines = ["line one\n", "line two\n"]
        Epic.buffer.extend(lines)
        real_open = builtins.open

        def failing_open(file, mode="r", *args, **kwargs):
            if Path(file) == logfile and ("w" in mode or "a" in mode):
                raise OSError(28, "No space left on device")
            return real_open(file, mode, *args, **kwargs)

        monkeypatch.setattr(builtins, "open", failing_open)
        with pytest.raises(OSError):
            Epic.save_buffer(logfile=logfile)
        assert Epic.buffer == lines
        err = capsys.readouterr().err
        assert f"Failed to write log file '{logfile}'" in err
        assert "No space left on device" in err

    def test_save_buffer_report_error_false_still_requeues(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        logfile = tmp_path / "full.log"
        Epic.buffer.append("keep me\n")

        def failing_open(*args, **kwargs):
            raise OSError(5, "I/O error")

        monkeypatch.setattr(builtins, "open", failing_open)
        with pytest.raises(OSError):
            Epic.save_buffer(logfile=logfile, report_error=False)
        assert Epic.buffer == ["keep me\n"]
        assert capsys.readouterr().err == ""

    def test_save_buffer_empty_is_noop(self, tmp_path: Path) -> None:
        logfile = tmp_path / "never_created.log"
        Epic.save_buffer(logfile=logfile)
        assert not logfile.exists()

    def test_saver_loop_flushes_periodically(self, tmp_path: Path) -> None:
        logfile = tmp_path / "periodic.log"
        logfile.touch()
        Epic.stop_event.clear()
        t = threading.Thread(
            target=Epic.saver_loop, kwargs={"logfile": logfile, "interval": 0.05}, daemon=True
        )
        t.start()
        try:
            with Epic.lock:
                Epic.buffer.append("periodic line\n")
            deadline = time.monotonic() + 3.0
            content = ""
            while time.monotonic() < deadline:
                content = logfile.read_text(encoding="utf-8")
                if "periodic line\n" in content:
                    break
                time.sleep(0.02)
            assert "periodic line\n" in content
            assert Epic.buffer == []
        finally:
            Epic.stop_event.set()
            t.join(timeout=2.0)
        assert not t.is_alive()

    @pytest.mark.skipif(os.name != "posix", reason="POSIX permission bits only")
    def test_validate_environment_sets_0600_on_new_and_existing_files(self, tmp_path: Path) -> None:
        new_log = tmp_path / "new.log"
        Epic.validate_environment(new_log)
        assert stat.S_IMODE(new_log.stat().st_mode) == 0o600

        old_log = tmp_path / "old.log"
        old_log.touch()
        os.chmod(old_log, 0o644)
        Epic.validate_environment(old_log)
        assert stat.S_IMODE(old_log.stat().st_mode) == 0o600

    def test_validate_environment_bad_paths_raise_oserror(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            Epic.validate_environment(tmp_path / "missing" / "x.log")

        regular_file = tmp_path / "regular"
        regular_file.write_text("hi", encoding="utf-8")
        with pytest.raises(NotADirectoryError):
            Epic.validate_environment(regular_file / "child.log")

        directory = tmp_path / "adir"
        directory.mkdir()
        with pytest.raises(IsADirectoryError):
            Epic.validate_environment(directory)

    def test_log_permissions_0600_after_main_run(
        self, tmp_path: Path, fake_pynput
    ) -> None:
        if os.name != "posix":
            pytest.skip("POSIX only")
        logfile = tmp_path / "secure.log"
        fake_pynput(esc_session("m"))
        assert Epic.main(["--outfile", str(logfile), "--quiet"]) == 0
        assert stat.S_IMODE(logfile.stat().st_mode) == 0o600
