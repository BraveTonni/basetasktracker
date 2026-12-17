import os

from src.bus.base import BusPage, EventBus, EventBusError
from src.bus.hub import EventHub
from src.bus.http import HttpEventBus
from src.bus.memory import MemoryEventBus
from src.bus.null import NullEventBus


def bus_from_env() -> EventBus:
    """Pick the bus connection: HTTP when a token is configured."""
    if os.environ.get("EVENT_BUS_TOKEN"):
        return HttpEventBus.from_env()
    return MemoryEventBus()


__all__ = [
    "BusPage",
    "EventBus",
    "EventBusError",
    "EventHub",
    "HttpEventBus",
    "MemoryEventBus",
    "NullEventBus",
    "bus_from_env",
]
