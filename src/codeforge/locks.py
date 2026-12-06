from __future__ import annotations

import threading
from contextlib import contextmanager
from collections.abc import Iterator


class ServiceBusy(Exception):
    code = "service_busy"

    def __init__(self, message: str = "Another long-running operation is already in progress."):
        super().__init__(message)


@contextmanager
def exclusive(lock: threading.Lock, message: str = "") -> Iterator[None]:
    """Fail fast instead of queueing a duplicate request behind a slow one."""
    if not lock.acquire(blocking=False):
        raise ServiceBusy(message or "Another long-running operation is already in progress.")
    try:
        yield
    finally:
        lock.release()
