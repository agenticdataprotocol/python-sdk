"""
Shared utilities for the ADP SDK.

This module re-exports shared utilities for convenient access.
"""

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
)
from .message import (
    create_error_from_exception,
    create_error_response,
    create_result_response,
    deserialize_json,
    deserialize_request,
    serialize_message,
)
from .session import (
    BaseSession,
    DescribeHandler,
    DiscoverHandler,
    ExecuteHandler,
    InitializeHandler,
    PingHandler,
    SessionState,
    ValidateHandler,
)

__all__ = [
    # Exceptions
    "ADPError",
    "ParseError",
    "InvalidRequestError",
    "MethodNotFoundError",
    "InvalidParamsError",
    "InternalError",
    "ResourceNotFoundError",
    "ValidationFailedError",
    "UnauthorizedError",
    "ExecutionFailedError",
    # Message utilities
    "serialize_message",
    "deserialize_request",
    "deserialize_json",
    "create_result_response",
    "create_error_response",
    "create_error_from_exception",
    # Session
    "BaseSession",
    "SessionState",
    "InitializeHandler",
    "PingHandler",
    "DiscoverHandler",
    "DescribeHandler",
    "ValidateHandler",
    "ExecuteHandler",
]
