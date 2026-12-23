# this_file: tests/test_cli.py
"""CLI tests for twat-mp."""

import ast
import subprocess
import sys
from collections.abc import Callable

import pytest

import twat_mp
from twat_mp import __main__ as cli


def _run(*args: str) -> str:
    return subprocess.run(
        [sys.executable, "-m", "twat_mp", *args], capture_output=True, text=True, check=True, timeout=30
    ).stdout


@pytest.mark.parametrize("args", [(), ("pmap",), ("pfilter",), ("bench",)])
def test_help(args: tuple[str, ...]) -> None:
    assert "twat-mp" in _run(*args, "--help")


def test_version() -> None:
    assert _run("version").strip() == twat_mp.__version__
    assert "." in twat_mp.__version__


def test_bench_runs() -> None:
    assert "sequential_s" in _run("bench", "--n=4", "--workers=2")


@pytest.mark.parametrize("entry", [twat_mp.main, cli.cmd_version, cli.cmd_pmap, cli.cmd_pfilter, cli.cmd_bench])
def test_entry_help(
    entry: Callable[[], None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-mp", "--help"])
    entry()
    assert "SYNOPSIS" in capsys.readouterr().out


@pytest.mark.parametrize("option", ["--workers=false", "-w=2"])
def test_invalid_workers(option: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-mp-pmap", option])
    with pytest.raises(SystemExit, match=r"^2$"):
        cli.cmd_pmap()


def test_pmap_example() -> None:
    ast.parse(_run("pmap").split("Example: ")[1])


@pytest.mark.parametrize("extra", [[], ["--unknown"], ["--help"]])
def test_dispatch(monkeypatch: pytest.MonkeyPatch, extra: list[str]) -> None:
    calls = []

    # No production command takes paths or boolean flags.
    def probe(path: str, *, flag: bool = True) -> None:
        calls.append((path, flag))

    monkeypatch.setitem(cli.COMMANDS, "probe", probe)
    monkeypatch.setattr(sys, "argv", ["twat-mp", "probe", "2024_01", "--flag=false", *extra])
    if extra == ["--unknown"]:
        with pytest.raises(SystemExit, match=r"^2$"):
            cli.main()
    else:
        cli.main()
    assert calls == ([] if extra else [("2024_01", False)])
