"""
High-level ADP server implementation.

This module provides a high-level server with a decorator-based API
for defining handlers, similar to Flask or FastAPI.
"""

import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any, TypeVar

from adp_sdk.server.lowlevel import LowLevelServer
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
    ServerCapabilities,
    ValidateRequestParams,
    ValidateResult,
)

logger = logging.getLogger(__name__)

T = TypeVar("T")


class ADPServer:
    """High-level ADP server with decorator-based API.

    This server provides a convenient decorator-based API for defining
    request handlers, similar to Flask or FastAPI.

    Example:
        ```python
        server = ADPServer("my-server")

        @server.discover_handler
        async def handle_discover(params):
            return DiscoverResult(resources=[...])

        @server.execute_handler
        async def handle_execute(params):
            return ExecuteResult(results=[...])

        server.run(transport="stdio")
        ```
    """

    def __init__(
        self,
        name: str,
        version: str = "0.1.0",
        capabilities: ServerCapabilities | None = None,
        instructions: str | None = None,
        lifespan: Callable[["ADPServer"], AsyncIterator[Any]] | None = None,
    ) -> None:
        """Initialize the ADP server.

        Args:
            name: Name of the server.
            version: Version of the server.
            capabilities: Server capabilities to advertise.
            instructions: Instructions for using the server.
            lifespan: Optional async context manager for server lifecycle.
        """
        self._low_level = LowLevelServer(
            name=name,
            version=version,
            capabilities=capabilities,
            instructions=instructions,
        )
        self._lifespan = lifespan
        self._lifespan_context: Any = None

    @property
    def name(self) -> str:
        """Get the server name."""
        return self._low_level.name

    @property
    def version(self) -> str:
        """Get the server version."""
        return self._low_level.version

    # Decorator-style handler registration

    def initialize_handler(
        self,
        func: Callable[[InitializeRequestParams], Awaitable[InitializeResult]],
    ) -> Callable[[InitializeRequestParams], Awaitable[InitializeResult]]:
        """Decorator to register an initialize handler.

        Example:
            ```python
            @server.initialize_handler
            async def handle_initialize(params):
                return InitializeResult(...)
            ```
        """
        self._low_level.set_initialize_handler(func)
        return func

    def ping_handler(
        self,
        func: Callable[[RequestParams], Awaitable[EmptyResult]],
    ) -> Callable[[RequestParams], Awaitable[EmptyResult]]:
        """Decorator to register a ping handler."""
        self._low_level.set_ping_handler(func)
        return func

    def discover_handler(
        self,
        func: Callable[[DiscoverRequestParams], Awaitable[DiscoverResult]],
    ) -> Callable[[DiscoverRequestParams], Awaitable[DiscoverResult]]:
        """Decorator to register a discover handler.

        Example:
            ```python
            @server.discover_handler
            async def handle_discover(params):
                return DiscoverResult(resources=[...])
            ```
        """
        self._low_level.set_discover_handler(func)
        return func

    def describe_handler(
        self,
        func: Callable[[DescribeRequestParams], Awaitable[DescribeResult]],
    ) -> Callable[[DescribeRequestParams], Awaitable[DescribeResult]]:
        """Decorator to register a describe handler.

        Example:
            ```python
            @server.describe_handler
            async def handle_describe(params):
                return DescribeResult(...)
            ```
        """
        self._low_level.set_describe_handler(func)
        return func

    def validate_handler(
        self,
        func: Callable[[ValidateRequestParams], Awaitable[ValidateResult]],
    ) -> Callable[[ValidateRequestParams], Awaitable[ValidateResult]]:
        """Decorator to register a validate handler.

        Example:
            ```python
            @server.validate_handler
            async def handle_validate(params):
                return ValidateResult(valid=True)
            ```
        """
        self._low_level.set_validate_handler(func)
        return func

    def execute_handler(
        self,
        func: Callable[[ExecuteRequestParams], Awaitable[ExecuteResult]],
    ) -> Callable[[ExecuteRequestParams], Awaitable[ExecuteResult]]:
        """Decorator to register an execute handler.

        Example:
            ```python
            @server.execute_handler
            async def handle_execute(params):
                return ExecuteResult(results=[...])
            ```
        """
        self._low_level.set_execute_handler(func)
        return func

    # Programmatic handler registration (alternative to decorators)

    def set_discover_handler(
        self,
        handler: Callable[[DiscoverRequestParams], Awaitable[DiscoverResult]],
    ) -> None:
        """Set the discover handler programmatically."""
        self._low_level.set_discover_handler(handler)

    def set_describe_handler(
        self,
        handler: Callable[[DescribeRequestParams], Awaitable[DescribeResult]],
    ) -> None:
        """Set the describe handler programmatically."""
        self._low_level.set_describe_handler(handler)

    def set_validate_handler(
        self,
        handler: Callable[[ValidateRequestParams], Awaitable[ValidateResult]],
    ) -> None:
        """Set the validate handler programmatically."""
        self._low_level.set_validate_handler(handler)

    def set_execute_handler(
        self,
        handler: Callable[[ExecuteRequestParams], Awaitable[ExecuteResult]],
    ) -> None:
        """Set the execute handler programmatically."""
        self._low_level.set_execute_handler(handler)

    async def handle_message(self, message: str) -> str | None:
        """Handle an incoming JSON-RPC message.

        Args:
            message: The raw JSON-RPC message string.

        Returns:
            The JSON-RPC response string, or None for notifications.
        """
        return await self._low_level.handle_message(message)

    @asynccontextmanager
    async def _manage_lifespan(self) -> AsyncIterator[None]:
        """Manage the server lifespan."""
        if self._lifespan:
            async with self._lifespan(self) as context:
                self._lifespan_context = context
                yield
        else:
            yield

    def run(
        self,
        transport: str = "stdio",
        host: str = "127.0.0.1",
        port: int = 8000,
        path: str = "/",
        cors_origins: list[str] | None = None,
    ) -> None:
        """Run the server with the specified transport.

        Args:
            transport: Transport type ("stdio" or "streamable-http").
            host: Host address for HTTP transport.
            port: Port for HTTP transport.
            path: URL path for HTTP transport.
            cors_origins: CORS origins for HTTP transport.
        """
        asyncio.run(self.run_async(transport, host, port, path, cors_origins))

    async def run_async(
        self,
        transport: str = "stdio",
        host: str = "127.0.0.1",
        port: int = 8000,
        path: str = "/",
        cors_origins: list[str] | None = None,
    ) -> None:
        """Run the server asynchronously with the specified transport.

        Args:
            transport: Transport type ("stdio" or "streamable-http").
            host: Host address for HTTP transport.
            port: Port for HTTP transport.
            path: URL path for HTTP transport.
            cors_origins: CORS origins for HTTP transport.
        """
        async with self._manage_lifespan():
            if transport == "stdio":
                await self._low_level.run_stdio()
            elif transport == "streamable-http":
                await self._low_level.run_http(host, port, path, cors_origins)
            else:
                raise ValueError(f"Unknown transport: {transport}")
