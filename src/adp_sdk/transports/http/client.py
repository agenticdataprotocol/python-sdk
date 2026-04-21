# Copyright 2026 Datastrato, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""HTTP transport for ADP clients.

Communicates with an ADP server over HTTP by sending JSON-RPC
requests via ``POST`` and reading the response body.
"""

import logging

import httpx

from adp_sdk.transports.base import Transport

logger = logging.getLogger(__name__)

_DEFAULT_URL = "http://127.0.0.1:8000/adp"


class HttpClientTransport(Transport):
    """HTTP transport that communicates with an ADP server via POST.

    Each ``write_message`` / ``read_message`` pair corresponds to a single
    HTTP request-response cycle.  ``write_message`` sends the JSON-RPC
    request and buffers the response; ``read_message`` returns it.

    Usage::

        transport = HttpClientTransport("http://localhost:8000/adp")
        async with transport:
            await transport.write_message('{"jsonrpc":"2.0",...}')
            response = await transport.read_message()
    """

    def __init__(
        self,
        url: str = _DEFAULT_URL,
        headers: dict[str, str] | None = None,
    ) -> None:
        self._url = url
        self._headers = dict(headers) if headers else {}
        self._client: httpx.AsyncClient | None = None
        self._pending_response: str | None = None

    async def start(self) -> None:
        """Create the underlying HTTP client.

        Raises:
            RuntimeError: If the transport is already started.
        """
        if self._client is not None:
            raise RuntimeError("Transport already started")

        self._client = httpx.AsyncClient()
        logger.info("HTTP client transport started (url=%s)", self._url)

    async def read_message(self) -> str | None:
        """Return the buffered response from the last ``write_message`` call.

        Returns:
            The response body string.

        Raises:
            RuntimeError: If the transport is not started.
            RuntimeError: If called without a preceding ``write_message`` call.
        """
        if self._client is None:
            raise RuntimeError("Transport not started; call start() first")

        if self._pending_response is None:
            raise RuntimeError("No pending response; call write_message() first")

        response = self._pending_response
        self._pending_response = None
        return response

    async def write_message(self, message: str) -> None:
        """Send a JSON-RPC request via HTTP POST and buffer the response.

        The response body is stored internally and will be returned by the
        next ``read_message`` call.

        Args:
            message: The JSON-RPC request string to send.

        Raises:
            RuntimeError: If the transport is not started.
            RuntimeError: If the previous response has not been read yet.
            httpx.ConnectError: If the server is unreachable.
        """
        if self._client is None:
            raise RuntimeError("Transport not started; call start() first")
        if self._pending_response is not None:
            raise RuntimeError("Previous response not read; call read_message() before write_message() again")

        headers = {**self._headers, "Content-Type": "application/json"}
        response = await self._client.post(self._url, content=message, headers=headers)

        self._pending_response = response.text
        logger.debug("HTTP %s %s -> %d", "POST", self._url, response.status_code)

    async def close(self) -> None:
        """Close the HTTP client and release resources."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None
            self._pending_response = None
            logger.info("HTTP client transport closed")
