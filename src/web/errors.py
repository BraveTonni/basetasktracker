"""Translates domain and bus failures into HTTP responses."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.application.ports import EventBusError
from src.domain.errors import NotFoundError, ValidationError


def register_error_handlers(app: FastAPI) -> None:
    """Attach exception handlers; routes stay free of try/except."""

    @app.exception_handler(NotFoundError)
    def not_found(
        request: Request, error: NotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404, content={"detail": str(error)}
        )

    @app.exception_handler(ValidationError)
    def invalid(
        request: Request, error: ValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=400, content={"detail": str(error)}
        )

    @app.exception_handler(EventBusError)
    def bus_unavailable(
        request: Request, error: EventBusError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={
                "detail": f"event bus unavailable: {error}",
            },
        )
