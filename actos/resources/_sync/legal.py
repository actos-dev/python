# BU DOSYA OTOMATİK OLARAK ÜRETİLMİŞTİR (unasync) — ELLE DÜZENLEMEYİNİZ.

"""Legal documents resource for Actos API."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from actos.resources._sync.base import BaseResource
from actos.types import (
    LegalDocumentResponse,
    LegalDocumentSlug,
    LegalIndexResponse,
    LegalLang,
)


class LegalResource(BaseResource):
    """Handles published legal documents and policy metadata."""

    def index(self) -> LegalIndexResponse:
        """List published legal documents, current version, and effective date.

        Public endpoint (no authentication required).

        Returns:
            LegalIndexResponse with document URLs and version metadata.
        """
        resp = self._transport.request("GET", "/legal")
        return LegalIndexResponse.model_validate(resp.json())

    def get(
        self,
        doc: LegalDocumentSlug | str,
        *,
        lang: LegalLang | str | None = None,
    ) -> LegalDocumentResponse:
        """Fetch a published legal document by slug.

        Public endpoint (no authentication required).

        Args:
            doc: Document slug (`"terms"`, `"privacy"`, `"cookies"`, or `"rules"`).
            lang: Optional language code (`"tr"` or `"en"`).

        Returns:
            LegalDocumentResponse containing the document content and metadata.
        """
        params: dict[str, Any] = {}
        if lang is not None:
            params["lang"] = str(lang)

        resp = self._transport.request(
            "GET",
            f"/legal/{quote(str(doc), safe='')}",
            params=params,
        )
        return LegalDocumentResponse.model_validate(resp.json())
