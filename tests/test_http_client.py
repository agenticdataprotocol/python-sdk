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

"""Tests for HttpClientTransport."""

import json
import unittest
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx

from adp_sdk import http_client
from adp_sdk.transports.http import HttpClientTransport

# -- Helpers -----------------------------------------------------------------

_VALID_REQUEST = '{"jsonrpc":"2.0","id":1,"method":"test"}'
_VALID_RESPONSE = '{"jsonrpc":"2.0","id":1,"result":{}}'


class _MockedHttpTransport(HttpClientTransport):
    """Subclass for testing that uses a mock httpx transport layer."""

    def __init__(
        self,
        mock_http: httpx.MockTransport,
        url: str = "http://test/adp",
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(url=url, headers=headers)
        self._mock_http = mock_http

    async def start(self) -> None:
        if self._client is not None:
            raise RuntimeError("Transport already started")
        self._client = httpx.AsyncClient(transport=self._mock_http)


def _fixed_mock_transport(
    status_code: int = 200,
    body: str = _VALID_RESPONSE,
) -> httpx.MockTransport:
    """Build an httpx MockTransport that returns a fixed response."""

    def _handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=status_code, text=body)

    return httpx.MockTransport(_handler)


def _make_transport(
    url: str = "http://test/adp",
    headers: dict[str, str] | None = None,
    mock_http: httpx.MockTransport | None = None,
) -> _MockedHttpTransport:
    """Build a testable transport with an injected mock HTTP layer."""
    return _MockedHttpTransport(
        mock_http=mock_http or _fixed_mock_transport(),
        url=url,
        headers=headers,
    )


# ============================================================================


class TestHttpClientTransportLifecycle(unittest.IsolatedAsyncioTestCase):
    """Lifecycle tests for HttpClientTransport."""

    @patch("adp_sdk.transports.http.client.httpx.AsyncClient")
    async def test_start_and_close(self, mock_cls: Any) -> None:
        """Test basic lifecycle: start and close."""
        mock_instance = AsyncMock()
        mock_cls.return_value = mock_instance
        transport = HttpClientTransport()
        await transport.start()
        await transport.close()
        mock_instance.aclose.assert_awaited_once()

    async def test_close_without_start(self) -> None:
        """Close without start should be a no-op."""
        transport = HttpClientTransport()
        await transport.close()

    @patch("adp_sdk.transports.http.client.httpx.AsyncClient")
    async def test_start_twice_raises(self, mock_cls: Any) -> None:
        """Starting an already-started transport should raise."""
        mock_cls.return_value = AsyncMock()
        transport = HttpClientTransport()
        await transport.start()
        try:
            with self.assertRaises(RuntimeError):
                await transport.start()
        finally:
            await transport.close()

    async def test_context_manager(self) -> None:
        """Test async context manager usage."""
        transport = _make_transport()
        async with transport as t:
            self.assertIs(t, transport)
            await t.write_message(_VALID_REQUEST)
            result = await t.read_message()
            self.assertEqual(result, _VALID_RESPONSE)

    async def test_read_before_start_raises(self) -> None:
        """Reading before start should raise."""
        transport = HttpClientTransport()
        with self.assertRaises(RuntimeError):
            await transport.read_message()

    async def test_write_before_start_raises(self) -> None:
        """Writing before start should raise."""
        transport = HttpClientTransport()
        with self.assertRaises(RuntimeError):
            await transport.write_message(_VALID_REQUEST)


# ============================================================================


class TestHttpClientTransportMessages(unittest.IsolatedAsyncioTestCase):
    """Message send/receive tests for HttpClientTransport."""

    async def test_write_and_read(self) -> None:
        """write_message followed by read_message returns the response."""
        transport = _make_transport()
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            result = await transport.read_message()
            self.assertEqual(result, _VALID_RESPONSE)

    async def test_read_without_write_raises(self) -> None:
        """read_message without prior write_message raises RuntimeError."""
        transport = _make_transport()
        async with transport:
            with self.assertRaises(RuntimeError):
                await transport.read_message()

    async def test_read_clears_buffer(self) -> None:
        """After read_message, the buffer is cleared; a second read raises."""
        transport = _make_transport()
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            first = await transport.read_message()
            self.assertIsNotNone(first)
            with self.assertRaises(RuntimeError):
                await transport.read_message()

    async def test_multiple_request_response_cycles(self) -> None:
        """Multiple write/read cycles work correctly."""
        counter = {"n": 0}

        def _handler(request: httpx.Request) -> httpx.Response:
            counter["n"] += 1
            body = json.dumps({"jsonrpc": "2.0", "id": counter["n"], "result": {}})
            return httpx.Response(200, text=body)

        transport = _make_transport(mock_http=httpx.MockTransport(_handler))
        async with transport:
            for i in range(1, 4):
                await transport.write_message(json.dumps({"jsonrpc": "2.0", "id": i, "method": "test"}))
                raw = await transport.read_message()
                self.assertIsNotNone(raw)
                data = json.loads(raw)  # type: ignore[arg-type]
                self.assertEqual(data["id"], i)

    async def test_request_sent_to_correct_url(self) -> None:
        """The POST request is sent to the configured URL."""
        captured_urls: list[str] = []

        def _handler(request: httpx.Request) -> httpx.Response:
            captured_urls.append(str(request.url))
            return httpx.Response(200, text=_VALID_RESPONSE)

        transport = _make_transport(
            url="http://myhost:9090/adp",
            mock_http=httpx.MockTransport(_handler),
        )
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            self.assertEqual(captured_urls, ["http://myhost:9090/adp"])

    async def test_content_type_header_set(self) -> None:
        """The Content-Type header is always set to application/json."""
        captured_headers: list[httpx.Headers] = []

        def _handler(request: httpx.Request) -> httpx.Response:
            captured_headers.append(request.headers)
            return httpx.Response(200, text=_VALID_RESPONSE)

        transport = _make_transport(mock_http=httpx.MockTransport(_handler))
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            self.assertEqual(captured_headers[0]["content-type"], "application/json")

    async def test_custom_headers_included(self) -> None:
        """Custom headers passed to the constructor are included in requests."""
        captured_headers: list[httpx.Headers] = []

        def _handler(request: httpx.Request) -> httpx.Response:
            captured_headers.append(request.headers)
            return httpx.Response(200, text=_VALID_RESPONSE)

        transport = _make_transport(
            headers={"X-Custom": "value123"},
            mock_http=httpx.MockTransport(_handler),
        )
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            self.assertEqual(captured_headers[0]["x-custom"], "value123")

    async def test_authorization_header(self) -> None:
        """Authorization header is sent when configured."""
        captured_headers: list[httpx.Headers] = []

        def _handler(request: httpx.Request) -> httpx.Response:
            captured_headers.append(request.headers)
            return httpx.Response(200, text=_VALID_RESPONSE)

        transport = _make_transport(
            headers={"Authorization": "Bearer token123"},
            mock_http=httpx.MockTransport(_handler),
        )
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            self.assertEqual(captured_headers[0]["authorization"], "Bearer token123")

    async def test_write_with_unread_response_raises(self) -> None:
        """write_message raises if the previous response has not been read."""
        transport = _make_transport()
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            with self.assertRaises(RuntimeError):
                await transport.write_message(_VALID_REQUEST)


# ============================================================================


class TestHttpClientTransportErrorResponses(unittest.IsolatedAsyncioTestCase):
    """Tests for handling HTTP error responses."""

    async def test_http_error_returns_body(self) -> None:
        """HTTP error responses still return the body for JSON-RPC error handling."""
        error_body = '{"jsonrpc":"2.0","error":{"code":-32600,"message":"Invalid Request"},"id":null}'
        transport = _make_transport(
            mock_http=_fixed_mock_transport(status_code=400, body=error_body),
        )
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            result = await transport.read_message()
            self.assertIsNotNone(result)
            data = json.loads(result)  # type: ignore[arg-type]
            self.assertEqual(data["error"]["code"], -32600)

    async def test_http_500_returns_body(self) -> None:
        """HTTP 500 responses return the body for JSON-RPC error handling."""
        error_body = '{"jsonrpc":"2.0","error":{"code":-32603,"message":"Internal error"},"id":null}'
        transport = _make_transport(
            mock_http=_fixed_mock_transport(status_code=500, body=error_body),
        )
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            result = await transport.read_message()
            self.assertIsNotNone(result)
            data = json.loads(result)  # type: ignore[arg-type]
            self.assertEqual(data["error"]["code"], -32603)

    async def test_http_415_returns_body(self) -> None:
        """HTTP 415 responses return the body for JSON-RPC error handling."""
        error_body = '{"jsonrpc":"2.0","error":{"code":-32700,"message":"Unsupported Media Type"},"id":null}'
        transport = _make_transport(
            mock_http=_fixed_mock_transport(status_code=415, body=error_body),
        )
        async with transport:
            await transport.write_message(_VALID_REQUEST)
            result = await transport.read_message()
            self.assertIsNotNone(result)
            data = json.loads(result)  # type: ignore[arg-type]
            self.assertEqual(data["error"]["code"], -32700)


# ============================================================================


class TestHttpClientConvenience(unittest.IsolatedAsyncioTestCase):
    """Tests for the http_client convenience context manager."""

    @patch("adp_sdk.ClientSession")
    async def test_authorization_conflicts_with_header_raises(self, mock_session_cls: Any) -> None:
        """authorization argument must not be combined with an Authorization header."""
        mock_session = AsyncMock()
        mock_session.__aenter__.return_value = mock_session
        mock_session.__aexit__.return_value = None
        mock_session_cls.return_value = mock_session

        with self.assertRaises(ValueError):
            async with http_client(
                headers={"authorization": "Bearer from-header"},
                authorization="Bearer from-argument",
            ):
                self.fail("http_client should reject conflicting authorization inputs")
