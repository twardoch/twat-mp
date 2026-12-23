# this_file: src/twat_mp/__init__.py
"""twat-mp: Parallel processing utilities for twat using pathos and aiomultiprocess."""

from __future__ import annotations

from twat.common.cli import run_cli

from .__version__ import __version__

# aiomultiprocess (the `aio` extra) is only needed when these are used.
from twat_mp.async_mp import AsyncMultiPool, apmap
from twat_mp.mp import (
    MultiPool,
    ProcessPool,
    ThreadPool,
    WorkerError,
    amap,
    imap,
    mmap,
    pmap,
    set_debug_mode,
)


def _plugin_version() -> str:
    """Print the installed twat-mp version."""
    return f"twat-mp v{__version__}"


def main() -> None:
    """Run the version-only ``twat mp`` command."""
    run_cli(_plugin_version, name="twat mp")


__all__ = [
    "AsyncMultiPool",
    "MultiPool",
    "ProcessPool",
    "ThreadPool",
    "WorkerError",
    "__version__",
    "amap",
    "apmap",
    "imap",
    "main",
    "mmap",
    "pmap",
    "set_debug_mode",
]
