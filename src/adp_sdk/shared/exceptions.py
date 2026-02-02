"""
ADP-specific exceptions.

This module defines the exception classes used throughout the ADP SDK.
"""

from typing import Any

from adp_sdk.types import (
    EXECUTION_FAILED,
    INTERNAL_ERROR,
    INVALID_PARAMS,
    INVALID_REQUEST,
    METHOD_NOT_FOUND,
    PARSE_ERROR,
    RESOURCE_NOT_FOUND,
    UNAUTHORIZED,
    VALIDATION_FAILED,
)


class ADPError(Exception):
    """Base exception for all ADP errors."""

    def __init__(
        self,
        message: str,
        code: int = INTERNAL_ERROR,
        data: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.data = data

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(code={self.code}, message={self.message!r})"


class ParseError(ADPError):
    """Invalid JSON was received by the server."""

    def __init__(self, message: str = "Parse error", data: Any | None = None) -> None:
        super().__init__(message, PARSE_ERROR, data)


class InvalidRequestError(ADPError):
    """The JSON sent is not a valid Request object."""

    def __init__(self, message: str = "Invalid request", data: Any | None = None) -> None:
        super().__init__(message, INVALID_REQUEST, data)


class MethodNotFoundError(ADPError):
    """The method does not exist or is not available."""

    def __init__(self, message: str = "Method not found", data: Any | None = None) -> None:
        super().__init__(message, METHOD_NOT_FOUND, data)


class InvalidParamsError(ADPError):
    """Invalid method parameter(s)."""

    def __init__(self, message: str = "Invalid params", data: Any | None = None) -> None:
        super().__init__(message, INVALID_PARAMS, data)


class InternalError(ADPError):
    """Internal JSON-RPC error."""

    def __init__(self, message: str = "Internal error", data: Any | None = None) -> None:
        super().__init__(message, INTERNAL_ERROR, data)


class ResourceNotFoundError(ADPError):
    """The requested resource was not found."""

    def __init__(self, message: str = "Resource not found", data: Any | None = None) -> None:
        super().__init__(message, RESOURCE_NOT_FOUND, data)


class ValidationFailedError(ADPError):
    """Intent validation failed."""

    def __init__(self, message: str = "Validation failed", data: Any | None = None) -> None:
        super().__init__(message, VALIDATION_FAILED, data)


class UnauthorizedError(ADPError):
    """The request is not authorized."""

    def __init__(self, message: str = "Unauthorized", data: Any | None = None) -> None:
        super().__init__(message, UNAUTHORIZED, data)


class ExecutionFailedError(ADPError):
    """Intent execution failed."""

    def __init__(self, message: str = "Execution failed", data: Any | None = None) -> None:
        super().__init__(message, EXECUTION_FAILED, data)
