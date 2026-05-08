import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.exceptions.custom_exception import AppException

logger = logging.getLogger(__name__)


def _format_validation_field(loc: tuple) -> str:
    if not loc:
        return "request"

    parts = [str(part) for part in loc if part not in {"body"}]
    return ".".join(parts) if parts else "request"


def _translate_validation_message(error: dict) -> str:
    error_type = error.get("type", "")

    message_map = {
        "missing": "필수 항목입니다.",
        "string_type": "문자열 형식이어야 합니다.",
        "int_parsing": "정수를 입력해야 합니다.",
        "int_type": "정수 형식이어야 합니다.",
        "float_parsing": "숫자를 입력해야 합니다.",
        "float_type": "숫자 형식이어야 합니다.",
        "bool_parsing": "참 또는 거짓 값을 입력해야 합니다.",
        "bool_type": "불리언 형식이어야 합니다.",
        "list_type": "배열 형식이어야 합니다.",
        "dict_type": "객체 형식이어야 합니다.",
        "literal_error": "허용되지 않은 값입니다.",
    }

    return message_map.get(error_type, "요청 형식이 올바르지 않습니다.")


def app_exception_handler(
    request: Request,
    exc: AppException,
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "message": exc.message,
            "error_code": exc.error_code,
        },
    )


def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    errors = [
        {
            "field": _format_validation_field(error.get("loc", ())),
            "message": _translate_validation_message(error),
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "message": "요청값이 올바르지 않습니다.",
            "error_code": "INVALID_REQUEST",
            "errors": errors,
        },
    )


def internal_server_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.exception("처리되지 않은 예외가 발생했습니다.", exc_info=exc)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "message": "서버 내부 오류가 발생했습니다.",
            "error_code": "INTERNAL_SERVER_ERROR",
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(
        AppException,
        app_exception_handler,
    )
    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )
    app.add_exception_handler(
        Exception,
        internal_server_exception_handler,
    )
