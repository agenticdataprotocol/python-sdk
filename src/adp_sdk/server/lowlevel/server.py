"""
Low-level ADP server implementation.

This module provides a low-level server that gives full control over
message handling and routing.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import ValidationError

from adp_sdk.shared import (
    ADPError,
    InternalError,
    InvalidParamsError,
    MethodNotFoundError,
    ParseError,
    create_error_response,
    create_result_response,
    deserialize_json,
    serialize_message,
)
from adp_sdk.types import (
    LATEST_PROTOCOL_VERSION,
    DescribeRequestParams,
    DescribeResult,
    DiscoverRequestParams,
    DiscoverResult,
    EmptyResult,
    ExecuteRequestParams,
    ExecuteResult,
    Implementation,
    InitializeRequestParams,
    InitializeResult,
    RequestParams,
    ServerCapabilities,
    ValidateRequestParams,
    ValidateResult,
)

logger = logging.getLogger(__name__)


# ADP method names
METHOD_INITIALIZE = "adp.initialize"
METHOD_PING = "adp.ping"
METHOD_DISCOVER = "adp.discover"
METHOD_DESCRIBE = "adp.describe"
METHOD_VALIDATE = "adp.validate"
METHOD_EXECUTE = "adp.execute"

# Handler type aliases
InitializeHandler = Callable[[InitializeRequestParams], Awaitable[InitializeResult]]
PingHandler = Callable[[RequestParams], Awaitable[EmptyResult]]
DiscoverHandler = Callable[[DiscoverRequestParams], Awaitable[DiscoverResult]]
DescribeHandler = Callable[[DescribeRequestParams], Awaitable[DescribeResult]]
ValidateHandler = Callable[[ValidateRequestParams], Awaitable[ValidateResult]]
ExecuteHandler = Callable[[ExecuteRequestParams], Awaitable[ExecuteResult]]


class LowLevelServer:
    """Low-level ADP server implementation.

    This server provides direct access to message handling and routing,
    giving full control over the protocol implementation.
    """

    def __init__(
        self,
        name: str,
        version: str = "0.1.0",
        capabilities: ServerCapabilities | None = None,
        instructions: str | None = None,
    ) -> None:
        """Initialize the low-level server.

        Args:
            name: Name of the server.
            version: Version of the server.
            capabilities: Server capabilities to advertise.
            instructions: Instructions for using the server.
        """
        self._name = name
        self._version = version
        self._capabilities = capabilities or ServerCapabilities()
        self._instructions = instructions
        self._initialized = False
        self._init_lock = asyncio.Lock()

        # Handler registry
        self._handlers: dict[str, Callable[..., Awaitable[Any]]] = {}

        # Register default initialize and ping handlers
        self._handlers[METHOD_INITIALIZE] = self._default_initialize_handler
        self._handlers[METHOD_PING] = self._default_ping_handler

    @property
    def name(self) -> str:
        """Get the server name."""
        return self._name

    @property
    def version(self) -> str:
        """Get the server version."""
        return self._version

    @property
    def initialized(self) -> bool:
        """Check if the server has been initialized."""
        return self._initialized

    def set_initialize_handler(self, handler: InitializeHandler) -> None:
        """Set a custom initialize handler."""
        self._handlers[METHOD_INITIALIZE] = handler

    def set_ping_handler(self, handler: PingHandler) -> None:
        """Set a custom ping handler."""
        self._handlers[METHOD_PING] = handler

    def set_discover_handler(self, handler: DiscoverHandler) -> None:
        """Set the discover handler."""
        self._handlers[METHOD_DISCOVER] = handler

    def set_describe_handler(self, handler: DescribeHandler) -> None:
        """Set the describe handler."""
        self._handlers[METHOD_DESCRIBE] = handler

    def set_validate_handler(self, handler: ValidateHandler) -> None:
        """Set the validate handler."""
        self._handlers[METHOD_VALIDATE] = handler

    def set_execute_handler(self, handler: ExecuteHandler) -> None:
        """Set the execute handler."""
        self._handlers[METHOD_EXECUTE] = handler

    async def _default_initialize_handler(self, params: InitializeRequestParams) -> InitializeResult:
        """Default handler for adp.initialize."""
        async with self._init_lock:
            if self._initialized:
                logger.warning("Server already initialized, re-initializing")
            self._initialized = True
        return InitializeResult(
            protocol_version=LATEST_PROTOCOL_VERSION,
            capabilities=self._capabilities,
            server_info=Implementation(name=self._name, version=self._version),
            instructions=self._instructions,
        )

    async def _default_ping_handler(self, params: RequestParams) -> EmptyResult:
        """Default handler for adp.ping."""
        return EmptyResult()

    def _parse_params(self, method: str, params: dict[str, Any] | None) -> Any:
        """Parse and validate request parameters.

        Args:
            method: The JSON-RPC method name.
            params: The raw parameters dictionary.

        Returns:
            The validated parameters object.

        Raises:
            InvalidParamsError: If parameters are invalid.
        """
        params = params or {}

        try:
            if method == METHOD_INITIALIZE:
                return InitializeRequestParams.model_validate(params)
            elif method == METHOD_PING:
                return RequestParams.model_validate(params)
            elif method == METHOD_DISCOVER:
                return DiscoverRequestParams.model_validate(params)
            elif method == METHOD_DESCRIBE:
                return DescribeRequestParams.model_validate(params)
            elif method == METHOD_VALIDATE:
                return ValidateRequestParams.model_validate(params)
            elif method == METHOD_EXECUTE:
                return ExecuteRequestParams.model_validate(params)
            else:
                return params
        except ValidationError:
            # Don't leak internal validation details in error messages
            raise InvalidParamsError("Invalid parameters for request") from None

    async def handle_message(self, message: str) -> str | None:
        """Handle an incoming JSON-RPC message.

        Args:
            message: The raw JSON-RPC message string.

        Returns:
            The JSON-RPC response string, or None for notifications.
        """
        request_id = None

        try:
            # Parse the JSON
            try:
                data = deserialize_json(message)
            except ParseError as e:
                return serialize_message(create_error_response(None, e))

            # Validate basic JSON-RPC structure
            request_id = data.get("id")
            method = data.get("method")

            if not method:
                raise ParseError("Missing 'method' field")

            # Check if handler exists
            handler = self._handlers.get(method)
            if handler is None:
                raise MethodNotFoundError(f"Method not found: {method}")

            # Check initialization (allow initialize and ping without init)
            async with self._init_lock:
                if not self._initialized and method not in (METHOD_INITIALIZE, METHOD_PING):
                    raise InvalidParamsError("Server not initialized. Call adp.initialize first.")

            # Parse and validate parameters
            params = self._parse_params(method, data.get("params"))

            # Call the handler
            result = await handler(params)

            # Serialize the response
            result_dict = result.model_dump(by_alias=True, exclude_none=True)
            return serialize_message(create_result_response(request_id, result_dict))

        except ADPError as e:
            logger.error(f"ADP error: {e}")
            return serialize_message(create_error_response(request_id, e))
        except Exception as e:
            logger.exception(f"Unexpected error: {e}")
            # Don't leak internal error details in response
            error = InternalError("Internal server error")
            return serialize_message(create_error_response(request_id, error))

    async def run_stdio(self) -> None:
        """Run the server using stdio transport."""
        from .stdio import run_stdio_server

        await run_stdio_server(self.handle_message)

    async def run_http(
        self,
        host: str = "127.0.0.1",
        port: int = 8000,
        path: str = "/",
        cors_origins: list[str] | None = None,
    ) -> None:
        """Run the server using Streamable HTTP transport.

        Args:
            host: The host address to bind to.
            port: The port to bind to.
            path: The URL path for the JSON-RPC endpoint.
            cors_origins: List of allowed CORS origins.
        """
        from .streamable_http import run_streamable_http_server

        await run_streamable_http_server(
            self.handle_message,
            host=host,
            port=port,
            path=path,
            cors_origins=cors_origins,
        )
