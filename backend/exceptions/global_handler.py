from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from backend.exceptions.custom_exception import DuplicateBedException


def duplicate_bed_exception_handler(
    request: Request,
    exc: DuplicateBedException,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "message": exc.message,
            "error_code": "BED_DUPLICATE",
        },
    )


def internal_server_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "message": "Internal server error",
            "error_code": "INTERNAL_SERVER_ERROR",
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(
        DuplicateBedException,
        duplicate_bed_exception_handler,
    )
    app.add_exception_handler(
        Exception,
        internal_server_exception_handler,
    )
