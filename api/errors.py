# The one error type of the app and the one JSON shape it is sent in.
from fastapi import Request
from fastapi.responses import JSONResponse

# Codes from POC-PLAN.md 5.9, and the HTTP status each one travels with.
STATUS = {
    "passphrase": 401,
    "not_found": 404,
    "busy": 409,
    "table_in_use": 409,
    "only_note": 409,
}


class AppError(Exception):
    """An error whose message is written for the builder, not for us."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def error_response(error: AppError) -> JSONResponse:
    body = {"error": {"code": error.code, "message": error.message}}
    return JSONResponse(body, status_code=STATUS.get(error.code, 400))


async def handle_app_error(_request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, AppError)
    return error_response(error)
