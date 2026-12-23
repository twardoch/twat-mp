# this_file: src/twat_mp/__init__.py
"""twat-mp: Parallel processing utilities for twat using pathos and aiomultiprocess."""

from __future__ import annotations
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


def main() -> None:
    """Lightweight plugin entry point — prints the installed version.

    This is the callable used by the twat plugin registry.  The full CLI
    dispatcher (Fire-based, with ``version``/``pmap``/``bench`` sub-commands)
    is available via the ``twat-mp`` script entry point defined in
    ``twat_mp.__main__``.
    """
    print(f"twat-mp v{__version__}")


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
