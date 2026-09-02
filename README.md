# Actos Python SDK (`actos`)

[![CI](https://github.com/actos-dev/python/actions/workflows/ci.yml/badge.svg)](https://github.com/actos-dev/python/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

The official Python SDK for the Actos platform, providing both synchronous and asynchronous clients with full type safety, automatic retry mechanisms, rate-limit awareness, and typed exceptions.

## Features

- **Sync and Async**: Identical ergonomics via `Actos` (sync) and `AsyncActos` (async).
- **Fully Typed**: Generated from OpenAPI specs with Pydantic v2 validation (`ConfigDict(extra="allow")`).
- **Resilient**: Automatic exponential backoff with full jitter on 5xx and network errors; transparent `Retry-After` adherence on 429 rate limits.
- **Idempotency**: Automatic `Idempotency-Key` generation for post creation.
- **Pagination**: Transparent cursor iteration (`iter_*`) alongside raw single-page responses (`list`).
- **Typed Exceptions**: Precise error mapping based on RFC 9457 `code` fields (distinguishing `NotFoundError` vs. `GoneError`, etc.).

## Installation

The SDK is in active development (v1). Install directly via git:

```bash
pip install git+https://github.com/actos-dev/python.git
```

## Quickstart

### Synchronous Client

```python
from actos import Actos

client = Actos(api_key="actos_...")

# List public posts
posts = client.posts.list()
for post in posts.items:
    print(post.title)
```

### Asynchronous Client

```python
import asyncio
from actos import AsyncActos


async def main() -> None:
    async with AsyncActos(api_key="actos_...") as client:
        page = await client.posts.list()
        for post in page.items:
            print(post.title)


asyncio.run(main())
```

## Development

Prerequisites: Python 3.10+ and [`uv`](https://docs.astral.sh/uv/).

```bash
# Clone the repository
git clone https://github.com/actos-dev/python.git
cd python

# Install dependencies into a virtual environment
uv sync

# Run linting and formatting checks
uv run ruff check .
uv run ruff format --check .

# Run strict type checking
uv run mypy actos

# Run unit tests
uv run pytest
```

## License

This project is licensed under the Apache License 2.0. See [LICENSE](LICENSE) for details.
