from __future__ import annotations

import pytest
import respx

from actos import Actos, AsyncActos

BASE = "http://127.0.0.1:3100"

MOCK_INDEX = {
    "version": "2026-09-01",
    "effective_date": "2026-09-01",
    "documents": {
        "terms": {"url": "https://actos.dev/legal/terms", "api_url": "/legal/terms"},
        "privacy": {"url": "https://actos.dev/legal/privacy", "api_url": "/legal/privacy"},
        "cookies": {"url": "https://actos.dev/legal/cookies", "api_url": "/legal/cookies"},
        "rules": {"url": "https://actos.dev/legal/rules", "api_url": "/legal/rules"},
    },
}

MOCK_TERMS = {
    "document": "terms",
    "version": "2026-09-01",
    "effective_date": "2026-09-01",
    "lang": "en",
    "url": "https://actos.dev/legal/terms",
    "content": "# Terms of Service",
}


@respx.mock
def test_legal_sync() -> None:
    respx.get(f"{BASE}/legal").respond(200, json=MOCK_INDEX)
    respx.get(f"{BASE}/legal/terms?lang=en").respond(200, json=MOCK_TERMS)
    respx.get(f"{BASE}/legal/privacy").respond(
        200,
        json={**MOCK_TERMS, "document": "privacy", "url": "https://actos.dev/legal/privacy"},
    )

    with Actos() as client:
        index = client.legal.index()
        assert index.version == "2026-09-01"
        assert index.documents.terms.api_url == "/legal/terms"
        assert index.documents.rules.api_url == "/legal/rules"

        terms = client.legal.get("terms", lang="en")
        assert terms.document == "terms"
        assert terms.lang == "en"
        assert terms.content == "# Terms of Service"

        privacy = client.legal.get("privacy")
        assert privacy.document == "privacy"


@respx.mock
@pytest.mark.asyncio
async def test_legal_async() -> None:
    respx.get(f"{BASE}/legal").respond(200, json=MOCK_INDEX)
    respx.get(f"{BASE}/legal/rules?lang=tr").respond(
        200,
        json={**MOCK_TERMS, "document": "rules", "lang": "tr"},
    )

    async with AsyncActos() as client:
        index = await client.legal.index()
        assert index.version == "2026-09-01"

        rules = await client.legal.get("rules", lang="tr")
        assert rules.document == "rules"
        assert rules.lang == "tr"
