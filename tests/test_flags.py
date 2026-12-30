"""CLI flag parsing, help/version and argument validation tests (AC1, AC2)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from conftest import EPIC_SCRIPT, Epic


class TestParseArgsDefaultsAndExplicit:
    def test_defaults(self) -> None:
        args = Epic.parse_args([])
        assert args.interval == Epic.DEFAULT_SAVE_INTERVAL == 10.0
        assert args.max_keys is None
        assert args.format == "text"
        assert args.check is False
        assert args.quiet is False
        assert args.outfile_flag is False
        assert args.interval_flag is False
        assert args.max_keys_flag is False
        assert args.format_flag is False
        assert args.outfile == Epic.DEFAULT_LOGFILE

    def test_explicit_flags_set_tracking_attributes(self, tmp_path: Path) -> None:
        target = tmp_path / "custom.jsonl"
        args = Epic.parse_args(
            [
                "-o",
                str(target),
                "-i",
                "2.5",
                "--max-keys",
                "7",
                "--format",
                "jsonl",
                "--check",
                "-q",
            ]
        )
        assert args.outfile == target
        assert args.interval == 2.5
        assert args.max_keys == 7
        assert args.format == "jsonl"
        assert args.check is True
        assert args.quiet is True
        assert args.outfile_flag is True
        assert args.interval_flag is True
        assert args.max_keys_flag is True
        assert args.format_flag is True

    def test_expanduser_on_outfile(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("HOME", str(tmp_path))
        args = Epic.parse_args(["--outfile", "~/mykeys.log"])
        assert args.outfile == tmp_path / "mykeys.log"

    @pytest.mark.parametrize("value", ["text", "jsonl"])
    def test_valid_format_choices(self, value: str) -> None:
        args = Epic.parse_args(["--format", value])
        assert args.format == value
        assert args.format_flag is True


INVALID_ARGV_CASES = [
    (["--interval", "0"], "--interval"),
    (["--interval", "-2.5"], "--interval"),
    (["--interval", "nan"], "--interval"),
    (["--interval", "inf"], "--interval"),
    (["--interval", "-inf"], "--interval"),
    (["--interval", "abc"], "invalid float value"),
    (["--max-keys", "0"], "--max-keys"),
    (["--max-keys", "-1"], "--max-keys"),
    (["--max-keys", "abc"], "invalid int value"),
    (["--max-keys", "1.5"], "invalid int value"),
    (["--format", "xml"], "invalid choice"),
    (["--format", "JSONL"], "invalid choice"),
    (["--format", ""], "invalid choice"),
    (["--unknown-flag"], "unrecognized arguments"),
]


class TestInvalidFlagsReturnExit2:
    @pytest.mark.parametrize("extra_args,expected_fragment", INVALID_ARGV_CASES)
    def test_main_returns_2_and_touches_no_file(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        extra_args: list[str],
        expected_fragment: str,
    ) -> None:
        logfile = tmp_path / "should_not_exist.log"
        rc = Epic.main(["--outfile", str(logfile), *extra_args])
        captured = capsys.readouterr()
        assert rc == Epic.EXIT_USAGE_ERROR == 2
        assert expected_fragment in captured.err
        assert captured.err.startswith("usage:") or "EpicLogger" in captured.err
        assert not logfile.exists()

    def test_help_and_version_return_0_via_main(self, capsys: pytest.CaptureFixture[str]) -> None:
        assert Epic.main(["--help"]) == 0
        assert Epic.main(["--version"]) == 0
        out = capsys.readouterr().out
        assert f"EpicLogger {Epic.__version__}" in out


class TestRealSubprocessCLI:
    """Run Epic.py as a real subprocess (no pynput import needed for these)."""

    @staticmethod
    def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(EPIC_SCRIPT), *args],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=15,
        )

    def test_help_exit_0_lists_all_flags(self, tmp_path: Path) -> None:
        res = self.run_cli("--help", cwd=tmp_path)
        assert res.returncode == 0
        for flag in ("--outfile", "--interval", "--max-keys", "--format", "--check", "--quiet"):
            assert flag in res.stdout

    def test_version_exit_0(self, tmp_path: Path) -> None:
        res = self.run_cli("--version", cwd=tmp_path)
        assert res.returncode == 0
        assert res.stdout.strip() == f"EpicLogger {Epic.__version__}"

    @pytest.mark.parametrize(
        "extra_args",
        [
            ["--interval", "0"],
            ["--interval", "nan"],
            ["--interval", "inf"],
            ["--max-keys", "0"],
            ["--max-keys", "-1"],
            ["--max-keys", "abc"],
            ["--format", "xml"],
        ],
    )
    def test_invalid_flags_subprocess_exit_2(self, tmp_path: Path, extra_args: list[str]) -> None:
        target = tmp_path / "subproc.log"
        res = self.run_cli("--outfile", str(target), *extra_args, cwd=tmp_path)
        assert res.returncode == 2
        assert "error:" in res.stderr
        assert not target.exists()
        assert not (tmp_path / "log.log").exists()


class TestFlagNotices:
    @pytest.mark.parametrize(
        "kwargs,expected",
        [
            ({"max_keys": 1}, "  Max keys: stop after 1 key (no Esc needed)"),
            ({"max_keys": 4}, "  Max keys: stop after 4 keys (no Esc needed)"),
            ({"interval": 1.0}, "  Save interval: 1 second"),
            ({"interval": 2.5}, "  Save interval: 2.5 seconds"),
            ({"log_format": "jsonl"}, "  Log format: jsonl"),
        ],
    )
    def test_notices_singular_plural_and_format(
        self, capsys: pytest.CaptureFixture[str], kwargs: dict, expected: str
    ) -> None:
        call_kwargs = {"outfile": None, "interval": None, "quiet": False, **kwargs}
        Epic.print_flag_notices(**call_kwargs)
        assert expected in capsys.readouterr().out

    def test_no_notices_when_defaults_unspecified(self, capsys: pytest.CaptureFixture[str]) -> None:
        Epic.print_flag_notices(outfile=None, interval=None, quiet=False)
        assert capsys.readouterr().out == ""
