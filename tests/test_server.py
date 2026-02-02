"""Tests for ADP server implementations."""

import pytest

from adp_sdk import (
    ADPServer,
    DiscoverResult,
    ExecuteResult,
    Resource,
)


class TestADPServer:
    """Tests for ADPServer."""

    def test_create_server(self):
        """Test creating an ADPServer."""
        server = ADPServer("test-server", version="1.0.0")
        assert server.name == "test-server"
        assert server.version == "1.0.0"

    def test_discover_handler_decorator(self):
        """Test registering a discover handler with decorator."""
        server = ADPServer("test-server")

        @server.discover_handler
        async def handle_discover(params):
            return DiscoverResult(resources=[])

        # Handler should be registered
        assert server._low_level._handlers.get("adp.discover") is not None

    def test_execute_handler_decorator(self):
        """Test registering an execute handler with decorator."""
        server = ADPServer("test-server")

        @server.execute_handler
        async def handle_execute(params):
            return ExecuteResult(results=[])

        assert server._low_level._handlers.get("adp.execute") is not None

    @pytest.mark.asyncio
    async def test_handle_initialize(self):
        """Test handling initialize request."""
        server = ADPServer("test-server", version="1.0.0")

        message = (
            '{"jsonrpc":"2.0","id":1,"method":"adp.initialize",'
            '"params":{"protocolVersion":"2026-01-20","capabilities":{},'
            '"clientInfo":{"name":"test-client","version":"1.0.0"}}}'
        )

        response = await server.handle_message(message)
        assert response is not None

        import json

        data = json.loads(response)
        assert data["jsonrpc"] == "2.0"
        assert data["id"] == 1
        assert "result" in data
        assert data["result"]["serverInfo"]["name"] == "test-server"

    @pytest.mark.asyncio
    async def test_handle_ping(self):
        """Test handling ping request."""
        server = ADPServer("test-server")

        # First initialize
        init_msg = (
            '{"jsonrpc":"2.0","id":1,"method":"adp.initialize",'
            '"params":{"protocolVersion":"2026-01-20","capabilities":{},'
            '"clientInfo":{"name":"test-client","version":"1.0.0"}}}'
        )
        await server.handle_message(init_msg)

        # Then ping
        ping_msg = """{"jsonrpc":"2.0","id":2,"method":"adp.ping","params":{}}"""
        response = await server.handle_message(ping_msg)

        import json

        data = json.loads(response)
        assert data["id"] == 2
        assert "result" in data

    @pytest.mark.asyncio
    async def test_handle_discover(self):
        """Test handling discover request."""
        server = ADPServer("test-server")

        @server.discover_handler
        async def handle_discover(params):
            return DiscoverResult(
                resources=[
                    Resource(
                        resource_id="com.example:users",
                        summary="User data",
                    )
                ]
            )

        # Initialize first
        init_msg = (
            '{"jsonrpc":"2.0","id":1,"method":"adp.initialize",'
            '"params":{"protocolVersion":"2026-01-20","capabilities":{},'
            '"clientInfo":{"name":"test-client","version":"1.0.0"}}}'
        )
        await server.handle_message(init_msg)

        # Discover
        discover_msg = """{"jsonrpc":"2.0","id":2,"method":"adp.discover","params":{}}"""
        response = await server.handle_message(discover_msg)

        import json

        data = json.loads(response)
        assert data["id"] == 2
        assert len(data["result"]["resources"]) == 1
        assert data["result"]["resources"][0]["resourceId"] == "com.example:users"

    @pytest.mark.asyncio
    async def test_method_not_found(self):
        """Test handling unknown method."""
        server = ADPServer("test-server")

        message = """{"jsonrpc":"2.0","id":1,"method":"unknown.method","params":{}}"""
        response = await server.handle_message(message)

        import json

        data = json.loads(response)
        assert "error" in data
        assert data["error"]["code"] == -32601  # Method not found

    @pytest.mark.asyncio
    async def test_not_initialized_error(self):
        """Test error when calling methods before initialization."""
        server = ADPServer("test-server")

        @server.discover_handler
        async def handle_discover(params):
            return DiscoverResult(resources=[])

        # Try to discover without initializing
        discover_msg = """{"jsonrpc":"2.0","id":1,"method":"adp.discover","params":{}}"""
        response = await server.handle_message(discover_msg)

        import json

        data = json.loads(response)
        assert "error" in data
        assert "not initialized" in data["error"]["message"].lower()
