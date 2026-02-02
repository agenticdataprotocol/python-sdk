"""
stdio transport for ADP protocol.

This module implements the stdio transport for ADP servers,
allowing communication via standard input/output streams.
"""

import asyncio
import logging
import sys
from collections.abc import AsyncGenerator, Callable, Coroutine
from contextlib import asynccontextmanager
from typing import Any, TextIO

import anyio
from anyio.streams.text import TextReceiveStream

logger = logging.getLogger(__name__)


async def _read_line_async(stream: TextReceiveStream) -> str | None:
    """Read a line from an async text stream.

    Args:
        stream: The async text stream to read from.

    Returns:
        The line read, or None if EOF.
    """
    try:
        line = await stream.receive()
        return line.strip() if line else None
    except anyio.EndOfStream:
        return None


class StdioServerTransport:
    """stdio transport for ADP servers.

    This transport reads JSON-RPC messages from stdin (one per line)
    and writes responses to stdout.
    """

    def __init__(
        self,
        stdin: TextIO | None = None,
        stdout: TextIO | None = None,
    ) -> None:
        """Initialize the stdio transport.

        Args:
            stdin: Input stream (defaults to sys.stdin).
            stdout: Output stream (defaults to sys.stdout).
        """
        self._stdin = stdin or sys.stdin
        self._stdout = stdout or sys.stdout
        self._closed = False
        self._read_lock = asyncio.Lock()
        self._write_lock = asyncio.Lock()

    async def read_message(self) -> str | None:
        """Read a JSON-RPC message from stdin.

        Returns:
            The message as a string, or None if stdin is closed.
        """
        if self._closed:
            return None

        async with self._read_lock:
            try:
                line = await anyio.to_thread.run_sync(self._stdin.readline)
                if not line:
                    return None
                return line.strip()
            except Exception as e:
                logger.error(f"Error reading from stdin: {e}")
                return None

    async def write_message(self, message: str) -> None:
        """Write a JSON-RPC message to stdout.

        Args:
            message: The message to write.
        """
        if self._closed:
            return

        async with self._write_lock:
            try:
                await anyio.to_thread.run_sync(lambda: (self._stdout.write(message + "\n"), self._stdout.flush()))
            except Exception as e:
                logger.error(f"Error writing to stdout: {e}")

    async def close(self) -> None:
        """Close the transport."""
        self._closed = True


@asynccontextmanager
async def stdio_server(
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
) -> AsyncGenerator[StdioServerTransport, None]:
    """Context manager for stdio server transport.

    Args:
        stdin: Input stream (defaults to sys.stdin).
        stdout: Output stream (defaults to sys.stdout).

    Yields:
        The StdioServerTransport instance.
    """
    transport = StdioServerTransport(stdin, stdout)
    try:
        yield transport
    finally:
        await transport.close()


async def run_stdio_server(
    message_handler: Callable[[str], Coroutine[Any, Any, str | None]],
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
) -> None:
    """Run an ADP server using stdio transport.

    This function reads JSON-RPC messages from stdin, processes them using
    the provided handler, and writes responses to stdout.

    Args:
        message_handler: Async function that processes a message and returns a response.
        stdin: Input stream (defaults to sys.stdin).
        stdout: Output stream (defaults to sys.stdout).
    """
    async with stdio_server(stdin, stdout) as transport:
        logger.info("ADP server started on stdio")

        while True:
            message = await transport.read_message()
            if message is None:
                logger.info("stdin closed, shutting down")
                break

            if not message:
                continue

            logger.debug(f"Received message: {message[:100]}...")

            try:
                response = await message_handler(message)
                if response:
                    await transport.write_message(response)
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                # Error handling should be done in the message_handler
                # to return proper JSON-RPC error responses
