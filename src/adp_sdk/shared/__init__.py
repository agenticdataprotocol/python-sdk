"""Shared utilities for the ADP SDK."""

from .exceptions import (
    ADPError,
    ExecutionFailedError,
    InternalError,
    InvalidParamsError,
    InvalidRequestError,
    MethodNotFoundError,
    ParseError,
    ResourceNotFoundError,
    UnauthorizedError,
    ValidationFailedError,
    get_exception_for_error_code,
)
from .message import (
    create_error_from_exception,
    create_error_response,
    create_result_response,
    deserialize_json,
    deserialize_request,
    serialize_message,
)

__all__ = [
    # Exceptions
    "ADPError",
    "ExecutionFailedError",
    "InternalError",
    "InvalidParamsError",
    "InvalidRequestError",
    "MethodNotFoundError",
    "ParseError",
    "ResourceNotFoundError",
    "UnauthorizedError",
    "ValidationFailedError",
    "get_exception_for_error_code",
    # Message utilities
    "create_error_from_exception",
    "create_error_response",
    "create_result_response",
    "deserialize_json",
    "deserialize_request",
    "serialize_message",
]
