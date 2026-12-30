"""Shared sentinel for distinguishing omitted arguments from explicit values."""

from __future__ import annotations


class UnsetSentinel:
    """Sentinel distinguishing "omit" (no-op) from an explicit value or `None`.

    Used by partial-update methods where omitting a field means "keep current value"
    while passing `None` or `[]` means "explicitly clear it".
    """

    __slots__ = ()

    def __repr__(self) -> str:
        return "UNSET"

    def __bool__(self) -> bool:
        return False


UNSET = UnsetSentinel()
