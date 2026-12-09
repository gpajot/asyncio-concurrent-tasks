import asyncio
from collections.abc import Callable, Coroutine, Generator
from contextlib import AbstractAsyncContextManager, suppress
from contextvars import Context
from typing import Any, Generic, ParamSpec, Self, TypeVar

T = TypeVar("T")
P = ParamSpec("P")


class BackgroundTask(AbstractAsyncContextManager, Generic[T]):
    """Run an async task in the background."""

    def __init__(
        self,
        func: Callable[P, Coroutine[Any, Any, T]],
        *args: P.args,
        **kwargs: P.kwargs,
    ):
        self._func = func
        self._args = args
        self._kwargs = kwargs
        self._task: asyncio.Task[T] | None = None

    async def __aenter__(self) -> Self:
        await self.create()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.cancel()

    def __await__(self) -> Generator[Any, None, T | None]:
        if self._task:
            return self._task.__await__()
        return _empty_gen()

    def _create(self, context: Context | None = None) -> asyncio.Task[T]:
        task = asyncio.create_task(
            self._func(*self._args, **self._kwargs),
            context=context,
        )
        task.add_done_callback(self._done_callback)
        self._task = task
        return task

    async def create(self, context: Context | None = None) -> asyncio.Task[T]:
        await self.cancel()
        return self._create(context)

    async def cancel(self) -> None:
        if task := self._task:
            task.cancel()
            self._task = None
            with suppress(asyncio.CancelledError):
                await task
        return None

    def create_sync(self, context: Context | None = None) -> asyncio.Task[T]:
        self.cancel_sync()
        return self._create(context)

    def cancel_sync(self) -> None:
        if task := self._task:
            task.cancel()
            self._task = None
        return None

    def _done_callback(self, task: asyncio.Task[T]) -> T | None:
        """When a task is referenced, exception will be silenced
        Call result to raise the potential exception.
        """
        if self._task is task:
            self._task = None
        if not task.cancelled():
            return task.result()
        return None


def _empty_gen() -> Generator[Any, None, None]:
    yield
