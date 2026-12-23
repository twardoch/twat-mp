#!/usr/bin/env -S uv run -s
# /// script
# dependencies = ["pytest", "pytest-asyncio", "aiomultiprocess"]
# ///
# this_file: tests/test_async_mp.py

"""
Tests for the async multiprocessing functionality.
"""

import asyncio
import multiprocessing
import subprocess
import sys
from queue import SimpleQueue
from typing import Any
from unittest.mock import AsyncMock, Mock

import pytest
from aiomultiprocess import Pool

from twat_mp import AsyncMultiPool, apmap
from twat_mp.async_mp import _checked


def test_import_does_not_load_async_extra() -> None:
    subprocess.run(
        [sys.executable, "-c", "import sys, twat_mp; assert 'aiomultiprocess' not in sys.modules"],
        check=True,
        timeout=5,
    )


def test_missing_async_extra_names_install_target(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "aiomultiprocess", None)
    with pytest.raises(ImportError, match=r"twat-mp\[aio\]"):
        AsyncMultiPool()


async def async_double(x: int) -> int:
    """Simple async function that doubles its input."""
    await asyncio.sleep(0.01)  # Simulate some async work
    return x * 2


async def async_double_no_sleep(x: int) -> int:
    """Simple async function that doubles its input, without sleep."""
    return x * 2


async def async_sum(*args: int) -> int:
    """Sum the arguments."""
    await asyncio.sleep(0.01)
    return sum(args)


@apmap
async def decorated_double(x: int) -> int:
    """Module level, so that worker processes can import it."""
    await asyncio.sleep(0.01)
    return x * 2


async def async_raise_error(x: Any) -> Any:
    """Async function that raises an error."""
    raise ValueError(f"Error processing {x}")


@pytest.mark.asyncio
async def test_async_multi_pool_map() -> None:
    """Test basic mapping functionality."""
    async with AsyncMultiPool(processes=1) as pool:
        results = await pool.map(async_double_no_sleep, range(5))
    assert results == [0, 2, 4, 6, 8]


@pytest.mark.asyncio
async def test_async_multi_pool_empty() -> None:
    """Test mapping with empty iterable."""
    async with AsyncMultiPool() as pool:
        results = await pool.map(async_double, [])
    assert results == []


@pytest.mark.asyncio
async def test_async_multi_pool_error() -> None:
    """Test error handling in pool."""
    # Exception types do not survive the process boundary; the message does.
    with pytest.raises(RuntimeError, match="Error processing"):
        async with AsyncMultiPool() as pool:
            await pool.map(async_raise_error, range(5))


@pytest.mark.asyncio
async def test_async_multi_pool_imap() -> None:
    """Test imap functionality."""
    async with AsyncMultiPool() as pool:
        results = []
        async for result in pool.imap(async_double, range(5)):
            results.append(result)
    assert results == [0, 2, 4, 6, 8]


@pytest.mark.asyncio
async def test_async_multi_pool_starmap() -> None:
    """Test starmap functionality."""

    async with AsyncMultiPool() as pool:
        results = await pool.starmap(async_sum, [(1, 2), (3, 4), (5, 6)])
    assert results == [3, 7, 11]


@pytest.mark.parametrize("direct", [True, False])
async def test_apmap_decorator(direct: bool) -> None:
    double = apmap(async_double) if direct else decorated_double
    async with asyncio.timeout(10):
        assert await double(range(5)) == [0, 2, 4, 6, 8]


@pytest.mark.parametrize("method", ["map", "starmap", "imap"])
async def test_scheduler_receives_original_work(method: str, monkeypatch: pytest.MonkeyPatch) -> None:
    # Exercise the real queue_work without starting worker processes.
    monkeypatch.setattr(Pool, "init", Mock())
    monkeypatch.setattr(Pool, "results", AsyncMock(return_value=[3]))
    scheduler = Mock()
    scheduler.schedule_task.return_value = 0
    async with AsyncMultiPool(processes=1, scheduler=scheduler) as pool:
        assert pool.pool is not None
        pool.pool.queues[0] = (SimpleQueue(), SimpleQueue())
        if method == "starmap":
            await pool.starmap(async_sum, [(1, 2)])
        elif method == "imap":
            await anext(pool.imap(async_sum, [3]))
        else:
            await pool.map(async_sum, [3])
    args = (1, 2) if method == "starmap" else (3,)
    worker = scheduler.schedule_task.call_args.args[1]
    scheduler.schedule_task.assert_called_once_with(1, worker, args, {})
    assert await worker(*args) == 3


@pytest.mark.parametrize(("method", "error"), [("starmap", "TypeError"), ("map", "TypeError"), ("imap", "ValueError")])
async def test_invalid_worker_call_fails_promptly(method: str, error: str) -> None:
    async with asyncio.timeout(5), AsyncMultiPool(processes=1) as pool:
        with pytest.raises(RuntimeError, match=error):
            if method == "starmap":
                await pool.starmap(async_double, [(1, 2)])
            elif method == "map":
                await pool.map(int, [1])
            else:
                await anext(pool.imap(int, ["invalid"]))


def test_preflight_rejects_argument_that_cannot_be_unpickled() -> None:
    class BadArgument:
        def __reduce__(self) -> tuple[type[int], tuple[str]]:
            return int, ("invalid",)

    with pytest.raises(RuntimeError, match="invalid literal"):
        _checked(async_double, BadArgument())


def test_preflight_releases_duplicate_pipe_writer() -> None:
    reader, writer = multiprocessing.Pipe(duplex=False)
    with reader:
        with writer:
            assert _checked(async_double, writer) is writer
        assert reader.poll(1), "Preflight left a duplicate writer open"
        with pytest.raises(EOFError):
            reader.recv_bytes()


@pytest.mark.parametrize("method", ["map", "starmap", "imap"])
@pytest.mark.parametrize("case", ["local-worker", "bad-argument", "closed-pipe"])
async def test_unpicklable_work_fails_promptly(method: str, case: str) -> None:
    async def local(x: int) -> int:
        return x

    worker = local if case == "local-worker" else async_double
    item: Any = 1 if case == "local-worker" else local
    if case == "closed-pipe":
        # Ordinary pickle accepts it, but the queue's ForkingPickler rejects it.
        item, writer = multiprocessing.Pipe(duplex=False)
        item.close()
        writer.close()
    async with asyncio.timeout(5), AsyncMultiPool(processes=1) as pool:
        with pytest.raises(RuntimeError, match="picklable"):
            if method == "imap":
                await anext(pool.imap(worker, [item]))
            elif method == "starmap":
                await pool.starmap(worker, [(item,)])
            else:
                await pool.map(worker, [item])


@pytest.mark.asyncio
async def test_pool_not_initialized() -> None:
    """Test error when using pool methods without initialization."""
    pool = AsyncMultiPool()
    with pytest.raises(RuntimeError, match="Pool not initialized"):
        await pool.map(async_double, range(5))


@pytest.mark.asyncio
async def test_pool_cleanup() -> None:
    """Test that pool is properly cleaned up after use."""
    pool = AsyncMultiPool()
    async with pool:
        assert pool.pool is not None
        await pool.map(async_double, range(5))
    assert pool.pool is None
