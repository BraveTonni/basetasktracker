"""Bus factory: HTTP when a token is configured, memory otherwise."""

import os

from src.application.ports import EventBus
from src.infrastructure.bus.http import HttpEventBus
from src.infrastructure.bus.memory import MemoryEventBus


def bus_from_env() -> EventBus:
    if os.environ.get("EVENT_BUS_TOKEN"):
        return HttpEventBus.from_env()
    return MemoryEventBus()
