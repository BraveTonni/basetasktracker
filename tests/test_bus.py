import asyncio
import http.client
import re
from unittest.mock import patch

import pytest

from src.application.ports import EventBus, EventBusError
from src.infrastructure.bus.fanout import FanOutBus
from src.infrastructure.bus.http import HttpEventBus
from src.infrastructure.bus.hub import EventHub
from src.infrastructure.bus.memory import MemoryEventBus


def test_hub_delivers_to_subscriber() -> None:
    async def scenario() -> dict:
        hub = EventHub()
        queue = hub.subscribe()
        hub.publish({"kind": "sample"})
        event = await asyncio.wait_for(queue.get(), timeout=1)
        hub.unsubscribe(queue)
        return event

    event = asyncio.run(scenario())
    assert event == {"kind": "sample"}


def test_fanout_reaches_hub_and_inner_bus() -> None:
    async def scenario() -> tuple[dict, list[dict]]:
        hub = EventHub()
        inner = MemoryEventBus()
        bus: EventBus = FanOutBus(inner, hub)
        queue = hub.subscribe()
        bus.publish("kanban.sample", {"a": 1}, event_id="e1")
        event = await asyncio.wait_for(queue.get(), timeout=1)
        return event, inner.events

    event, stored = asyncio.run(scenario())
    assert event == {
        "kind": "kanban.sample",
        "payload": {"a": 1},
        "event_id": "e1",
    }
    assert stored[0]["kind"] == "kanban.sample"


def test_fanout_mints_one_uuid_event_id_for_both_channels() -> None:
    async def scenario() -> tuple[dict, dict]:
        hub = EventHub()
        inner = MemoryEventBus()
        bus: EventBus = FanOutBus(inner, hub)
        queue = hub.subscribe()
        bus.publish("kanban.sample", {"a": 1})
        hub_event = await asyncio.wait_for(queue.get(), timeout=1)
        return hub_event, inner.events[0]

    hub_event, stored = asyncio.run(scenario())
    assert re.fullmatch(r"[0-9a-f]{32}", hub_event["event_id"])
    assert hub_event["event_id"] == stored["event_id"]


def test_unsubscribed_queue_gets_nothing() -> None:
    async def scenario() -> None:
        hub = EventHub()
        queue = hub.subscribe()
        hub.unsubscribe(queue)
        hub.publish({"kind": "sample"})
        await asyncio.sleep(0.05)
        assert queue.empty()

    asyncio.run(scenario())


def test_http_bus_wraps_broken_connection() -> None:
    """RemoteDisconnected escapes urlopen unwrapped; must be
    converted to EventBusError so the API can answer 502."""
    bus = HttpEventBus("http://bus.invalid", "token", "sender")
    with patch(
        "urllib.request.urlopen",
        side_effect=http.client.RemoteDisconnected("bye"),
    ):
        with pytest.raises(EventBusError):
            bus.publish("kanban.sample", {})
