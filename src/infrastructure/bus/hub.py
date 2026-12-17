"""In-process fan-out of events to SSE subscribers."""

import asyncio
import threading


class EventHub:
    """Broadcasts events to subscriber queues.

    Safe to publish from worker threads (FastAPI runs sync
    endpoints there): every delivery is rescheduled onto the
    subscriber's own event loop with ``call_soon_threadsafe``.
    """

    def __init__(self, maxsize: int = 200):
        self._maxsize = maxsize
        self._lock = threading.Lock()
        self._subscribers: list[
            tuple[asyncio.Queue, asyncio.AbstractEventLoop]
        ] = []

    def subscribe(self) -> asyncio.Queue:
        """Attach a new queue bound to the current event loop."""
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue(maxsize=self._maxsize)
        with self._lock:
            self._subscribers.append((queue, loop))
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        with self._lock:
            self._subscribers = [
                (existing, loop)
                for existing, loop in self._subscribers
                if existing is not queue
            ]

    def publish(self, event: dict) -> None:
        """Deliver an event to every live subscriber."""
        with self._lock:
            subscribers = list(self._subscribers)
        for queue, loop in subscribers:
            if loop.is_closed():
                self.unsubscribe(queue)
                continue
            try:
                loop.call_soon_threadsafe(self._offer, queue, event)
            except RuntimeError:
                # Loop went away between the check and the call.
                self.unsubscribe(queue)

    @staticmethod
    def _offer(queue: asyncio.Queue, event: dict) -> None:
        try:
            queue.put_nowait(event)
        except asyncio.QueueFull:
            # Slow consumer: drop, it will refetch state anyway.
            pass
