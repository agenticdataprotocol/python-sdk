"""
Base session handling for ADP protocol.

This module provides the base session class for managing ADP protocol sessions.
"""

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from adp_sdk.types import (
    DescribeRequestParams,
    DescribeResult,
    DiscoverRequestParams,
    DiscoverResult,
    EmptyResult,
    ExecuteRequestParams,
    ExecuteResult,
    InitializeRequestParams,
    InitializeResult,
    RequestParams,
    ValidateRequestParams,
    ValidateResult,
)

logger = logging.getLogger(__name__)


# Type aliases for handlers
InitializeHandler = Callable[[InitializeRequestParams], Awaitable[InitializeResult]]
PingHandler = Callable[[RequestParams], Awaitable[EmptyResult]]
DiscoverHandler = Callable[[DiscoverRequestParams], Awaitable[DiscoverResult]]
DescribeHandler = Callable[[DescribeRequestParams], Awaitable[DescribeResult]]
ValidateHandler = Callable[[ValidateRequestParams], Awaitable[ValidateResult]]
ExecuteHandler = Callable[[ExecuteRequestParams], Awaitable[ExecuteResult]]


@dataclass
class SessionState:
    """State of an ADP session."""

    initialized: bool = False
    protocol_version: str | None = None
    client_info: dict[str, Any] | None = None
    server_info: dict[str, Any] | None = None
    capabilities: dict[str, Any] = field(default_factory=dict)


class BaseSession:
    """Base class for ADP protocol sessions.

    This class manages the state of an ADP session and routes messages
    to the appropriate handlers.
    """

    def __init__(self) -> None:
        self._state = SessionState()
        self._handlers: dict[str, Callable[..., Awaitable[Any]]] = {}

    @property
    def state(self) -> SessionState:
        """Get the current session state."""
        return self._state

    @property
    def initialized(self) -> bool:
        """Check if the session has been initialized."""
        return self._state.initialized

    def register_handler(self, method: str, handler: Callable[..., Awaitable[Any]]) -> None:
        """Register a handler for a specific method.

        Args:
            method: The JSON-RPC method name (e.g., 'adp.discover').
            handler: The async handler function.
        """
        self._handlers[method] = handler

    def get_handler(self, method: str) -> Callable[..., Awaitable[Any]] | None:
        """Get the handler for a specific method.

        Args:
            method: The JSON-RPC method name.

        Returns:
            The handler function if registered, None otherwise.
        """
        return self._handlers.get(method)

    def mark_initialized(
        self,
        protocol_version: str,
        client_info: dict[str, Any],
        server_info: dict[str, Any],
        capabilities: dict[str, Any],
    ) -> None:
        """Mark the session as initialized.

        Args:
            protocol_version: The negotiated protocol version.
            client_info: Information about the client.
            server_info: Information about the server.
            capabilities: The negotiated capabilities.
        """
        self._state.initialized = True
        self._state.protocol_version = protocol_version
        self._state.client_info = client_info
        self._state.server_info = server_info
        self._state.capabilities = capabilities
        logger.debug(f"Session initialized with protocol version: {protocol_version}")

    def reset(self) -> None:
        """Reset the session state."""
        self._state = SessionState()
        logger.debug("Session state reset")
