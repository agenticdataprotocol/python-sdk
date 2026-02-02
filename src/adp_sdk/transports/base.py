"""
Base transport classes for ADP protocol.

This module defines the abstract base classes for ADP transports.
"""

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager


class Transport(ABC):
    """Abstract base class for ADP transports.

    A transport handles the low-level communication between client and server,
    abstracting away the details of how messages are sent and received.
    """

    @abstractmethod
    async def read_message(self) -> str | None:
        """Read a message from the transport.

        Returns:
            The message as a string, or None if the transport is closed.
        """
        ...

    @abstractmethod
    async def write_message(self, message: str) -> None:
        """Write a message to the transport.

        Args:
            message: The message to write.
        """
        ...

    @abstractmethod
    async def close(self) -> None:
        """Close the transport."""
        ...


class ReadTransport(ABC):
    """Abstract base class for read-only transports."""

    @abstractmethod
    async def read_message(self) -> str | None:
        """Read a message from the transport.

        Returns:
            The message as a string, or None if the transport is closed.
        """
        ...


class WriteTransport(ABC):
    """Abstract base class for write-only transports."""

    @abstractmethod
    async def write_message(self, message: str) -> None:
        """Write a message to the transport.

        Args:
            message: The message to write.
        """
        ...


class TransportPair:
    """A pair of read and write transports."""

    def __init__(self, read: ReadTransport, write: WriteTransport) -> None:
        self.read = read
        self.write = write


@asynccontextmanager
async def null_transport_context() -> AsyncGenerator[TransportPair, None]:
    """A null transport context for testing purposes."""

    class NullReadTransport(ReadTransport):
        async def read_message(self) -> str | None:
            return None

    class NullWriteTransport(WriteTransport):
        async def write_message(self, message: str) -> None:
            pass

    yield TransportPair(NullReadTransport(), NullWriteTransport())
