"""
Server session management for ADP protocol.

This module provides session management for ADP servers.
"""

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class ServerSessionState:
    """State of an ADP server session."""

    initialized: bool = False
    protocol_version: str | None = None
    client_info: dict[str, Any] | None = None
    capabilities: dict[str, Any] = field(default_factory=dict)


class ServerSession:
    """Manages the state of an ADP server session.

    This class tracks the state of a single client connection,
    including initialization status and negotiated capabilities.
    """

    def __init__(self) -> None:
        self._state = ServerSessionState()

    @property
    def state(self) -> ServerSessionState:
        """Get the current session state."""
        return self._state

    @property
    def initialized(self) -> bool:
        """Check if the session has been initialized."""
        return self._state.initialized

    @property
    def protocol_version(self) -> str | None:
        """Get the negotiated protocol version."""
        return self._state.protocol_version

    @property
    def client_info(self) -> dict[str, Any] | None:
        """Get information about the connected client."""
        return self._state.client_info

    def mark_initialized(
        self,
        protocol_version: str,
        client_info: dict[str, Any],
        capabilities: dict[str, Any],
    ) -> None:
        """Mark the session as initialized.

        Args:
            protocol_version: The negotiated protocol version.
            client_info: Information about the client.
            capabilities: The negotiated capabilities.
        """
        self._state.initialized = True
        self._state.protocol_version = protocol_version
        self._state.client_info = client_info
        self._state.capabilities = capabilities
        logger.debug(f"Session initialized with protocol version: {protocol_version}")

    def reset(self) -> None:
        """Reset the session state."""
        self._state = ServerSessionState()
        logger.debug("Session state reset")
