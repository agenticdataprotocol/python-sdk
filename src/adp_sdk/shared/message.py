"""
Message serialization and deserialization utilities.

This module provides utilities for working with JSON-RPC messages in the ADP protocol.
"""

import json
from typing import Any

from pydantic import ValidationError

from adp_sdk.types import (
    JSONRPCError,
    JSONRPCErrorResponse,
    JSONRPCRequest,
    JSONRPCResultResponse,
    RequestId,
)

from .exceptions import ADPError, ParseError


def serialize_message(message: JSONRPCRequest | JSONRPCResultResponse | JSONRPCErrorResponse) -> str:
    """Serialize a JSON-RPC message to a JSON string.

    Args:
        message: The JSON-RPC message to serialize.

    Returns:
        A JSON string representation of the message.
    """
    return message.model_dump_json(by_alias=True, exclude_none=True)


def deserialize_request(data: str | bytes) -> JSONRPCRequest:
    """Deserialize a JSON string to a JSON-RPC request.

    Args:
        data: The JSON string or bytes to deserialize.

    Returns:
        A JSONRPCRequest object.

    Raises:
        ParseError: If the JSON is invalid.
        InvalidRequestError: If the request structure is invalid.
    """
    try:
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        return JSONRPCRequest.model_validate_json(data)
    except json.JSONDecodeError as e:
        raise ParseError(f"Invalid JSON: {e}") from e
    except ValidationError as e:
        raise ParseError(f"Invalid request structure: {e}") from e


def deserialize_json(data: str | bytes) -> dict[str, Any]:
    """Deserialize a JSON string to a dictionary.

    Args:
        data: The JSON string or bytes to deserialize.

    Returns:
        A dictionary representation of the JSON.

    Raises:
        ParseError: If the JSON is invalid.
    """
    try:
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        return json.loads(data)
    except json.JSONDecodeError as e:
        raise ParseError(f"Invalid JSON: {e}") from e


def create_result_response(request_id: RequestId, result: dict[str, Any]) -> JSONRPCResultResponse:
    """Create a successful JSON-RPC response.

    Args:
        request_id: The ID from the original request.
        result: The result data.

    Returns:
        A JSONRPCResultResponse object.
    """
    return JSONRPCResultResponse(id=request_id, result=result)


def create_error_response(
    request_id: RequestId | None,
    error: ADPError | JSONRPCError,
) -> JSONRPCErrorResponse:
    """Create an error JSON-RPC response.

    Args:
        request_id: The ID from the original request (None if parse error).
        error: The error object.

    Returns:
        A JSONRPCErrorResponse object.
    """
    if isinstance(error, ADPError):
        json_error = JSONRPCError(code=error.code, message=error.message, data=error.data)
    else:
        json_error = error

    return JSONRPCErrorResponse(id=request_id, error=json_error)


def create_error_from_exception(
    request_id: RequestId | None,
    code: int,
    message: str,
    data: Any | None = None,
) -> JSONRPCErrorResponse:
    """Create an error JSON-RPC response from exception details.

    Args:
        request_id: The ID from the original request (None if parse error).
        code: The error code.
        message: The error message.
        data: Additional error data.

    Returns:
        A JSONRPCErrorResponse object.
    """
    return JSONRPCErrorResponse(
        id=request_id,
        error=JSONRPCError(code=code, message=message, data=data),
    )
