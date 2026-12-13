"""Domain errors and their mapping to RFC 9457 problem-details responses."""

from collections.abc import Mapping, Sequence
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas import ProblemDetail

PROBLEM_JSON = "application/problem+json"


class DomainError(Exception):
    status: HTTPStatus = HTTPStatus.BAD_REQUEST

    def __init__(self, detail: str, errors: list[dict[str, str]] | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        self.errors = errors


class NotFoundError(DomainError):
    status = HTTPStatus.NOT_FOUND


class UnauthenticatedError(DomainError):
    status = HTTPStatus.UNAUTHORIZED


class ForbiddenError(DomainError):
    status = HTTPStatus.FORBIDDEN


class ConflictError(DomainError):
    status = HTTPStatus.CONFLICT


class InvalidConfigurationError(DomainError):
    status = HTTPStatus.UNPROCESSABLE_ENTITY


class UnavailableError(DomainError):
    status = HTTPStatus.SERVICE_UNAVAILABLE


def _problem(
    request: Request,
    status: int,
    detail: str | None,
    errors: list[dict[str, str]] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = ProblemDetail(
        title=HTTPStatus(status).phrase,
        status=status,
        detail=detail,
        instance=request.url.path,
        errors=errors,
    )
    return JSONResponse(
        body.model_dump(exclude_none=True),
        status_code=status,
        media_type=PROBLEM_JSON,
        headers=dict(headers) if headers else None,
    )


def _format_loc(loc: Sequence[Any]) -> str:
    return ".".join(str(part) for part in loc)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain(request: Request, exc: DomainError) -> JSONResponse:
        return _problem(request, exc.status, exc.detail, exc.errors)

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"loc": _format_loc(e["loc"]), "msg": e["msg"]} for e in exc.errors()]
        return _problem(request, 422, "The request is not valid.", errors)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else None
        return _problem(request, exc.status_code, detail, headers=exc.headers)


def problem_responses(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """OpenAPI documentation for the error responses an endpoint can return."""
    return {
        status: {
            "model": ProblemDetail,
            "description": HTTPStatus(status).phrase,
            "content": {PROBLEM_JSON: {}},
        }
        for status in statuses
    }
