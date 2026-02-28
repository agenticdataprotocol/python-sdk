# ADP Python SDK

Python SDK for the Agentic Data Protocol (ADP) - a deterministic, policy-aware protocol that allows AI agents to access heterogeneous data systems safely and reproducibly via a unified intent interface.

## Installation

```bash
# Using uv (recommended)
uv add adp-sdk

# Using pip
pip install adp-sdk
```

## Development

```bash
# Install development dependencies
uv sync --all-extras

# Run tests
uv run pytest

# Type checking
uv run pyright

# Linting
uv run ruff check .
```

## License

Apache-2.0
