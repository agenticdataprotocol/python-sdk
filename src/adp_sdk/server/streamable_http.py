"""
Streamable HTTP transport for ADP protocol.

This module implements the Streamable HTTP transport for ADP servers,
allowing communication via HTTP POST requests with optional SSE streaming.
"""

import json
import logging
from collections.abc import Callable, Coroutine
from typing import Any

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

logger = logging.getLogger(__name__)

# Maximum request body size (1MB)
MAX_BODY_SIZE = 1024 * 1024


class StreamableHTTPTransport:
    """Streamable HTTP transport for ADP servers.

    This transport handles HTTP POST requests containing JSON-RPC messages
    and returns JSON-RPC responses.
    """

    def __init__(
        self,
        message_handler: Callable[[str], Coroutine[Any, Any, str | None]],
        path: str = "/",
        cors_origins: list[str] | None = None,
        max_body_size: int = MAX_BODY_SIZE,
    ) -> None:
        """Initialize the Streamable HTTP transport.

        Args:
            message_handler: Async function that processes a message and returns a response.
            path: The URL path for the JSON-RPC endpoint.
            cors_origins: List of allowed CORS origins. If None, CORS is disabled.
            max_body_size: Maximum allowed request body size in bytes.
        """
        self._message_handler = message_handler
        self._path = path
        self._cors_origins = cors_origins or []
        self._max_body_size = max_body_size

    async def handle_request(self, request: Request) -> Response:
        """Handle an incoming HTTP request.

        Args:
            request: The Starlette request object.

        Returns:
            A Starlette Response object.
        """
        if request.method != "POST":
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "error": {"code": -32600, "message": "Only POST method is allowed"},
                    "id": None,
                },
                status_code=405,
            )

        # Check content-length header for early rejection
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > self._max_body_size:
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "error": {"code": -32600, "message": "Request body too large"},
                    "id": None,
                },
                status_code=413,
            )

        try:
            body = await request.body()
            # Double-check actual body size
            if len(body) > self._max_body_size:
                return JSONResponse(
                    {
                        "jsonrpc": "2.0",
                        "error": {"code": -32600, "message": "Request body too large"},
                        "id": None,
                    },
                    status_code=413,
                )
            message = body.decode("utf-8")
        except Exception:
            logger.error("Error reading request body")
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "error": {"code": -32700, "message": "Parse error"},
                    "id": None,
                },
                status_code=400,
            )

        if not message:
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "error": {"code": -32600, "message": "Empty request body"},
                    "id": None,
                },
                status_code=400,
            )

        logger.debug(f"Received HTTP message: {message[:100]}...")

        try:
            response = await self._message_handler(message)
            if response:
                return JSONResponse(
                    json.loads(response),
                    status_code=200,
                    media_type="application/json",
                )
            else:
                return Response(status_code=204)
        except Exception:
            logger.exception("Error processing message")
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "error": {"code": -32603, "message": "Internal server error"},
                    "id": None,
                },
                status_code=500,
            )

    def create_app(self) -> Starlette:
        """Create a Starlette application for this transport.

        Returns:
            A configured Starlette application.
        """
        routes = [
            Route(self._path, self.handle_request, methods=["POST", "OPTIONS"]),
        ]

        middleware = []
        if self._cors_origins:
            middleware.append(
                Middleware(
                    CORSMiddleware,
                    allow_origins=self._cors_origins,
                    allow_credentials=True,
                    allow_methods=["POST", "OPTIONS"],
                    allow_headers=["*"],
                )
            )

        return Starlette(routes=routes, middleware=middleware)


def create_streamable_http_app(
    message_handler: Callable[[str], Coroutine[Any, Any, str | None]],
    path: str = "/",
    cors_origins: list[str] | None = None,
    max_body_size: int = MAX_BODY_SIZE,
) -> Starlette:
    """Create a Starlette application for Streamable HTTP transport.

    Args:
        message_handler: Async function that processes a message and returns a response.
        path: The URL path for the JSON-RPC endpoint.
        cors_origins: List of allowed CORS origins. If None, CORS is disabled.
        max_body_size: Maximum allowed request body size in bytes.

    Returns:
        A configured Starlette application.
    """
    transport = StreamableHTTPTransport(message_handler, path, cors_origins, max_body_size)
    return transport.create_app()


async def run_streamable_http_server(
    message_handler: Callable[[str], Coroutine[Any, Any, str | None]],
    host: str = "127.0.0.1",
    port: int = 8000,
    path: str = "/",
    cors_origins: list[str] | None = None,
) -> None:
    """Run an ADP server using Streamable HTTP transport.

    Args:
        message_handler: Async function that processes a message and returns a response.
        host: The host address to bind to.
        port: The port to bind to.
        path: The URL path for the JSON-RPC endpoint.
        cors_origins: List of allowed CORS origins. If None, CORS is disabled.
    """
    import uvicorn

    app = create_streamable_http_app(message_handler, path, cors_origins)
    logger.info(f"ADP server starting on http://{host}:{port}{path}")

    config = uvicorn.Config(app, host=host, port=port, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()
