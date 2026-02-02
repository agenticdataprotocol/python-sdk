# ADP Python SDK

Python SDK for the Agentic Data Protocol (ADP) - a deterministic, policy-aware protocol that allows AI agents to access heterogeneous data systems safely and reproducibly via a unified intent interface.

## Installation

```bash
# Using uv (recommended)
uv add adp-sdk

# Using pip
pip install adp-sdk
```

## Quick Start

### Creating an ADP Server

```python
from adp_sdk import ADPServer
from adp_sdk.types import (
    DiscoverResult,
    DescribeResult,
    ExecuteResult,
    Resource,
)

# Create server instance
server = ADPServer("my-data-server")

@server.discover_handler
async def handle_discover(params):
    """Return available resources."""
    return DiscoverResult(
        resources=[
            Resource(
                resourceId="com.example:users",
                summary="User data",
                intentClasses=["QUERY", "LOOKUP"],
            )
        ]
    )

@server.describe_handler
async def handle_describe(params):
    """Return resource schema and capabilities."""
    # Implementation here
    pass

@server.execute_handler
async def handle_execute(params):
    """Execute intent against resource."""
    # Implementation here
    pass

# Run with stdio transport
if __name__ == "__main__":
    server.run(transport="stdio")
```

### Running with Different Transports

```python
# stdio transport (for CLI integration)
server.run(transport="stdio")

# Streamable HTTP transport (for web integration)
server.run(transport="streamable-http", host="0.0.0.0", port=8000)
```

## Protocol Overview

ADP uses **JSON-RPC 2.0** as its transport format. The protocol defines the following methods:

| Method           | Purpose                                         |
| ---------------- | ----------------------------------------------- |
| `adp.initialize` | Establish connection and negotiate capabilities |
| `adp.ping`       | Health check                                    |
| `adp.discover`   | Browse available resources                      |
| `adp.describe`   | Get usage contract for a resource               |
| `adp.validate`   | Dry-run validation of Intent IR                 |
| `adp.execute`    | Execute Intent IR against backend               |

## Intent Classes

| Category  | Intent       | Description                                        |
| --------- | ------------ | -------------------------------------------------- |
| READ      | `LOOKUP`     | Retrieve single entity by unique key               |
| READ      | `QUERY`      | Retrieve entity set using boolean predicates       |
| WRITE     | `INGEST`     | Create/append new data                             |
| WRITE     | `REVISE`     | Update existing entries                            |
| COGNITIVE | `SYNTHESIZE` | Transform/extract structure from unstructured data |

## Development

```bash
# Install development dependencies
uv sync --group dev

# Run tests
uv run pytest

# Type checking
uv run pyright

# Linting
uv run ruff check .
```

## License

Apache-2.0
