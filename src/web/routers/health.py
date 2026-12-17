"""Liveness endpoint."""

from fastapi import APIRouter


def health_router() -> APIRouter:
    """Build the /api/v1/health router."""
    router = APIRouter(prefix="/api/v1", tags=["system"])

    @router.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    return router
