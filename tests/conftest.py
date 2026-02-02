"""Pytest configuration and fixtures for adp_sdk tests."""

import pytest


@pytest.fixture
def sample_resource():
    """Create a sample resource for testing."""
    from adp_sdk.types import Resource

    return Resource(
        resource_id="com.example:users",
        version=1,
        intent_classes=["QUERY", "LOOKUP"],
        summary="User data",
        tags=["users", "example"],
    )


@pytest.fixture
def sample_discover_result(sample_resource):
    """Create a sample discover result."""
    from adp_sdk.types import DiscoverResult

    return DiscoverResult(resources=[sample_resource])
