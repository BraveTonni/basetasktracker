"""Server-sent events stream."""

import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from src.infrastructure.bus.hub import EventHub


def events_router(hub: EventHub) -> APIRouter:
    """Build the /api/v1/events SSE router."""
    router = APIRouter(prefix="/api/v1", tags=["events"])

    @router.get("/events")
    async def stream_events() -> StreamingResponse:
        """Every domain change, pushed live."""
        queue = hub.subscribe()

        async def generator():
            try:
                while True:
                    event = await queue.get()
                    data = json.dumps(event, ensure_ascii=False)
                    yield f"data: {data}\n\n"
            finally:
                hub.unsubscribe(queue)

        return StreamingResponse(
            generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    return router
