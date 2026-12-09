import asyncio
import time

import pytest

from concurrent_tasks.background import BackgroundTask


class TestBackgroundTask:
    async def test_canceled_error(self, sleep):
        # Simply test that canceled error is not raised.
        async with BackgroundTask(sleep, 1):
            await asyncio.sleep(0.001)

    async def test_cancel(self, sleep):
        task = BackgroundTask(sleep, 1)
        _task = await task.create()
        await asyncio.sleep(0.001)
        await task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await _task

    async def test_output(self, sleep):
        output = await (await BackgroundTask(sleep, 0.01).create())
        assert output == 0.01

    async def test_concurrency(self, sleep):
        start = time.monotonic()
        task1 = await BackgroundTask(sleep, 0.01).create()
        task2 = await BackgroundTask(sleep, 0.01).create()
        assert await asyncio.gather(task1, task2) == [0.01, 0.01]
        assert time.monotonic() - start < 0.02

    async def test_restart(self, sleep):
        task = BackgroundTask(sleep, 0.01)
        task1 = await task.create()
        await task.cancel()
        task2 = await task.create()
        assert await task2 == 0.01
        with pytest.raises(asyncio.CancelledError):
            await task1

    async def test_await(self, sleep):
        task = BackgroundTask(sleep, 0.01)
        await task.create()
        assert await task == 0.01
        # Should not fail when not started but return nothing.
        assert await task is None
